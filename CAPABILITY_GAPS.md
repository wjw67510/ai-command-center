# Capability Gaps

This is the human-readable backlog that drives the daily open-source radar. The machine-readable source is `config/capability_gaps.json`.

The radar searches for candidates that address these gaps. Discovery is not approval: no repository is automatically cloned, executed, installed, registered, or merged.

| Priority | Gap | Why it matters |
|---|---|---|
| High | Persistent agent runtime and durable task queue | GitHub Actions runners are temporary; long tasks need saved state, retry, and recovery. |
| High | Task planning and dependency graphs | The current intake routes a request but does not build or re-plan a dependency DAG. |
| High | MCP tool registry and lifecycle | Departments need governed, real execution adapters rather than metadata-only declarations. |
| High | Agent sandbox and filesystem allowlists | Prompt rules and post-run checks are not a complete sandbox. |
| High | Cross-repository task receipts | Dispatch needs explicit correlation IDs and machine-readable, verified receipts. |
| High | Zero-cost local runtime options | Any always-on proposal must be tested against the zero-budget constraint; paid VPS is not the default. |
| Medium | Browser automation worker | No controlled browser worker is currently connected. |
| Medium | Media production pipeline | Image/video/audio rendering is not connected to the central repository. |
| Medium | Content production workflow | Editorial research, fact-checking, drafting, and review need a dedicated workflow. |
| Medium | Business opportunity discovery | Lead discovery and qualification are not yet validated execution capabilities. |

## Integration rules

1. Rank candidates by direct fit to one or more listed gaps, maintenance, license, security, tests, runtime cost, and integration effort.
2. Read documentation and inspect dependency/supply-chain risk before proposing integration.
3. Add candidates to a trial branch or isolated test only after review; never run unknown code in the discovery workflow.
4. Keep the current system working if an optional tool is unavailable.
5. No paid API, paid hosting, account authorization, publishing, messaging, trading, production deployment, or permission changes without explicit approval.
6. Remove or reprioritize a gap only when the corresponding capability has reproducible evidence, not because a repository was added to the registry.
