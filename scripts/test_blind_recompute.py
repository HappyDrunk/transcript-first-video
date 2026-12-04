#!/usr/bin/env python3
"""Check the published blind results and the recompute CLI's exit codes."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evals" / "results" / "blind"
SCRIPT = EVIDENCE / "recompute.py"


def run_recompute(*args):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


def snapshot():
    return {
        path.relative_to(EVIDENCE): path.read_bytes() if path.is_file() else None
        for path in EVIDENCE.rglob("*")
    }


class BlindRecomputeTests(unittest.TestCase):
    def test_published_results_are_stable_and_read_only(self):
        before = snapshot()
        checked = run_recompute("--check")
        self.assertEqual(checked.returncode, 0, checked.stderr)

        report = run_recompute("--json")
        self.assertEqual(report.returncode, 0, report.stderr)
        result = json.loads(report.stdout)
        self.assertEqual(report.stdout, json.dumps(result, sort_keys=True, indent=2) + "\n")
        self.assertEqual(result["overall"], {
            "wins": 3, "ties": 1, "losses": 3, "pairs": 7,
            "skill_errors": 2, "bare_errors": 2,
            "skill_visual_miss": 17, "bare_visual_miss": 22, "q2_refused": 7,
        })
        self.assertEqual(result["ocr_active"], {
            "wins": 2, "ties": 0, "losses": 0, "pairs": 2,
            "skill_errors": 1, "bare_errors": 0,
            "skill_visual_miss": 2, "bare_visual_miss": 13, "q2_refused": 2,
        })
        self.assertEqual(result["ocr_active_pairs"], ["U01", "U02"])
        self.assertEqual(result["transcript_or_fallback"], {
            "wins": 1, "ties": 1, "losses": 3, "pairs": 5,
            "skill_errors": 1, "bare_errors": 2,
            "skill_visual_miss": 15, "bare_visual_miss": 9, "q2_refused": 5,
        })
        self.assertEqual(snapshot(), before)

    def test_changed_verdict_fails_published_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            evidence = Path(tmp) / "blind"
            shutil.copytree(EVIDENCE, evidence)
            report = min(evidence.glob("pairs/*/eval_report.md"))
            marker = "@@RESULT@@"
            body, payload = report.read_text(encoding="utf-8").split(marker)
            verdict = json.loads(payload)
            verdict["overall"] = "A胜" if verdict["overall"] == "平局" else "平局"
            report.write_text(f"{body}{marker} {json.dumps(verdict)}\n", encoding="utf-8", newline="\n")

            checked = run_recompute("--root", str(evidence), "--check")
            self.assertEqual(checked.returncode, 1, checked.stdout + checked.stderr)
            self.assertIn("overall.ties: expected", checked.stderr)

    def test_missing_note_is_invalid_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            evidence = Path(tmp) / "blind"
            shutil.copytree(EVIDENCE, evidence)
            next(evidence.glob("pairs/*/note_A.md")).unlink()

            checked = run_recompute("--root", str(evidence), "--check")
            self.assertEqual(checked.returncode, 2, checked.stdout + checked.stderr)
            self.assertIn("note_A.md", checked.stderr)


if __name__ == "__main__":
    unittest.main()
