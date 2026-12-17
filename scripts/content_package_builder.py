#!/usr/bin/env python3
"""Package a reviewed Chinese content draft for Toutiao and Douyin.

This is a deterministic formatter and evidence gate, not a research or publishing bot.
It never invents facts, fetches sources, generates media, or posts to external accounts.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
from urllib.parse import urlparse


def validate_package(data: dict) -> list[str]:
    errors: list[str] = []
    for field in ("title", "article", "summary"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"missing_required_field:{field}")

    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("at_least_one_source_required")
        sources = []
    source_ids: set[str] = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"invalid_source:{index}")
            continue
        sid, url = str(source.get("id") or "").strip(), str(source.get("url") or "").strip()
        if not sid or sid in source_ids:
            errors.append(f"missing_or_duplicate_source_id:{index}")
        source_ids.add(sid)
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"source_must_be_https:{sid or index}")

    claims = data.get("claims", [])
    if not isinstance(claims, list):
        errors.append("claims_must_be_a_list")
        claims = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict) or not str(claim.get("text") or "").strip():
            errors.append(f"invalid_claim:{index}")
            continue
        refs = claim.get("source_ids")
        if not isinstance(refs, list) or not refs:
            errors.append(f"claim_without_sources:{index}")
            continue
        missing = [str(ref) for ref in refs if str(ref) not in source_ids]
        if missing:
            errors.append(f"claim_unknown_source:{index}:{','.join(missing)}")

    if not isinstance(data.get("article"), str) or len(data.get("article", "").strip()) < 80:
        errors.append("article_too_short_min_80_chars")
    return errors


def build_douyin_outline(article: str) -> list[str]:
    """Select up to three verbatim article sentences; never invent connective facts."""
    normalized = re.sub(r"\s+", " ", article).strip()
    candidates = [
        part.strip()
        for part in re.split(r"(?<=[。！？；.!?;])", normalized)
        if len(part.strip()) >= 8
    ]
    if not candidates:
        candidates = [normalized] if normalized else []
    return candidates[:3]


def build_markdown(data: dict) -> str:
    title = data["title"].strip()
    article = data["article"].strip()
    summary = data["summary"].strip()
    sources = data["sources"]
    claims = data.get("claims", [])
    douyin_beats = build_douyin_outline(article)

    lines = [
        f"# {title}", "",
        "> 内容状态：待人工核实与审核；本工具只整理已提供的资料，不代表来源真实性已验证。", "",
        "## 今日头条长文草稿", "",
        f"**摘要：** {summary}", "",
        article, "",
        "## 抖音短视频提炼草稿（需人工润色与计时）", "",
        f"**开场钩子：** {title}", "",
        f"**核心观点：** {summary}", "",
        "**正文节选（按原文顺序，最多三句；不是完整口播稿）：**", "",
    ]
    if douyin_beats:
        for index, beat in enumerate(douyin_beats, start=1):
            lines.append(f"{index}. {beat}")
    else:
        lines.append("- 原文没有可提取的句子，请人工补写。")
    lines += [
        "", "**结尾建议：** 回到文章核心观点，提出一个具体问题邀请观众讨论。",
        "", "> 本段仅为原文节选提纲，不含配音、镜头、字幕、素材或时长设计；不得把节选当作已完成视频脚本。", "",
        "## 事实核查清单", "",
    ]
    if claims:
        for claim in claims:
            refs = ", ".join(f"[{ref}]" for ref in claim["source_ids"])
            lines.append(f"- [ ] {claim['text']}（待核对来源：{refs}）")
    else:
        lines.append("- [ ] 作者需逐段标出事实性主张及其来源；当前没有结构化 claims。")
    lines += ["", "## 来源清单", ""]
    for source in sources:
        label = source.get("title") or source["id"]
        lines.append(f"- [{source['id']}] [{label}]({source['url']})")
    lines += [
        "", "## 发布前验收", "",
        "- [ ] 逐一打开来源，核实页面仍可访问、发布日期、作者及上下文。",
        "- [ ] 每条关键事实均有可靠来源；观点、推测和事实明确区分。",
        "- [ ] 检查标题是否夸大、误导或承诺收益；删除无法证实的表述。",
        "- [ ] 检查原创性、隐私、肖像、版权、平台规则及必要的 AI 内容标识。",
        "- [ ] 人工完成口播润色、镜头/字幕/素材、时长与封面检查。",
        "- [ ] 人工确认最终文案、封面/视频素材与发布账号。",
        "- [ ] 发布需另行获得用户明确授权；本工具不会发布或发送内容。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="UTF-8 JSON content package")
    parser.add_argument("--output", default="content-output", help="Output directory")
    args = parser.parse_args()
    input_path = pathlib.Path(args.input)
    output_dir = pathlib.Path(args.output)
    data = json.loads(input_path.read_text(encoding="utf-8"))
    errors = validate_package(data)
    if errors:
        print(json.dumps({"status": "rejected", "errors": errors}, ensure_ascii=False))
        return 2
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "platform-content-package.md"
    target.write_text(build_markdown(data), encoding="utf-8")
    print(json.dumps({
        "status": "draft_packaged",
        "artifact": str(target),
        "sources": len(data["sources"]),
        "claims": len(data.get("claims", [])),
        "external_publishing": False,
        "source_verification": "manual_review_required",
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
