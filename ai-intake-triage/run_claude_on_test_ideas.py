"""Sends the ten test ideas to Claude and compares with the agreed levels.

THIS IS BILLED: one Claude call per idea. Run: python run_claude_on_test_ideas.py
Claude is not sent the idea's short name or the agreed level.
"""
import json
from pathlib import Path

import claude_review
from rules_checker import minimum_level
from test_rules_checker import CASES, answers

FOLDER = Path(__file__).parent


def descriptions():
    out = {}
    for line in (FOLDER / "test-ideas.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0].isdigit():
            out[int(cells[0])] = cells[1]
    return out


def main():
    text, results, matched = descriptions(), [], 0
    for number, name, code, _, agreed in CASES:
        given = answers(code)
        rules_level, _ = minimum_level(given)
        found = claude_review.ask_claude("(not given)", text[number], given, rules_level)
        final = claude_review.suggested_level(rules_level, found["level"])
        matched += final == agreed
        results.append({"idea": number, "agreed": agreed, "rules": rules_level, "suggested": final, **found})
        print(f"{'MATCH' if final == agreed else 'DIFF '} {number:>2}. {name}: "
              f"agreed {agreed}, rules {rules_level}, Claude {found['level']}, suggested {final}")
        for concern in found["concerns"]:
            print(f"        {concern['kind']}: {concern['detail']}")
    (FOLDER / "claude-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n{matched} of {len(CASES)} match the agreed level. Saved to claude-results.json.")
    print("These ideas were drafted by Claude and confirmed by a person, so this is not an independent test.")


if __name__ == "__main__":
    main()
