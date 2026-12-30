"""The 'How it works' screen: explains the process to someone new."""
import streamlit as st

from rules_checker import EVERY_IDEA, QUESTIONS

STORY = """
Someone has an idea for using AI. Before time is spent building it, the business needs to know **how risky it is** and **what it must prove before go-live**. The proposer describes the idea and answers **eight yes/no questions**. A person who doesn't know an answer chooses **Not sure**, which counts as Yes.
"""

FLOW = """digraph {
    rankdir=LR
    node [shape=box, style=rounded, fontname="sans-serif", fontsize=11]
    "Idea\\nform" -> "Rules set a\\nminimum risk" -> "Claude checks the\\ndescription" -> "AI Risk Lead\\ndecides" -> "Evidence\\nlist"
    "AI Risk Lead\\ndecides" -> "Decision log"
}"""

ROLES = """
| Who | Does what |
|---|---|
| Proposer | Describes the idea and answers the questions |
| This application | Sets the minimum risk level from the answers |
| Claude | Checks the description against the answers. It can raise the level, never lower it |
| AI Risk Lead | Decides the level or sends the idea back, and always gives a reason |
"""

LEVELS = """
| Minimum level | When the answer is Yes or Not sure to |
|---|---|
| **High** | question 6, or both questions 1 and 3 |
| **Medium** | any of questions 1, 2, 3, 5, 7 or 8, and it is not High |
| **Low** | nothing, or only question 4 |

The AI Risk Lead may go below the minimum, with a reason. The log records that it was lowered.
"""

FIRST_IDEA = """
1. Open **Test ideas** on the left. Load the ideas if the table is empty.
2. Open **Review and decide** and choose **Test 9. Email sorting**.
3. Compare the description with the answers. Which answers would you question?
4. If Claude hasn't reviewed it, click **Run Claude review** (each run is billed).
5. Under **Decision**, record your level with a reason, and read the evidence list.
6. Find it in the **Decision log**.
"""

LIMITS = """
- A prototype. All companies, people and ideas are fictional.
- The ten test ideas were drafted by Claude and confirmed by a person, so they are not an independent test.
- The risk levels are this project's own. They are not a legal or regulatory classification.
- It is not connected to other systems.
- The login is simple, and everyone who signs in can record decisions.
"""


def how_it_works():
    st.header("How it works")
    st.write("This tool suggests how risky a proposed AI use case is at Meridian Shield Insurance, a "
             "fictional insurer, and what evidence it will need before go-live. A named person decides.")
    st.markdown(STORY)
    st.subheader("The process")
    st.graphviz_chart(FLOW, width="stretch")
    st.subheader("Who does what")
    st.markdown(ROLES)
    st.subheader("How the minimum level is set")
    st.markdown(LEVELS)
    st.subheader("Try it: your first idea")
    st.markdown(FIRST_IDEA)
    with st.expander("The eight questions"):
        st.dataframe([{"No.": n, "Question": q} for n, q in QUESTIONS.items()],
                     hide_index=True, width="stretch")
    with st.expander("Evidence asked for"):
        st.markdown("**Every idea:**\n" + "\n".join(f"- {e}" for e in EVERY_IDEA))
        st.markdown("""**Added when it applies:**
- High risk: fairness testing across customer groups
- Question 2: a way for a customer to reach a person
- Question 5: a data protection assessment
- Question 8: a supplier check""")
    with st.expander("Limits of this prototype"):
        st.markdown(LIMITS)
