# Daily Open-Source Radar

The central command center performs a scheduled discovery pass every day at 03:17 UTC and can also be run manually from GitHub Actions.

## Scope

The first implementation searches GitHub public repositories across ten capability areas: AI agents, MCP/tool integration, automation/browser workflows, web/API monitoring, Android/APK/reverse engineering, data/blockchain analytics, free self-hosting, image/video/audio/content tooling, business productivity/education, and IoT/robotics.

## What the job does

- Uses GitHub's public repository search API and the built-in GitHub Actions token.
- Filters out archived, disabled, forked, stale, and very low-signal repositories.
- Produces a ranked Markdown report and machine-readable JSON artifact.
- Keeps the source URL, project description, stars, language, license metadata, last push date, discovery categories, and ranking evidence.
- Retains each report artifact for 30 days.

## What it deliberately does not do

This is discovery and triage, not autonomous software installation. The job never clones candidate repositories, executes their code, installs dependencies, changes the project registry, adds dependencies, grants permissions, or merges changes. Repository search metadata is not a security audit.

## Required review before integration

For every candidate, determine:

1. Which concrete capability gap it fills in the central system.
2. Whether its license permits the intended use and redistribution.
3. Whether the repository is maintained and has credible documentation and tests.
4. Whether security advisories, dependency health, and supply-chain risks are acceptable.
5. Whether its runtime, hosting, model, and API costs are genuinely free under our constraints.
6. Whether it duplicates an existing adapter or can replace a weaker component.
7. Whether integration can be isolated, tested, and rolled back.

Only after this review should a separate pull request propose integration. Unknown code must not run in the discovery workflow. External publishing, spending, production deployment, secrets, permissions, and other consequential actions remain approval-gated.

## Limitations

- GitHub is the first discovery source, not the whole open-source ecosystem.
- The initial ranking is a metadata heuristic; it cannot judge code quality, actual capability, or security by itself.
- GitHub Actions is a scheduled temporary runner, not a continuously running 24/7 service.
- A daily report does not mean projects have been automatically integrated. Integration requires evidence, compatibility review, tests, and a reviewable change.
