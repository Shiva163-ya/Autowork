<<<<<<< HEAD
# Autowork • ObserveAI 2.0 • Recording Studio

A local FastAPI and SQLite research prototype. Demonstrate an assignment on a synthetic employee form, review the recorded sequence and replay it in an isolated Chromium page. No real employee data is updated.

## Windows installation

Extract the whole ZIP into a writable private directory. Open the extracted ObserveAI folder containing app.py in VS Code. Use Python 3.12 with the Windows Python launcher. First setup needs internet for dependencies and Chromium. Double-click Start.cmd or run these commands separately in PowerShell.

```powershell
Get-Location
Test-Path .\app.py
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -c "import app; app.health()"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and keep the terminal open. Press Ctrl+C to stop. On later starts use the final command. No Node or API key is needed.

## Upgrade from 1.0

Stop the old server and back up its entire data directory. Copy that directory into this new folder before first launch, including report files. Alternatively set $env:OBSERVE_DATA to the full path of a private copy before running commands. The example environment file documents this variable and is not auto-loaded. Startup retains the existing users, sessions, approvals and runs tables and adds recordings and an owner index via migrations/002.sql. Never run two versions against the same live database. Roll back by restoring the backup with the old code.

## Five-minute demonstration

1. Create an account using an email and unique password of at least 10 characters. Registration is local with no email verification.
2. Select Start recording. Choose Ravi and Finance. Pause disables the form. Resume and select Assign locally. Stop. Discard clears an unsaved draft.
3. Review the timeline. Drag to reorder on desktop if desired. Timestamps describe sequence slots, not replay delays. End with an assignment and select Generate workflow. A draft holds at most 60 events. Discard incomplete drafts.
4. Open Workflow JSON to inspect the saved actions. Select Review & run, read the entire plan and approve. Each approval expires after ten minutes and works once. Look for Completed and Ravi → Finance in Execution history.
5. Under Draft from instructions try “Assign Neha to Support”. Generate it and expand Compare saved demonstrations. Matching action sequences are grouped and varying input positions are shown. A new draft requires separate review.
6. Review and run the Excel template, then download the department report from history. The browser template independently tests a synthetic form submission.

## Implementation and test record

| Stage | Implementation | Verification |
|---|---|---|
| V1 baseline | Original app.py, dashboard, SQLite, employee workbook and tests inspected. Browser executable missing. | Original test passed. Bundled Chromium unavailable. |
| V2 | Updated app.py, static/index.html, Start.cmd, requirements.txt, .gitignore and tests/test_app.py. Added studio.py, static/studio.js, static/form.html, migrations/002.sql and tests/ui_check.py. SQLite obtains a write transaction before consuming approvals. Browser confirmation is checked even under optimized Python. | Linux Python 3.12, isolated temp databases, Playwright with temporary Chromium from @sparticuz/chromium on PATH. |
| V3 preview | intelligence.py accepts assign, move or add followed by one sample employee, “to” and one team. Unsupported requests prompt clarification. | Parser, rejection and no implicit execution tested. No Gemini or general language model. |
| V4 preview | Drag to reorder stopped draft steps. | Manual drag behavior unverified. No selector repair. |
| V5 preview | Exact sequence grouping and variable comparison. | API tested. No agent orchestration or learned model. |
| V6 preview | Health endpoint, Dockerfile and .dockerignore. | Health endpoint tested. Container build unverified. No PostgreSQL, UiPath, enterprise roles or worker fleet. |

Run from the project folder after installation.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tests.ui_check
```

Observed 6 passed in 6.65 seconds with two dependency deprecation warnings (AnyIO pytest integration and Starlette TestClient). UI passed separately including registration, pause, resume, discard, save, approval, replay and 375px overflow check. Migration test used a synthetic existing user. Windows launcher reviewed only. No personal database was provided.

## Boundaries and troubleshooting

- Only the two dropdowns and assignment button are observed. No arbitrary typing, passwords, other tabs, desktop, screenshots or external navigation. The local assignment receipt disappears when the isolated page closes. SQLite contains saved steps and history in plaintext. Keep the data folder private. Authentication is local and lacks recovery and rate limiting. Review is a user confirmation in the UI. A signed-in API client can call validate and run directly.
- If Test-Path returns False, use File → Open Folder on the folder containing app.py and open a new terminal. For missing py install Python 3.12 with the launcher. For missing pip run .\.venv\Scripts\python.exe -m ensurepip --upgrade. For application-control blocks contact the device administrator.
- If Chromium fails, rerun the browser install command in this environment. The Linux fallback looks for chromium on PATH. If the browser opens early refresh after Uvicorn starts. For port conflicts use --port 8001 and open the matching address.
- Optional local Docker smoke test uses docker build -t observe-local . then docker run --rm observe-local python -c "import app; app.health()". Container defaults to loopback inside the container. Use the Windows instructions for desktop access.
- Next priority is an opt-in Gemini draft provider with synthetic inputs, schema validation, offline fallback and measured accuracy against the local grammar. Keep execution separate from planning.
=======
# Autowork
>>>>>>> origin/main
