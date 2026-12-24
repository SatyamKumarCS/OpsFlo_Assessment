# Design Notes

## Assumptions

**Task 1**
- The task does not define priority. High means a safety risk or stopped
  equipment, Medium means degraded or worsening, Low means cosmetic or routine.
- With several faults, the category is the likely root cause and the priority is
  the highest that applies.
- A complaint that is vague or not a fault is `Unknown`.

**Task 4**
- "Grounded strictly" means refusing when the documents do not hold the answer.
- "Display or log" is met by logging. The interface shows only the answer.
- Each question stands alone; there is no conversation memory.

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| Tool-calling LLM, no keyword fallback | handles free-form wording, can use history | fails if the provider is down |
| SQLite | no server to run | on Streamlit Cloud, data can be lost on restart |
| Local embeddings | no second API or key | model download and slow first start |
| FAISS exact search | simple and accurate at 636 chunks | no metadata filtering, rebuilt as a whole |
| Fixed similarity cut-off (0.55) | skips the LLM for unrelated questions | tuned by hand for these documents |
| Short answers without citations | easy to read | the user cannot check the source in the interface |

## Known limits

- The LLM's decisions can differ between runs. In the latest run, `eval.py` for
  Task 1 passed 7 of 8: a scratched guard was labelled `Unknown`, not
  `Mechanical`.
- Grounding relies on the prompt. Answers are not checked against the chunks.
- PDF tables and figures are extracted poorly or not at all.
- No authentication or rate limiting. All visitors share one API quota and, in
  Task 1, see the same stored complaints.

## Improvements for production

- Authentication, per-user rate limits and a spending cap on the LLM key.
- A managed database (such as PostgreSQL) for complaints and logs.
- Retries with backoff and a queue for when the LLM provider fails.
- A larger labelled evaluation set, run in CI on every prompt or model change.
- Better retrieval: table-aware parsing, reference pages removed, hybrid keyword
  and vector search, and reranking.
- An automatic check that each answer is supported by its cited chunks, with the
  sources available to the user on request.
- Monitoring of latency, cost, refusals and user feedback.
