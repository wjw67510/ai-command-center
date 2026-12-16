# Persistent Orchestration Runtime Evaluation

**Decision: do not replace the current command center or install a second organization runtime yet.** Keep this repository as the single intake and governance layer. Evaluate external runtimes only as isolated prototypes against the capability gaps and zero-budget constraints.

## Candidate comparison

| Candidate | Verified strengths | Constraints that matter here | Decision |
|---|---|---|---|
| [Paperclip](https://github.com/paperclipai/paperclip) | MIT-licensed self-hosted agent control plane; organization chart, goals, task threads, review/approval stages, budgets, connectors, and responsive mobile web UI. | Requires Node.js 24.11+ and a persistent local/server process. Its hosted cloud is an invitation-only beta/waitlist, not a guaranteed free always-on service. It orchestrates external agents; it does not supply unlimited free model inference. | Best governance/control-plane candidate if a persistent host becomes available. Do not deploy on temporary GitHub Actions runners. |
| [SpielOS](https://github.com/ShayanSpiel/SpielOS) | MIT-licensed local-first workspace; durable goals/runs/work orders/approvals/evidence stored locally; Python 3.11+; supports Codex/OpenCode host workflows. | It is a local workspace/host integration, not a hosted 24/7 service. Its own documentation says enterprise isolation and untrusted-code sandboxing are not claimed. ChatGPT mobile is not a supported host in its documented setup. | Strong reference for durable state, evidence, and approvals. Test only in an isolated environment; do not treat it as a security boundary. |
| [OpenOPC](https://github.com/HKUDS/OpenOPC) | Broad company/team orchestration, task decomposition, dependency DAG, and office-style UI. | The published quickstart asks the operator to configure an LLM API key. That conflicts with the current no-paid-API/no-key default. It also introduces a large runtime and dependency surface. | Research reference only; not eligible for default integration under current constraints. |

## Architecture decision

1. **One command center remains the source of truth.** Departments stay logical modules; specialist repositories remain execution targets only when their own code/data is required.
2. **Separate orchestration from execution.** The command center owns intake, classification, approval policy, task IDs, evidence requirements, and final delivery state. Adapters execute bounded work.
3. **Do not mistake a workflow runner for a persistent runtime.** GitHub Actions remains suitable for scheduled discovery, CI, and bounded event-triggered tasks. It is not a durable queue or 24/7 worker.
4. **No paid hosting is assumed.** Until a genuinely free persistent host is verified, keep durable-runtime work in the gap backlog and use event-driven Actions without claiming always-on operation.
5. **No automatic adoption.** Candidate projects must pass license, maintenance, dependency, security, runtime, sandbox, and rollback review before a trial PR. A project being discovered is not permission to install or execute it.
6. **Preserve explicit approval gates.** Publishing, messaging, spending, trading/signing, production deployment, destructive data changes, and permission/secret changes remain human-approved.

## Next qualification tests

- Paperclip: verify whether a free, persistent host can be supplied without payment or account secrets; measure memory/CPU and whether local Ollama/OpenCode agents work within the available resources.
- SpielOS: inspect its approval/evidence state model and test local Ollama through a supported host; independently assess file-system isolation before any untrusted code execution.
- Current command center: complete correlation-ID receipts, delivery verification, and execution-path allowlists before adding a second orchestration runtime.

Until those tests pass, neither Paperclip, SpielOS, nor OpenOPC is registered as an active execution adapter.
