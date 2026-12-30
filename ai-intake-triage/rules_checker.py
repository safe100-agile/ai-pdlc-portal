"""Sets the minimum risk level from the eight intake answers. No AI involved.

The rules are described in questions-and-rules.md. Keep the two in step.
"""

QUESTIONS = {
    1: "Does it affect a customer's money, cover or claim?",
    2: "Do customers interact with it, or receive what it writes, directly?",
    3: "Does it act before a person has checked it?",
    4: "Does it use personal data?",
    5: "Does it use health or other sensitive data?",
    6: "Could it treat some customer groups or vulnerable customers worse than others?",
    7: "Would a mistake be hard to undo?",
    8: "Does company or customer data go to an outside supplier?",
}
ANSWERS = ("Yes", "No", "Not sure")


def minimum_level(answers):
    """answers: {question number: "Yes" | "No" | "Not sure"}.

    Returns (level, reason). Raises ValueError if an answer is missing or unknown,
    so that a blank form can never come out as Low.
    """
    for number in QUESTIONS:
        if answers.get(number) not in ANSWERS:
            raise ValueError(f"Question {number} needs an answer: Yes, No or Not sure.")

    yes = {n for n in QUESTIONS if answers[n] != "No"}  # Not sure counts as Yes

    if 6 in yes:
        return "High", "It could treat some customers worse than others (question 6)."
    if {1, 3} <= yes:
        return "High", "It affects money, cover or claim and acts before a person checks (questions 1 and 3)."

    medium = sorted(yes - {4, 6})
    if medium:
        return "Medium", "Yes or Not sure to question " + ", ".join(map(str, medium)) + "."
    return "Low", "Nothing raises the level. Personal data alone stays Low."


LEVELS = ["Low", "Medium", "High"]

# Matches what the release review app checks before go-live, so the two fit together.
EVERY_IDEA = [
    "A named business owner",
    "A written risk assessment",
    "Approval to use the data",
    "A passed test for every requirement",
    "Approval of the model version that will go live",
    "A way for a person to override it, and to switch it off or roll back",
    "Security testing with no serious finding open",
    "Monitoring, with a named incident owner",
]


def evidence_needed(level, answers):
    """What must exist before go-live, for the level the Risk Lead decided.

    Returns a list of (evidence, why it is asked for).
    """
    if level not in LEVELS:
        raise ValueError(f"Unknown risk level: {level}")
    needed = [(item, "Every AI use case") for item in EVERY_IDEA]
    if level == "High":
        needed.append(("Fairness testing across customer groups, including vulnerable customers", "High risk"))
    for number, item in [
        (2, "A way for a customer to reach a person"),
        (5, "A data protection assessment for the sensitive data"),
        (8, "A supplier check, covering where the data goes and what the supplier may do with it"),
    ]:
        if answers[number] != "No":
            needed.append((item, f"{answers[number]} to question {number}"))
    return needed


def compare(rules_level, decision, claude_level=None):
    """How the person's decision differs from what the rules, and Claude if asked, suggested."""
    if decision not in LEVELS:
        return "Sent back for more detail"
    chosen, floor = LEVELS.index(decision), LEVELS.index(rules_level)
    top = max(floor, LEVELS.index(claude_level)) if claude_level else floor
    if chosen < floor:
        return "Lowered below the rules minimum"
    if chosen > top:
        return "Raised above the suggested level"
    if top == floor:
        return "Confirmed the rules level"
    if chosen == top:
        return "Agreed with Claude's raise"
    return "Did not take all of Claude's raise"
