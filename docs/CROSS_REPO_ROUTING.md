# Cross-repository routing

## Routing behavior

The central intake resolves an explicit project ID or makes a deterministic first-pass choice from registry-defined keywords and routing domains. General work stays in this repository, Solana token research routes to `wjw67510/solana-meme-ai-researcher`, and reverse-engineering/security-analysis tasks route to `wjw67510/wjw67510-rea-lab`.

## Current receiver architecture

The routed-task receiver event is installed on the default branches of:
- `wjw67510/solana-meme-ai-researcher`
- `wjw67510/wjw67510-rea-lab`

The execution paths are intentionally not identical:
- **Solana:** its target workflow invokes the pinned central reusable executor.
- **REA Lab:** its target workflow uses a local bounded Ollama/Aider executor. This avoids the earlier cross-repository reusable-workflow startup failure. REA's local workflow validates that the repository is registered before execution.

New projects need an approved registry entry and a receiver workflow in their own default branch.

## ChatGPT command path

For a command issued in ChatGPT, the assistant can create a temporary branch named `command/<task-id>` in the selected target repository and add `.command/request.md` with the request. The commit message begins with `[COMMAND]`. The target workflow accepts this only when the push actor is `wjw67510`.

The target agent writes deliverables and uploads workflow artifacts. The assistant verifies the run and can create a review-required PR through the connected GitHub integration. This avoids depending on workflow-token PR creation. Temporary command branches are deleted only after successful execution; failed runs preserve the branch for diagnosis. The `.command/` descriptor is excluded from the deliverable PR.

Solana also accepts owner-authored `[COMMAND]` issues. REA Lab has GitHub Issues disabled, so its supported ChatGPT entry point is the command-branch route. Neither ChatGPT route needs the custom GitHub App secret below.

## Workflow token PR permission

If a target workflow itself must create a PR using `GITHUB_TOKEN`, the repository must enable **Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and approve pull requests**. When this is disabled, GitHub rejects `gh pr create` even if the workflow has `pull-requests: write`. Do not treat a pushed branch or uploaded artifact as proof that a PR exists.

## One-time authorization required for Actions-only central dispatch

GitHub's default `GITHUB_TOKEN` is repository-scoped and cannot dispatch into other repositories. The central workflow supports a short-lived GitHub App installation token, scoped to the single selected target repository for each task.

Create/install a GitHub App with only:
- Repository access: select only the target repositories that should receive tasks.
- Repository permissions: **Contents: read and write** (required for `repository_dispatch`) and **Actions: read** (read-only access to verify the target run and retrieve artifact metadata).
- No organization, administration, secrets, pull-request, or account permissions.

In `wjw67510/ai-command-center`, add:
- Repository variable `CROSS_REPO_APP_ID`: the GitHub App ID.
- Repository secret `CROSS_REPO_APP_PRIVATE_KEY`: the App private key.

The workflow mints an expiring installation token limited to the selected target repository. It emits the dispatch event, then polls the target's Actions run by a unique task ID and records the actual conclusion and available artifacts. The token is not used to modify target source files directly. Never paste private keys into issues, task descriptions, source files, or chat.

## Evidence and limits

A successful dispatch API response is not completion. The central Actions-only route waits for the matching target run and reports its conclusion, run URL, and artifact metadata. For ChatGPT command branches, the assistant verifies the target run, artifact, and review PR directly through the connected GitHub integration.

GitHub-hosted runners are temporary jobs, not persistent 24/7 workers. No credentials are provisioned by code. Without the App variable/secret, remote dispatch stops with a clear blocker. No PAT is embedded, no secrets are printed, and no permissions are widened automatically.


## Coordinated workstream dispatch readiness

For a multi-department task, the intake now prepares a machine-readable first-wave dispatch manifest from the dependency-aware routing report. Only workstreams with a verified registered project route and no dependencies are eligible for the first wave. Workstreams with dependencies are held until their prerequisites have verified receipts; blocked routes are excluded. Each eligible row carries its deterministic child task ID, parent task ID, idempotency key, department, domain, target repository, required capabilities, and scoped task goal.

The preparation step is deliberately separate from dispatch. It does not send repository events, mint credentials, or claim that any department started. Before enabling fan-out, the coordinator must use a least-privilege installation token for each exact target, correlate the target workflow by the child task ID, download the command-center-receipt-<task-id> artifact, and validate the receipt against the target repository and workflow run. A GitHub dispatch HTTP 202 response or artifact name alone is not completion evidence.

This first-wave manifest is a scheduling input, not the complete multi-wave DAG runner. Dependent workstreams remain waiting until an orchestrator consumes verified dependency receipts and schedules the next eligible wave. The existing single-project dispatch path remains separate.


## Parallel first-wave execution

The universal intake can now fan out the prepared first-wave matrix as independent GitHub Actions matrix jobs (up to four concurrently). Each job mints a short-lived GitHub App token scoped to exactly one registered target repository, sends one child task with its parent ID, deterministic child ID, department, domain, and idempotency key, then correlates the target run by repository, workflow path, run title, and dispatch time. A pre-dispatch lookup refuses to send again when a target run already exists for that child task ID.

A target run is not accepted as complete merely because `repository_dispatch` returned successfully. The coordinator waits for the correlated target workflow to finish, requires a receipt artifact and AI-agent deliverables artifact, downloads both, and runs the central receipt verifier against the target repository, run ID, task ID, delivery evidence, and constraints block. Each department is isolated: one failed matrix child does not cancel the other children, but the overall fan-out job remains failed unless every eligible child verifies.

Only dependency-free first-wave workstreams are dispatched. Dependent workstreams remain waiting; this implementation does not yet launch later DAG waves. It also deliberately does not auto-retry a child whose target run already exists: the idempotency guard prevents duplicate execution, while a durable retry ledger and explicit retry-attempt model remain follow-up work. If the GitHub App credentials or target installation are missing, token creation fails and no target execution is claimed.


## Parent workstream aggregation

For each eligible first-wave matrix child, the coordinator records a small outcome artifact even when dispatch or verification fails. A separate aggregation job downloads the available outcomes and produces `WORKSTREAM-AGGREGATE.md` plus machine-readable JSON. A child is marked **verified** only when its target workflow succeeded and the central receipt/evidence verifier passed. Dispatch acceptance, missing receipts, and failed verification are never counted as success. The aggregate is a report for the current coordinator run; it is not yet a durable cross-run retry ledger or a later-wave DAG scheduler.


## Dependency-wave planning

`scripts/plan_next_workstream_wave.py` computes the next eligible dependency wave from the complete routed workstream plan and per-department outcomes. It admits a dependent workstream only when every named dependency has a `verified` outcome, leaves missing or unfinished dependencies waiting, and blocks downstream work when a dependency failed or was blocked. It produces a matrix but does not itself dispatch it. A future orchestration change must connect this planner to a later workflow job and preserve the parent plan and receipts between waves.
