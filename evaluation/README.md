# Evaluation Set

This folder holds the first-pass question set for NyayaSetu.

## File

- `bns_eval_set.json`: 40 questions covering:
  - direct section retrieval
  - structural lookup
  - chapter counts and section lists
  - section ranges
  - explanation prompts
  - comparison prompts
  - multi-section prompts
  - natural-language legal questions
  - scenario-based questions
  - unsupported corpus requests
- `run_eval.py`: command-line runner that hits the live backend and scores:
  - route
  - intent
  - retrieval

## Intended use

Use this set to validate:

1. Intent routing
2. Provision retrieval
3. Compare flows
4. Scenario handling
5. Unsupported-query fallback

## Run

```bash
cd /Users/pranavsantoshrao/Navsetu/backend
source .venv/bin/activate
python evaluation/run_eval.py
```

Optional:

```bash
python evaluation/run_eval.py --category scenario
python evaluation/run_eval.py --json
python evaluation/run_eval.py --base-url http://127.0.0.1:5001
```

## Notes

- The set is intentionally BNS-focused for now.
- The questions are written so the app should infer the intent automatically.
- The `expected_route` field is a guide for what the backend should do next, not a user-facing label.
