# Commercial Opportunity Pipeline

## Purpose

Find open-source building blocks that could support a paid service or product, then test the business hypothesis before investing in integration. The first stage runs without paid model APIs.

## Current automated stages

1. **Discovery:** the daily radar searches GitHub public repository metadata for documented capability gaps.
2. **Commercial triage:** `scripts/commercial_opportunity_assessor.py` turns candidate metadata into explicit buyer, offer, cost-risk, and monetization hypotheses.
3. **Evidence labeling:** stars, forks, maintenance, license metadata, and text matches are shown as weak signals only. They are not customer counts, demand proof, or security review.
4. **Artifacts:** the daily workflow publishes `candidates.json`, `report.md`, `business-cases.json`, and `business-cases.md` together.

## Required next stage: human market validation

For the highest-ranked hypotheses:
- identify real target businesses and publicly available evidence of their pain;
- compare existing products, prices, and substitutes;
- interview at least five prospective buyers;
- build a small demonstration without running untrusted candidate code in the discovery job;
- seek one paid pilot or a clear purchase commitment;
- record acquisition effort, delivery hours, infrastructure/model/API cost, gross margin, and repeat demand.

A candidate advances only when there is evidence beyond repository popularity. Do not fabricate customer lists, conversations, purchase intent, revenue, or market size.

## Safety and budget

- No paid API, hosting, cloud GPU, or third-party subscription is assumed to be available.
- Any dependency with uncertain license or paid-service requirements remains blocked until reviewed.
- Discovery and triage do not clone, install, execute, publish, purchase, trade, or deploy candidate software.
- Unknown candidate code requires a separately approved, isolated trial with no production secrets and least privilege.
- Public posting, customer outreach, account access, spending, payments, and production deployment require explicit authorization.

## Scoring interpretation

The commercial score is a deterministic triage heuristic. It prioritizes what to investigate; it does not estimate revenue probability. Scores must never be presented as validated market demand or expected income.
