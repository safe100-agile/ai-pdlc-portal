"""Landing page: one sign-in, then the two apps.

Run from this folder: python -m streamlit run home.py --server.port 8500
Each app can still be run on its own from its own folder.
"""
import sys, time, tomllib
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
INTAKE = ROOT / "ai-intake-triage"
REVIEW = ROOT / "release-review-agent"
for folder in (INTAKE, REVIEW):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))

import auth  # noqa: E402

st.set_page_config(page_title="Meridian Shield AI PDLC", layout="wide")


def known_users():
    """Online, the users are in Streamlit's Secrets box. On this PC, in the release review app's file."""
    try:
        return dict(st.secrets["users"])
    except (KeyError, FileNotFoundError):
        path = REVIEW / ".streamlit" / "secrets.toml"
        return tomllib.loads(path.read_text(encoding="utf-8")).get("users", {}) if path.exists() else {}


def login():
    st.title("Meridian Shield AI PDLC")
    users = known_users()
    if not users:
        st.error("No users are set up, so nobody can sign in. In release-review-agent, run: python auth.py")
        st.stop()
    with st.form("login"):
        name = st.text_input("User name")
        password = st.text_input("Password", type="password")
        sent = st.form_submit_button("Sign in")
    if sent:
        name = name.strip().lower()
        if auth.check_password(users, name, password):
            st.session_state["user"] = name  # both apps read this, so there is no second sign-in
            st.rerun()
        time.sleep(2)  # slows down password guessing
        st.error("Wrong user name or password.")
    st.stop()


def home():
    st.title("Meridian Shield AI PDLC")
    st.write("Governance checkpoints across the AI product development lifecycle. In both, a named person makes the decision. "
             "Meridian Shield Insurance is fictional, and these are prototypes on synthetic data.")
    cards = [
        (intake, "1. Idea intake and risk triage", "When someone proposes an AI idea",
         "How risky is it, and what must it prove before go-live?", "Open idea intake"),
        (release, "2. Release review", "When a built feature is ready to go live",
         "Is the evidence good enough: go, go with conditions or hold?", "Open release review"),
    ]
    for column, (page, heading, when, question, label) in zip(st.columns(2), cards):
        with column.container(border=True):
            st.subheader(heading)
            st.caption(when)
            st.write(question)
            if st.button(label, type="primary"):
                st.switch_page(page)
    st.sidebar.write(f"Signed in as **{st.session_state['user']}**")
    if st.sidebar.button("Sign out"):
        st.session_state.clear()
        st.rerun()


if "user" not in st.session_state:
    login()

start = st.Page(home, title="Home", default=True)
intake = st.Page(INTAKE / "app.py", title="Idea intake and risk triage", url_path="intake")
release = st.Page(REVIEW / "app.py", title="Release review", url_path="release-review")
st.navigation([start, intake, release]).run()
