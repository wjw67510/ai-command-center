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
