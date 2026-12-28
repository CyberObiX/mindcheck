"""MindCheck — core logic for daily check-ins during a long job search (DEMO data).

What this tool does:
  1. Takes a daily check-in — mood, energy and stress, each on a
     1–5 scale — and turns it into a wellbeing score out of 100,
     with a plain-language reading of what the score means.
  2. Tracks the trend over the last N check-ins (improving, stable
     or declining) and explains how the trend was worked out.
  3. Suggests coping tools matched to the score: a breathing
     exercise, reframing prompts, small-win actions, and guidance
     on when to seek professional help.
  4. Tracks check-in streaks — how many days in a row you have
     checked in, and your longest streak.
  5. Shows a peer-support board of fictional DEMO encouragement
     notes from other (invented) job seekers.
  6. Keeps a rejection log that reframes each rejection as data:
     applications sent, interviews reached, and response rate —
     so a "no" becomes a number you can learn from, not a verdict
     on your worth.

What it does NOT do: this is a self-help support tool, not medical
advice. It does not diagnose anything, it does not replace a
professional, and it has no live data source — every check-in,
note and rejection in the built-in lists is fictional DEMO data,
invented so the logic can be demonstrated and tested. No real
person, organisation or clinic is named anywhere in this project.
If you are in crisis, contact a real professional or a local
helpline — do not rely on this tool.

Wellbeing score (explained in full in ``wellbeing_score``):
  stress is flipped first, because high stress is bad while high
  mood and energy are good:
      calm = 6 - stress          (stress 5 -> calm 1, stress 1 -> calm 5)
  then the three 1–5 numbers are added and scaled to 0–100:
      score = round((mood + energy + calm) / 15 * 100)
  So a perfect day (mood 5, energy 5, stress 1) scores 100, and
  the hardest day (mood 1, energy 1, stress 5) scores 20. The
  lowest possible score is 20, not 0 — because even on the worst
  day, the fact that you checked in counts for something.

Bands, from the score:
  80–100  IN A GOOD PLACE — things feel steady; keep the habits
          that got you here and bank a small win.
  60–79   DOING OKAY      — mostly coping; a low-effort tool today
          can keep the day from sliding.
  40–59   HOLDING ON      — the search is wearing you down; use a
          calming tool first, then one small win.
  20–39   RUNNING ON EMPTY — today is hard, and that is information,
          not failure; rest first, and reach out to someone.

Trend (explained in full in ``checkin_trend``):
  Take the last N check-ins in date order. Split them into an
  earlier half and a later half, average the wellbeing score of
  each half, and compare:
      later average - earlier average >= +5  -> IMPROVING
      later average - earlier average <= -5  -> DECLINING
      anything in between                   -> STABLE
  A 5-point gap is used so that one slightly better or worse day
  does not flip the trend — the trend only moves when the change
  is big enough to notice.

Rejection log (explained in full in ``rejection_summary``):
  response rate = interviews reached / applications sent x 100
  rejection rate = rejections / applications sent x 100
  A rejection is recorded with the stage it reached (application,
  screening, interview, final round), so the log shows how far
  you are getting — getting to interviews and then hearing "no"
  is a different story from hearing nothing at all, and the
  reframe for each entry says so.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

DISCLAIMER = (
    "MindCheck is a self-help support tool, not medical advice. "
    "It does not diagnose anything and it is not a substitute for "
    "professional mental-health support. If you are in crisis, or "
    "feeling unsafe, please contact a real professional or a local "
    "helpline right away — do not rely on this tool."
)

CRISIS_NOTE = (
    "If you are in crisis, please reach out to a real person now: "
    "a trusted friend or family member, your doctor, or a local "
    "crisis helpline in your country. You do not have to carry "
    "this alone."
)

# ---------------------------------------------------------------------------
# Check-ins
# ---------------------------------------------------------------------------

SCALE_MIN = 1
SCALE_MAX = 5

SCALE_LABELS = {
    1: "very low",
    2: "low",
    3: "okay",
    4: "good",
    5: "very good",
}


def validate_scale(value: int | str, name: str) -> int:
    """Validate one 1–5 scale answer and return it as an int.

    Raises ValueError for anything that is not a whole number
    from 1 to 5. ``name`` is used in the error message (e.g.
    "mood", "energy", "stress").
    """
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValueError(
            f"{name} must be a whole number from 1 to 5, got {value!r}."
        ) from None
    if number < SCALE_MIN or number > SCALE_MAX:
        raise ValueError(
            f"{name} must be between 1 and 5, got {number}."
        )
    return number


@dataclass
class CheckIn:
    """One daily check-in: mood, energy and stress on 1–5 scales."""

    day: date
    mood: int    # 1 = very low, 5 = very good
    energy: int  # 1 = very low, 5 = very good
    stress: int  # 1 = very low, 5 = very high (flipped in the score)
    note: str = ""  # optional one-line note about the day (DEMO data)

    def __post_init__(self) -> None:
        self.mood = validate_scale(self.mood, "mood")
        self.energy = validate_scale(self.energy, "energy")
        self.stress = validate_scale(self.stress, "stress")


@dataclass
class CheckInResult:
    """One check-in, scored and explained."""

    checkin: CheckIn
    score: int  # wellbeing score, 20–100
    band: str  # IN A GOOD PLACE / DOING OKAY / HOLDING ON / RUNNING ON EMPTY
    reading: str  # plain-language reading of the score
    explanation: str  # how the score was worked out, step by step
    tools: list[dict]  # coping tools matched to this score


# ---------------------------------------------------------------------------
# Wellbeing score and bands
# ---------------------------------------------------------------------------


def wellbeing_score(checkin: CheckIn) -> int:
    """Wellbeing score out of 100 for one check-in.

    Stress is flipped first (calm = 6 - stress), because high
    stress is bad while high mood and energy are good. Then:
        score = round((mood + energy + calm) / 15 * 100)
    A perfect day (5, 5, 1) scores 100; the hardest day
    (1, 1, 5) scores 20 — the floor is 20, not 0, because
    checking in at all still counts.
    """
    calm = 6 - checkin.stress
    total = checkin.mood + checkin.energy + calm
    return round(total / 15 * 100)


def wellbeing_band(score: int) -> tuple[str, str]:
    """Return (band, reading) for a wellbeing score.

    80–100  IN A GOOD PLACE
    60–79   DOING OKAY
    40–59   HOLDING ON
    20–39   RUNNING ON EMPTY
    """
    if score >= 80:
        return "IN A GOOD PLACE", (
            "Things feel steady today. Your mood and energy are "
            "holding up and stress is manageable. Keep doing what "
            "is working, and bank a small win while you have the "
            "energy for it."
        )
    if score >= 60:
        return "DOING OKAY", (
            "You are mostly coping. Something is pulling at you — "
            "low energy or rising stress — but you are still in "
            "the game. A low-effort tool today can keep the day "
            "from sliding."
        )
    if score >= 40:
        return "HOLDING ON", (
            "The search is wearing you down. That is not a "
            "failure — it is what months of rejection do to a "
            "person. Use a calming tool first, then one small win. "
            "You do not have to fix everything today."
        )
    return "RUNNING ON EMPTY", (
        "Today is hard, and that is information, not failure. "
        "Rest comes first — no applications, no inbox, no "
        "refreshing job boards. Do one kind thing for yourself, "
        "and reach out to someone if you can. If this feeling "
        "lasts for weeks, please talk to a professional."
    )


def score_checkin(checkin: CheckIn) -> CheckInResult:
    """Score one check-in and explain the result, step by step."""
    score = wellbeing_score(checkin)
    band, reading = wellbeing_band(score)
    calm = 6 - checkin.stress
    explanation = (
        f"Mood {checkin.mood}/5 ({SCALE_LABELS[checkin.mood]}), "
        f"energy {checkin.energy}/5 ({SCALE_LABELS[checkin.energy]}), "
        f"stress {checkin.stress}/5 — stress is flipped to calm "
        f"{calm}/5, because high stress counts against wellbeing. "
        f"({checkin.mood} + {checkin.energy} + {calm}) / 15 x 100 = "
        f"{score}/100, which is the '{band}' band. The lowest "
        "possible score is 20, so even a hard day is not a zero."
    )
    return CheckInResult(
        checkin=checkin,
        score=score,
        band=band,
        reading=reading,
        explanation=explanation,
        tools=coping_tools_for_score(score),
    )


# ---------------------------------------------------------------------------
# Coping tools
# ---------------------------------------------------------------------------

# Each tool: name, kind, and either steps (something to do) or
# prompts (something to think or write about). Tools are matched
# to a score band — the lower the score, the gentler the tool.
# None of these is therapy. They are small, practical things that
# help on a hard day in a long job search.

COPING_TOOLS: dict[str, list[dict]] = {
    "IN A GOOD PLACE": [
        {
            "name": "Bank a small win",
            "kind": "small-win action",
            "steps": [
                "Pick one application, follow-up or skill task "
                "you have been putting off.",
                "Do just that one thing, then stop and notice "
                "that you did it.",
                "Write it down in your log — wins count double "
                "when you can see them.",
            ],
        },
        {
            "name": "Help someone else",
            "kind": "small-win action",
            "steps": [
                "Send one encouragement note to another job "
                "seeker, or share a useful vacancy you saw.",
                "Helping someone else is one of the fastest ways "
                "to remember you are not only a job seeker — "
                "you are useful now, not only when hired.",
            ],
        },
        {
            "name": "Plan tomorrow, then close the laptop",
            "kind": "reframing prompt",
            "prompts": [
                "What is the single most useful thing I could do "
                "tomorrow morning?",
                "What time will I stop applying tomorrow, so the "
                "search does not eat the whole day?",
            ],
        },
    ],
    "DOING OKAY": [
        {
            "name": "Box breathing (4-4-4-4)",
            "kind": "breathing exercise",
            "steps": [
                "Breathe in slowly through your nose for 4 counts.",
                "Hold your breath for 4 counts.",
                "Breathe out slowly through your mouth for 4 counts.",
                "Hold empty for 4 counts.",
                "Repeat 4 times. That is about 2 minutes — enough "
                "to slow a racing mind before you open the inbox.",
            ],
        },
        {
            "name": "Reframe one rejection",
            "kind": "reframing prompt",
            "prompts": [
                "What did this application teach me — about the "
                "role, the market, or my own CV?",
                "What is one fact about me that this rejection "
                "does not change?",
                "If a friend got this same 'no', what would I "
                "tell them?",
            ],
        },
        {
            "name": "One small win",
            "kind": "small-win action",
            "steps": [
                "Do one tiny, finishable thing: update one CV line, "
                "send one follow-up, learn one interview answer.",
                "Small and finished beats big and half-done when "
                "your energy is limited.",
            ],
        },
    ],
    "HOLDING ON": [
        {
            "name": "Slow breathing (4-7-8)",
            "kind": "breathing exercise",
            "steps": [
                "Breathe in quietly through your nose for 4 counts.",
                "Hold your breath for 7 counts.",
                "Breathe out slowly through your mouth for 8 counts.",
                "Repeat 4 times. If you feel dizzy, stop and "
                "breathe normally — the point is slowing down, "
                "not pushing through.",
            ],
        },
        {
            "name": "Separate the fact from the story",
            "kind": "reframing prompt",
            "prompts": [
                "The fact is: I got a 'no' (or no reply). What is "
                "the story I am adding to it — 'nobody wants me', "
                "'I will never get hired'?",
                "What evidence is there against that story? (One "
                "interview, one callback, one skill you know you "
                "have.)",
                "What would I say to a friend who believed that "
                "story about themselves?",
            ],
        },
        {
            "name": "Do the smallest possible win",
            "kind": "small-win action",
            "steps": [
                "Pick the smallest useful thing you can finish in "
                "10 minutes — one email, one profile fix, one "
                "practice question.",
                "Do it, then stop. Rest is also a win today.",
            ],
        },
    ],
    "RUNNING ON EMPTY": [
        {
            "name": "Rest first — no applications today",
            "kind": "small-win action",
            "steps": [
                "Close the job boards and the inbox. The search "
                "will still be there tomorrow.",
                "Drink some water, eat something, and get outside "
                "for a short walk if you can.",
                "Sleep is not laziness. A rested mind applies "
                "better than an exhausted one.",
            ],
        },
        {
            "name": "Grounding: 5-4-3-2-1",
            "kind": "breathing exercise",
            "steps": [
                "Name 5 things you can see around you.",
                "Name 4 things you can touch.",
                "Name 3 things you can hear.",
                "Name 2 things you can smell.",
                "Name 1 thing you can taste.",
                "Then take 3 slow breaths. This pulls your mind "
                "out of the spiral and back into the room.",
            ],
        },
        {
            "name": "Reach out to one person",
            "kind": "small-win action",
            "steps": [
                "Message or call one person you trust — a friend, "
                "a family member, someone from the peer board. "
                "You do not have to explain everything; 'today "
                "was a hard day' is enough.",
                "If the hard feeling lasts for weeks, or you feel "
                "unsafe, please talk to a real professional or a "
                "local helpline. Asking for help is not weakness.",
            ],
        },
    ],
}

# When the score is low, say plainly that professional help is
# worth considering — a self-help tool has a limit, and naming it
# is part of being honest.
WHEN_TO_SEEK_HELP = (
    "Consider talking to a professional — a counsellor, your "
    "doctor, or a local helpline — if low mood, exhaustion or "
    "anxiety lasts for two weeks or more, if you stop enjoying "
    "things you used to enjoy, if sleep or appetite change a lot, "
    "or if you ever feel unsafe. This tool cannot diagnose or "
    "treat anything; it can only point you towards real help."
)


def coping_tools_for_score(score: int) -> list[dict]:
    """Return the coping tools matched to a wellbeing score.

    The band is worked out from the score (see
    ``wellbeing_band``), and that band's tools are returned as a
    fresh copy. Raises ValueError for a score outside 20–100.
    """
    if score < 20 or score > 100:
        raise ValueError(
            f"Wellbeing score must be between 20 and 100, got {score}."
        )
    band, _reading = wellbeing_band(score)
    return [dict(tool) for tool in COPING_TOOLS[band]]


def coping_tools_for_band(band: str) -> list[dict]:
    """Return the coping tools for one band name.

    Raises ValueError for an unknown band.
    """
    if band not in COPING_TOOLS:
        raise ValueError(
            f"Unknown band: {band!r}. Choose one of: "
            + ", ".join(COPING_TOOLS)
            + "."
        )
    return [dict(tool) for tool in COPING_TOOLS[band]]


# ---------------------------------------------------------------------------
# Trend over the last N check-ins
# ---------------------------------------------------------------------------

TREND_THRESHOLD = 5  # points of average-score change needed to move


@dataclass
class TrendResult:
    """The trend over the last N check-ins, explained."""

    direction: str  # IMPROVING / STABLE / DECLINING / NOT ENOUGH DATA
    checkins_used: int
    earlier_average: float | None
    later_average: float | None
    change: float | None  # later average minus earlier average
    explanation: str


def checkin_trend(checkins: list[CheckIn], n: int = 7) -> TrendResult:
    """Work out the trend over the last ``n`` check-ins.

    The last N check-ins are taken in date order and split into
    an earlier half and a later half; each half's wellbeing scores
    are averaged and compared. A gap of 5 points or more means
    IMPROVING (later higher) or DECLINING (later lower);
    anything smaller is STABLE. Fewer than 2 check-ins means
    NOT ENOUGH DATA — one day cannot show a trend.
    """
    if n < 2:
        raise ValueError(f"Trend needs at least 2 check-ins, got n={n}.")
    recent = sorted(checkins, key=lambda c: c.day)[-n:]
    if len(recent) < 2:
        return TrendResult(
            direction="NOT ENOUGH DATA",
            checkins_used=len(recent),
            earlier_average=None,
            later_average=None,
            change=None,
            explanation=(
                f"Only {len(recent)} check-in(s) recorded. A trend "
                "needs at least 2 check-ins — check in again "
                "tomorrow and the trend will start to show."
            ),
        )
    half = len(recent) // 2
    earlier = recent[:half]
    later = recent[half:]
    earlier_avg = sum(wellbeing_score(c) for c in earlier) / len(earlier)
    later_avg = sum(wellbeing_score(c) for c in later) / len(later)
    change = later_avg - earlier_avg
    if change >= TREND_THRESHOLD:
        direction = "IMPROVING"
        word = (
            f"up {change:.1f} points on average — the later half "
            "of your check-ins scores higher than the earlier "
            "half. Whatever you changed, it seems to be helping."
        )
    elif change <= -TREND_THRESHOLD:
        direction = "DECLINING"
        word = (
            f"down {abs(change):.1f} points on average — the later "
            "half of your check-ins scores lower than the earlier "
            "half. That is a sign to rest, use a calming tool, and "
            "reach out to someone, not to push harder."
        )
    else:
        direction = "STABLE"
        word = (
            f"changed by only {change:+.1f} points on average — "
            "less than the 5-point threshold, so your wellbeing "
            "is holding steady rather than rising or falling."
        )
    return TrendResult(
        direction=direction,
        checkins_used=len(recent),
        earlier_average=round(earlier_avg, 1),
        later_average=round(later_avg, 1),
        change=round(change, 1),
        explanation=(
            f"Trend over the last {len(recent)} check-in(s): earlier "
            f"half averaged {earlier_avg:.1f}/100, later half "
            f"averaged {later_avg:.1f}/100 — {word}"
        ),
    )


# ---------------------------------------------------------------------------
# Streaks
# ---------------------------------------------------------------------------


@dataclass
class StreakResult:
    """Check-in streaks, from a list of check-ins."""

    total_checkins: int
    current_streak: int  # consecutive days up to the latest check-in
    longest_streak: int  # longest run of consecutive days ever
    explanation: str


def checkin_streak(checkins: list[CheckIn]) -> StreakResult:
    """Work out the current and longest check-in streaks.

    A streak is consecutive calendar days with a check-in. The
    current streak counts backwards from the latest check-in date;
    the longest streak is the best run anywhere in the list.
    Multiple check-ins on the same day count as one day.
    """
    days = sorted({c.day for c in checkins})
    if not days:
        return StreakResult(
            total_checkins=0,
            current_streak=0,
            longest_streak=0,
            explanation="No check-ins yet — your first check-in "
                        "starts a streak of 1.",
        )
    day_set = set(days)
    # Longest run anywhere.
    longest = 1
    run = 1
    for previous, current in zip(days, days[1:]):
        if (current - previous).days == 1:
            run += 1
            longest = max(longest, run)
        else:
            run = 1
    # Current run, counting backwards from the latest day.
    current = 1
    latest = days[-1]
    while (latest - timedelta(days=current)) in day_set:
        current += 1
    return StreakResult(
        total_checkins=len(checkins),
        current_streak=current,
        longest_streak=longest,
        explanation=(
            f"{len(checkins)} check-in(s) across {len(days)} day(s). "
            f"Current streak: {current} day(s) in a row, longest "
            f"ever: {longest} day(s). A streak is not a test — "
            "missing a day does not erase the days you showed up."
        ),
    )


# ---------------------------------------------------------------------------
# Peer-support board (fictional DEMO notes)
# ---------------------------------------------------------------------------

@dataclass
class PeerNote:
    """One encouragement note on the peer-support board (DEMO)."""

    author: str  # fictional first name + invented handle, DEMO only
    tag: str  # what the note is about, e.g. "rejection", "interview"
    text: str


# *** DEMO DATA — fictional peer notes for demonstration only. ***
# These people do not exist. Their names were invented for this
# project, and every note was written for the demo. No real person
# is quoted here. In a real tool these would be notes from real
# users who chose to share them; here they only show how the
# board would look and work.

DEMO_PEER_NOTES: list[PeerNote] = [
    PeerNote(
        author="Adaeze (DEMO)",
        tag="rejection",
        text="Got my 14th 'no' this week. It still stings, but I "
             "am still here, still applying, still learning. If "
             "you are reading this after a rejection too — you "
             "are not the only one.",
    ),
    PeerNote(
        author="Tunde (DEMO)",
        tag="interview",
        text="First interview in three months today. I was nervous "
             "and I stumbled on one question, but I finished it. "
             "That counts. Practice the answer, then let it go.",
    ),
    PeerNote(
        author="Fatima (DEMO)",
        tag="streak",
        text="Day 21 of checking in every morning. My score is not "
             "high, but I can see the weeks now instead of one "
             "long blur of waiting. The streak keeps me honest.",
    ),
    PeerNote(
        author="Emeka (DEMO)",
        tag="rejection",
        text="A role I really wanted went to someone else. I let "
             "myself be upset for one evening, then I wrote down "
             "what the interview taught me. The 'no' had data in "
             "it — I just had to look.",
    ),
    PeerNote(
        author="Blessing (DEMO)",
        tag="small win",
        text="Small win today: I rewrote one CV bullet to show a "
             "result, not just a duty. One line. It took ten "
             "minutes and I felt useful again.",
    ),
    PeerNote(
        author="Yusuf (DEMO)",
        tag="rest",
        text="I took a whole day off the job boards this week. No "
             "applications, no inbox. I came back calmer and my "
             "next application was better. Rest is part of the "
             "search, not a break from it.",
    ),
    PeerNote(
        author="Chioma (DEMO)",
        tag="interview",
        text="They asked about the gap in my CV and I answered "
             "honestly instead of apologising for it. The "
             "interviewer nodded. Honesty is easier to carry "
             "than a perfect story.",
    ),
    PeerNote(
        author="Ibrahim (DEMO)",
        tag="encouragement",
        text="Eight months searching. Still going. If your score "
             "is low today, that is the search talking, not the "
             "truth about you. Check in tomorrow and see.",
    ),
]


def peer_board(tag: str | None = None) -> list[PeerNote]:
    """Return the DEMO peer-support board, optionally filtered by tag.

    ``tag`` matches case-insensitively (e.g. "rejection",
    "interview", "rest"). Leave it out for every note.
    """
    if tag is None:
        return list(DEMO_PEER_NOTES)
    wanted = tag.strip().lower()
    return [n for n in DEMO_PEER_NOTES if n.tag.lower() == wanted]


PEER_TAGS = sorted({note.tag for note in DEMO_PEER_NOTES})


# ---------------------------------------------------------------------------
# Rejection log — rejections reframed as data
# ---------------------------------------------------------------------------

STAGES = ("application", "screening", "interview", "final round")

STAGE_LABELS = {
    "application": "Application",
    "screening": "Screening",
    "interview": "Interview",
    "final round": "Final round",
}


@dataclass
class Rejection:
    """One rejection, logged with the stage it reached (DEMO)."""

    employer: str  # fictional employer name, DEMO only
    role: str
    day: date
    stage: str  # one of STAGES — how far the application got
    outcome: str = "rejected"  # "rejected" or "no reply"

    def __post_init__(self) -> None:
        cleaned = str(self.stage or "").strip().lower()
        if cleaned not in STAGES:
            raise ValueError(
                f"Unknown stage: {self.stage!r}. Choose one of: "
                + ", ".join(STAGES)
                + "."
            )
        self.stage = cleaned
        if self.outcome not in ("rejected", "no reply"):
            raise ValueError(
                f"Unknown outcome: {self.outcome!r}. Choose "
                "'rejected' or 'no reply'."
            )


@dataclass
class RejectionSummary:
    """A rejection log turned into numbers and a reframe."""

    applications: int  # applications sent (log entries)
    interviews: int  # entries that reached interview or final round
    rejections: int  # entries with outcome "rejected"
    no_replies: int  # entries with outcome "no reply"
    response_rate: float  # interviews / applications x 100
    rejection_rate: float  # rejections / applications x 100
    furthest_stage: str | None
    reframe: str  # plain-language reading of what the numbers mean
    entries: list[Rejection] = field(default_factory=list)


def _reframe_for(rejection: Rejection) -> str:
    """One line that reframes a single rejection as data."""
    if rejection.stage in ("interview", "final round"):
        return (
            f"Reached the {rejection.stage} at {rejection.employer} "
            f"(DEMO) — that means the CV and the early rounds "
            "worked. A 'no' this far in is about fit for one "
            "role, not about whether you can do the work."
        )
    if rejection.stage == "screening":
        return (
            f"Reached screening at {rejection.employer} (DEMO) — "
            "a human looked at the application and moved it "
            "forward once. That is progress, even though it "
            "ended in a 'no'."
        )
    return (
        f"No reply or early 'no' from {rejection.employer} (DEMO) "
        "— most applications end this way, and it says nothing "
        "about your worth. It is one data point, not a verdict."
    )


def reframe_rejection(rejection: Rejection) -> str:
    """Return the data reframe for one rejection entry."""
    return _reframe_for(rejection)


def rejection_summary(entries: list[Rejection]) -> RejectionSummary:
    """Turn a rejection log into numbers and a plain-language reframe.

    response rate  = interviews reached / applications sent x 100
    rejection rate = rejections / applications sent x 100
    An empty log returns zero rates and a reframe saying there is
    nothing to learn from yet — not a failure, just no data.
    """
    applications = len(entries)
    interviews = sum(1 for e in entries
                     if e.stage in ("interview", "final round"))
    rejections = sum(1 for e in entries if e.outcome == "rejected")
    no_replies = sum(1 for e in entries if e.outcome == "no reply")
    response_rate = (interviews / applications * 100
                     if applications else 0.0)
    rejection_rate = (rejections / applications * 100
                      if applications else 0.0)
    furthest = None
    if entries:
        furthest = max(entries,
                       key=lambda e: STAGES.index(e.stage)).stage
    if not entries:
        reframe = (
            "No rejections logged yet — there is nothing to learn "
            "from here, which is fine. Log each 'no' as it comes "
            "and this summary will start showing your response "
            "rate and how far your applications are getting."
        )
    elif interviews == 0:
        reframe = (
            f"{applications} application(s), no interviews yet. "
            "That usually points at the CV or the targeting — "
            "not at you. Try tailoring one application closely "
            "to the role and asking someone to read the CV once."
        )
    elif response_rate >= 25:
        reframe = (
            f"{applications} application(s), {interviews} "
            f"interview(s) — a {response_rate:.0f}% response "
            "rate. That is strong: your applications are getting "
            "through. The rejections after interview are about "
            "fit for one role, and each one is practice for the "
            "next interview."
        )
    else:
        reframe = (
            f"{applications} application(s), {interviews} "
            f"interview(s) — a {response_rate:.0f}% response "
            "rate. You are getting through sometimes, which "
            "means the approach works; the 'no's are the cost "
            "of the search, not proof it cannot work."
        )
    return RejectionSummary(
        applications=applications,
        interviews=interviews,
        rejections=rejections,
        no_replies=no_replies,
        response_rate=round(response_rate, 1),
        rejection_rate=round(rejection_rate, 1),
        furthest_stage=furthest,
        reframe=reframe,
        entries=list(entries),
    )


# *** DEMO DATA — fictional rejection log for demonstration only. ***
# These employers do not exist and these applications never
# happened. The names were invented for this project so the
# rejection-as-data logic can be demonstrated and tested. No real
# person, organisation or clinic is named here.

DEMO_REJECTIONS: list[Rejection] = [
    Rejection("BrightPath Logistics (DEMO)", "IT Support Officer",
              date(2026, 12, 18), "application", "no reply"),
    Rejection("Northgate Services (DEMO)", "Customer Service Associate",
              date(2026, 12, 19), "screening", "rejected"),
    Rejection("ClearView Technologies (DEMO)", "Junior Network Admin",
              date(2026, 12, 20), "interview", "rejected"),
    Rejection("Harborline Foods (DEMO)", "Administrative Officer",
              date(2026, 12, 21), "application", "no reply"),
    Rejection("Summit Health Partners (DEMO)", "IT Assistant",
              date(2026, 12, 22), "interview", "rejected"),
    Rejection("Golden Gate Retail (DEMO)", "Operations Assistant",
              date(2026, 12, 23), "final round", "rejected"),
]

# *** DEMO DATA — fictional check-ins for demonstration only. ***
# These check-ins never happened. The scores were invented so the
# trend and streak logic can be demonstrated and tested.

DEMO_CHECKINS: list[CheckIn] = [
    CheckIn(date(2026, 12, 22), mood=2, energy=2, stress=5,
            note="Third rejection in a week. (DEMO)"),
    CheckIn(date(2026, 12, 23), mood=3, energy=2, stress=4,
            note="Took a walk instead of refreshing the inbox. (DEMO)"),
    CheckIn(date(2026, 12, 24), mood=2, energy=3, stress=4,
            note="No replies again. (DEMO)"),
    CheckIn(date(2026, 12, 25), mood=3, energy=3, stress=3,
            note="Spoke to a friend about the search. (DEMO)"),
    CheckIn(date(2026, 12, 26), mood=4, energy=3, stress=3,
            note="Finished a small course module. (DEMO)"),
    CheckIn(date(2026, 12, 27), mood=4, energy=4, stress=2,
            note="Interview invite came in. (DEMO)"),
    CheckIn(date(2026, 12, 28), mood=4, energy=4, stress=3,
            note="Preparing for the interview. (DEMO)"),
]


def demo_checkin_today() -> CheckIn:
    """The DEMO example check-in: a middling day in a long search."""
    return CheckIn(date(2026, 12, 28), mood=3, energy=3, stress=4,
                   note="A normal hard day in the search. (DEMO)")
