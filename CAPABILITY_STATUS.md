# Capability Status

This file is the evidence-based capability register for the AI Command Center. A department name or configuration entry is not proof that an execution adapter exists.

## Status definitions

- **verified** — an end-to-end run demonstrates the stated capability; link the run and its artifact or PR.
- **partial** — executable code exists, but important integration, reliability, or end-to-end evidence is missing.
- **scaffold** — configuration, documentation, or templates exist without a working execution adapter.
- **planned** — a proposal only; no implementation is claimed.

A successful agent step is not equivalent to a completed task. A task is complete only after its required artifact, verification, and delivery channel are checked.

## Current snapshot

| Capability | Status | What is actually evidenced | What is not established |
|---|---|---|---|
| GitHub Actions validation and task routing | partial | Deterministic keyword fast path, optional registry-constrained Ollama L1 fallback, and mocked fallback/approval-isolation tests exist; PR #24 CI passed. | L1 is disabled by default and has not been validated against live model outputs; compound-intent planning and DAG execution remain absent. |
| Bounded Ollama + Aider code/document edits | partial | A smoke task has demonstrated a small file edit and artifact/patch generation. | Reliable complex repository work, semantic acceptance, durable execution, or guaranteed PR creation. |
| Open-source metadata radar | verified | Scheduled run [49672695476](https://github.com/wjw67510/ai-command-center/actions/runs/49672695476) completed and uploaded the `daily-open-source-radar` artifact. It reported 116 metadata candidates; it did not execute or integrate candidate code. | Candidate quality, automatic adoption, code execution, or commercial value. |
| Cross-repository dispatch to Solana and REA | partial | Central intake requires a task-ID-specific receipt artifact; Solana PR #337 and REA PR #13 now pin the receipt-enabled executor and forward the central task ID. Both target workflow PRs passed CI and merged. | A live central-to-target dispatch using the configured GitHub App, followed by matching receipt/artifact verification, has not yet been demonstrated. |
| REA specialist analysis | partial | REA repository contains dedicated analysis workflows and bounded target-path checks. | A complete central-command-to-REA task with authorization evidence and verified returned report. |
| Solana research pipeline | partial | A separate Solana repository and its own scheduled/specialist workflows exist. | Reliable central routing, early-token recall/precision, and verified recommendation quality. |
| Content drafting | partial | A bounded text agent can create document-style drafts in a repository workspace. | Dedicated editorial workflow, source verification contract, image rendering, or direct publishing. |
| Image/video/audio generation | scaffold | Briefs and capability descriptions exist. | A connected renderer, generated media artifacts, or tested media pipeline. |
| Social publishing (WeChat, Toutiao, Douyin, etc.) | scaffold | Publishing is explicitly marked not connected. | OAuth, official API integration, upload, review-state tracking, or publishing. |
| Browser, phone, and device control | scaffold | Documentation and capability labels only. | A connected browser/device worker or safe, tested control plane. |
| Persistent queue, resumable tasks, and mobile dashboard | planned | Design concepts appear in documentation. | Durable service, database-backed task state, mobile UI, retry/recovery, and user-facing status callbacks. |
| Multi-agent collaboration and task DAG planning | planned | Department metadata and fixed routing stages exist. | Independent agents, message bus, shared state, supervisor graph, replanning, or parallel result arbitration. |
| Business opportunity discovery and revenue workflow | planned | Open-source metadata discovery can supply research candidates. | Validated demand, customer acquisition, delivery, payments, or proven revenue. |

## Known delivery and safety gaps

1. L0 keyword routing remains deterministic. An optional Ollama L1 semantic fallback is implemented but disabled by default pending live accuracy and runtime evaluation.
2. The executor now checks every changed path against a per-project allowlist before publishing a patch. This is a publication boundary, not an OS-level sandbox; the agent still runs inside the checkout.
3. Cross-repository completion now requires an artifact named with the explicit task ID and containing a machine-readable receipt. Solana and REA receiver workflows now forward that ID, but a live dispatch/receipt round trip remains unverified.
4. Aider success, a pushed branch, or an uploaded artifact must not independently mark a task complete.
5. PR creation can fail after agent execution. The final state must distinguish execution, verification, and publication/delivery.
6. Small Ollama models are a constrained fallback. Context length and task suitability must be checked before complex work is attempted.
7. GitHub Actions runners are temporary. They do not provide a persistent 24/7 service or durable queue.
8. No external publishing, messaging, spending, trading/signing, production deployment, destructive data changes, or permission/secret changes may occur without explicit approval.

## Change policy

- Update this file whenever a capability is added, removed, or its evidence changes.
- A status may move to **verified** only with a reproducible end-to-end run link and a concrete artifact/PR or other acceptance evidence.
- Keep unconnected departments visible, but label them **scaffold** or **planned** rather than implying they can execute.
- Do not report a capability as complete based only on a README statement, configuration entry, unit test, or successful agent exit code.
