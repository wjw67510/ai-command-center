# AI Command Center

A lightweight, free-first coordination hub for the user's projects.

## Purpose
The user states an outcome in natural language. The coordinator records a task, routes it to the right project workflow, tracks evidence, and reports only verified outcomes.

## Registered projects
- `solana-meme-ai-researcher`: early Solana meme-token discovery, risk research, candidate reporting.
- `wjw67510-rea-lab`: authorized reverse engineering and application analysis.

See [project registry](config/projects.json), [task format](schemas/task.schema.json), and [execution boundaries](docs/EXECUTION_BOUNDARIES.md).

## Current capabilities
- Central project registry and task contract.
- Reusable task template.
- GitHub Actions validation for registry and task records.
- A consistent result-report format.

## Important limitation
This repository is the coordination foundation, not yet an autonomous AI runtime. GitHub Actions can validate and run explicitly configured workflows; it does not itself provide a free general-purpose AI model or automatically inject ChatGPT conversations into other repositories. Cross-repository execution requires an authorized integration and will be added only when available.

## How work is accepted
A task is complete only when its evidence is linked: commit/PR, workflow run, test result, artifact, or a clearly stated blocker. Plans and unverified claims are not completion evidence.
