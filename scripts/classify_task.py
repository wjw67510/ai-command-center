#!/usr/bin/env python3
"""Deterministic first-pass intent classification for the central command center."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

try:
    from .load_constraints import requires_approval
except ImportError:
    from load_constraints import requires_approval

RULES = [
    ("finance_crypto", "finance-chain-research", ["solana", "gmgn", "ave", "金狗", "新币", "链上", "钱包", "代币", "crypto", "token"]),
    ("security", "cybersecurity-audit", ["逆向", "反编译", "ghidra", "ida", "rizin", "apk分析", "manifest", "漏洞", "安全审计", "reverse engineering"]),
    ("web_mobile", "mobile-app-lab", ["android", "apk", "安卓", "手机应用", "electron", "网站", "网页", "api接口"]),
    ("video_audio", "creative-studio", ["视频", "短视频", "剪辑", "配音", "字幕", "音频", "video", "audio"]),
    ("image", "creative-studio", ["图片", "绘图", "海报", "封面", "logo", "设计图", "image"]),
    ("content", "content-publishing", ["公众号", "头条", "抖音", "文章", "文案", "发布内容", "seo", "写作", "内容创作"]),
    ("business", "business-services", ["表格", "财务报表", "办公", "客户", "crm", "电商", "营销", "销售", "商业"]),
    ("data", "data-observatory", ["数据分析", "监控", "统计", "可视化", "仪表盘", "数据采集", "分析报告"]),
    ("education", "education-knowledge", ["课程", "教学", "学习计划", "教材", "培训", "教育"]),
    ("iot_robotics", "device-robotics", ["机器人", "物联网", "iot", "传感器", "设备控制"]),
    ("automation", "automation-integration", ["自动化", "mcp", "工作流", "定时任务", "浏览器自动化", "agent", "智能体"]),
    ("software", "software-engineering", ["代码", "编程", "修复bug", "软件开发", "github", "仓库", "程序", "测试"]),
]
def classify(goal: str, capabilities: dict, departments: dict, projects: dict | None = None, *, llm_enabled: bool | None = None) -> dict:
    text = goal.casefold()
    explicit = []
    for domain, department, keywords in RULES:
        hits = [word for word in keywords if word.casefold() in text]
        if hits:
            explicit.append((len(hits), max(map(len, hits)), domain, department, hits))
    workstreams = []
    if explicit:
        explicit.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        _, _, domain, department, hits = explicit[0]
        domain_entry = next((d for d in capabilities.get("domains", []) if d.get("id") == domain), {})
        required_capabilities = domain_entry.get("capabilities", [])
        reason = "keyword match: " + ", ".join(sorted(hits, key=len, reverse=True)[:4])
        readiness = "partial"

        # Preserve every distinct domain hit instead of silently dropping
        # secondary departments in compound natural-language requests.
        seen_domains = set()
        for _, _, matched_domain, matched_department, matched_hits in explicit:
            if matched_domain in seen_domains:
                continue
            seen_domains.add(matched_domain)
            matched_entry = next(
                (d for d in capabilities.get("domains", []) if d.get("id") == matched_domain),
                {},
            )
            matched_department_entry = next(
                (d for d in departments.get("departments", []) if d.get("id") == matched_department),
                {},
            )
            workstreams.append({
                "domain": matched_domain,
                "department_id": matched_department,
                "department_name": matched_department_entry.get("name", matched_department),
                "matched_keywords": sorted(matched_hits, key=len, reverse=True)[:5],
                "required_capabilities": matched_entry.get("capabilities", []),
                "role": "lead" if matched_domain == domain else "supporting",
                "execution_status": "planned_not_executed",
            })
    else:
        domain = "auto-detect"
        department = "command-office"
        project_id_hint = "auto-detect"
        required_capabilities = ["intent_review", "task_planning"]
        reason = "no confident domain match; retain coordinator ownership"
        readiness = "coordinator_only"
        enabled = (os.getenv("ROUTER_LLM", "0").casefold() in {"1", "true", "yes"}) if llm_enabled is None else llm_enabled
        if enabled and projects is not None:
            try:
                try:
                    from .llm_classify import classify as classify_semantically
                except ImportError:
                    from llm_classify import classify as classify_semantically
                semantic = classify_semantically(goal, capabilities, departments, projects)
                valid_domains = {item.get("id") for item in capabilities.get("domains", [])}
                valid_departments = {item.get("id") for item in departments.get("departments", [])}
                valid_projects = {item.get("id") for item in projects.get("projects", []) if item.get("status") in {"active", "registered"}}
                confidence = semantic.get("confidence", 0)
                if (
                    isinstance(confidence, (int, float)) and not isinstance(confidence, bool)
                    and confidence >= 0.6
                    and semantic.get("domain") in valid_domains
                    and semantic.get("department_id") in valid_departments
                    and semantic.get("project_id") in valid_projects | {"auto-detect"}
                    and (
                        not next((d for d in departments.get("departments", []) if d.get("id") == semantic.get("department_id")), {}).get("domains")
                        or semantic.get("domain") in next((d for d in departments.get("departments", []) if d.get("id") == semantic.get("department_id")), {}).get("domains", [])
                        or "all" in next((d for d in departments.get("departments", []) if d.get("id") == semantic.get("department_id")), {}).get("domains", [])
                    )
                    and (
                        semantic.get("project_id") == "auto-detect"
                        or not next((p for p in projects.get("projects", []) if p.get("id") == semantic.get("project_id")), {}).get("domains")
                        or semantic.get("domain") in next((p for p in projects.get("projects", []) if p.get("id") == semantic.get("project_id")), {}).get("domains", [])
                    )
                ):
                    domain = semantic["domain"]
                    department = semantic["department_id"]
                    project_id_hint = semantic["project_id"]
                    domain_entry = next((d for d in capabilities.get("domains", []) if d.get("id") == domain), {})
                    required_capabilities = domain_entry.get("capabilities", [])
                    reason = "local semantic route (confidence {:.2f}): {}".format(confidence, str(semantic.get("reason", ""))[:240])
                    readiness = "partial"
                else:
                    reason = "local semantic route below confidence threshold or invalid registry label; coordinator owns"
            except Exception as exc:
                reason = "local semantic router unavailable; coordinator fallback ({})".format(type(exc).__name__)
    _, approvals = requires_approval(goal)
    department_entry = next((d for d in departments.get("departments", []) if d.get("id") == department), {})
    adapter_by_domain = {
        "software": ["github_actions", "ollama_aider"],
        "content": ["github_actions", "ollama_aider"],
        "finance_crypto": ["github_actions", "cross_repo_dispatch"],
        "security": ["github_actions", "cross_repo_dispatch"],
        "web_mobile": ["github_actions", "cross_repo_dispatch"],
        "automation": ["github_actions"],
    }
    adapters = adapter_by_domain.get(domain, ["github_actions"] if domain != "auto-detect" else [])
    return {
        "domain": domain,
        "project_id_hint": locals().get("project_id_hint", "auto-detect"),
        "workstreams": workstreams or [{
            "domain": domain,
            "department_id": department,
            "department_name": department_entry.get("name", "总指挥办公室"),
            "matched_keywords": [],
            "required_capabilities": required_capabilities,
            "role": "lead",
            "execution_status": "planned_not_executed",
        }],
        "coordination_required": len(workstreams) > 1,
        "decomposition_status": "multi_department_plan_only" if len(workstreams) > 1 else "single_department_or_coordinator",
        "department_id": department,
        "department_name": department_entry.get("name", "总指挥办公室"),
        "required_capabilities": required_capabilities,
        "candidate_adapters": adapters,
        "readiness": readiness,
        "approval_required": bool(approvals),
        "approval_gates": approvals,
        "reason": reason,
        "execution_policy": "hold_for_explicit_approval" if approvals else "continue_with_registered_safe_adapters",
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--goal", required=True)
    parser.add_argument("--capabilities", required=True)
    parser.add_argument("--departments", required=True)
    parser.add_argument("--projects")
    args = parser.parse_args()
    capabilities = json.loads(Path(args.capabilities).read_text(encoding="utf-8"))
    departments = json.loads(Path(args.departments).read_text(encoding="utf-8"))
    projects = json.loads(Path(args.projects).read_text(encoding="utf-8")) if args.projects else None
    print(json.dumps(classify(args.goal, capabilities, departments, projects), ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
