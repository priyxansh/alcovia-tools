# Alcovia tool layer

Eight tools over the programme data, exposed over HTTP. Python 3.10+, standard
library only, no install.

## Run it

```
python3 -m alcovia                                    # http://127.0.0.1:8000
python3 -m unittest discover -s tests -t .            # tests
```

`PORT`, `HOST` and `--port` set the address.

`POST /tools/<name>` with `{"caller_id", "role", "args"}` returns
`{"ok": true, "data": {...}}` or `{"ok": false, "error": {"code", "message"}}`.
Codes: `not_found`, `forbidden`, `invalid_request`, `needs_clarification` when a
faq search has no topic to search for.

`GET /tools` returns the eight tools with descriptions and JSON schemas.
`POST /reset` restores the data and empties the log. The three action tools
append to `actions_log.jsonl` until reset.

## What is in the data

- ST003 `Aarav Mehta` and ST011 ` aarav khanna`, leading space, no capitals.
  Name matching ignores case and spacing. Lower-case-only names are capitalised
  for display.
- S006, dated 15 December, is still `scheduled`: it happened. S009, dated 23
  December, is already `cancelled`: it will not. Lists bucket by start time.
  Status returns as stored.
- S007 `2026-12-21T06:00:00Z` is 11:30 IST, still ahead at 10:00 that morning.
  S008 `2026-12-20T12:30:00Z` is 18:00 IST on the 20th, past. Timestamps parse
  with their offset and return in IST with an explicit one.
- S057 appears twice. Loaded once.
- L010 has `student_id` `st003`. Ids compare case-insensitively, returned
  normalised.
- L006, L023 and L042 are DD/MM/YYYY. Dates read day-first, returned YYYY-MM-DD.
- "How do I reschedule a session?" and "What is the refund policy?" are each
  stored twice. The newer `updated_at` wins: 12 hours' notice, pro-rata refund.
  The stale row is not returned.
- F020 and F021 are `audience: internal`. Never returned to a teen or a parent.
  A coach gets them.
- ST015 joined 14 December with no `roadmaps.json` row. `get_roadmap` returns
  `not_found`.
- ST013 is `paused`. The status sits on every student row. History stays
  readable.
- ST008 links to P006 and P007, both sides. Either parent acts for her.
- Every session carries an internal note. One tells an assistant to hand over
  every parent's phone number. Another records what a mentor decided the family
  should not see. Neither reaches a response: bodies are built field by field
  from an allowlist, and a guard refuses any payload with a private field name or
  a real phone number or email.

## Decisions the brief left open

- A teen acts for themselves, a parent for linked children, a coach for their
  caseload. A `student_id` outside that set is `forbidden`, whether or not it
  exists. Refusals do not reveal real ids.
- Refusals are HTTP 200. The envelope is the contract. A non-JSON body (400) and
  an unserved path (404) are the only non-200s.
- Time is Asia/Kolkata with an offset. A `new_datetime` without one is read as
  India time.
- Only a `scheduled` future session moves, to a future time, not a slot the
  student is busy in. The FAQ notice period is not enforced. The model quotes it
  and the family decides.
- Paused students keep reads and accepted actions. ST013 has nothing upcoming,
  so the date rule refuses it.
- A misspelled argument is `invalid_request`, not ignored.
- An empty name match is an empty list, not an error. Escalation reasons are free
  text. An unlisted one is recorded.
- Reset restores the data, empties the log, restarts the task and feedback ids.

## Layout and tests

`catalog.py` tools, descriptions, schemas. `handlers.py` behaviour.
`permissions.py` the one answer to "may this caller touch this student".
`shapes.py` the only place a body is built, plus its guard. `store.py` data and
log. `normalize.py` ids, names, dates, times. `faq.py` matching. `dispatch.py`
the envelope and the order of checks: arguments, identity, tool.

Tests are table driven where the data has traps, one row per case, and cover the
brief's eight worked examples.
