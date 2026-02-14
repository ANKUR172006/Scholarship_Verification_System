# Experiment and Evaluation Plan

## Objectives

Evaluate the prototype against baseline manual workflow assumptions from the project brief.

## Metrics

1. OCR Accuracy (future integrated OCR)
- Character Error Rate (CER)
- Word Error Rate (WER)

2. Field Extraction Quality
- Precision/Recall/F1 for:
  - income amount
  - category
  - domicile
  - academic score
  - date fields

3. Eligibility Decision Reliability
- False positive and false negative rate for:
  - eligible approvals
  - risk flagging
  - rejection decisions

4. Operational Efficiency
- Mean processing time per application (system vs manual baseline).
- Queue reduction for manual officers (percentage manually reviewed).

5. Duplicate Detection
- Precision/Recall for detected reused documents.

## Experimental Setup

- Dataset mix:
  - synthetic scholarship application bundles
  - anonymized sample records
  - OCR benchmark subset for scanned/phone-captured docs
- Split:
  - train/tune (if ML components added): 70%
  - validation: 15%
  - test: 15%

## Baseline Comparison

- Baseline: manual verification workflow (document-by-document review).
- Compare:
  - turnaround time
  - consistency of decisions
  - escalation load.

## Acceptance Targets (Prototype-to-Pilot)

- Field extraction F1 >= 0.90 on core fields.
- Manual review load reduction >= 40%.
- False rejection rate < 2% for validated clean samples.
