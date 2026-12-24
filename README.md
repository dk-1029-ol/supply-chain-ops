# Supply Chain Operations Tasks

| Task | Folder | Status |
|---|---|---|
| Exception Management SOP | 01-exception-sop | Templates ready, delay logging pending |
| Carrier Onboarding Checklist | 02-carrier-onboarding | Draft ready, contract audit pending |
| Milk-Run Route Simulation | 03-milk-run | Solver run on sample data |

## Milk-run result (sample data)
- 15 of 15 drops served
- 3 vehicles used out of 4
- Total load: 1875 kg, capacity per vehicle: 800 kg

## How to run
    cd 03-milk-run
    source .venv/bin/activate
    python solve.py