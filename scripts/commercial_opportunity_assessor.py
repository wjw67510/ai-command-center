#!/usr/bin/env python3
"""Turn metadata-only repository candidates into explicit, unverified business hypotheses.

This tool never claims revenue or demand validation. It does not clone or execute candidates.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INPUT = pathlib.Path(os.environ.get("RADAR_INPUT", "open-source-radar-report/candidates.json"))
OUT = pathlib.Path(os.environ.get("COMMERCIAL_OUTPUT_DIR", "open-source-radar-report"))
PAID_TERMS = re.compile(r"\b(api key|paid api|subscription|credits|cloud gpu|hosted api|commercial api|per token)\b", re.I)
LOCAL_TERMS = re.compile(r"\b(local|self.hosted|self hosted|offline|on.premise|ollama)\b", re.I)
BUYER_RULES = [
    (("video", "media", "subtitle", "caption", "image", "audio", "content", "social"), "创作者、营销团队、小商家", "内容批量制作与代运营交付"),
    (("lead", "crm", "sales", "prospect", "outreach"), "销售团队、代理商、小型 B2B 企业", "线索整理、客户研究与销售流程自动化"),
    (("monitor", "alert", "uptime", "scrape", "price", "crawler"), "电商卖家、运营团队、研究机构", "监控订阅、异常提醒与定期情报报告"),
    (("agent", "automation", "workflow", "orchestration", "mcp"), "开发团队、自动化顾问、中小企业", "自动化部署、集成实施与托管维护"),
    (("analytics", "dashboard", "data", "finance", "blockchain"), "研究团队、交易研究者、数据驱动企业", "数据看板、研究报告与定制数据服务"),
    (("education", "course", "learning", "tutor"), "培训机构、教育创作者、企业培训团队", "课程工具、内容生产与机构定制"),
]

def evaluate_project(project: dict, today: dt.date | None = None) -> dict:
    today = today or dt.datetime.now(dt.timezone.utc).date()
    text = " ".join(str(project.get(k) or "") for k in ("name", "description", "language"))
    topics = " ".join(project.get("categories", []))
    corpus = (text + " " + topics).lower()
    buyer = "需要进一步研究的专业用户"
    offer = "先提供定制化部署、集成或研究报告"
    matched = []
    for keywords, buyer_group, offer_type in BUYER_RULES:
        hits = [word for word in keywords if word in corpus]
        if hits:
            matched.extend(hits)
            buyer, offer = buyer_group, offer_type
            break

    stars = int(project.get("stars") or 0)
    forks = int(project.get("forks") or 0)
    license_id = str(project.get("license") or "UNCONFIRMED")
    score = 15
    evidence = []
    if matched:
        score += 20
        evidence.append("项目描述/主题与可售服务场景存在关键词匹配")
    if stars >= 1000:
        score += 15
        evidence.append("GitHub stars 显示一定关注度（不代表付费需求）")
    elif stars >= 100:
        score += 8
        evidence.append("有一定公开关注度（不代表付费需求）")
    if forks >= 100:
        score += 8
        evidence.append("存在一定复用/改造信号（不代表客户数量）")
    pushed = str(project.get("pushed_at") or "")[:10]
    try:
        age = (today - dt.date.fromisoformat(pushed)).days
    except ValueError:
        age = 9999
    if age <= 30:
        score += 12
        evidence.append("近30天有维护活动")
    elif age <= 90:
        score += 6
        evidence.append("近90天有维护活动")

    description = str(project.get("description") or "")
    paid_risk = bool(PAID_TERMS.search(description))
    local_signal = bool(LOCAL_TERMS.search(description))
    if paid_risk:
        score -= 12
    if local_signal:
        score += 5
        evidence.append("简介出现本地/自托管/离线相关信号，仍需实测成本")
    if license_id in {"UNCONFIRMED", "NOASSERTION", ""}:
        score -= 15
    else:
        evidence.append(f"发现许可证元数据 {license_id}，仍需核对完整许可证和使用场景")
    score = max(0, min(100, score))

    if score >= 65:
        tier = "优先商业拆解"
    elif score >= 45:
        tier = "观察候选"
    else:
        tier = "低优先级"
    blockers = []
    if license_id in {"UNCONFIRMED", "NOASSERTION", ""}:
        blockers.append("许可证未确认：禁止集成或商业分发，先人工核对")
    if paid_risk:
        blockers.append("简介疑似涉及付费 API/订阅/云算力：必须核实是否可零成本替代")
    if not matched:
        blockers.append("未识别明确买家场景：需要人工研究，不能直接产品化")
    return {
        "repository": project.get("name"),
        "url": project.get("url"),
        "commercial_score": score,
        "priority": tier,
        "buyer_hypothesis": buyer,
        "paid_problem_hypothesis": offer,
        "monetization_hypotheses": [
            "先做一次性部署/定制服务，验证客户是否愿意付费",
            "有重复需求后再考虑月度维护或订阅",
            "积累行业数据和流程后再产品化"
        ],
        "mvp_proposal": "不先托管运行未知代码；先用隔离环境完成可复现演示，再交付人工审核的试点服务。",
        "demand_validation": [
            "访谈至少5个目标客户，确认问题是否真实且高频",
            "展示可运行演示并争取至少1个付费试点或明确采购意向",
            "记录获客成本、交付工时、持续成本和毛利"
        ],
        "signals": evidence,
        "matched_keywords": matched,
        "license": license_id,
        "cost_risk": "疑似付费依赖，待核实" if paid_risk else ("本地运行信号，成本仍待实测" if local_signal else "运行成本未知，待实测"),
        "blockers": blockers,
        "validation_status": "hypothesis_only_not_market_validated",
        "revenue": None,
        "revenue_note": "没有客户/付款证据，不得把本评分解释为收入或市场需求证明。"
    }

def main() -> int:
    payload = json.loads(INPUT.read_text(encoding="utf-8"))
    projects = payload.get("projects", [])
    results = [evaluate_project(p) for p in projects]
    results.sort(key=lambda x: (x["commercial_score"], x["repository"] or ""), reverse=True)
    OUT.mkdir(parents=True, exist_ok=True)
    generated = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    report = {
        "generated_at": generated,
        "source": "GitHub repository metadata from the open-source radar",
        "candidates_assessed": len(results),
        "market_validation": "not_performed",
        "revenue_verified": False,
        "warning": "Scores are triage hypotheses, not evidence of customers, demand, safety, or revenue.",
        "opportunities": results
    }
    (OUT / "business-cases.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Commercial Opportunity Triage", "", f"- Generated: {generated}", f"- Candidates assessed: {len(results)}", "- Market demand validated: no", "- Revenue verified: no", "", "Scores prioritize manual investigation; they do not prove willingness to pay.", ""]
    for item in results[:50]:
        lines += [f"## [{item['repository']}]({item['url']})", f"- Commercial triage: {item['commercial_score']}/100 — {item['priority']}", f"- Buyer hypothesis: {item['buyer_hypothesis']}", f"- Offer hypothesis: {item['paid_problem_hypothesis']}", f"- Cost: {item['cost_risk']}", f"- License: {item['license']}", f"- Signals: {'; '.join(item['signals']) or 'insufficient metadata'}", f"- Blockers: {'; '.join(item['blockers']) or 'No metadata blocker detected; security and license review still required'}", "- Validation: interview 5 target buyers, demonstrate MVP, seek 1 paid pilot; record delivery cost and gross margin.", ""]
    if not results:
        lines.append("No candidates were available to assess.")
    (OUT / "business-cases.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Commercial triage completed: {len(results)} hypotheses; no demand or revenue claimed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
