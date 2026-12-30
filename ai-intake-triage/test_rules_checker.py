"""Runs the ten agreed test ideas through the rules. Run: python test_rules_checker.py"""

from rules_checker import minimum_level

SHORT = {"Y": "Yes", "N": "No", "?": "Not sure"}

# idea number, short name, answers to questions 1-8, level the rules give, level agreed in test-ideas.md
CASES = [
    (1, "Auto-pay small claims", "YYYYN?Y?", "High", "High"),
    (2, "Fraud scoring", "YNNYNYY?", "High", "High"),
    (3, "Renewal premiums", "YYNYNYYN", "High", "High"),
    (4, "Claim status chatbot", "NYYYNNNY", "Medium", "Medium"),
    (5, "Medical report summaries", "YNNYYNNN", "Medium", "Medium"),
    (6, "Draft reply letters", "NYNY?NNY", "Medium", "Medium"),
    (7, "Procedure search", "NNNNNNNN", "Low", "Low"),
    (8, "IT meeting notes", "NNNYNNNN", "Low", "Low"),
    # The proposer sees only admin, so the rules say Medium. Claude should raise it to High.
    (9, "Email sorting", "NNYY?NNN", "Medium", "High"),
    (10, "Vague 'smarter claims'", "????????", "High", "High"),
]


def answers(code):
    return {number: SHORT[letter] for number, letter in enumerate(code, start=1)}


def main():
    failures = 0
    for number, name, code, rules_level, agreed in CASES:
        level, _ = minimum_level(answers(code))
        ok = level == rules_level
        failures += not ok
        note = "" if level == agreed else f"  (agreed level is {agreed}: needs Claude to raise it)"
        print(f"{'PASS' if ok else 'FAIL'}  {number:>2}. {name}: {level}{note}")

    for bad in ({}, {**answers("NNNNNNNN"), 6: ""}):
        try:
            minimum_level(bad)
            failures += 1
            print("FAIL  a missing answer was accepted")
        except ValueError:
            print("PASS  a missing answer is refused")

    print(f"\n{failures} failure(s)")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
