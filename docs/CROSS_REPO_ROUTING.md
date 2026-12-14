# Cross-repository routing

## Routing behavior

The central intake resolves an explicit project ID or makes a deterministic first-pass choice from registry-defined keywords and routing domains. General work stays in this repository, Solana token research routes to `wjw67510/solana-meme-ai-researcher`, and reverse-engineering/security-analysis tasks route to `wjw67510/wjw67510-rea-lab`.

A cross-repository task is sent as a `repository_dispatch` event. The destination caller invokes the central reusable executor in the destination repository's context, so changes, artifacts, and review PRs belong to the target repository.

## Current receiver status

The routed-task receiver event is installed on the default branches of:
- `wjw67510/solana-meme-ai-researcher`
- `wjw67510/wjw67510-rea-lab`

New projects still need the receiver workflow installed in their own default branch.

## One-time authorization required

GitHub's default `GITHUB_TOKEN` is repository-scoped and cannot dispatch into other repositories. The central workflow supports a short-lived GitHub App installation token, scoped to the single selected target repository for each task.

Create/install a GitHub App with only:
- Repository access: select only the target repositories that should receive tasks.
- Repository permission: **Contents: read and write** (required for `repository_dispatch`).
- No organization, administration, secrets, pull-request, or account permissions.

In `wjw67510/ai-command-center`, add:
- Repository variable `CROSS_REPO_APP_ID`: the GitHub App ID.
- Repository secret `CROSS_REPO_APP_PRIVATE_KEY`: the App private key.

The workflow mints an expiring installation token limited to the selected target repository and uses it only to emit the dispatch event. Never paste private keys into issues, task descriptions, source files, or chat.

## Target caller behavior

The target caller accepts only events whose payload identifies `wjw67510/ai-command-center` as the source and contains a non-empty task goal. The reusable executor independently checks that the destination is registered and `active`/`registered` before running.

GitHub allows public reusable workflows when the destination repository's Actions policy permits them. If a repository blocks public reusable workflows, its owner must review that policy; the coordinator does not change repository settings.

## Evidence and limits

A successful dispatch API response proves only that GitHub accepted the event. It does not prove a target workflow ran or completed. Completion evidence is the destination Actions run, artifact, report, and review PR.

No credentials are provisioned by code. Without the App variable/secret, remote dispatch stops with a clear blocker. No PAT is embedded, no secrets are printed, and no permissions are widened automatically.
