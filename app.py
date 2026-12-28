"""Web UI for MindCheck (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8028
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
check-ins, peer notes and rejections shown are fictional DEMO data.

MindCheck is a self-help support tool, not medical advice. It does
not diagnose anything and it is not a substitute for professional
mental-health support. If you are in crisis, contact a real
professional or a local helpline — do not rely on this tool.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    CRISIS_NOTE,
    DEMO_CHECKINS,
    DEMO_REJECTIONS,
    DISCLAIMER,
    WHEN_TO_SEEK_HELP,
    CheckIn,
    checkin_streak,
    checkin_trend,
    peer_board,
    reframe_rejection,
    rejection_summary,
    score_checkin,
    wellbeing_score,
)

# Check-ins submitted through this web UI live only in memory while
# the server runs. They start from the fictional DEMO list.
CHECKINS: list[CheckIn] = list(DEMO_CHECKINS)

SCALE_OPTIONS = (
    ("1", "1 — very low"),
    ("2", "2 — low"),
    ("3", "3 — okay"),
    ("4", "4 — good"),
    ("5", "5 — very good"),
)

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>MindCheck — daily check-in for job seekers (DEMO)</title>
<style>
body {{ font-family: sans-serif; max-width: 860px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
select, input[type=text] {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
.crisis {{ background: #fde8e8; border: 1px solid #b3261e; padding: 0.75em; }}
.score {{ background: #e8f4fd; border: 1px solid #7fb3d5; padding: 0.75em; margin-top: 1em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }}
blockquote {{ background: #f6f6f6; border-left: 4px solid #7fb3d5; margin: 0.5em 0; padding: 0.5em 1em; }}
</style></head>
<body>
<h1>MindCheck</h1>
<p>Job searches can run for months, and the rejections pile up with
no support and nobody talking about the toll. Check in each day —
mood, energy and stress — see a plain-language score and trend,
get a coping tool matched to how today feels, read encouragement
from other job seekers, and turn your rejections into data instead
of a verdict on your worth. Everything runs on this computer —
nothing you enter leaves it.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> every check-in, peer note
and rejection shown here is fictional, invented for demonstration
only. There is no live data source behind this tool, and no real
person, organisation or clinic is named.</p>
<p class="crisis"><b>Not medical advice:</b> MindCheck is a self-help
support tool. It does not diagnose anything and it is not a
substitute for professional mental-health support. {crisis}</p>
<form method="post" action="/">
  <label>Mood today (1 = very low, 5 = very good)
    <select name="mood">{mood_options}</select></label>
  <label>Energy today (1 = very low, 5 = very good)
    <select name="energy">{energy_options}</select></label>
  <label>Stress today (1 = very low, 5 = very high)
    <select name="stress">{stress_options}</select></label>
  <label>One line about today (optional)
    <input type="text" name="note" value=""></label>
  <button type="submit">Check in</button>
</form>
{result}
{trend}
{board}
{rejections}
<p>{disclaimer}</p>
</body></html>
"""

RESULT_HTML = """<hr>
<div class="score">
<h2>Your check-in — {score}/100: {band}</h2>
<p>{reading}</p>
<p><b>How the score was worked out:</b> {explanation}</p>
<h3>Coping tools for today</h3>
{tools}
{help_box}
</div>
"""

TOOL_HTML = """<h4>[{kind}] {name}</h4>
<ul>{items}</ul>
"""

HELP_HTML = """<p><b>When to seek professional help:</b> {help}</p>"""

TREND_HTML = """<hr>
<h2>Trend — last {used} check-in(s): {direction}</h2>
<p>{explanation}</p>
<table>
<tr><th>Date</th><th>Mood</th><th>Energy</th><th>Stress</th>
<th>Score</th><th>Note (DEMO)</th></tr>
{rows}
</table>
<p>{streak}</p>
"""

BOARD_HTML = """<hr>
<h2>Peer-support board (DEMO — fictional notes only)</h2>
{notes}
"""

NOTE_HTML = """<blockquote><b>{author}</b> [{tag}]<br>{text}</blockquote>
"""

REJECTIONS_HTML = """<hr>
<h2>Rejection log — rejections as data (DEMO — fictional entries only)</h2>
<p>Applications sent: <b>{applications}</b> | Interviews reached:
<b>{interviews}</b> | Rejections: <b>{rejections}</b> | No reply:
<b>{no_replies}</b><br>
Response rate: <b>{response_rate}%</b> (interviews / applications
&times; 100) | Rejection rate: <b>{rejection_rate}%</b> | Furthest
stage reached: <b>{furthest}</b></p>
<p>{reframe}</p>
<table>
<tr><th>Date</th><th>Employer (DEMO)</th><th>Role</th><th>Stage</th>
<th>Outcome</th><th>Reframe</th></tr>
{rows}
</table>
"""


