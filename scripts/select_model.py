#!/usr/bin/env python3
"""Choose a free local Ollama model for a task using deterministic rules."""
from __future__ import annotations

import argparse
import re

CODING_DOMAINS = {"software", "web_mobile", "security"}
CODING_TERMS = re.compile(
    r"code|coding|bug|debug|implement|refactor|apk|electron|reverse engineering|"
    r"逆向|反编译|代码|编程|修复|开发",
    re.IGNORECASE,
)


def select_model(domain: str, goal: str) -> str:
    if domain in CODING_DOMAINS or CODING_TERMS.search(goal):
        return "qwen2.5-coder:3b"
    return "qwen2.5:3b"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="auto-detect")
    parser.add_argument("--goal", required=True)
    args = parser.parse_args()
    print(f"model={select_model(args.domain, args.goal)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
