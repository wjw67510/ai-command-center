# Register a new project

1. Confirm the repository owner has authorized this integration.
2. Add one unique project record to `config/projects.json`:
   - `id`: lowercase stable identifier; do not use spaces.
   - `repository`: exact `owner/name`.
   - `purpose`: concise outcome and scope.
   - `domains`: one or more IDs from `config/capabilities.json`.
   - `default_mode`: an executor mode supported by the installed caller.
   - `constraints`: safety, budget, and scope limits.
3. Copy `templates/project-task-template.yml` to `.github/workflows/ai-command-center.yml` in the target repository.
4. Keep the caller owner-only. Use the `enhancement` label at issue creation, or a manually dispatched workflow.
5. Grant only the repository permissions needed to create a review branch and PR. Do not add broad tokens or paid secrets by default.
6. Open a test task. Verify the exact repository, workflow run, artifact, CI result, and review PR.
7. Only then mark the project operational in the registry and report its supported task types.

## Not automatically connected
Registering a repository does not grant GitHub access, install its workflow, connect external accounts, or make its project-specific test runner available. Cross-repository dispatch needs an explicitly authorized GitHub App or token with least-privilege access; it is not silently assumed.
