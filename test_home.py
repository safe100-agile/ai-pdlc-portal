"""Signs in and opens each app from the landing page, on temporary databases. Run: python test_home.py"""
import os, tempfile
from pathlib import Path

folder = tempfile.TemporaryDirectory()
os.environ["INTAKE_DB"] = str(Path(folder.name) / "intake.db")
os.environ["AUDIT_DB"] = str(Path(folder.name) / "review.db")

from streamlit.testing.v1 import AppTest

app = AppTest.from_file("home.py", default_timeout=60)
app.secrets["users"] = {"tester": "not-used"}  # so this runs without a password file
app.run()
assert not app.exception and not app.button[0].label.startswith("Open"), "sign-in must come first"



def signed_in():
    page = AppTest.from_file("home.py", default_timeout=60)
    page.session_state["user"] = "tester"
    return page.run()


for label, title in [("Open idea intake", "AI Use Case Intake"), ("Open release review", "Release Review Agent")]:
    app = signed_in()
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception, app.exception
    assert app.sidebar.title[0].value == title and app.header[0].value == "How it works"
    for screen in app.sidebar.radio[0].options[1:]:
        app.sidebar.radio[0].set_value(screen).run()
        assert not app.exception, (title, screen, app.exception)
print("Landing page checks passed")
