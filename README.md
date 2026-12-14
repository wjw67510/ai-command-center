# AI Command Center

A free-first, event-driven coordination hub for registered projects. The central repository is itself a registered project and provides the universal task intake.

## Connected projects
- `wjw67510/ai-command-center` — universal task intake, project registry, agent orchestration, and result coordination.
- `wjw67510/solana-meme-ai-researcher` — very-early token discovery, cross-source risk research, and candidate reporting.
- `wjw67510/wjw67510-rea-lab` — authorized web, Android, Electron, and native application analysis.

## Send a task to the command center
1. Open **Actions → AI Command Center - Universal Task Intake → Run workflow**.
2. Enter the desired outcome in natural language.
3. The workflow checks the registered project list and runs the bounded free Ollama + Qwen2.5-Coder 3B + Aider agent.
4. If code changes are produced, it creates a review-required branch and pull request. Nothing is auto-merged.

You can also create an issue in a registered repository with the `enhancement` label already applied when the issue is opened. Issue-triggered execution is restricted to the repository owner `wjw67510`; adding a label later does not trigger a second run.

## Project-specific entry points
- Meme researcher: Actions → **AI Command Center - Meme Researcher** → Run workflow. Choose `tests` or `ai-agent`.
- REA lab: Actions → **AI Command Center - REA Lab** → Run workflow. Choose full CI qualification, JavaScript/Electron target analysis, or `ai-agent`.

## Add another project
- Add its exact `owner/repository` entry and purpose/constraints to `config/projects.json`.
- Add the reusable workflow caller from `templates/project-task-template.yml` to that repository.
- Grant the caller `contents: write` and `pull-requests: write` so it can publish a review branch/PR.
- Keep the task trigger restricted to a trusted issue author.
- The central executor fetches the public registry at run time and refuses repositories that are not registered.

A project is not automatically connected merely because it exists on GitHub: its workflow caller must be installed and its repository registered.

## Free runtime and limits
- The coding agent uses Ollama + Qwen2.5-Coder 3B + Aider on a GitHub-hosted runner; it does not require a paid model API or prepaid credits.
- It runs only when a GitHub event starts a workflow; it is not a permanently running 24/7 process.
- GitHub Actions free usage, runner availability, model download time, and small-model quality are platform-limited.
- The agent does not run arbitrary project code just to create a patch. Pull requests must pass project CI and human review.
- ChatGPT conversations are not automatically ingested by GitHub. Submit tasks through the Actions input or a GitHub issue.

## Security and completion
- No auto-merge, no secret modification, no paid services, and no weakening of security checks.
- External account connections, publishing permissions, live market scans, Telegram delivery, and production deployment must be verified separately. A successful coding workflow does not prove those operations occurred.
- Publishing, spending, trading, or destructive actions require explicit user approval.
