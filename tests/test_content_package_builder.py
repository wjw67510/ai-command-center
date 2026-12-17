import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "content_package_builder.py"
SPEC = importlib.util.spec_from_file_location("content_package_builder", SCRIPT)
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def valid_package():
    return {
        "title": "把复杂问题讲清楚",
        "summary": "先核实资料，再把结论讲清楚。",
        "article": "第一句说明问题并交代背景。第二句给出关键证据与出处！第三句解释原因以及影响？第四句提出可执行的建议。第一句说明问题并交代背景。第二句给出关键证据与出处！第三句解释原因以及影响？第四句提出可执行的建议。",
        "sources": [{"id": "S1", "title": "公开资料", "url": "https://example.org/report"}],
        "claims": [{"text": "示例事实需要核实", "source_ids": ["S1"]}],
    }


class ContentPackageBuilderTests(unittest.TestCase):
    def test_accepts_grounded_draft_and_preserves_source_links(self):
        data = valid_package()
        self.assertEqual(BUILDER.validate_package(data), [])
        output = BUILDER.build_markdown(data)
        self.assertIn("[S1] [公开资料](https://example.org/report)", output)
        self.assertIn("今日头条长文草稿", output)
        self.assertIn("抖音短视频提炼草稿", output)
        self.assertIn("1. 第一句说明问题并交代背景。", output)
        self.assertIn("3. 第三句解释原因以及影响？", output)
        self.assertNotIn("4. 第四句提出建议。", output)
        self.assertIn("不是完整口播稿", output)
        self.assertIn("发布需另行获得用户明确授权", output)

    def test_douyin_outline_uses_verbatim_first_three_sentences(self):
        article = "第一条事实需要保留。第二条事实也需要保留！第三条事实同样需要保留？第四条事实不应出现。"
        self.assertEqual(
            BUILDER.build_douyin_outline(article),
            ["第一条事实需要保留。", "第二条事实也需要保留！", "第三条事实同样需要保留？"],
        )

    def test_rejects_claim_without_source(self):
        data = valid_package()
        data["claims"][0]["source_ids"] = []
        self.assertIn("claim_without_sources:0", BUILDER.validate_package(data))

    def test_rejects_unknown_source_reference(self):
        data = valid_package()
        data["claims"][0]["source_ids"] = ["MISSING"]
        self.assertIn("claim_unknown_source:0:MISSING", BUILDER.validate_package(data))

    def test_rejects_non_https_or_missing_source(self):
        data = valid_package()
        data["sources"][0]["url"] = "http://example.org"
        self.assertIn("source_must_be_https:S1", BUILDER.validate_package(data))

    def test_rejects_short_or_incomplete_article(self):
        data = valid_package()
        data["article"] = "太短"
        self.assertIn("article_too_short_min_80_chars", BUILDER.validate_package(data))


if __name__ == "__main__":
    unittest.main()
