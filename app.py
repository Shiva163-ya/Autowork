import os, sqlite3, secrets, hashlib, json, time, re, threading
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("OBSERVE_DATA", str(ROOT / "data")))
DATA.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="ObserveAI V2.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
lock = threading.Lock()


def db():
    c = sqlite3.connect(DATA / "observe.db")
    c.row_factory = sqlite3.Row
    return c


with db() as c:
    c.executescript(
        "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires REAL); CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,uid INTEGER,workflow TEXT,status TEXT,detail TEXT,created REAL); CREATE TABLE IF NOT EXISTS approvals(token TEXT PRIMARY KEY,uid INTEGER,workflow TEXT,expires REAL);"
    )
from studio import Recording, launch, replay

with db() as c:
    c.executescript((ROOT / "migrations/002.sql").read_text())


def recording(uid, wid):
    if not re.fullmatch(r"rec-[0-9]{1,18}", wid):
        raise HTTPException(400, "Unknown workflow")
    with db() as c:
        row = c.execute(
            "SELECT actions FROM recordings WHERE uid=? AND id=?", (uid, int(wid[4:]))
        ).fetchone()
    if not row:
        raise HTTPException(404, "Recording unavailable")
    return Recording.model_validate_json(row[0])


def password(p, s):
    return hashlib.pbkdf2_hmac("sha256", p.encode(), bytes.fromhex(s), 600000).hex()


class Credentials(BaseModel):
    email: str
    password: str


class Choice(BaseModel):
    workflow: str


class Approval(BaseModel):
    token: str


WORKFLOWS = {
    "excel": {
        "name": "Excel department report",
        "steps": [
            "Read sample employee workbook",
            "Group employees by department",
            "Write a new summary workbook",
        ],
        "risk": "Low",
    },
    "browser": {
        "name": "Browser form automation",
        "steps": [
            "Open isolated Chromium page",
            "Fill synthetic employee form",
            "Submit locally and verify confirmation",
        ],
        "risk": "Low",
    },
}


def user(request: Request):
    with db() as c:
        r = c.execute(
            "SELECT uid FROM sessions WHERE token=? AND expires>?",
            (request.cookies.get("session", ""), time.time()),
        ).fetchone()
    if not r:
        raise HTTPException(401, "Sign in required")
    return r["uid"]


@app.middleware("http")
async def guard(request, call_next):
    if (
        request.method == "POST"
        and request.headers.get("origin")
        and request.headers["origin"] != str(request.base_url).rstrip("/")
    ):
        return Response("Origin rejected", 403)
    return await call_next(request)


@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")


