"""AI use case intake and risk triage: the screens.

The rules set a minimum risk level, Claude can raise it, and the named AI Risk Lead decides.

Run: python -m streamlit run app.py
"""
import sys, time, tomllib
from pathlib import Path

import anthropic
import streamlit as st

import claude_review
import intake_guide
import intake_store as store
import test_set
from rules_checker import ANSWERS, LEVELS, QUESTIONS, compare, evidence_needed, minimum_level

FOLDER = Path(__file__).parent
FIRST_APP = FOLDER.parent / "release-review-agent"
sys.path.append(str(FIRST_APP))  # appended, so this folder's own files are found first
import auth  # noqa: E402  (the login check is shared with the release review app)

RISK_LEAD = "Daniel Okoro"
DECISIONS = LEVELS + ["Send back"]


def users():
    """Online, Streamlit's Secrets box. Otherwise this app's user list, or the release review app's."""
    try:
        return dict(st.secrets["users"])
    except (KeyError, FileNotFoundError):
        pass
    for folder in (FOLDER, FIRST_APP):
        path = folder / ".streamlit" / "secrets.toml"
        if path.exists():
            return tomllib.loads(path.read_text(encoding="utf-8")).get("users", {})
    return {}


def require_login():
    """Stop here unless someone on the user list has signed in."""
    if "user" in st.session_state:
        return st.session_state["user"]
    st.title("AI Use Case Intake")
    known = users()
    if not known:
        st.error("No users are set up, so nobody can sign in.")
        st.stop()
    with st.form("login"):
        name = st.text_input("User name")
        password = st.text_input("Password", type="password")
        sent = st.form_submit_button("Sign in")
    if sent:
        name = name.strip().lower()
        if auth.check_password(known, name, password):
            st.session_state["user"] = name
            st.rerun()
        time.sleep(2)  # slows down password guessing
        st.error("Wrong user name or password.")
    st.stop()


def new_idea(user):
    st.header("Propose an AI idea")
    st.caption("Use made-up examples only. If you don't know an answer, choose 'Not sure'; it counts as 'Yes'.")
    with st.form("idea"):
        title = st.text_input("Short name")
        description = st.text_area("What would it do, and who would use it?")
        answers = {n: st.radio(f"{n}. {q}", ANSWERS, index=None, horizontal=True, key=f"q{n}")
                   for n, q in QUESTIONS.items()}
        sent = st.form_submit_button("Submit idea")
    if not sent:
        return
    unanswered = [str(n) for n, a in answers.items() if a is None]
    if not title.strip() or not description.strip():
        st.error("Give the idea a short name and a description.")
    elif unanswered:
        st.error("Answer question " + ", ".join(unanswered) + ".")
    else:
        level, reason = minimum_level(answers)
        number = store.add_idea(user, title, description, answers, level, reason)
        st.success(f"Idea {number} submitted. Minimum risk level: **{level}**. {reason} "
                   f"It now waits for the AI Risk Lead, {RISK_LEAD}.")


def claude_check(number, idea):
    """Show Claude's review, or offer to run it. Returns Claude's level, or None."""
    st.subheader("Claude's check of the description")
    found = idea["review"]
    if not found:
        st.write("Not run yet. Running it sends the name, description and answers to the Claude API "
                 "and is billed.")
        if st.button("Run Claude review"):
            try:
                with st.spinner("Claude is reading the description..."):
                    result = claude_review.ask_claude(test_set.title_for_claude(idea), idea["description"],
                                                      idea["answers"], idea["rules_level"])
            except (anthropic.AnthropicError, RuntimeError, TypeError, ValueError) as error:
                st.error(f"The review failed, so nothing was saved. {error}")
                return None
            store.save_review(number, result)
            st.rerun()
        return None
    final = claude_review.suggested_level(idea["rules_level"], found["level"])
    if final != idea["rules_level"]:
        st.error(f"Claude raises the level to **{final}**.")
    else:
        st.info(f"The level stays at **{final}**. Claude cannot lower what the rules set.")
    st.text(found["reason"])  # st.text: Claude's words are shown, never run as formatting
    for concern in found["concerns"]:
        st.text(f"{concern['kind']}: {concern['detail']}")
    if found["questions"]:
        st.write("Questions for the proposer:")
        st.text("\n".join(f"- {q}" for q in found["questions"]))
    return found["level"]


