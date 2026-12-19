# Policy Assistant Engineering

Build and test three components of a support assistant against synthetic workshop policies. The lab runs locally on Python 3.12 with no third-party packages or API credentials.

| Guide | Component | What to inspect |
| --- | --- | --- |
| Ground answers in versioned policy | Evidence retrieval | Source ID, scope, effective date, and excerpt |
| Benchmark policy answers before release | Deterministic evaluation | Answer status, evidence, and required text |
| Route ambiguous policy questions safely | Policy decision logic | Answer, clarification, and escalation |

## Run the lab

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m policy_lab ground "advanced workshop duration" --limit 2
python -m policy_lab evaluate
python -m policy_lab review duration --as-of 2027-01-20
python -m policy_lab review duration --audience advanced --as-of 2027-01-20
python -m policy_lab review duration --audience partner --as-of 2027-01-20
```

The reference run used Python 3.12.16. Ten unit tests passed. The first-match baseline passed 3/8 fixture cases and the policy resolver passed 8/8. See the [unaltered terminal output](runs/validation.txt).

- [Policy fixtures](data/rules.json) contain synthetic text and explicit replacement metadata.
- [Benchmark cases](data/cases.json) pin dates and expected outcomes.
- [Decision and retrieval code](policy_lab/core.py) keeps search relevance separate from policy applicability.
- [Benchmark code](policy_lab/benchmark.py) reports which assertion failed for each case.
- [Figures](figures) include editable Graphviz sources.

This is a deterministic implementation of the evidence and decision layers. A production deployment should add an authorized, versioned document store, audit logging, and a separate evaluation for any model that turns decisions into responses.
