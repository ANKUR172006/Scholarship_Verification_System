# Prototype Demo Script

## Demo Goal

Show automated scholarship verification from batch upload to risk-based decisions.

## Steps

1. Run batch pipeline:

```powershell
python -m src.main --input data/sample_applications.json --output outputs/results.json --csv outputs/results.csv
```

2. Explain decisioning:
- `Eligible`: no critical issues.
- `Needs Review`: missing docs, inconsistencies, duplicate/fraud risk, or medium/high score.
- `Not Eligible`: hard fail against scheme policy criteria.

3. Launch front-end:

```powershell
python -m http.server 8080 --directory demo
```

4. Open `http://localhost:8080` and review:
- Total applications
- Status distribution
- Per-application risk score
- Per-application risk level (`Low/Medium/High`) and rationale
- Eligibility/document/duplicate flags

## Key Talking Points

- Tailored to Indian scholarship workflows and document types.
- Supports scale through batch processing and structured outputs.
- Keeps human-in-the-loop review for flagged cases.
