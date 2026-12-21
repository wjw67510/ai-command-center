#!/usr/bin/env python3
"""Evidence-linked daily audit of workflows in the central project registry."""
import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request
import urllib.error

API = "https://api.github.com"

def api_get(path, token):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ai-command-center-evidence-audit",
    })
    try:
        response_context = urllib.request.urlopen(req, timeout=25)
    except urllib.error.HTTPError as exc:
        # The default GITHUB_TOKEN is scoped to this repository. Public registered
        # repositories can still be inspected anonymously when that token is denied.
        if exc.code not in {401, 403, 404}:
            raise
        public_req = urllib.request.Request(API + path, headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ai-command-center-daily-evidence-audit",
        })
        response_context = urllib.request.urlopen(public_req, timeout=25)
    with response_context as response:
        value = json.loads(response.read().decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("GitHub API response is not an object")
    return value

def classify(run):
    if run.get("status") != "completed":
        return "in_progress"
    return {"success":"success", "failure":"failure", "timed_out":"failure",
            "action_required":"failure", "cancelled":"cancelled",
            "skipped":"skipped"}.get(run.get("conclusion"), "unknown")

def collect(project, token):
    repo = project["repository"]
    item = {"project_id":project["id"], "repository":repo,
            "registry_status":project.get("status","unknown"),
            "domains":project.get("domains",[]), "latest_runs":[],
            "latest_artifacts":[], "check_status":"not_checked", "error":None}
    if project.get("status") == "paused":
        item["check_status"] = "paused"
        item["note"] = "Paused in registry; workflow health is not inferred."
        return item
    try:
        runs = api_get("/repos/" + repo + "/actions/runs?per_page=5", token).get("workflow_runs", [])
        if not isinstance(runs, list):
            raise ValueError("workflow_runs is not a list")
        for run in runs:
            item["latest_runs"].append({
                "id":run.get("id"), "name":run.get("name") or run.get("display_title") or "Unnamed workflow",
                "status":run.get("status"), "conclusion":run.get("conclusion"),
                "classification":classify(run), "event":run.get("event"),
                "branch":run.get("head_branch"), "commit_sha":run.get("head_sha"),
                "created_at":run.get("created_at"), "updated_at":run.get("updated_at"),
                "url":run.get("html_url")})
        if not runs:
            item["check_status"] = "no_runs"
            return item
        latest = runs[0]
        item["check_status"] = classify(latest)
        if latest.get("id"):
            try:
                artifacts = api_get("/repos/" + repo + "/actions/runs/" + str(latest["id"]) + "/artifacts?per_page=100", token).get("artifacts", [])
                item["latest_artifacts"] = [{
                    "id":a.get("id"), "name":a.get("name"), "size_in_bytes":a.get("size_in_bytes"),
                    "expired":a.get("expired"), "url":a.get("archive_download_url")} for a in artifacts]
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                item["artifact_lookup_error"] = type(exc).__name__ + ": " + str(exc)
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        item["check_status"] = "unavailable"
        item["error"] = type(exc).__name__ + ": " + str(exc)
    return item

def build_report(projects, token, generated_at):
    results = [collect(p, token) for p in projects]
    counts = {}
    for item in results:
        key = item["check_status"]
        counts[key] = counts.get(key, 0) + 1
    return {"schema_version":1, "report_type":"unified_daily_evidence_audit",
            "generated_at":generated_at,
            "generated_by":"ai-command-center/.github/workflows/daily-evidence-audit.yml",
            "scope":"All projects registered in config/projects.json",
            "interpretation":"Workflow runs and artifacts are evidence of execution only, not capability completeness.",
            "summary":{"project_count":len(results),"status_counts":counts},
            "projects":results}

def render_markdown(report):
    lines = ["# Unified Daily Evidence Audit", "",
        "- Generated: " + report["generated_at"],
        "- Projects checked: " + str(report["summary"]["project_count"]),
        "- Status counts: " + json.dumps(report["summary"]["status_counts"], sort_keys=True), "",
        "> A green workflow proves only that workflow run succeeded; it does not prove the capability is complete.", "",
        "| Project | Registry | Audit status | Latest workflow | Result | Run | Artifacts |",
        "|---|---|---|---|---|---|---|"]
    for p in report["projects"]:
        latest = p["latest_runs"][0] if p["latest_runs"] else {}
        link = "[#" + str(latest["id"]) + "](" + latest["url"] + ")" if latest.get("id") and latest.get("url") else "—"
        artifacts = ", ".join(a["name"] for a in p["latest_artifacts"]) or "—"
        lines.append("| " + p["repository"] + " | " + p["registry_status"] + " | **" +
            p["check_status"] + "** | " + latest.get("name","—") + " | " +
            str(latest.get("conclusion") or latest.get("status") or "—") + " | " +
            link + " | " + artifacts + " |")
        if p.get("error"):
            lines.append("Lookup error for " + p["repository"] + ": " + p["error"])
    lines += ["", "## Evidence rules", "",
        "- JSON records run IDs, URLs, commit SHAs, branches, events, and timestamps.",
        "- Artifacts are listed only when confirmed by the GitHub Actions API.",
        "- no_runs, unavailable, in_progress, failure, cancelled, and paused are not successes.",
        "- This audit never merges PRs, publishes, messages, spends, trades, deploys, or changes permissions.", ""]
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default="config/projects.json")
    parser.add_argument("--output-dir", default="daily-evidence-report")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("GITHUB_TOKEN or GH_TOKEN is required.", file=sys.stderr)
        return 2
    registry = json.loads(pathlib.Path(args.registry).read_text(encoding="utf-8"))
    projects = registry.get("projects")
    if not isinstance(projects, list):
        print("Project registry must contain a projects list.", file=sys.stderr)
        return 2
    generated = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    report = build_report(projects, token, generated)
    out = pathlib.Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "daily-evidence-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown = render_markdown(report)
    (out / "daily-evidence-audit.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
