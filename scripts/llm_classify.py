#!/usr/bin/env python3
"""Optional L1 semantic router backed by a local Ollama model.

This module only selects registry labels. It never evaluates approvals or safety policy.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any


def build_schema(capabilities: dict, departments: dict, projects: dict) -> dict:
    domains = [item["id"] for item in capabilities.get("domains", []) if item.get("id")]
    department_ids = [item["id"] for item in departments.get("departments", []) if item.get("id")]
    project_ids = [item["id"] for item in projects.get("projects", []) if item.get("id") and item.get("status") in {"active", "registered"}]
    if not domains or not department_ids or not project_ids:
        raise ValueError("Semantic routing requires non-empty domain, department, and project registries")
    return {
        "type": "object",
        "required": ["domain", "department_id", "project_id", "confidence", "reason"],
        "properties": {
            "domain": {"type": "string", "enum": domains + ["auto-detect"]},
            "department_id": {"type": "string", "enum": department_ids},
            "project_id": {"type": "string", "enum": project_ids + ["auto-detect"]},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "reason": {"type": "string"},
        },
        "additionalProperties": False,
    }


def classify(
    goal: str,
    capabilities: dict,
    departments: dict,
    projects: dict,
    *,
    url: str | None = None,
    model: str | None = None,
    timeout: float | None = None,
) -> dict[str, Any]:
    schema = build_schema(capabilities, departments, projects)
    domain_catalog = [
        {"id": item["id"], "name": item.get("name", ""), "capabilities": item.get("capabilities", [])}
        for item in capabilities.get("domains", [])
    ]
    department_catalog = [
        {"id": item["id"], "name": item.get("name", ""), "purpose": item.get("purpose", ""), "domains": item.get("domains", [])}
        for item in departments.get("departments", [])
    ]
    project_catalog = [
        {"id": item["id"], "purpose": item.get("purpose", ""), "domains": item.get("domains", []), "status": item.get("status", "")}
        for item in projects.get("projects", [])
        if item.get("status") in {"active", "registered"}
    ]
    payload = {
        "model": model or os.getenv("ROUTER_LLM_MODEL", "qwen2.5:3b"),
        "stream": False,
        "format": schema,
        "options": {"temperature": 0},
        "messages": [
            {
                "role": "system",
                "content": (
                    "Classify the user's task into exactly one registry domain, department, and project. "
                    "Use only the supplied registry entries. If uncertain, choose auto-detect for domain "
                    "and project, command-office for department, and confidence below 0.6. "
                    "Do not decide approvals, safety, permissions, publishing, spending, trading, or deletion. "
                    "Those are handled by deterministic code."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {"goal": goal, "domains": domain_catalog, "departments": department_catalog, "projects": project_catalog},
                    ensure_ascii=False,
                ),
            },
        ],
    }
    endpoint = (url or os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")).rstrip("/") + "/api/chat"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout or float(os.getenv("ROUTER_LLM_TIMEOUT", "20"))) as response:
        body = json.loads(response.read().decode("utf-8"))
    result = json.loads(body["message"]["content"])
    if not isinstance(result, dict):
        raise ValueError("Ollama returned a non-object classification")
    return result
