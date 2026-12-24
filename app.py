import re

import streamlit as st

st.set_page_config(page_title="Multi-Agent Research", page_icon="🔎", layout="centered")

STEPS = {
    1: "Search agent is finding sources",
    2: "Reader agent is scraping the best source",
    3: "Writer is drafting the report",
    4: "Critic is reviewing the report",
}


@st.cache_resource
def load_pipeline():
    # Imported lazily so a missing API key shows as a message, not a crash
    from src.pipelines.pipelines import run_research_pipeline
    return run_research_pipeline


def run(topic: str):
    with st.status("Starting the agents", expanded=True) as status:
        def on_step(step, state):
            status.update(label=f"Step {step} of 4: {STEPS[step]}")
            st.write(f"{step}. {STEPS[step]}")

        try:
            result = load_pipeline()(topic, on_step=on_step)
        except Exception as e:
            status.update(label="Research stopped", state="error")
            st.error(f"{type(e).__name__}: {e}")
            st.info("Check GROQ_API_KEY and TAVILY_API_KEY in your .env file, then try again.")
            return

        status.update(label="Research complete", state="complete", expanded=False)

    st.session_state.result = result
    st.session_state.topic = topic


st.title("Multi-agent research desk")
st.write("Enter a topic. Four agents search, read, write and review it for you.")

with st.form("research"):
    topic = st.text_input("Research topic", placeholder="e.g. Your topic here")
    submitted = st.form_submit_button("Run research", type="primary")

if submitted:
    st.session_state.pop("result", None)
    if topic.strip():
        run(topic.strip())
    else:
        st.warning("Type a topic first.")

if "result" in st.session_state:
    result = st.session_state.result
    st.subheader(st.session_state.topic)

    score = re.search(r"Score\W*(\d+(?:\.\d+)?)\s*/\s*10", result["feedback"])
    if score:
        st.metric("Critic score", f"{score.group(1)} / 10")

    report, review, search, scraped = st.tabs(["Report", "Critic review", "Search results", "Reader notes"])
    with report:
        st.markdown(result["report"])
        slug = re.sub(r"[^a-z0-9]+", "-", st.session_state.topic.lower()).strip("-")[:50]
        st.download_button(
            "Download report",
            result["report"],
            file_name=f"{slug or 'report'}.md",
            mime="text/markdown",
        )
    with review:
        if result["feedback"].strip():
            st.markdown(result["feedback"])
        else:
            st.warning("The critic returned no text. Run the research again.")
    with search:
        st.markdown(result["search_results"])
    with scraped:
        st.markdown(result["scraped_content"])