@app.post("/api/register")
def register(x: Credentials):
    email = x.email.strip().lower()
    if (
        not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
        or not 10 <= len(x.password) <= 256
    ):
        raise HTTPException(
            400, "Valid email and password of 10–256 characters required"
        )
    s = secrets.token_hex(16)
    try:
        with db() as c:
            c.execute(
                "INSERT INTO users(email,password) VALUES (?,?)",
                (email, s + ":" + password(x.password, s)),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Account already exists")
    return {"ok": True}


@app.post("/api/login")
def login(x: Credentials, response: Response):
    with db() as c:
        r = c.execute(
            "SELECT * FROM users WHERE email=?", (x.email.strip().lower(),)
        ).fetchone()
        if not r:
            raise HTTPException(401, "Invalid credentials")
        s, h = r["password"].split(":")
        if not secrets.compare_digest(h, password(x.password, s)):
            raise HTTPException(401, "Invalid credentials")
        t = secrets.token_urlsafe(32)
        c.execute(
            "INSERT INTO sessions VALUES (?,?,?)", (t, r["id"], time.time() + 86400)
        )
    response.set_cookie("session", t, httponly=True, samesite="strict", max_age=86400)
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with db() as c:
        c.execute(
            "DELETE FROM sessions WHERE token=?", (request.cookies.get("session", ""),)
        )
    response.delete_cookie("session")
    return {"ok": True}


@app.get("/api/dashboard")
def dashboard(uid: int = Depends(user)):
    with db() as c:
        runs = [
            dict(r)
            for r in c.execute(
                "SELECT * FROM runs WHERE uid=? ORDER BY id DESC", (uid,)
            )
        ]
    plans = WORKFLOWS.copy()
    with db() as c:
        for row in c.execute(
            "SELECT * FROM recordings WHERE uid=? ORDER BY id DESC", (uid,)
        ):
            plans["rec-" + str(row["id"])] = Recording.model_validate_json(
                row["actions"]
            ).plan()
    return {"workflows": plans, "runs": runs}


@app.post("/api/validate")
def validate(x: Choice, uid: int = Depends(user)):
    plan = WORKFLOWS.get(x.workflow) or recording(uid, x.workflow).plan()
    t = secrets.token_urlsafe(32)
    with db() as c:
        c.execute(
            "INSERT INTO approvals VALUES (?,?,?,?)",
            (t, uid, x.workflow, time.time() + 600),
        )
    return {"token": t, **plan}


def excel(out):
    w = load_workbook(ROOT / "sample_data/employees.xlsx", read_only=True)
    counts = {}
    for _, _, dept in w.active.iter_rows(min_row=2, values_only=True):
        counts[dept] = counts.get(dept, 0) + 1
    w.close()
    result = Workbook()
    result.active.append(["Department", "Employees"])
    for k, v in sorted(counts.items()):
        result.active.append([k, v])
    result.save(out)
    return (
        f"Report created: {sum(counts.values())} employees, {len(counts)} departments."
    )


def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = launch(p)
        try:
            page = b.new_page()
            page.route("**/*", lambda route: route.abort())
            page.set_content(
                """<form onsubmit="event.preventDefault();document.querySelector('#result').textContent='Saved: '+document.querySelector('#name').value"><label>Name <input id="name"></label><button>Submit</button></form><p id="result"></p>"""
            )
            page.get_by_label("Name").fill("Demo Employee")
            page.get_by_role("button", name="Submit").click()
            if page.locator("#result").inner_text() != "Saved: Demo Employee":
                raise RuntimeError("Confirmation mismatch")
            return "Chromium form submitted and confirmation verified. No external network used."
        finally:
            b.close()


@app.post("/api/run")
def run(x: Approval, uid: int = Depends(user)):
    with lock, db() as c:
        c.execute("BEGIN IMMEDIATE")
        r = c.execute(
            "SELECT workflow FROM approvals WHERE token=? AND uid=? AND expires>?",
            (x.token, uid, time.time()),
        ).fetchone()
        if not r:
            raise HTTPException(403, "Approval missing, expired or used")
        c.execute("DELETE FROM approvals WHERE token=?", (x.token,))
        wid = r["workflow"]
        rid = c.execute(
            "INSERT INTO runs(uid,workflow,status,detail,created) VALUES (?,?,?,?,?)",
            (uid, wid, "Running", "", time.time()),
        ).lastrowid
    try:
        detail = (
            excel(DATA / f"report-{rid}.xlsx")
            if wid == "excel"
            else browser()
            if wid == "browser"
            else replay(recording(uid, wid))
        )
        status = "Completed"
    except Exception as e:
        detail = (
            "Execution failed ("
            + type(e).__name__
            + "). Check Chromium installation and data directory permissions."
        )
        status = "Failed"
    with db() as c:
        c.execute("UPDATE runs SET status=?,detail=? WHERE id=?", (status, detail, rid))
    return {"id": rid, "status": status, "detail": detail}


@app.get("/api/report/{rid}")
def report(rid: int, uid: int = Depends(user)):
    with db() as c:
        r = c.execute(
            "SELECT id FROM runs WHERE id=? AND uid=? AND workflow='excel' AND status='Completed'",
            (rid, uid),
        ).fetchone()
    p = DATA / f"report-{rid}.xlsx"
    if not r or not p.exists():
        raise HTTPException(404, "Report not found")
    return FileResponse(p, filename="department-report.xlsx")


@app.post("/api/recordings")
def save(x: Recording, uid: int = Depends(user)):
    plan = x.plan()
    with db() as c:
        rid = c.execute(
            "INSERT INTO recordings(uid,actions,created) VALUES (?,?,?)",
            (uid, x.model_dump_json(), time.time()),
        ).lastrowid
    return {"workflow": "rec-" + str(rid), **plan}


@app.get("/api/recordings/{wid}")
def read_recording(wid: str, uid: int = Depends(user)):
    return recording(uid, wid)


from intelligence import Intent, parse, compare


@app.post("/api/draft")
def draft(x: Intent, uid: int = Depends(user)):
    return parse(x.instruction)


@app.get("/api/patterns")
def patterns(uid: int = Depends(user)):
    with db() as c:
        return compare(
            Recording.model_validate_json(row[0])
            for row in c.execute("SELECT actions FROM recordings WHERE uid=?", (uid,))
        )


@app.get("/health")
def health():
    with db() as c:
        c.execute("SELECT id FROM recordings LIMIT 1")
    return {"status": "ok"}