def _select_options(selected: str) -> str:
    rows = []
    for value, label in SCALE_OPTIONS:
        sel = "selected" if value == selected else ""
        rows.append(
            f'<option value="{value}" {sel}>'
            f"{html.escape(label)}</option>"
        )
    return "\n".join(rows)


def _render_tools(tools: list[dict]) -> str:
    parts = []
    for tool in tools:
        items = ""
        for step in tool.get("steps", []):
            items += f"<li>{html.escape(step)}</li>"
        for prompt in tool.get("prompts", []):
            items += f"<li>{html.escape(prompt)}</li>"
        parts.append(TOOL_HTML.format(
            kind=html.escape(tool["kind"]),
            name=html.escape(tool["name"]),
            items=items,
        ))
    return "".join(parts)


def _render_result(result) -> str:
    help_box = ""
    if result.score < 60:
        help_box = HELP_HTML.format(help=html.escape(WHEN_TO_SEEK_HELP))
    return RESULT_HTML.format(
        score=result.score,
        band=html.escape(result.band),
        reading=html.escape(result.reading),
        explanation=html.escape(result.explanation),
        tools=_render_tools(result.tools),
        help_box=help_box,
    )


def _render_trend() -> str:
    trend = checkin_trend(CHECKINS)
    streak = checkin_streak(CHECKINS)
    rows = "".join(
        "<tr><td>{day}</td><td>{mood}</td><td>{energy}</td>"
        "<td>{stress}</td><td>{score}/100</td><td>{note}</td></tr>".format(
            day=html.escape(str(c.day)),
            mood=c.mood,
            energy=c.energy,
            stress=c.stress,
            score=wellbeing_score(c),
            note=html.escape(c.note or "—"),
        )
        for c in sorted(CHECKINS, key=lambda c: c.day)
    )
    return TREND_HTML.format(
        used=trend.checkins_used,
        direction=html.escape(trend.direction),
        explanation=html.escape(trend.explanation),
        rows=rows,
        streak=html.escape(streak.explanation),
    )


def _render_board() -> str:
    notes = "".join(
        NOTE_HTML.format(
            author=html.escape(n.author),
            tag=html.escape(n.tag),
            text=html.escape(n.text),
        )
        for n in peer_board()
    )
    return BOARD_HTML.format(notes=notes)


def _render_rejections() -> str:
    summary = rejection_summary(DEMO_REJECTIONS)
    rows = "".join(
        "<tr><td>{day}</td><td>{employer}</td><td>{role}</td>"
        "<td>{stage}</td><td>{outcome}</td><td>{reframe}</td></tr>".format(
            day=html.escape(str(e.day)),
            employer=html.escape(e.employer),
            role=html.escape(e.role),
            stage=html.escape(e.stage),
            outcome=html.escape(e.outcome),
            reframe=html.escape(reframe_rejection(e)),
        )
        for e in summary.entries
    )
    return REJECTIONS_HTML.format(
        applications=summary.applications,
        interviews=summary.interviews,
        rejections=summary.rejections,
        no_replies=summary.no_replies,
        response_rate=summary.response_rate,
        rejection_rate=summary.rejection_rate,
        furthest=html.escape(summary.furthest_stage or "—"),
        reframe=html.escape(summary.reframe),
        rows=rows,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, mood="3", energy="3", stress="3", result="") -> str:
        return FORM_HTML.format(
            crisis=html.escape(CRISIS_NOTE),
            mood_options=_select_options(mood),
            energy_options=_select_options(energy),
            stress_options=_select_options(stress),
            result=result,
            trend=_render_trend(),
            board=_render_board(),
            rejections=_render_rejections(),
            disclaimer=html.escape(DISCLAIMER),
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(self._page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        mood = get("mood") or "3"
        energy = get("energy") or "3"
        stress = get("stress") or "3"
        note = get("note")
        try:
            checkin = CheckIn(date.today(), int(mood), int(energy),
                              int(stress), note=note)
            CHECKINS.append(checkin)
            rendered = _render_result(score_checkin(checkin))
        except ValueError as exc:
            rendered = (
                "<hr><p><b>Error:</b> "
                f"{html.escape(str(exc))}</p>"
                "<p>Each answer must be a whole number from 1 to 5.</p>"
            )
        self._send(self._page(mood=mood, energy=energy, stress=stress,
                              result=rendered))


def main() -> None:
    parser = argparse.ArgumentParser(description="MindCheck web UI")
    parser.add_argument("--port", type=int, default=8028)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
