# One Command Center, Many Departments

## The intended operating model

This system is designed like a government with one central cabinet and specialist departments. The user gives one natural-language order to the central command center. The command center classifies the request, assigns a department, creates a plan, invokes available tools, verifies the result, and returns one concise delivery report.

**Departments are logical modules, not separate GitHub repositories.** Do not create a repository just because a new subject area appears. The central repository owns the department registry, task intake, routing, policy, execution coordination, audit trail, and result format. Existing specialist repositories are optional execution targets only when their code or data is needed.

## Department registry

The machine-readable source of truth is `config/departments.json`. It defines the departments, their remit, domains, and honest readiness state. Adding a department should normally mean adding a registry entry and its adapter contract—not creating another repository.

## Common task lifecycle

1. Receive one user command.
2. Identify the desired outcome, constraints, deadline, and domain.
3. Route to one lead department; create sub-tasks for other departments only when needed.
4. Check the adapter registry for a real tool, permission, runtime, and cost.
5. Execute available work; queue unsupported work as blocked with a clear reason.
6. Verify outputs and evidence; run tests or factual checks where appropriate.
7. Pause for explicit approval before publishing, messaging, spending, trading/signing, production deployment, destructive edits, permission changes, or new secrets.
8. Deliver the finished artifacts and a short status: completed, partially completed, blocked, or failed.

## No-new-repository rule

- New department: add a department record in the central registry.
- New skill/tool: add an adapter contract and health check in the central registry.
- New task type: extend the central planner/dispatcher and tests.
- Existing project-specific code: route to an already registered project repository.
- Create another repository only when the user explicitly asks or a technical isolation requirement is documented and approved.

## What is connected today

The existing repository has a universal intake workflow, a project registry, deterministic routing, a bounded Ollama/Aider GitHub Actions executor, report/artifact output, and review-required PR creation. The current registered specialist repositories are the Solana researcher and REA Lab.

This is **not yet a fully operational all-department system**. The registry maps the intended organization, but several departments still lack their execution adapters. In particular, real image/video/audio rendering, authenticated social publishing, browser/phone control, analytics account ingestion, and persistent 24/7 workers are not connected in the repository runtime. A draft, storyboard, implementation plan, or integration specification is not the same as a rendered or published result.

## Operating principles

- One inbox and one command center; departments share common infrastructure.
- Free/open-source first; no paid API, prepaid service, or paid hosting without approval.
- Prefer reusable adapters and existing repositories over new repositories.
- Least privilege; never expose or request passwords, tokens, or private keys in chat.
- No external side effect without explicit approval.
- Never auto-merge AI-generated changes.
- Every status claim must be backed by a run, artifact, test, PR, or external receipt.
