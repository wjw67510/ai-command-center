#!/usr/bin/env python3
"""Machine-enforced rules for AI Command Center.

The human-readable, canonical source is docs/COMMANDER_CHARTER.md.
Keep its hard constraints aligned with this module.
"""
from __future__ import annotations

import hashlib
import json

CONSTITUTION_VERSION = 1
HARD_CONSTRAINTS = (
    "free-first",
    "phone-first",
    "one-headquarters",
    "integrate-over-rebuild",
    "no-silent-removal",
    "evidence-based-delivery",
    "no-auto-merge",
    "security-ratchet",
    "approval-before-side-effects",
)

# Keep these categories and phrases aligned with the deterministic task router.
APPROVAL_RULES = {
    "external_publishing": [
        "发布", "发到公众号", "发到头条", "发抖音", "公开发布",
        "post publicly", "publish externally", "publish this",
    ],
    "sending_messages": [
        "发送消息", "群发", "给客户发", "发消息", "发邮件",
        "send message", "send email", "email customers",
    ],
    "spending_money": [
        "付款", "购买", "充值", "投广告", "下单付款",
        "spend money", "buy ads", "purchase", "subscribe paid",
    ],
    "trading_or_wallet_signing": [
        "买入", "卖出", "交易", "签名", "转账", "swap",
        "trade", "wallet signing", "wallet sign", "transfer",
    ],
    "production_deployment": [
        "生产部署", "上线生产", "部署到正式环境", "部署到生产环境", "deploy to production",
        "production deploy",
    ],
    "deleting_or_overwriting_user_data": [
        "删除数据", "清空数据库", "覆盖原文件", "永久删除",
        "delete data", "drop table", "delete repository",
    ],
    "granting_permissions_or_storing_new_secrets": [
        "添加密钥", "创建密钥", "轮换密钥", "重置密钥", "更改权限", "授权访问", "改权限", "create secret", "rotate secret", "rotate credentials", "store secret",
        "change permission", "grant access",
    ],
}
NEGATIVE_INTENTS = {
    "external_publishing": ["不要发布", "不发布", "不要发抖音", "不发抖音", "不要发到公众号", "不发到公众号", "暂不发布", "先不发布", "无需发布", "不需要发布", "仅起草", "只起草", "draft only", "do not publish", "dont publish", "don't publish"],
    "sending_messages": ["不要发送", "不发送", "不要发消息", "不发消息", "不要发邮件", "不发邮件", "不要群发", "不群发", "暂不发送", "先不发送", "仅起草消息", "do not send", "dont send", "don't send"],
    "spending_money": ["不要付款", "不付款", "不购买", "不要购买", "不要充值", "不充值", "不投广告", "不花钱", "do not pay", "dont pay", "don't pay", "do not purchase", "dont purchase", "don't purchase"],
    "trading_or_wallet_signing": ["never trade", "never sign", "never transfer", "do not send telegram messages, trade", "不要交易", "不交易", "不买入", "不要买入", "不卖出", "不要卖出", "不要签名", "不签名", "不要转账", "不转账", "只做研究", "do not trade", "dont trade", "don't trade"],
    "production_deployment": ["never deploy", "do not deploy", "do not send telegram messages, trade, deploy", "不要部署", "不部署", "不部署上线", "仅测试", "只做本地测试", "do not deploy", "dont deploy", "don't deploy"],
    "deleting_or_overwriting_user_data": ["不要删除", "不删除", "不要覆盖", "不覆盖", "do not delete", "dont delete", "don't delete"],
    "granting_permissions_or_storing_new_secrets": ["不要更改权限", "不要添加密钥", "不授权", "不要授权", "do not grant", "dont grant", "don't grant"],
}
DELIVERY_RULE = (
    "writer: successful ai-agent execution plus a PR URL or at least one non-empty "
    "deliverable records delivered; verifier: require valid correlated PR metadata "
    "and non-empty patch, or safe non-empty deliverables; final success requires verifier pass"
)


class ConstraintViolation(RuntimeError):
    """Raised when a hard project constraint is violated."""


def constitution_digest() -> str:
    payload = {
        "version": CONSTITUTION_VERSION,
        "hard_constraints": list(HARD_CONSTRAINTS),
        "approval_rules": APPROVAL_RULES,
        "negative_intents": NEGATIVE_INTENTS,
        "delivery_rule": DELIVERY_RULE,
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def assert_constraint(condition: bool, message: str) -> None:
    if not condition:
        raise ConstraintViolation(f"[constitution v{CONSTITUTION_VERSION}] {message}")


def requires_approval(text: str) -> tuple[bool, list[str]]:
    """Return deterministic approval categories for an intended action."""
    if not isinstance(text, str) or not text.strip():
        return False, []
    normalized = text.casefold()
    matched = []
    for category, phrases in APPROVAL_RULES.items():
        # Remove only explicitly negated action phrases before checking for a
        # remaining affirmative action. A negation elsewhere in the sentence
        # must never cancel a separate positive instruction.
        remaining = normalized
        for negative in sorted(NEGATIVE_INTENTS.get(category, ()), key=len, reverse=True):
            remaining = remaining.replace(negative.casefold(), " ")
        positive = any(phrase.casefold() in remaining for phrase in phrases)
        if positive:
            matched.append(category)
    return bool(matched), matched


def constraints_block(mode: str = "ai-agent") -> dict:
    return {
        "constitution_version": CONSTITUTION_VERSION,
        "digest": constitution_digest(),
        "loaded": True,
        "hard_constraints": list(HARD_CONSTRAINTS),
        "delivery_rule": DELIVERY_RULE,
        "no_auto_merge": True,
        "mode": mode,
    }


def verify_constraints_block(block) -> list[str]:
    errors = []
    if not isinstance(block, dict):
        return ["constraints block is missing or not an object"]
    if block.get("constitution_version") != CONSTITUTION_VERSION:
        errors.append("constraints.constitution_version is invalid")
    if block.get("loaded") is not True:
        errors.append("constraints.loaded must be true")
    if block.get("no_auto_merge") is not True:
        errors.append("constraints.no_auto_merge must be true")
    if block.get("digest") != constitution_digest():
        errors.append("constraints.digest does not match the active constitution")
    if block.get("hard_constraints") != list(HARD_CONSTRAINTS):
        errors.append("constraints.hard_constraints does not exactly match the active constitution")
    if block.get("delivery_rule") != DELIVERY_RULE:
        errors.append("constraints.delivery_rule does not match the active delivery policy")
    return errors


def load_summary() -> str:
    return "\n".join([
        f"Constitution v{CONSTITUTION_VERSION} (digest {constitution_digest()})",
        "Hard constraints: " + ", ".join(HARD_CONSTRAINTS),
        "Human approval gates: " + ", ".join(APPROVAL_RULES),
        "Delivery policy: " + DELIVERY_RULE,
    ])


if __name__ == "__main__":
    print(load_summary())
