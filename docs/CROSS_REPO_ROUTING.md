# Cross-repository routing

## Routing behavior

The central intake resolves an explicit project selection or makes a deterministic first-pass choice from the task domain and wording. General work stays in this repository, Solana token research routes to `wjw67510/solana-meme-ai-researcher`, and reverse-engineering/security-analysis tasks route to `wjw67510/wjw67510-rea-lab`.

A cross-repository task is sent as a `repository_dispatch` event. The destination must have the caller workflow installed on its default branch. That caller invokes the central reusable executor in the destination repository's context, so changes, artifacts, and review PRs belong to the target repository.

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

## Install the destination caller

Copy `templates/project-task-template.yml` to the target repository as `.github/workflows/ai-command-center-caller.yml` and commit it to the default branch. It accepts only dispatches whose payload identifies `wjw67510/ai-command-center` as the source. The executor independently checks that the destination is registered and active/registered before running.

GitHub allows public reusable workflows when the destination repository's Actions policy permits them. If a repository blocks public reusable workflows, its owner must review that policy; the coordinator does not change repository settings.

## Evidence and limits

A successful dispatch API response proves only that GitHub accepted the event. It does not prove a target workflow ran or completed. Completion evidence is the destination Actions run, artifact, report, and review PR.

No credentials are provisioned by code. Without the App variable/secret or the destination caller workflow, cross-repository tasks stop with a clear blocker. No PAT is embedded, no secrets are printed, and no permissions are widened automatically.
