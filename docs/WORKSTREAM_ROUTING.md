# Per-workstream routing contract

The command center now produces one deterministic route record per planned workstream.
Each record receives a stable child task ID, a registered repository target (when one
supports the domain), an explicit blocker list, and separate dispatch/execution states.

## Safety and evidence boundaries

- Only projects in the central registry with status `active` or `registered` are eligible.
- Domain and required-capability names are validated against the capability registry.
- A route marked `routed_not_dispatched` is only a routing decision; it is not a dispatch.
- All rows begin with `dispatch_status=not_attempted`, `execution_status=not_started`,
  and no evidence.
- Unknown capabilities and domains without a registered project are blocked.
- No credentials, permissions, secrets, or external side effects are changed.

## Next integration boundary

Actual fan-out requires a separate dispatch worker with an authorized GitHub App,
target receiver workflow, task correlation, and verified target receipt for each child
task. The routing artifact deliberately does not simulate that work.
