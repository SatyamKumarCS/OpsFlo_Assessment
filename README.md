# OpsFlo AI Developer Assessment

Two of the five tasks: **Task 1** (Intelligent Maintenance Agent) and **Task 4**
(Retrieval-Based AI Assistant). Both use Python, Streamlit and
`openai/gpt-oss-120b` on Groq.

| Task | Live demo | Code |
|---|---|---|
| 1. Maintenance Agent (agentic AI + SQL) | https://opsfloassessment-ima.streamlit.app/ | [Intelligent Maintenance Agent/](Intelligent%20Maintenance%20Agent/) |
| 4. RAG Assistant | https://opsfloassessment-rag.streamlit.app/ | [RAG/](RAG/) |

A demo that has been idle may take a while to wake up. Assumptions, trade-offs
and production improvements are in [DESIGN_NOTES.md](DESIGN_NOTES.md).

## Setup

Needs Python 3.12 and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/SatyamKumarCS/OpsFlo_Assessment.git
cd OpsFlo_Assessment
```

**Task 1**

```bash
cd "Intelligent Maintenance Agent"
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r ../requirements.txt
cp .env.example .env              # add your key
streamlit run app.py
# or: python cli.py "Pump P-101 is making a grinding noise and getting hot"
```

**Task 4** (from the repository root, in a new terminal)

```bash
cd RAG
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # add your key
python cli.py build               # chunk, embed and index the documents
streamlit run app.py
# or: python cli.py "How does oil analysis detect bearing wear?"
```

In each folder, `pytest` runs offline tests and `python eval.py` scores the real
model (needs the key).

## Task 1: Maintenance Agent

```mermaid
flowchart LR
  A[Complaint] --> B[LLM]
  B -->|lookup_history| C[(SQLite)]
  C --> B
  B -->|save_assessment| D{Valid?}
  D -->|no: error sent back| B
  D -->|yes| C
  D -->|yes| E[JSON]
```

| File | What it does |
|---|---|
| `maintenance_agent/agent.py` | prompt, tool definitions, agent loop, argument validation |
| `maintenance_agent/db.py` | SQLite table and parameterised queries |
| `app.py`, `cli.py` | web and command-line interfaces |

### Sample input and output

Input: `Smoke and sparks are coming from control panel CP-3`

```json
{
  "id": 2,
  "complaint": "Smoke and sparks are coming from control panel CP-3",
  "equipment_id": "CP-3",
  "category": "Electrical",
  "priority": "High",
  "reasoning": "Smoke and sparks from control panel indicate an electrical fault with imminent fire or shock risk, requiring immediate shutdown and repair.",
  "model": "openai/gpt-oss-120b",
  "created_at": "2026-12-24T13:41:21+00:00"
}
```

| Input | Category | Priority |
|---|---|---|
| Pump P-101 is making a grinding noise and getting hot | Mechanical | Medium |
| Temperature sensor TS-7 readings jump between 20 and 90 degrees | Sensor | Medium |
| Something seems off today | Unknown | Low |

## Task 4: RAG Assistant

```mermaid
flowchart LR
  D[PDF documents] --> C[Chunk] --> E[Embed] --> F[(FAISS)]
  Q[Question] --> QE[Embed] --> F
  F -->|top 5 above 0.55| L[LLM]
  F -->|nothing above 0.55| N[Not found]
  L --> A[Short answer]
  L --> G[Log: cited answer + chunks]
```

| File | What it does |
|---|---|
| `rag/chunking.py` | reads the PDFs and packs sentences into overlapping chunks |
| `rag/store.py` | local embeddings (`bge-small-en-v1.5`) and the FAISS index |
| `rag/assistant.py` | retrieval, grounded prompt, refusal and query log |
| `app.py`, `cli.py` | chat and command-line interfaces |
| `documents/` | chapters 5, 6 and 9 of the US DOE *O&M Best Practices Guide* |

### Sample inputs and outputs

| Question | Answer |
|---|---|
| How does oil analysis detect bearing wear? | Oil analysis detects bearing wear by measuring the amount of ferrous wear metals, especially iron, that appear in the lubricant; techniques such as direct-read ferrography or analytical ferrography quantify these particles to reveal wear levels. Trending increased iron concentrations in oil samples indicates that bearing surfaces are deteriorating. |
| How do I replace the timing belt on a car? | I could not find this in the maintenance documents. |

The chunks used for each answer are written to `RAG/logs/queries.jsonl`. Excerpt
(first two chunks, text shortened):

```json
{
  "question": "How does oil analysis detect bearing wear?",
  "answer": "Oil analysis detects bearing wear by measuring the amount of ferrous wear metals, especially iron, that appear in the lubricant; techniques such as direct‑read ferrography or analytical ferrography quantify these particles to reveal wear levels. Trending increased iron concentrations in oil samples indicates that bearing surfaces are deteriorating. [1][5]",
  "chunks": [
    {
      "id": 1,
      "score": 0.83,
      "source": "OM_6.pdf",
      "page": 12,
      "text": "If the analysis is to be done on-site, analytical equipment must be purchased, installed, ..."
    },
    {
      "id": 2,
      "score": 0.821,
      "source": "OM_6.pdf",
      "page": 12,
      "text": "Third is the machine condition itself. By analyzing wear particles existing in the lubrica..."
    }
  ]
}
```
