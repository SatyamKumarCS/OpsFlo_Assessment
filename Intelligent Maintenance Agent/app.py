"""Demo UI. Run: streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAIError

from maintenance_agent import db
from maintenance_agent.agent import MAX_COMPLAINT_CHARS, AgentError, MaintenanceAgent

load_dotenv()
st.set_page_config(page_title="Intelligent Maintenance Agent")
st.title("Intelligent Maintenance Agent")

with st.form("complaint_form"):
    complaint = st.text_area(
        "Maintenance complaint",
        placeholder="Pump P-101 is making a loud grinding noise and getting hot.",
        max_chars=MAX_COMPLAINT_CHARS,
    )
    submitted = st.form_submit_button("Assess")

if submitted:
    try:
        with st.spinner("Assessing..."):
            result = MaintenanceAgent.from_env().process(complaint)
    except (AgentError, ValueError, OpenAIError) as error:
        st.error(str(error))
    else:
        category, priority = st.columns(2)
        category.metric("Category", result["category"])
        priority.metric("Priority", result["priority"])
        st.json(result)

st.subheader("Stored assessments")
rows = db.recent(db.default_path())
if rows:
    st.dataframe(rows, hide_index=True)
else:
    st.caption("Nothing stored yet.")
