import os, tempfile

os.environ["OBSERVE_DATA"] = tempfile.mkdtemp()
from app import app
from fastapi.testclient import TestClient


def test_flow():
    c = TestClient(app)
    assert c.get("/api/dashboard").status_code == 401
    x = {"email": "demo@example.com", "password": "strong-password"}
    assert c.post("/api/register", json=x).status_code == 200
    assert c.post("/api/login", json=x).status_code == 200
    assert c.post("/api/validate", json={"workflow": "bad"}).status_code == 400
    t = c.post("/api/validate", json={"workflow": "excel"}).json()["token"]
    r = c.post("/api/run", json={"token": t}).json()
    assert r["status"] == "Completed"
    assert c.get("/api/report/" + str(r["id"])).status_code == 200
    assert c.post("/api/run", json={"token": t}).status_code == 403
    other = TestClient(app)
    y = {"email": "other@example.com", "password": "strong-password"}
    other.post("/api/register", json=y)
    other.post("/api/login", json=y)
    assert other.get("/api/report/" + str(r["id"])).status_code == 404
    assert c.post("/api/logout").status_code == 200
    assert c.get("/api/dashboard").status_code == 401


def account(name):
    c = TestClient(app)
    data = {"email": name + "@example.com", "password": os.urandom(12).hex()}
    assert c.post("/api/register", json=data).is_success
    assert c.post("/api/login", json=data).is_success
    return c


steps = [
    dict(target="employee", value="Neha", ms=0),
    dict(target="team", value="Finance", ms=80),
    dict(target="assign", value="click", ms=125),
]


def execute(c, key):
    token = c.post("/api/validate", json={"workflow": key}).json()["token"]
    result = c.post("/api/run", json={"token": token}).json()
    assert result["status"] == "Completed", result
    return result


def test_browser():
    execute(account("browser"), "browser")


def test_recording():
    c = account("author")
    key = c.post("/api/recordings", json={"actions": steps}).json()["workflow"]
    assert c.get("/api/recordings/" + key).json()["actions"] == steps
    other = account("peer")
    assert key not in other.get("/api/dashboard").json()["workflows"]
    assert other.post("/api/validate", json={"workflow": key}).status_code == 404
    assert other.get("/api/recordings/" + key).status_code == 404
    assert "Neha → Finance" in execute(c, key)["detail"]


def test_filter():
    c = account("filter")
    for actions in [
        [],
        steps[:-1],
        steps * 2,
        [dict(steps[0], target="password"), steps[-1]],
        [dict(steps[0], value="unexpected"), steps[-1]],
        [dict(steps[-1], text="extra")],
        steps * 21,
    ]:
        assert c.post("/api/recordings", json={"actions": actions}).status_code in (
            400,
            422,
        )
    assert len(c.get("/api/dashboard").json()["workflows"]) == 2
    assert c.post("/api/run", json={"token": "x"}).status_code == 403


def test_intelligence():
    c = account("planner")
    for instruction in ["Assign Ravi to Finance", "Move Asha to Finance"]:
        r = c.post("/api/draft", json={"instruction": instruction})
        assert r.is_success
        assert c.post("/api/recordings", json=r.json()).is_success
    assert c.get("/api/patterns").json()[0]["variables"] == ["1. employee"]
    for bad in [
        "Assign Asha",
        "Assign Asha to Unknown",
        "Assign Ravi to Finance and delete",
    ]:
        assert c.post("/api/draft", json={"instruction": bad}).status_code == 400
    assert not c.get("/api/dashboard").json()["runs"]
    assert c.get("/health").is_success


def test_migration():
    import sqlite3
    from pathlib import Path

    con = sqlite3.connect(":memory:")
    con.executescript(
        "CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT);INSERT INTO users VALUES(1,'existing','hash');"
    )
    sql = (Path(__file__).resolve().parents[1] / "migrations/002.sql").read_text()
    con.executescript(sql)
    con.executescript(sql)
    assert con.execute("SELECT * FROM users").fetchone() == (1, "existing", "hash")
