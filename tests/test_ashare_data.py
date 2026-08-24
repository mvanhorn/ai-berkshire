import contextlib
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import ashare_data


def tencent_quote_payload(timestamp="20260823150003"):
    fields = [""] * 50
    fields[0] = "1"
    fields[1] = "招商银行"
    fields[2] = "600036"
    fields[3] = "41.25"
    fields[4] = "40.90"
    fields[5] = "41.00"
    fields[6] = "123456"
    fields[7] = "65432"
    fields[8] = "58024"
    fields[30] = timestamp
    fields[31] = "0.35"
    fields[32] = "0.86"
    fields[33] = "41.60"
    fields[34] = "40.80"
    fields[37] = "508123.45"
    fields[38] = "0.48"
    fields[39] = "6.85"
    fields[44] = "7812.34"
    fields[45] = "10384.56"
    fields[46] = "0.92"
    fields[47] = "44.99"
    fields[48] = "36.81"
    return f'v_sh600036="{"~".join(fields)}";'


class TencentQuoteParsingTests(unittest.TestCase):
    def test_parser_exposes_market_observation_timestamp(self):
        quote = ashare_data._parse_qq_quote(tencent_quote_payload())

        self.assertEqual(quote["observed_at"], "2026-08-23 15:00:03")

    def test_parser_rejects_missing_or_malformed_quote_data(self):
        malformed_payloads = (
            "v_sh600036=\"\";",
            tencent_quote_payload(timestamp="not-a-timestamp"),
            tencent_quote_payload().replace("~41.25~", "~not-a-price~", 1),
        )

        for payload in malformed_payloads:
            with self.subTest(payload=payload):
                self.assertEqual(ashare_data._parse_qq_quote(payload), {})


class QuoteCommandTests(unittest.TestCase):
    def run_command(self, command, payload):
        output = io.StringIO()
        with mock.patch.object(ashare_data, "_curl", return_value=payload):
            with contextlib.redirect_stdout(output):
                status = command("600036")
        return status, output.getvalue()

    def test_quote_output_includes_observation_timestamp(self):
        status, output = self.run_command(
            ashare_data.cmd_quote, tencent_quote_payload()
        )

        self.assertEqual(status, 0)
        self.assertIn("行情时间:     2026-08-23 15:00:03 (Asia/Shanghai)", output)
        self.assertIn("当前价:     41.25", output)

    def test_valuation_output_includes_observation_timestamp(self):
        status, output = self.run_command(
            ashare_data.cmd_valuation, tencent_quote_payload()
        )

        self.assertEqual(status, 0)
        self.assertIn("行情时间:     2026-08-23 15:00:03 (Asia/Shanghai)", output)

    def test_quote_and_valuation_fail_for_unusable_payloads(self):
        for command in (ashare_data.cmd_quote, ashare_data.cmd_valuation):
            with self.subTest(command=command.__name__):
                status, output = self.run_command(command, 'v_sh600036="";')
                self.assertNotEqual(status, 0)
                self.assertIn("未找到或行情数据无效", output)

    def test_main_propagates_quote_failure_status(self):
        with mock.patch.object(sys, "argv", ["ashare_data.py", "quote", "600036"]):
            with mock.patch.object(ashare_data, "_curl", return_value='v_sh600036="";'):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertNotEqual(ashare_data.main(), 0)


class GeneratedWorkflowTests(unittest.TestCase):
    def test_investment_research_routes_ashares_through_local_price_tool(self):
        for relative_path in (
            "skills/investment-research.md",
            "codex-skills/investment-research/SKILL.md",
        ):
            with self.subTest(path=relative_path):
                text = (ROOT / relative_path).read_text(encoding="utf-8")
                self.assertIn("ashare_data.py search", text)
                self.assertIn("ashare_data.py quote", text)
                self.assertIn("ashare_data.py valuation", text)
                self.assertIn("行情时间", text)
                self.assertIn("数据缺口", text)

    def test_financial_data_documents_quote_source_and_independent_check(self):
        for relative_path in (
            "skills/financial-data.md",
            "codex-skills/financial-data/SKILL.md",
        ):
            with self.subTest(path=relative_path):
                text = (ROOT / relative_path).read_text(encoding="utf-8")
                self.assertIn("ashare_data.py quote", text)
                self.assertIn("ashare_data.py valuation", text)
                self.assertIn("腾讯", text)
                self.assertIn("东方财富", text)
                self.assertIn("巨潮资讯", text)

    def test_generated_codex_skills_are_synchronized(self):
        result = subprocess.run(
            [sys.executable, "scripts/sync-codex-skills.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
