#!/usr/bin/env python3
from __future__ import annotations
import json, pathlib, subprocess, sys
def main() -> int:
    registry_path, repository = sys.argv[1:3]
    registry = json.loads(pathlib.Path(registry_path).read_text(encoding="utf-8"))
    project = next((p for p in registry.get("projects", []) if p.get("repository") == repository), None)
    if project is None:
        raise SystemExit("Repository is not registered.")
    allowed = [str(p).rstrip("/") + "/" for p in project.get("agent_write_allowlist", [])]
    if not allowed:
        raise SystemExit("No agent write allowlist configured; refusing changes.")
    changed = subprocess.check_output(["git", "diff", "HEAD", "--name-only"], text=True).splitlines()
    rejected = []
    for raw in changed:
        path = pathlib.PurePosixPath(raw)
        if path.is_absolute() or ".." in path.parts or not any(raw.startswith(prefix) for prefix in allowed):
            rejected.append(raw)
        elif pathlib.Path(raw).is_symlink():
            rejected.append(raw + " (symlink)")
    if rejected:
        print("Agent changed paths outside the registered allowlist:", file=sys.stderr)
        print("\n".join(rejected), file=sys.stderr)
        return 4
    print(f"Agent path policy passed for {len(changed)} changed path(s).")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
