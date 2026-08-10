import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class AShareSkillRoutingTest(unittest.TestCase):
    def setUp(self):
        self.financial_data = (ROOT / "skills/financial-data.md").read_text(
            encoding="utf-8"
        )
        self.investment_research = (ROOT / "skills/investment-research.md").read_text(
            encoding="utf-8"
        )

    def test_financial_data_documents_local_ashare_commands(self):
        commands = [
            "python3 tools/ashare_data.py search {公司名}",
            "python3 tools/ashare_data.py quote {六位股票代码}",
            "python3 tools/ashare_data.py valuation {六位股票代码}",
            "python3 tools/ashare_data.py financials {六位股票代码}",
        ]

        positions = [self.financial_data.index(command) for command in commands]
        self.assertEqual(positions, sorted(positions))
        self.assertIn(
            "已提供六位股票代码时跳过 `search`", self.financial_data
        )
        self.assertIn("至少一个独立来源", self.financial_data)
        self.assertIn("tools/financial_rigor.py", self.financial_data)
        self.assertIn("命令失败、返回空数据", self.financial_data)
        self.assertIn("最近交易日", self.financial_data)
        self.assertIn("不得用模型训练知识", self.financial_data)

    def test_investment_research_routes_ashares_before_network_research(self):
        local_route = self.investment_research.index(
            "#### A股本地数据路由（必须先执行）"
        )
        network_research = self.investment_research.index(
            "使用 Task 工具启动后台 Agent，从网络收集以下数据"
        )
        self.assertLess(local_route, network_research)

        for command in (
            "python3 tools/ashare_data.py search {公司名}",
            "python3 tools/ashare_data.py quote {六位股票代码}",
            "python3 tools/ashare_data.py valuation {六位股票代码}",
            "python3 tools/ashare_data.py financials {六位股票代码}",
        ):
            self.assertIn(command, self.investment_research)

        self.assertIn(
            "已提供六位股票代码时跳过 `search`", self.investment_research
        )
        self.assertIn("命令失败、返回空数据", self.investment_research)
        self.assertIn("最近交易日", self.investment_research)
        self.assertIn("不得用模型训练知识", self.investment_research)

    def test_generated_codex_skills_include_canonical_workflows_exactly(self):
        pairs = (
            ("financial-data", self.financial_data),
            ("investment-research", self.investment_research),
        )

        for skill_name, canonical in pairs:
            with self.subTest(skill=skill_name):
                generated = (
                    ROOT / "codex-skills" / skill_name / "SKILL.md"
                ).read_text(encoding="utf-8")
                self.assertTrue(generated.endswith(canonical.rstrip() + "\n"))

        result = subprocess.run(
            [sys.executable, "scripts/sync-codex-skills.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
