# Intelligent Maintenance Agent

An LLM agent that reads a maintenance complaint about industrial equipment,
classifies it, assigns a priority, returns JSON and stores the result in SQLite.

## Setup

Needs Python 3.11 or later and an API key for an LLM provider.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r ../requirements.txt
cp .env.example .env    # then add your Groq key
```

## Run

```bash
python cli.py "Pump P-101 is making a grinding noise and getting hot"
streamlit run app.py    # demo UI
pytest                  # no API key needed
python eval.py          # scores the real model on labelled examples
```

## Output

Example of the shape (values are illustrative):

```json
{
  "id": 1,
  "complaint": "Pump P-101 is making a grinding noise and getting hot",
  "equipment_id": "P-101",
  "category": "Mechanical",
  "priority": "Medium",
  "reasoning": "Grinding and heat point to bearing wear; the pump is still running.",
  "model": "openai/gpt-oss-120b",
  "created_at": "2026-12-24T09:30:00+00:00"
}
```

## How it works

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

The model has two tools. `lookup_history` returns earlier complaints for the same
machine. `save_assessment` records the decision. The loop stops after 5 model
turns, and nothing is stored if no valid assessment was made.

| Category | Meaning |
|---|---|
| Electrical | power, wiring, breakers, motor windings, control panels |
| Mechanical | bearings, belts, gears, seals, pumps, vibration, leaks |
| Sensor | faulty, drifting or missing instrument readings |
| Unknown | too vague, or not an equipment fault |

| Priority | Rule |
|---|---|
| High | safety risk (smoke, fire, sparks, shock, leak) or equipment stopped |
| Medium | running but degraded or getting worse |
| Low | cosmetic or routine, no effect on operation |

With several faults, the category is the likely root cause and the priority is
the highest that applies. The task did not define priority, so these rules are
an assumption of this project.

## Design choices

- **LLM only.** No keyword fallback. If the provider is unavailable, the request
  fails with an error and nothing is stored.
- **OpenAI-compatible API**, so the provider is set in `.env`.
- **Validation in code and in the database.** Tool arguments are checked before
  saving, and the table has `CHECK` constraints.
- **SQL safety.** All queries are parameterised. The model cannot write SQL.
- **Prompt injection.** The prompt tells the model to treat complaint text as
  data. This reduces the risk but does not remove it.

## Limits

- History is matched on the machine identifier as written, so "Pump 101" and
  "P-101" count as different machines.
- No authentication. This is a local demo.
- Complaint text is sent to the LLM provider.
