# Maintenance RAG Assistant

Gives short answers to maintenance questions from a small document set. The
retrieved chunks and source numbers are logged, not shown.

## Setup

Needs Python 3.11 or 3.12 and a Groq API key.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then add your Groq key
```

## Run

```bash
python cli.py build      # once; downloads the embedding model on first run
python cli.py "How does oil analysis detect bearing wear?"
streamlit run app.py     # demo UI
pytest                   # no key or model download needed
python eval.py           # 11 labelled questions against the real system
```

## How it works

```mermaid
flowchart LR
  D[documents/] --> C[Chunk] --> E[Embed] --> F[(FAISS)]
  Q[Question] --> QE[Embed] --> F
  F -->|top 5 above 0.55| L[Groq LLM]
  F -->|nothing above 0.55| N[Not found]
  L --> A[Short answer]
  L --> G[logs/queries.jsonl: cited answer + chunks]
```

| Step | Choice |
|---|---|
| Chunking | whole sentences, up to 1000 characters, about 150 overlap, never across pages |
| Embeddings | `BAAI/bge-small-en-v1.5` via FastEmbed, runs locally |
| Vector store | FAISS `IndexFlatIP` on normalised vectors (cosine similarity, exact search) |
| LLM | `openai/gpt-oss-120b` on Groq, set in `.env` |

## Grounding

Two layers. If no chunk scores at least 0.55, the LLM is not called. Otherwise
the prompt allows only the retrieved sources, requires citations and tells the
model to say when the answer is not there. This also covers questions that are
about maintenance but not in the documents, which can score above 0.55.

Every query is appended to `logs/queries.jsonl` with its answer and chunks.

## Documents

US Department of Energy, Federal Energy Management Program, *Operations &
Maintenance Best Practices Guide, Release 3.0*:

| File | Chapter | Source |
|---|---|---|
| `OM_5.pdf` | 5, Types of maintenance programs | https://www1.eere.energy.gov/femp/pdfs/OM_5.pdf |
| `OM_6.pdf` | 6, Predictive maintenance technologies | https://www1.eere.energy.gov/femp/pdfs/OM_6.pdf |
| `OM_9.pdf` | 9, O&M ideas for major equipment | https://www1.eere.energy.gov/femp/pdfs/OM_9.pdf |

To use other documents, put PDF, `.txt` or `.md` files in `documents/` and run
`python cli.py build` again.

## Limits

- Grounding relies on the prompt. Answers are not automatically checked against
  the cited chunks, so verify anything safety-related in the source.
- Tables and figures come out of the PDFs poorly or not at all.
- The 0.55 threshold was set by hand for this model and these documents.
- Questions and retrieved text are sent to Groq.
- The guide dates from 2010. No authentication; this is a local demo.
