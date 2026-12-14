# Cross-repository routing

## Routing behavior

The central intake resolves an explicit project ID or makes a deterministic first-pass choice from registry-defined keywords and routing domains. General work stays in this repository, Solana token research routes to `wjw67510/solana-meme-ai-researcher`, and reverse-engineering/security-analysis tasks route to `wjw67510/wjw67510-rea-lab`.

A cross-repository task is sent as a `repository_dispatch` event. The destination caller invokes the central reusable executor in the destination repository's context, so changes, artifacts, and review PRs belong to the target repository.

## Current receiver status

The routed-task receiver event is installed on the default branches of:
- `wjw67510/solana-meme-ai-researcher`
- `wjw67510/wjw67510-rea-lab`

New projects still need the receiver workflow installed in their own default branch.

## ChatGPT command path (no custom App secret required)\n\nFor a command issued in ChatGPT, the assistant can create a temporary branch named `command/<task-id>` in the selected target repository and add `.command/request.md` with the request. The commit message begins with `[COMMAND]` and contains the full task. The target workflow accepts this only when the push actor is `wjw67510`, invokes the pinned central executor, creates a review-required PR against the repository's default branch, and deletes the temporary command branch only after successful execution. On failure the branch remains for diagnosis. The `.command/` descriptor is excluded from the deliverable PR.\n\nSolana also accepts owner-authored `[COMMAND]` issues. REA Lab has GitHub Issues disabled, so the command-branch route is the supported ChatGPT entry point there. Neither ChatGPT route needs the custom GitHub App secret below.\n\n## One-time authorization required for Actions-only central dispatch

GitHub's default `GITHUB_TOKEN` is repository-scoped and cannot dispatch into other repositories. The central workflow supports a short-lived GitHub App installation token, scoped to the single selected target repository for each task.

Create/install a GitHub App with only:
- Repository access: select only the target repositories that should receive tasks.
- Repository permissions: **Contents: read and write** (required for `repository_dispatch`) and **Actions: read** (read-only access to verify the target run and retrieve artifact metadata).
- No organization, administration, secrets, pull-request, or account permissions.

In `wjw67510/ai-command-center`, add:
- Repository variable `CROSS_REPO_APP_ID`: the GitHub App ID.
- Repository secret `CROSS_REPO_APP_PRIVATE_KEY`: the App private key.

The workflow mints an expiring installation token limited to the selected target repository. It emits the dispatch event, then polls the target's Actions run by a unique task ID and records the actual conclusion and available artifacts. The token is not used to modify target source files directly. Never paste private keys into issues, task descriptions, source files, or chat.

## Target caller behavior

The target caller accepts only central dispatch events whose payload identifies `wjw67510/ai-command-center` as the source and contains a non-empty task goal and unique task ID. It also accepts only owner-authored command-branch pushes with the `[COMMAND]` prefix; Solana accepts owner-authored `[COMMAND]` issues as an alternative. The reusable executor independently checks that the destination is registered and `active`/`registered` before running.

GitHub allows public reusable workflows when the destination repository's Actions policy permits them. If a repository blocks public reusable workflows, its owner must review that policy; the coordinator does not change repository settings.

## Evidence and limits

A successful dispatch API response is not completion. The central Actions-only route waits for the matching target run and reports its conclusion, run URL, and artifact metadata. For ChatGPT command branches, the assistant verifies the target run and review PR directly through the connected GitHub integration.

No credentials are provisioned by code. Without the App variable/secret, remote dispatch stops with a clear blocker. No PAT is embedded, no secrets are printed, and no permissions are widened automatically.
