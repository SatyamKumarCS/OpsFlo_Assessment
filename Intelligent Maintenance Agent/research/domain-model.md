# Domain Model

The folder was empty when this was written. There is no existing code, data model or integration.
"Confirmed" means stated in the task brief. "Proposed" still needs a decision.

## 1. System Boundary
Confirmed: accept a natural-language complaint, classify it, assign a priority, return structured JSON, store the result in SQL.

## 2. Actors
- Proposed: complaint reporter (operator or technician).
- Proposed: maintenance planner who reads stored results.
- Confirmed by context: the company reviewer who runs the assessment.

## 3. Core Entities
- **Complaint**: the original text as submitted.
- **Assessment**: category (Electrical, Mechanical, Sensor, Unknown) and priority (Low, Medium, High) produced for a Complaint.

## 4. Entity Relationships
Proposed: one Complaint has one Assessment.

## 5. Domain Events
Complaint submitted, complaint assessed, assessment stored.

## 6. Major Workflows
```mermaid
flowchart LR
  A[Complaint text] --> B[Classify] --> C[Prioritise] --> D[Validate] --> E[(SQL)] --> F[JSON response]
```

## 7. Business Rules
Confirmed: category and priority come only from the fixed lists above.
Not given by the brief: what makes a priority High, and how to treat a complaint with several faults.

## 8. External Systems
Proposed: an LLM API.

## 9. Data Ownership
The application owns the SQL database.

## 10. Security Boundaries
- Complaint text is untrusted input: parameterised SQL only, and it must not be able to override the classification instructions.
- API keys come from the environment, never from the repository.

## 11. Assumptions
"Simplified" means a small runnable project, not a production deployment.

## 12. Open Questions
Deadline is unknown. Decided: LLM only, tool-calling agent with history lookup, Python with a Streamlit demo, SQLite, priority rules as written in the README. Deliverable is a GitHub repo with README and tests.

## 13. Architecture Implications
Keep the classifier behind one interface so the engine can be swapped, and validate its output before storing it.
