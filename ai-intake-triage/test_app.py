"""Clicks through the screens with a temporary database. No browser needed. Run: python test_app.py"""
import os, sqlite3, tempfile
from pathlib import Path

folder = tempfile.TemporaryDirectory()
os.environ["INTAKE_DB"] = str(Path(folder.name) / "test.db")  # set before store is imported

from streamlit.testing.v1 import AppTest

import claude_review
import intake_store as store


def fake_claude(title, description, answers, rules_level):  # no API call, so no cost
    return {"level": "High", "reason": "A complaint could be missed.", "concerns": [],
            "questions": ["Who checks the inbox?"], "model": "fake"}


claude_review.ask_claude = fake_claude
assert claude_review.suggested_level("High", "Low") == "High", "Claude must never lower a level"

app = AppTest.from_file("app.py", default_timeout=30)
app.run()
assert not app.sidebar.radio, "screens must be hidden until sign-in"

app.session_state["user"] = "tester"
app.run()


def button(label):
    return next(b for b in app.button if b.label == label)


assert not app.exception and app.header[0].value == "How it works"
app.sidebar.radio[0].set_value("New idea").run()
button("Submit idea").click().run()
assert app.error and not store.ideas(), "an empty form must be refused"

app.text_input[0].input("Email sorting")
app.text_area[0].input("Sort incoming customer emails into team inboxes.")
for n, answer in enumerate(["No", "No", "Yes", "Yes", "Not sure", "No", "No", "No"], start=1):
    app.radio(key=f"q{n}").set_value(answer)
button("Submit idea").click().run()
assert store.ideas()[0]["rules_level"] == "Medium"

app.sidebar.radio[0].set_value("Review and decide").run()
button("Run Claude review").click().run()
assert not app.exception and store.ideas()[0]["review"]["level"] == "High"
assert any("raises the level" in e.value for e in app.error)
decision = next(r for r in app.radio if r.label.startswith("Risk level"))
decision.set_value("High")
button("Record decision").click().run()
assert app.error and not store.ideas()[0]["decision"], "a decision without a reason must be refused"

next(r for r in app.radio if r.label.startswith("Risk level")).set_value("High")
app.text_area[0].input("A complaint could sit unseen.")
button("Record decision").click().run()
assert store.ideas()[0]["decision"]["comparison"] == "Agreed with Claude's raise"
assert any("Evidence needed" in s.value for s in app.subheader)

app.sidebar.radio[0].set_value("Decision log").run()
assert not app.exception and len(store.log()) == 3

con = sqlite3.connect(os.environ["INTAKE_DB"])
try:
    con.execute("DELETE FROM decisions")
    raise AssertionError("the log must not be erasable")
except sqlite3.DatabaseError:
    pass
con.close()
import test_set

test_set.RESULTS = Path(folder.name) / "none.json"
test_set.load.__defaults__ = (test_set.RESULTS,)  # keep the real results out of this test
app.sidebar.radio[0].set_value("Test ideas").run()
button("Load the ten test ideas").click().run()
assert len(test_set.comparison()) == 10 and test_set.load() == 0, "loading twice must not duplicate"
button("Run Claude on 10 not yet reviewed (billed)").click().run()
assert not app.exception and all(r["Claude"] == "High" for r in test_set.comparison())
print("All screen checks passed")
