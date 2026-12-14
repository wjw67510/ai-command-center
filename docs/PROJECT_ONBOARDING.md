# Register a new project

## Phone-friendly registration
1. Open **Actions → AI Command Center - Register Project → Run workflow**.
2. Enter the stable project ID, exact public GitHub repository, purpose, and supported domain IDs.
3. For automatic routing, also enter specialist routing domains, keywords/phrases, and a priority from 0 to 100. Routing domains must be a subset of the supported domains. If left blank, the project can still be selected explicitly by its ID.
4. Add constraints and choose the default task mode.
5. The workflow verifies the public repository exists and is not archived, validates all metadata, and opens a review-required PR with status `pending_onboarding`.
6. Review and merge the registry PR.
7. Install the routed-task receiver workflow in the target repository, configure the explicitly authorized GitHub App if central dispatch is required, then run a harmless test task.
8. Verify the target workflow run, artifact, and PR. Only after this succeeds, change the project status to `registered`.

The registration action does not install workflows in another repository, grant permissions, connect external accounts, or make private repositories accessible. Private repositories need an explicitly authorized integration. Public third-party repositories can be listed, but they remain pending until their owner permits the caller workflow.

## Manual registration contract
Add one unique project record to `config/projects.json`:
- `id`: lowercase stable identifier; do not use spaces.
- `repository`: exact `owner/name`.
- `purpose`: concise outcome and scope.
- `domains`: one or more IDs from `config/capabilities.json`.
- `routing_domains`: optional specialist domains; must be a subset of `domains`.
- `routing_keywords`: optional phrases that should route tasks to this project.
- `routing_priority`: integer from 0 to 100 used to break routing ties.
- `default_mode`: an executor mode supported by the installed caller.
- `status`: `pending_onboarding` until verified; then `registered`.
- `constraints`: safety, budget, and scope limits.

## Not automatically connected
Registering a repository does not grant GitHub access, install its workflow, connect external accounts, or make its project-specific test runner available. Cross-repository dispatch needs an explicitly authorized GitHub App with least-privilege access and a receiver workflow on the target's default branch; it is not silently assumed.
