"""End-to-end CLI smoke tests on real multilingual JSON datasets."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestCLISmoke(unittest.TestCase):
    def test_cli_analyze_ask_eval_radar_evolve(self):
        sample_ds = ROOT / "evals" / "datasets" / "work_sprint_zh.json"
        raw = json.loads(sample_ds.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            chat_json = Path(td) / "result.json"
            out_md = Path(td) / "report.md"
            out_json = Path(td) / "report.json"
            chat_json.write_text(json.dumps(raw["chat"], ensure_ascii=False), encoding="utf-8")

            env = dict(__import__("os").environ)
            env["DATA_DIR"] = td
            env["DB_PATH"] = str(Path(td) / "test.sqlite")
            p1 = subprocess.run(
                [sys.executable, "-m", "chatanalyser.cli", "analyze", str(chat_json), "--lang", "zh", "--offline", "--no-embed", "-o", str(out_md), "--json-out", str(out_json)],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(out_md.is_file())
            self.assertIn("v2.4.0", out_md.read_text(encoding="utf-8"))
            meta = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(meta["invalid_citations"], [])
            self.assertEqual(meta["scene"], "work")

            p2 = subprocess.run(
                [sys.executable, "-m", "chatanalyser.cli", "ask", "PR #412 P99", "--file", str(chat_json), "--lang", "zh", "--offline", "--no-embed"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("45ms", p2.stdout)

            p3 = subprocess.run(
                [sys.executable, "-m", "chatanalyser.cli", "eval", "--check-baseline"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("REGRESSION GATE PASSED", p3.stdout)

            p4 = subprocess.run(
                [sys.executable, "-m", "chatanalyser.cli", "radar", "--offline"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("dependencies", p4.stdout)

            if not __import__("os").environ.get("CHATANALYSER_IN_EVOLVE_GATE"):
                p5 = subprocess.run(
                    [sys.executable, "-m", "chatanalyser.cli", "evolve", "--offline", "--max-candidates", "4"],
                    cwd=str(ROOT),
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                evo_res = json.loads(p5.stdout)
                self.assertTrue(evo_res["tests_passed"])
                self.assertTrue(evo_res["eval_gate_passed"])


if __name__ == "__main__":
    unittest.main()
