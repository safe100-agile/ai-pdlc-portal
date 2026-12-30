"""All database code: ideas and decisions, in SQLite.

Ideas and decisions are only ever added; the database itself refuses to change or delete them.
"""
import json, os, sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB = Path(os.environ.get("INTAKE_DB") or Path(__file__).parent / "intake.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas (
    id INTEGER PRIMARY KEY, time TEXT NOT NULL, submitted_by TEXT NOT NULL,
    title TEXT NOT NULL CHECK (trim(title) <> ''),
    description TEXT NOT NULL CHECK (trim(description) <> ''),
    answers TEXT NOT NULL, rules_level TEXT NOT NULL, rules_reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY, time TEXT NOT NULL, idea_id INTEGER NOT NULL REFERENCES ideas(id),
    decided_by TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('Low', 'Medium', 'High', 'Send back')),
    reason TEXT NOT NULL CHECK (trim(reason) <> ''),
    comparison TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY, time TEXT NOT NULL, idea_id INTEGER NOT NULL REFERENCES ideas(id),
    model TEXT NOT NULL, result TEXT NOT NULL);
""" + "".join(
    f"CREATE TRIGGER IF NOT EXISTS {table}_no_{action} BEFORE {action} ON {table} "
    f"BEGIN SELECT RAISE(ABORT, 'audit records cannot be changed'); END;\n"
    for table in ("ideas", "decisions", "reviews") for action in ("UPDATE", "DELETE"))


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def connect():
    """Open the database, save everything together or nothing, then close."""
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        con.executescript(SCHEMA)
        with con:
            yield con
    finally:
        con.close()


def add_idea(submitted_by, title, description, answers, rules_level, rules_reason):
    with connect() as con:
        return con.execute(
            "INSERT INTO ideas (time, submitted_by, title, description, answers, rules_level, rules_reason) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now(), submitted_by, title.strip(), description.strip(), json.dumps(answers),
             rules_level, rules_reason)).lastrowid


def ideas():
    """Every idea, newest first, each with its latest decision (or None)."""
    with connect() as con:
        out = []
        for row in con.execute("SELECT * FROM ideas ORDER BY id DESC"):
            idea = dict(row)
            idea["answers"] = {int(k): v for k, v in json.loads(idea["answers"]).items()}
            last = con.execute("SELECT * FROM decisions WHERE idea_id = ? ORDER BY id DESC LIMIT 1",
                               (idea["id"],)).fetchone()
            idea["decision"] = dict(last) if last else None
            review = con.execute("SELECT * FROM reviews WHERE idea_id = ? ORDER BY id DESC LIMIT 1",
                                 (idea["id"],)).fetchone()
            idea["review"] = {**json.loads(review["result"]), "time": review["time"]} if review else None
            out.append(idea)
    return out


def save_review(idea_id, result):
    with connect() as con:
        con.execute("INSERT INTO reviews (time, idea_id, model, result) VALUES (?, ?, ?, ?)",
                    (now(), idea_id, result["model"], json.dumps(result)))


def record_decision(idea_id, decided_by, decision, reason, comparison):
    with connect() as con:
        con.execute("INSERT INTO decisions (time, idea_id, decided_by, decision, reason, comparison) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (now(), idea_id, decided_by, decision, reason.strip(), comparison))


def log():
    """Every submission, Claude review and decision, newest first."""
    with connect() as con:
        rows = con.execute("""
            SELECT time, id AS idea_id, title, 'Submitted' AS type, submitted_by AS by_whom,
                   rules_level, '' AS decision, '' AS comparison, '' AS reason, 0 AS step, id
            FROM ideas
            UNION ALL
            SELECT r.time, i.id, i.title, 'Claude review', r.model,
                   i.rules_level, '', 'Claude gave ' || json_extract(r.result, '$.level'),
                   json_extract(r.result, '$.reason'), 1, r.id
            FROM reviews r JOIN ideas i ON i.id = r.idea_id
            UNION ALL
            SELECT d.time, i.id, i.title, 'Decision', d.decided_by,
                   i.rules_level, d.decision, d.comparison, d.reason, 2, d.id
            FROM decisions d JOIN ideas i ON i.id = d.idea_id
            ORDER BY time DESC, step DESC, id DESC""").fetchall()
    return [dict(row) for row in rows]
