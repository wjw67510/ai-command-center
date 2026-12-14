# AI Command Center

A free-first, event-driven coordination hub for registered projects.

## Connected projects
- `wjw67510/solana-meme-ai-researcher` — early token discovery, risk research, and candidate reporting.
- `wjw67510/wjw67510-rea-lab` — authorized reverse engineering and application analysis.

## Automatic task flow
1. In a registered project, create an issue describing the requested engineering task.
2. Add the `ai-task` label. The event starts the local Ollama + Qwen2.5-Coder 3B + Aider runner automatically, but only when the issue author is the repository owner `wjw67510`.
3. The agent inspects the project and prepares a patch. If there are changes, the workflow pushes a dedicated branch and opens a review-required pull request.
4. Normal repository CI checks the pull request. Nothing is auto-merged; a human reviews and merges.
5. Workflow reports and patch artifacts remain available in Actions.

## Adding another project
- Add its exact `owner/repository` entry and purpose/constraints to `config/projects.json`.
- Add the reusable workflow caller file from `.github/workflows/project-task-template.yml` to that repository.
- Grant the caller workflow `contents: write` and `pull-requests: write` so it can publish a review branch/PR.
- Keep the task trigger restricted to a trusted issue author; do not enable arbitrary public issue execution.
- The central executor fetches the public registry at run time and refuses repositories that are not registered.

A project is not automatically connected merely because it exists on GitHub: GitHub Actions workflows must be installed in that repository and the project must be registered. The template is the onboarding path.

## Manual entry points
- Meme researcher: Actions → **AI Command Center - Meme Researcher** → Run workflow. Choose `tests` or `ai-agent`.
- REA lab: Actions → **AI Command Center - REA Lab** → Run workflow. Choose full CI qualification, JavaScript/Electron target analysis, or `ai-agent`.

## Free runtime and limits
- The agent uses Ollama + Qwen2.5-Coder 3B + Aider on a standard GitHub-hosted runner. It does not require a paid model API or prepaid credits.
- It runs only when a GitHub event starts a workflow; it is not a permanently running 24/7 process.
- GitHub Actions free usage, runner availability, model download time, and small-model quality are platform-limited. The workflow has a bounded timeout.
- The agent does not run arbitrary project code just to create a patch. Pull requests must pass the project's normal CI and human review.
- The issue trigger is intentionally owner-only to prevent public users from consuming runner minutes or steering the agent.
- ChatGPT conversations are not automatically ingested by GitHub. A task must be represented as a GitHub issue or a manual workflow input.

## Security and completion
- No auto-merge, no secret modification, no workflow/permission edits by the agent, no paid services, and no weakening of security checks.
- A successful workflow means the agent completed its bounded run; it does not prove a live market scan, Telegram delivery, or production deployment.
