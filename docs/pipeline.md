# TypeTrack Member 2 · Python typing pipeline

## Local run

From the repository root, activate the Python environment and install
`requirements.txt`. Set a private `SECRET_KEY` and development database in
`.env` as described in the README.

```powershell
python -m flask --app app db upgrade
python -m scripts.seed --typing
python -m scripts.verify_seed --typing
python -m pipeline.run
python -m unittest discover -s tests -v
python -m flask --app app run --port 8000
```

`--typing` adds historical fixtures to the foundation seed. Rerunning the seed
keeps the same 120 completed attempts. The CLI accepts `--interactive` and
reads a fictional fixture from `data/raw`. It writes result JSON under
`data/processed` and uses demo time on the development database.

## API contract for the frontend

| Method and path | Request | Response |
|---|---|---|
| POST `/api/attempts` | `mode`, `duration_seconds`, `difficulty`, optional `text_id` and `class_id` | 201 with ID, `target_text`, UTC `started_at` and `deadline_at` |
| PUT `/api/attempts/{id}` | JSON object containing only `events` | 200 with completed score, grouped errors and result links |
| DELETE `/api/attempts/{id}` | Empty | 204 for successful cancellation |
| GET `/api/attempts/{id}` | None | 200 with safe status or score; completed class results are visible to that class's instructor |
| GET `/api/pipeline/runs/latest` | None | 200 with the signed-in actor's latest run and stage diagnostics |
| GET `/api/dictionary/{word}` | ASCII letters, 1–64 | 200 with normalized word, phonetic, definitions, cache flags and source |

The client keeps its Flask session cookie and sends `X-CSRFToken` on
POST, PUT and DELETE. Get a new token from `/api/auth/csrf` after logging in.
An example of consecutive events follows.

```json
{
  "events": [
    {"seq": 0, "t_ms": 120, "type": "char", "char": "a"},
    {"seq": 1, "t_ms": 290, "type": "char", "char": "x"},
    {"seq": 2, "t_ms": 510, "type": "backspace"},
    {"seq": 3, "t_ms": 630, "type": "char", "char": "b"}
  ]
}
```

Sequence starts at zero. Times are nondecreasing integer milliseconds since
attempt start. The server accepts up to 10,000 events and a 1 MiB request.
Practice supports 30, 60 and 120 seconds. Ranked requires an enrolled class,
60 seconds and a benchmark selected by the server. Send a full-duration
submission at the deadline or within five seconds after it. An early practice
submission must exactly match the full target. Duplicate, cancelled and expired
submissions return 409.

The target is a snapshot. An overrun against the end of that snapshot uses
`∅` as the expected character in grouped errors. Backspace removes a buffer
character and preserves any previously recorded mistake. WPM uses the count of
correct final characters. Accuracy uses all scored keystrokes. Stored scores
use four decimal places and the API returns display scores as two-place decimal
strings. Ranked eligibility uses the exact 90% accuracy threshold.

## Execution and recovery

All six stage objects inherit `PipelineStage`. The runner creates a run row
before validation and logs elapsed time and record counts for each stage.
Store checks the attempt's state in the update and commits the score and grouped
errors together. A stage failure rolls back pending writes and records the
failure plus skipped stages. A Serve failure leaves an already committed
attempt accessible through its GET endpoint. The latest-run endpoint
recovers interrupted runs older than 15 minutes for the signed-in actor.

Dictionary entries use a 24-hour success cache and a one-hour not-found cache.
A provider failure can return expired successful data with `stale: true`.
The provider connection has a three-second socket timeout and a 256 KiB response
cap. The foundation's rate limiter allows 30 lookup requests per IP per minute
per worker. Automated tests mock the provider.

## Explaining the code in class

- **Lists and loops:** The replay buffer appends typed characters and pops on backspace.
- **Tuples and dictionaries:** Each pair of expected and actual characters maps to a count.
- **Sets and validation:** Validate checks sequence IDs, event fields, ASCII and time bounds.
- **OOP and polymorphism:** The runner calls `run(context)` on six stage subclasses.
- **Exceptions and transactions:** A controlled error stops the runner. The Store stage
  persists attempt details and grouped errors atomically.
- **JSON and file handling:** The CLI loads a fixture and writes the score as JSON.

The handover PDF supplied the working requirements. The separate blueprint
was unavailable, so confirm the event field names, score formatting and frontend
links with the group. The browser UI, analytics, live dictionary verification,
hosted PostgreSQL and deployment are pending group integration.

## Local evidence

The combined suite and fixture outputs are appended to
[test-results.txt](test-results.txt). The images below render captured command
output for review.

- [Scoring and replay tests](screenshots/m2_scoring_tests.png)
- [Pipeline CLI replay](screenshots/m2_pipeline_cli.png)
- [Mocked dictionary lookup test](screenshots/m2_dictionary_lookup.png)
