# MindCheck

A small tool for people in long job searches: check in each day —
mood, energy and stress — get a plain-language wellbeing score and
trend, coping tools matched to how today feels, encouragement from
a peer-support board, and a rejection log that turns each "no"
into data instead of a verdict on your worth.

## The problem

Job seekers face months of rejection with no support. The toll is
real and never discussed: the inbox goes quiet, the rejections
pile up, and each one feels personal. There is no daily habit that
says "how are you holding up, actually?" — so the search grinds
people down in silence.

This tool shows how such support would work: a daily check-in that
takes under a minute, a score you can watch over a week instead of
guessing, coping tools sized to the day you are actually having,
notes from other job seekers who have been there, and a rejection
log that counts interviews reached and response rate — so a "no"
becomes a number you can learn from.

**MindCheck is a self-help support tool, not medical advice.** It
does not diagnose anything and it is not a substitute for
professional mental-health support. If you are in crisis, contact
a real professional or a local helpline — do not rely on this tool.

## What it checks

| Check | Why it matters |
| --- | --- |
| Daily check-in | Mood, energy and stress, each 1–5, for today — under a minute |
| Wellbeing score | One number out of 100, with a plain-language reading of what it means |
| Trend | Improving, stable or declining over the last 7 check-ins, with the maths shown |
| Streak | Consecutive days checked in, and your longest streak — showing up counts |
| Coping tools | Breathing exercises, reframing prompts and small-win actions matched to your score |
| Peer-support board | Fictional DEMO encouragement notes from other (invented) job seekers |
| Rejection log | Applications sent, interviews reached, response rate — each rejection reframed as data |

The wellbeing score is transparent. Stress is flipped first,
because high stress is bad while high mood and energy are good:

**calm = 6 − stress, then score = (mood + energy + calm) / 15 × 100**

A perfect day (mood 5, energy 5, stress 1) scores 100. The
hardest day (mood 1, energy 1, stress 5) scores 20 — the floor is
20, not 0, because even on the worst day, checking in counts for
something. The score is explained step by step for every check-in.

Bands, from the score:

- **IN A GOOD PLACE (80–100)** — things feel steady; bank a small win and help someone else.
- **DOING OKAY (60–79)** — mostly coping; a low-effort tool today can keep the day from sliding.
- **HOLDING ON (40–59)** — the search is wearing you down; calm first, then one small win.
- **RUNNING ON EMPTY (20–39)** — today is hard, and that is information, not failure; rest first, and reach out to someone.

The trend compares the average score of the earlier half of your
last 7 check-ins with the later half. A gap of 5 points or more
means IMPROVING (later higher) or DECLINING (later lower);
anything smaller is STABLE — so one slightly better or worse day
does not flip the trend.

The rejection log works the same honest way:

- **response rate = interviews reached / applications sent × 100**
- **rejection rate = rejections / applications sent × 100**

Each rejection is logged with the stage it reached (application,
screening, interview, final round), so the log shows how far you
are getting. Getting to interviews and then hearing "no" is a
different story from hearing nothing at all — and the reframe for
each entry says so.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/mindcheck.git
cd mindcheck
```

## Run

**Command line — the built-in DEMO example (one check-in, trend, streak, peer board and rejection log):**

```bash
python cli.py --example
```

**Command line — your own check-in:**

```bash
python cli.py --mood 3 --energy 3 --stress 4
python cli.py --mood 5 --energy 5 --stress 1
```

**Command line — peer board and rejection log:**

```bash
python cli.py --board
python cli.py --board --tag rejection
python cli.py --rejections
```

**Command line — interactive (prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8028
```

## Example

