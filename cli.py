"""Command-line interface for MindCheck.

Usage:
    python cli.py --example
    python cli.py --mood 3 --energy 3 --stress 4
    python cli.py --board
    python cli.py --rejections
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

MindCheck is a self-help support tool, not medical advice. It does
not diagnose anything and it is not a substitute for professional
mental-health support. All check-ins, peer notes and rejections in
the built-in lists are fictional DEMO data. If you are in crisis,
contact a real professional or a local helpline — do not rely on
this tool.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from checker import (
    CRISIS_NOTE,
    DEMO_CHECKINS,
    DEMO_REJECTIONS,
    DISCLAIMER,
    PEER_TAGS,
    WHEN_TO_SEEK_HELP,
    CheckIn,
    checkin_streak,
    checkin_trend,
    demo_checkin_today,
    peer_board,
    reframe_rejection,
    rejection_summary,
    score_checkin,
    validate_scale,
    wellbeing_score,
)


def _print_checkin_result(result) -> None:
    checkin = result.checkin
    print(f"\nCheck-in for {checkin.day} (DEMO data)")
    print("=" * 64)
    print(f"  Mood:   {checkin.mood}/5")
    print(f"  Energy: {checkin.energy}/5")
    print(f"  Stress: {checkin.stress}/5")
    if checkin.note:
        print(f"  Note:   {checkin.note}")
    print(f"\nWellbeing score: {result.score}/100 — {result.band}")
    print(f"\n{result.reading}")
    print(f"\nHow the score was worked out:\n  {result.explanation}")
    print("\nCoping tools for today:")
    _print_tools(result.tools)
    if result.score < 60:
        print(f"\nWhen to seek professional help:\n  {WHEN_TO_SEEK_HELP}")


def _print_tools(tools: list[dict]) -> None:
    for tool in tools:
        print(f"\n  [{tool['kind']}] {tool['name']}")
        if "steps" in tool:
            for step in tool["steps"]:
                print(f"    - {step}")
        if "prompts" in tool:
            for prompt in tool["prompts"]:
                print(f"    - {prompt}")


def _print_trend(checkins) -> None:
    trend = checkin_trend(checkins)
    print(f"\nTrend over the last {trend.checkins_used} check-in(s): "
          f"{trend.direction}")
    print(f"  {trend.explanation}")
    print("\n  Recent scores (DEMO data):")
    for checkin in sorted(checkins, key=lambda c: c.day):
        print(f"    {checkin.day}: {wellbeing_score(checkin)}/100 "
              f"(mood {checkin.mood}, energy {checkin.energy}, "
              f"stress {checkin.stress})")


def _print_streak(checkins) -> None:
    streak = checkin_streak(checkins)
    print(f"\nStreak: {streak.current_streak} day(s) in a row "
          f"(longest ever: {streak.longest_streak} day(s), "
          f"{streak.total_checkins} check-in(s) total)")
    print(f"  {streak.explanation}")


def _print_board(tag=None) -> None:
    notes = peer_board(tag)
    heading = f"Peer-support board (DEMO — fictional notes only)"
    if tag:
        heading += f" — tag: {tag}"
    print(f"\n{heading}")
    print("=" * 64)
    if not notes:
        print("No DEMO notes with that tag. Tags: "
              + ", ".join(PEER_TAGS) + ".")
        return
    for note in notes:
        print(f"\n  {note.author} — [{note.tag}]")
        print(f"  \"{note.text}\"")


def _print_rejections(entries) -> None:
    summary = rejection_summary(entries)
    print("\nRejection log — rejections reframed as data "
          "(DEMO — fictional entries only)")
    print("=" * 64)
    print(f"  Applications sent: {summary.applications}")
    print(f"  Interviews reached: {summary.interviews}")
    print(f"  Rejections: {summary.rejections} | "
          f"No reply: {summary.no_replies}")
    print(f"  Response rate: {summary.response_rate}% "
          f"(interviews / applications x 100)")
    print(f"  Rejection rate: {summary.rejection_rate}%")
    print(f"  Furthest stage reached: {summary.furthest_stage or '—'}")
    print(f"\n  {summary.reframe}")
    for entry in summary.entries:
        print(f"\n  {entry.day} — {entry.employer}: {entry.role}")
        print(f"    Stage: {entry.stage} | Outcome: {entry.outcome}")
        print(f"    {reframe_rejection(entry)}")


def _checkin_json(result) -> dict:
    return {
        "date": str(result.checkin.day),
        "mood": result.checkin.mood,
        "energy": result.checkin.energy,
        "stress": result.checkin.stress,
        "note": result.checkin.note,
        "score": result.score,
        "band": result.band,
        "reading": result.reading,
        "explanation": result.explanation,
        "tools": result.tools,
        "demo": True,
    }


def _example_json() -> dict:
    result = score_checkin(demo_checkin_today())
    trend = checkin_trend(DEMO_CHECKINS)
    streak = checkin_streak(DEMO_CHECKINS)
    summary = rejection_summary(DEMO_REJECTIONS)
    return {
        "checkin": _checkin_json(result),
        "trend": {
            "direction": trend.direction,
            "checkins_used": trend.checkins_used,
            "earlier_average": trend.earlier_average,
            "later_average": trend.later_average,
            "change": trend.change,
            "explanation": trend.explanation,
        },
        "streak": {
            "total_checkins": streak.total_checkins,
            "current_streak": streak.current_streak,
            "longest_streak": streak.longest_streak,
            "explanation": streak.explanation,
        },
        "peer_notes": [
            {"author": n.author, "tag": n.tag, "text": n.text,
             "demo": True}
            for n in peer_board()
        ],
        "rejection_summary": {
            "applications": summary.applications,
            "interviews": summary.interviews,
            "rejections": summary.rejections,
            "no_replies": summary.no_replies,
            "response_rate": summary.response_rate,
            "rejection_rate": summary.rejection_rate,
            "furthest_stage": summary.furthest_stage,
            "reframe": summary.reframe,
            "demo": True,
        },
        "disclaimer": DISCLAIMER,
        "demo": True,
    }


def _ask_scale(prompt: str) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            return validate_scale(raw, prompt.split()[0].lower())
        except ValueError as exc:
            print(f"Error: {exc} Try again (1–5).")


def _interactive() -> CheckIn:
    print("Daily check-in (DEMO data — nothing is saved or sent "
          "anywhere)\n")
    print("Answer each question from 1 to 5. There are no wrong "
          "answers — this is about how today feels, not how it "
          "should feel.\n")
    mood = _ask_scale("Mood today (1 = very low, 5 = very good): ")
    energy = _ask_scale("Energy today (1 = very low, 5 = very good): ")
    stress = _ask_scale("Stress today (1 = very low, 5 = very high): ")
    note = input("One line about today (optional, press Enter to "
                 "skip): ").strip()
    return CheckIn(date.today(), mood, energy, stress, note=note)


def _example() -> None:
    """The DEMO example: one check-in, trend, streak, board, log."""
    result = score_checkin(demo_checkin_today())
    _print_checkin_result(result)
    _print_trend(DEMO_CHECKINS)
    _print_streak(DEMO_CHECKINS)
    _print_board()
    _print_rejections(DEMO_REJECTIONS)
    print(f"\n{DISCLAIMER}")
    print(f"\n{CRISIS_NOTE}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="MindCheck — daily check-in, peer support and "
                    "coping tools for people in long job searches. "
                    "Self-help only, not medical advice. All data "
                    "is fictional DEMO data."
    )
    parser.add_argument("--mood", type=int,
                        help="Mood today, 1–5 (1 = very low, "
                             "5 = very good)")
    parser.add_argument("--energy", type=int,
                        help="Energy today, 1–5 (1 = very low, "
                             "5 = very good)")
    parser.add_argument("--stress", type=int,
                        help="Stress today, 1–5 (1 = very low, "
                             "5 = very high)")
    parser.add_argument("--board", action="store_true",
                        help="Show the DEMO peer-support board")
    parser.add_argument("--tag",
                        help="Filter the peer board by tag "
                             "(e.g. rejection, interview, rest)")
    parser.add_argument("--rejections", action="store_true",
                        help="Show the DEMO rejection log and its "
                             "response-rate summary")
    parser.add_argument("--example", action="store_true",
                        help="Run the built-in DEMO example: one "
                             "check-in, trend, streak, peer board "
                             "and rejection log")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter today's check-in interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    if args.example:
        if args.json:
            print(json.dumps(_example_json(), indent=2))
        else:
            _example()
        return 0

    if args.board:
        _print_board(args.tag)
        return 0

    if args.rejections:
        _print_rejections(DEMO_REJECTIONS)
        return 0

    if args.interactive or len(sys.argv) == 1:
        checkin = _interactive()
    elif args.mood is not None or args.energy is not None \
            or args.stress is not None:
        if args.mood is None or args.energy is None \
                or args.stress is None:
            print("Error: give all three — --mood, --energy and "
                  "--stress (each 1–5).")
            return 2
        try:
            checkin = CheckIn(date.today(), args.mood, args.energy,
                              args.stress)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 2
    else:
        checkin = _interactive()

    result = score_checkin(checkin)
    if args.json:
        print(json.dumps(_checkin_json(result), indent=2))
    else:
        _print_checkin_result(result)
        print(f"\n{DISCLAIMER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
