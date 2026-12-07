import json
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).resolve().with_name("rose.py")


class DirectorCliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ENTRY), "direct", *args], capture_output=True, text=True,
                              encoding="utf-8", timeout=10)

    def test_help_no_missing_import(self):
        proc = self.run_cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--seconds", proc.stdout)

    def test_arabic_and_requested_settings(self):
        proc = self.run_cli("مشهد مطر هادي", "--kind", "landscape", "--seconds", "10",
                            "--styles", "ألوان مائية+حبر")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(r["brief"], "مشهد مطر هادي")
        self.assertEqual(r["result_type"], "plan_only")
        self.assertEqual(r["requested_duration_seconds"], 10)
        self.assertEqual(r["requested_styles"], ["ألوان مائية", "حبر"])
        self.assertTrue(r["image_prompt"] and r["rules_applied"])
        self.assertTrue(any(x["option"] == "style" for x in r["overrides"]))

    def test_wrong_duration_and_empty_styles_fail(self):
        for args in (("--seconds","nan"),("--seconds","0"),("--styles","still+"),("--seconds","601")):
            with self.subTest(args=args):
                out = self.run_cli("render a shot", *args)
                self.assertEqual(out.returncode, 2)
                self.assertEqual(out.stdout, "")
                self.assertNotIn("Traceback",out.stderr)

    def test_blank_brief_fails(self):
        self.assertEqual(self.run_cli("  ").returncode,2)
