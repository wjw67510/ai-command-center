# Register a new project

## Phone-friendly registration
1. Open **Actions → AI Command Center - Register Project → Run workflow**.
2. Enter a stable project ID, exact public GitHub repository, purpose, domain IDs, and constraints.
3. The workflow verifies the public repository exists and is not archived, validates domains, and opens a review-required PR adding it to the central registry with status `pending_onboarding`.
4. Review and merge that registry PR.
5. Copy `templates/project-task-template.yml` to `.github/workflows/ai-command-center.yml` in the target repository. Keep the trigger owner-only and use least-privilege permissions.
6. Run a harmless test task and verify the workflow, artifact, and PR. Only after this succeeds, change the project status to `registered`.

The registration action does not install workflows in another repository, grant permissions, connect external accounts, or make private repositories accessible. Private repositories need an explicitly authorized integration. Public third-party repositories can be listed, but they remain pending until their owner permits the caller workflow.

## Manual registration contract
Add one unique project record to `config/projects.json`:
- `id`: lowercase stable identifier; do not use spaces.
- `repository`: exact `owner/name`.
- `purpose`: concise outcome and scope.
- `domains`: one or more IDs from `config/capabilities.json`.
- `default_mode`: an executor mode supported by the installed caller.
- `status`: `pending_onboarding` until verified; then `registered`.
- `constraints`: safety, budget, and scope limits.

## Not automatically connected
Registering a repository does not grant GitHub access, install its workflow, connect external accounts, or make its project-specific test runner available. Cross-repository dispatch needs an explicitly authorized GitHub App or token with least-privilege access; it is not silently assumed.