```bash
$ python cli.py --example

Check-in for 2026-12-28 (DEMO data)
================================================================
  Mood:   3/5
  Energy: 3/5
  Stress: 4/5
  Note:   A normal hard day in the search. (DEMO)

Wellbeing score: 53/100 — HOLDING ON

The search is wearing you down. That is not a failure — it is
what months of rejection do to a person. Use a calming tool
first, then one small win. You do not have to fix everything
today.

How the score was worked out:
  Mood 3/5 (okay), energy 3/5 (okay), stress 4/5 — stress is
  flipped to calm 2/5, because high stress counts against
  wellbeing. (3 + 3 + 2) / 15 x 100 = 53/100, which is the
  'HOLDING ON' band. The lowest possible score is 20, so even a
  hard day is not a zero.

Coping tools for today:

  [breathing exercise] Slow breathing (4-7-8)
    - Breathe in quietly through your nose for 4 counts.
    - Hold your breath for 7 counts.
    - Breathe out slowly through your mouth for 8 counts.
    - Repeat 4 times. If you feel dizzy, stop and breathe
      normally — the point is slowing down, not pushing through.

  [reframing prompt] Separate the fact from the story
    - The fact is: I got a 'no' (or no reply). What is the story
      I am adding to it — 'nobody wants me', 'I will never get
      hired'?
    - What evidence is there against that story? (One interview,
      one callback, one skill you know you have.)
    - What would I say to a friend who believed that story about
      themselves?

  [small-win action] Do the smallest possible win
    - Pick the smallest useful thing you can finish in 10
      minutes — one email, one profile fix, one practice
      question.
    - Do it, then stop. Rest is also a win today.

When to seek professional help:
  Consider talking to a professional — a counsellor, your doctor,
  or a local helpline — if low mood, exhaustion or anxiety lasts
  for two weeks or more, if you stop enjoying things you used to
  enjoy, if sleep or appetite change a lot, or if you ever feel
  unsafe. This tool cannot diagnose or treat anything; it can only
  point you towards real help.

Trend over the last 7 check-in(s): IMPROVING
  Trend over the last 7 check-in(s): earlier half averaged
  42.3/100, later half averaged 70.0/100 — up 27.7 points on
  average — the later half of your check-ins scores higher than
  the earlier half. Whatever you changed, it seems to be helping.

  Recent scores (DEMO data):
    2026-12-22: 33/100 (mood 2, energy 2, stress 5)
    2026-12-23: 47/100 (mood 3, energy 2, stress 4)
    2026-12-24: 47/100 (mood 2, energy 3, stress 4)
    2026-12-25: 60/100 (mood 3, energy 3, stress 3)
    2026-12-26: 67/100 (mood 4, energy 3, stress 3)
    2026-12-27: 80/100 (mood 4, energy 4, stress 2)
    2026-12-28: 73/100 (mood 4, energy 4, stress 3)

Streak: 7 day(s) in a row (longest ever: 7 day(s), 7 check-in(s) total)
  7 check-in(s) across 7 day(s). Current streak: 7 day(s) in a
  row, longest ever: 7 day(s). A streak is not a test — missing a
  day does not erase the days you showed up.

Peer-support board (DEMO — fictional notes only)
================================================================

  Adaeze (DEMO) — [rejection]
  "Got my 14th 'no' this week. It still stings, but I am still
  here, still applying, still learning. If you are reading this
  after a rejection too — you are not the only one."

  Tunde (DEMO) — [interview]
  "First interview in three months today. I was nervous and I
  stumbled on one question, but I finished it. That counts.
  Practice the answer, then let it go."

  [... 6 more DEMO notes: Fatima, Emeka, Blessing, Yusuf, Chioma,
  Ibrahim]

Rejection log — rejections reframed as data (DEMO — fictional entries only)
================================================================
  Applications sent: 6
  Interviews reached: 3
  Rejections: 4 | No reply: 2
  Response rate: 50.0% (interviews / applications x 100)
  Rejection rate: 66.7%
  Furthest stage reached: final round

  6 application(s), 3 interview(s) — a 50% response rate. That
  is strong: your applications are getting through. The
  rejections after interview are about fit for one role, and
  each one is practice for the next interview.

  2026-12-18 — BrightPath Logistics (DEMO): IT Support Officer
    Stage: application | Outcome: no reply
    No reply or early 'no' from BrightPath Logistics (DEMO) —
    most applications end this way, and it says nothing about
    your worth. It is one data point, not a verdict.

  [... 5 more DEMO entries, including a final-round rejection
  at Golden Gate Retail (DEMO)]
```

All check-ins, peer notes, employers and rejection entries in the
examples are fictional DEMO data. No real person, organisation or
clinic is named.

## Project structure

```
mindcheck/
├── checker.py             # check-in engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8028)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **There is no live data source for this.** No registry, API or
  service feeds this tool real check-ins, peer notes or rejection
  outcomes. It works only from the check-in you type in and its
  own built-in lists.
- **All built-in data is fictional DEMO data.** The seven demo
  check-ins, the eight peer notes, the six rejection entries and
  every employer name were invented for this project so the
  scoring, trend, streak and response-rate logic can be
  demonstrated and tested. No real person, organisation or clinic
  is named anywhere in this project.
- **It cannot diagnose anything.** A low score means "today feels
  hard on a 1–5 self-report", not a medical finding. It cannot
  tell you whether you have depression, anxiety or any other
  condition, and a high score does not mean everything is fine.
- **It is not a substitute for professional mental-health
  support.** The coping tools are small, practical self-help
  steps — breathing, reframing, one small win. They are not
  therapy, and they cannot replace a counsellor, a doctor or a
  helpline. If low mood, exhaustion or anxiety lasts for two
  weeks or more, or you ever feel unsafe, please talk to a real
  professional.
- **It cannot contact anyone for you.** It cannot message a
  friend, book a counsellor or call a helpline. In a crisis,
  reach out to a real person now — a trusted friend or family
  member, your doctor, or a local crisis helpline in your
  country.
- **It cannot tell you why a rejection happened.** The rejection
  log can only count what you record — applications sent,
  interviews reached, response rate. It cannot see the employer's
  reasons, and a response rate is a fact about the search, not a
  judgement about you.

## Notes and limits

- The score is a simple, explained formula (mood + energy +
  flipped stress, scaled to 100). It is a self-report snapshot,
  not a measurement — two people can score the same day very
  differently, and that is fine.
- The trend needs at least 2 check-ins and only moves on a
  5-point average change, so one bad day does not rewrite the
  story of your week.
- Check-ins entered in the web UI live only in memory while the
  server runs; nothing is saved to disk and nothing is sent
  anywhere. The CLI does not save anything either.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