def review(user):
    st.header("Review and decide")
    all_ideas = {i["id"]: i for i in store.ideas()}
    if not all_ideas:
        st.write("No ideas yet. Add one under 'New idea'.")
        return
    number = st.selectbox("Idea", list(all_ideas), format_func=lambda n: f"{n}. {all_ideas[n]['title']}")
    idea = all_ideas[number]
    st.text(idea["description"])  # shown as typed, never as formatting
    st.caption(f"Submitted by {idea['submitted_by']} on {idea['time']}.")
    st.warning(f"Minimum risk level from the rules: **{idea['rules_level']}**. {idea['rules_reason']}")
    st.dataframe([{"No.": n, "Question": q, "Answer": idea["answers"][n]} for n, q in QUESTIONS.items()],
                 hide_index=True, width="stretch")

    claude_level = claude_check(number, idea)

    st.subheader("Decision")
    last = idea["decision"]
    if last:
        st.info(f"Latest decision: {last['decision']} ({last['comparison'].lower()}), "
                f"by {last['decided_by']} on {last['time']}.")
        st.text(f"Reason: {last['reason']}")
    st.write(f"You are acting as **{RISK_LEAD}**, AI Risk Lead. A new decision is added to the log; "
             "earlier ones are kept.")
    with st.form(f"decision-{number}"):
        decision = st.radio("Risk level, or send it back for more detail", DECISIONS, index=None,
                            horizontal=True)
        reason = st.text_area("Reason (required). If sending back, list your questions.")
        sent = st.form_submit_button("Record decision")
    if sent:
        if not decision:
            st.error("Choose a level, or 'Send back'.")
        elif not reason.strip():
            st.error("A reason is required.")
        else:
            store.record_decision(number, f"{RISK_LEAD} (login: {user})", decision, reason,
                                  compare(idea["rules_level"], decision, claude_level))
            st.rerun()

    if last and last["decision"] in LEVELS:
        st.subheader(f"Evidence needed before go-live ({last['decision']} risk)")
        st.dataframe([{"Evidence": e, "Why": why}
                      for e, why in evidence_needed(last["decision"], idea["answers"])],
                     hide_index=True, width="stretch")


def test_ideas():
    st.header("Test ideas")
    st.caption("Ten made-up ideas with agreed levels, drafted by Claude and confirmed by a person, "
               "so this shows the app works. It is not an independent measure of accuracy.")
    rows = test_set.comparison()
    if len(rows) < 10:
        if st.button("Load the ten test ideas"):
            test_set.load()
            st.rerun()
    if not rows:
        return
    done = [r for r in rows if r["Claude"] != "Not run"]
    if done:
        st.metric("Match the agreed level", f"{sum(r['Result'] == 'Match' for r in done)} of {len(done)}")
    st.dataframe(rows, hide_index=True, width="stretch")
    st.write("To see Claude's reasons or record a decision, open the idea under 'Review and decide'.")

    waiting = [i for i in test_set.loaded().values() if not i["review"]]
    if waiting and st.button(f"Run Claude on {len(waiting)} not yet reviewed (billed)"):
        bar = st.progress(0.0, "Claude is reading...")
        for done_count, idea in enumerate(waiting, start=1):
            try:
                result = claude_review.ask_claude("(not given)", idea["description"],
                                                  idea["answers"], idea["rules_level"])
            except (anthropic.AnthropicError, RuntimeError, TypeError, ValueError) as error:
                st.error(f"Stopped at {idea['title']}. Earlier reviews are saved. {error}")
                return
            store.save_review(idea["id"], result)
            bar.progress(done_count / len(waiting), "Claude is reading...")
        st.rerun()


def decision_log():
    st.header("Decision log")
    entries = store.log()
    if not entries:
        st.write("Nothing recorded yet.")
        return
    st.dataframe([{"Time": e["time"], "Idea": f"{e['idea_id']}. {e['title']}", "Type": e["type"],
                   "By": e["by_whom"], "Rules level": e["rules_level"], "Decision": e["decision"],
                   "Compared with rules": e["comparison"], "Reason": e["reason"]} for e in entries],
                 hide_index=True, width="stretch")


st.set_page_config(page_title="AI Use Case Intake", layout="wide")
user = require_login()
st.sidebar.title("AI Use Case Intake")
st.sidebar.caption("Meridian Shield Insurance (fictional). Prototype on synthetic data.")
screen = st.sidebar.radio("Screen", ["How it works", "New idea", "Review and decide", "Test ideas", "Decision log"])
st.sidebar.write(f"Signed in as **{user}**")
if st.sidebar.button("Sign out"):
    st.session_state.clear()
    st.rerun()

if screen == "How it works":
    intake_guide.how_it_works()
elif screen == "New idea":
    new_idea(user)
elif screen == "Review and decide":
    review(user)
elif screen == "Test ideas":
    test_ideas()
else:
    decision_log()
