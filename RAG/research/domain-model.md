# Domain Model

## 1. System Boundary
Confirmed by the brief: answer maintenance queries from a document knowledge base
(chunk, embed, store in a vector database, retrieve, generate, show the chunks).

## 2. Actors
Proposed: a technician asking questions; a reviewer assessing the project.

## 3. Core Entities
Document, Chunk (source, page, text), Embedding, Query, Answer.

## 4. Entity Relationships
A Document has many Chunks; a Chunk has one Embedding; a Query retrieves up to
five Chunks and produces one Answer.

## 5. Domain Events
Index built, question asked, chunks retrieved, answer generated or refused, query logged.

## 6. Major Workflows
See the diagram in the README.

## 7. Business Rules
Confirmed: answers are grounded strictly in retrieved content, and the chunks
used are displayed or logged.

## 8. External Systems
Groq API (answers). Hugging Face Hub (one-time embedding model download).

## 9. Data Ownership
The documents belong to their publisher (US DOE). The index and logs are local.

## 10. Security Boundaries
Questions and document text are untrusted input to the LLM. The API key stays in `.env`.

## 11. Assumptions
Same delivery shape as Task 1: CLI, Streamlit demo, README and tests.

## 12. Open Questions
None blocking. Decided: Groq, FAISS, public documents, interface as in Task 1.

## 13. Architecture Implications
The embedder and LLM client are passed in, so tests run offline and either can be replaced.

Wayfinder map: not created, because the work fitted in one session.
