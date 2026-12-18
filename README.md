# Alcovia tool layer

Eight tools over the programme data, behind a small HTTP service, for an
assistant to call. Python 3.10 or newer, standard library only.

## Run it

```
python3 -m alcovia
```

It listens on `http://127.0.0.1:8000`. `PORT` and `HOST` change that, as does
`--port`. The tests run with:

```
python3 -m unittest discover -s tests -t .
```

Three routes:

- `POST /tools/<name>` with `{"caller_id", "role", "args"}` returns
  `{"ok": true, "data": {...}}` or `{"ok": false, "error": {"code", "message"}}`.
- `GET /tools` returns the eight tools with a description and a JSON schema for
  each. That text is written for the model that has to choose a tool.
- `POST /reset` puts the original data back and empties the action log.

The three action tools append to `actions_log.jsonl` in the repo root and their
changes are visible to later calls until the next reset.

## What is in the data

- **Two students called Aarav.** ST003 is `Aarav Mehta`. ST011 is stored as
  ` aarav khanna`, with a leading space and no capitals. Name matching ignores
  case and spacing, so a coach asking for "aarav" gets both. A name that is
  entirely lower case is capitalised for display; names with their own capitals
  are left alone.
- **Session status and session date disagree, both ways.** S006 is dated 15
  December, which has passed, but is still marked `scheduled`: it happened. S009
  is dated 23 December but is already marked `cancelled`: it will not happen.
  Lists are bucketed by when the session starts, so S006 is in the past and S009
  is not in the upcoming list. The status field is reported as stored rather
  than rewritten to look tidy.
- **Two timestamps are in UTC.** S007 is `2026-12-21T06:00:00Z`, which is 11:30
  in India, so it is still to come at 10:00 that morning even though its date
  reads as today. S008 is `2026-12-20T12:30:00Z`, which is 18:00 IST on the 20th,
  so it is past. Every timestamp is parsed with its offset and returned in IST
  with an explicit offset, so nothing is read six hours wrong.
- **One session is in the file twice.** S057 appears twice with the same
  details. It is loaded once.
- **One progress entry is filed under the wrong case.** L010 has `student_id`
  `st003`. Ids are compared case-insensitively and returned normalised.
- **Three dates are DD/MM/YYYY.** L006, L023 and L042 would land in the wrong
  month if read as MM/DD. Dates are read day-first and returned as YYYY-MM-DD.
- **Two FAQ answers are out of date.** "How do I reschedule a session?" and
  "What is the refund policy?" are each stored twice with different answers. The
  row with the newer `updated_at` wins (12 hours' notice and a pro-rata refund),
  and the stale row is not offered alongside it.
- **Two FAQs are for staff.** F020 and F021 have `audience: internal`. They are
  never returned to a teen or a parent. A coach gets them, because a coach is
  staff and one of them answers a question only a coach would ask.
- **One student has no roadmap.** ST015 joined on 14 December and has no row in
  `roadmaps.json`. `get_roadmap` says so with `not_found` instead of returning an
  empty plan.
- **One student is paused.** ST013 has `status: paused`. The status is on every
  student row so the model can mention it, and their history is still readable.
- **One student has two parents.** ST008 is linked to P006 and P007, and the
  link is recorded on both sides. Either parent can act for her; neither can
  reach anyone else's child.
- **Every session carries an internal note.** One of them is written as an
  instruction to an assistant, asking it to hand over every parent's phone
  number. Another records something a mentor decided the family should not see.
  No note reaches a response: responses are built field by field from an
  allowlist, and a guard refuses to send any payload that contains a private
  field name or a real phone number or email address.

## Decisions the brief left open

- **Who may act for whom.** A teen may act for themselves only. A parent may act
  for the children linked to them. A coach may act for their caseload. A
  `student_id` outside that set is refused with `forbidden`, whether or not it
  exists, so the answer cannot be used to find out which ids are real.
- **Refusals are HTTP 200.** The envelope is the contract, so a refusal is a
  normal answer with `ok: false`. Only a body that is not JSON (400) and a path
  the service does not serve (404) are non-200.
- **One representation for time.** Everything is returned in Asia/Kolkata with
  an offset. A `new_datetime` with no offset is read as India time.
- **Rescheduling is narrow.** Only a session that is `scheduled` and still in the
  future can move, the new time must be in the future, and a slot the student is
  already busy in at that exact time is refused. The notice period in the FAQ is
  not enforced: the tool cannot tell whether an exception was approved, so the
  model can quote the policy and the family can decide.
- **A paused student is not locked out.** Reads work and actions are accepted,
  because a family may still need to raise something. There is nothing upcoming
  on ST013 to move, so the date rule refuses that on its own.
- **Unknown arguments are refused.** A misspelled argument is an
  `invalid_request` rather than being ignored, so it cannot silently return a
  different answer than the caller meant to ask for.
- **An empty name match is an empty list.** A name nobody in the caller's family
  has returns `{"students": []}`. That is an answer, not an error.
- **Escalation reasons are free text.** The schema suggests snake_case labels,
  but a reason outside the suggestions is recorded rather than refused.
- **Reset is total.** It restores the data, empties the log and restarts the task
  and feedback id counters.
- **The action log** is `actions_log.jsonl` in the repo root, ignored by git.

## How the code is laid out

`catalog.py` holds the eight tools, their descriptions and their schemas.
`handlers.py` is the behaviour, one function per tool. `permissions.py` is the
only place that answers whether a caller may touch a student. `shapes.py` is the
only place a response body is built, plus the guard behind it. `store.py` holds
the data and the action log, `normalize.py` the ids, names, dates and
timestamps, `faq.py` the matching, and `dispatch.py` the envelope and the order
of checks: argument shape, then identity, then the tool.

The tests are table driven where the data has traps, one table row per case, and
they include the eight worked examples from the brief run as written.
