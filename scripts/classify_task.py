#!/usr/bin/env python3
"""Deterministic first-pass intent classification for the central command center."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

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
APPROVAL_RULES = {
    "external_publishing": ["发布", "发到公众号", "发到头条", "发抖音", "公开发布", "post publicly", "publish externally"],
    "sending_messages": ["发送消息", "群发", "给客户发", "send message", "email customers"],
    "spending_money": ["付款", "购买", "充值", "投广告", "下单付款", "spend money", "buy ads"],
    "trading_or_wallet_signing": ["买入", "卖出", "交易", "签名", "转账", "swap", "trade", "wallet signing"],
    "production_deployment": ["生产部署", "上线生产", "部署到正式环境", "deploy to production"],
    "deleting_or_overwriting_user_data": ["删除数据", "清空数据库", "覆盖原文件", "永久删除"],
    "granting_permissions_or_storing_new_secrets": ["添加密钥", "更改权限", "授权访问", "rotate secret", "grant access"],
}

def classify(goal: str, capabilities: dict, departments: dict, projects: dict | None = None, *, llm_enabled: bool | None = None) -> dict:
    text = goal.casefold()
    explicit = []
    for domain, department, keywords in RULES:
        hits = [word for word in keywords if word.casefold() in text]
        if hits:
            explicit.append((len(hits), max(map(len, hits)), domain, department, hits))
    if explicit:
        explicit.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        _, _, domain, department, hits = explicit[0]
        domain_entry = next((d for d in capabilities.get("domains", []) if d.get("id") == domain), {})
        required_capabilities = domain_entry.get("capabilities", [])
        reason = "keyword match: " + ", ".join(sorted(hits, key=len, reverse=True)[:4])
        readiness = "partial"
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
    negative_intents = {
        "external_publishing": ["不要发布", "暂不发布", "先不发布", "无需发布", "不需要发布", "仅起草", "只起草", "draft only"],
        "sending_messages": ["不要发送", "暂不发送", "先不发送", "仅起草消息"],
        "spending_money": ["不要付款", "不购买", "不要充值", "不投广告", "不花钱"],
        "trading_or_wallet_signing": ["不要交易", "不买入", "不卖出", "不要签名", "不要转账", "只做研究"],
        "production_deployment": ["不要部署", "不部署上线", "仅测试", "只做本地测试"],
        "deleting_or_overwriting_user_data": ["不要删除", "不删除", "不要覆盖"],
        "granting_permissions_or_storing_new_secrets": ["不要更改权限", "不要添加密钥", "不授权"],
    }
    approvals = sorted(
        gate for gate, keywords in APPROVAL_RULES.items()
        if any(word.casefold() in text for word in keywords)
        and not any(word.casefold() in text for word in negative_intents.get(gate, []))
    )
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
