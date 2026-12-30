# Meridian Shield AI PDLC

Prototype governance checkpoints across the AI product development lifecycle, for a fictional insurer. All data is made up. In each tool, a named person makes the decision.

| Tool | When | What it does |
|---|---|---|
| Idea intake and risk triage | Someone proposes an AI idea | Rules set a minimum risk level, Claude can raise it but not lower it, and the AI Risk Lead decides. The decision gives the evidence needed before go-live |
| Release review | A built feature is ready to go live | Code checks the facts, Claude judges the quality of the evidence, and the Go-Live Approver decides |

## Run it

Needs Python 3.11 or later.

```
pip install -r requirements.txt
cd release-review-agent
python auth.py
cd ..
python -m streamlit run home.py
```

Claude reviews need an `ANTHROPIC_API_KEY` and are billed.

## Limits

These are prototypes. The ten intake test ideas were drafted by Claude and confirmed by a person, so they are not an independent test. Risk levels are this project's own, not a legal or regulatory classification.
