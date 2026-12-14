import unittest

from scripts.select_model import select_model


class ModelSelectionTests(unittest.TestCase):
    def test_software_domain_uses_coder(self):
        self.assertEqual(select_model("software", "Write a report"), "qwen2.5-coder:3b")

    def test_security_domain_uses_coder(self):
        self.assertEqual(select_model("security", "Review a target"), "qwen2.5-coder:3b")

    def test_chinese_code_request_uses_coder_when_domain_is_auto(self):
        self.assertEqual(select_model("auto-detect", "帮我修复这个 APK 的代码"), "qwen2.5-coder:3b")

    def test_general_content_uses_general_model(self):
        self.assertEqual(select_model("content", "写一篇公众号文章"), "qwen2.5:3b")

    def test_crypto_research_uses_general_model(self):
        self.assertEqual(select_model("finance_crypto", "研究 Solana 新币"), "qwen2.5:3b")


if __name__ == "__main__":
    unittest.main()
