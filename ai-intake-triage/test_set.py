"""Puts the ten agreed test ideas into the app, and compares the app's results with them."""
import json
from pathlib import Path

import intake_store as store
from rules_checker import minimum_level
from run_claude_on_test_ideas import descriptions
from test_rules_checker import CASES, answers

RESULTS = Path(__file__).parent / "claude-results.json"  # written by the terminal run
SUBMITTER = "test set"


def title(number, name):
    return f"Test {number}. {name}"


def title_for_claude(idea):
    """Test idea names hint at the answer (such as 'Vague'), so Claude is not sent them."""
    return "(not given)" if idea["submitted_by"] == SUBMITTER else idea["title"]


def loaded():
    """{title: idea} for the test ideas already in the app."""
    return {i["title"]: i for i in store.ideas() if i["submitted_by"] == SUBMITTER}


def load(results_file=RESULTS):
    """Add the ideas not yet there, with any saved Claude review, so it is not billed twice."""
    text, there, added = descriptions(), loaded(), 0
    saved = {}
    if Path(results_file).exists():
        saved = {r["idea"]: r for r in json.loads(Path(results_file).read_text(encoding="utf-8"))}
    for number, name, code, _, _ in CASES:
        if title(number, name) in there:
            continue
        given = answers(code)
        level, reason = minimum_level(given)
        new = store.add_idea(SUBMITTER, title(number, name), text[number], given, level, reason)
        if number in saved:
            store.save_review(new, {k: saved[number][k] for k in
                                    ("level", "reason", "concerns", "questions", "model")})
        added += 1
    return added


def comparison():
    """One row per test idea in the app."""
    there, rows = loaded(), []
    for number, name, _, _, agreed in CASES:
        idea = there.get(title(number, name))
        if not idea:
            continue
        claude = idea["review"]["level"] if idea["review"] else None
        suggested = max(idea["rules_level"], claude or "Low", key=["Low", "Medium", "High"].index)
        rows.append({"Idea": idea["title"], "Agreed": agreed, "Rules": idea["rules_level"],
                     "Claude": claude or "Not run",
                     "Result": ("Match" if suggested == agreed else "Differs") if claude else "-",
                     "Decision": idea["decision"]["decision"] if idea["decision"] else "Waiting"})
    return rows
