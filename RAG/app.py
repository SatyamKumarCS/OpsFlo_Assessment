"""Chat UI. Run: streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAIError

from rag.assistant import INDEX_DIR, MAX_QUESTION_CHARS, Assistant, without_citations
from rag.chunking import load_chunks
from rag.store import ROOT, Embedder, VectorStore

EXAMPLES = [
    "How does oil analysis detect bearing wear?",
    "What are the rules for lockout and tagout?",
    "What is the difference between preventive and predictive maintenance?",
    "How does infrared thermography help find electrical faults?",
]

load_dotenv(ROOT / ".env")
st.set_page_config(page_title="Maintenance Assistant")


@st.cache_resource
def get_assistant() -> Assistant:
    # A fresh deployment has no index, because index/ is not in git.
    if not (INDEX_DIR / "faiss.index").exists():
        VectorStore.build(load_chunks(ROOT / "documents"), Embedder()).save(INDEX_DIR)
    return Assistant.from_env()


def show(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])


messages = st.session_state.setdefault("messages", [])

with st.sidebar:
    st.header("Maintenance Assistant")
    st.write(
        "Answers come only from the US DOE *O&M Best Practices Guide* "
        "(chapters 5, 6 and 9)."
    )
    st.caption("Each question is answered on its own, so include the equipment name.")
    if st.button("New chat", use_container_width=True, disabled=not messages):
        messages.clear()
        st.rerun()

st.title("Maintenance Assistant")

typed = st.chat_input("Ask a maintenance question", max_chars=MAX_QUESTION_CHARS)
picked = None

if not messages and not typed:
    welcome = st.empty()
    with welcome.container():
        show({"role": "assistant", "text": "Hi! Ask me about equipment maintenance, or try one of these:"})
        for example in EXAMPLES:
            if st.button(example, use_container_width=True):
                picked = example
    if picked:
        welcome.empty()

for message in messages:
    show(message)

question = (typed or picked or "").strip()
if question:
    messages.append({"role": "user", "text": question})
    show(messages[-1])
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the documents..."):
                reply = without_citations(get_assistant().ask(question)["answer"])
        except (ValueError, FileNotFoundError, OpenAIError) as error:
            reply = f"Error: {error}"
        st.markdown(reply)
    messages.append({"role": "assistant", "text": reply})
    st.rerun()  # redraw so the New chat button is enabled
