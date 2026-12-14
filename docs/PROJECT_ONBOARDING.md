# Register and connect a project

## Phone-friendly registration
1. Open **Actions → AI Command Center - Register Project → Run workflow**.
2. Enter a stable project ID, exact public GitHub repository, purpose, domain IDs, and constraints.
3. The workflow verifies the public repository exists and is not archived, validates domains, and opens a review-required PR adding it to the central registry with status `pending_onboarding`.
4. Review and merge that registry PR.
5. Install the receiver template as `.github/workflows/ai-command-center.yml` in the target repository. The template listens for the signed-in central dispatch event and calls the central reusable executor while checking out and modifying only the target repository.
6. Install a dedicated GitHub App on the central repository and only the intended target repositories. Grant only **Contents: write** for repository-dispatch delivery. Add the App ID and private key as repository Actions secrets named `COMMAND_CENTER_APP_ID` and `COMMAND_CENTER_APP_PRIVATE_KEY` in the central repository. Do not use a broad classic PAT.
7. Run a harmless smoke test from the central intake and verify the target repository's workflow run, artifact, report, and review PR.
8. Only after the receiver is installed and the end-to-end test succeeds, change the project status to `registered`.

The central workflow creates an installation token scoped to the selected target repository for each dispatch. The token is short-lived and is not saved as a persistent secret. The App private key remains a secret that you must explicitly install; the workflow cannot create or retrieve it on your behalf.

## Manual registration contract
Add one unique project record to `config/projects.json`:
- `id`: lowercase stable identifier; do not use spaces.
- `repository`: exact `owner/name`.
- `purpose`: concise outcome and scope.
- `domains`: one or more IDs from `config/capabilities.json`.
- `default_mode`: an executor mode supported by the installed receiver.
- `status`: `pending_onboarding` until verified; then `registered`.
- `constraints`: safety, budget, and scope limits.
- `routing_keywords` (optional): phrases that should route natural-language tasks to this project; use distinctive terms and avoid generic words.

## Permission and evidence boundaries
Registration does not install workflows, grant repository permissions, connect external accounts, or make private repositories accessible. The App needs only the target repository's Contents: write permission to send `repository_dispatch`. The receiver uses its own target-repository `GITHUB_TOKEN` for local checkout and review-PR creation.

GitHub returning HTTP 204 means the event was accepted, not that a workflow ran or completed. A target run, artifact/report, and PR/CI evidence are required before reporting completion. A repository without the receiver workflow will not execute the event.

Private repositories require an explicitly authorized App installation. Public third-party repositories can be listed, but they remain pending until their owner permits the receiver workflow and access.
