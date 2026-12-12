import json
import os
from pathlib import Path
import tempfile
import unittest

from living_pen import workforce_dec11_libfive as libfive, workforce_proof


class LibfiveProbeTest(unittest.TestCase):
    def test_registered_opt_in(self):
        inventory = workforce_proof.inventory()
        self.assertEqual(inventory["candidate_count"], 173)
        entry = next(row for row in inventory["entries"] if row["name"] == "libfive")
        self.assertEqual(entry["verification"], "probe_available")
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                libfive.geometry("libfive", Path(folder), None)

    def test_rejects_empty_or_degenerate_geometry(self):
        with self.assertRaisesRegex(ValueError, "eight"):
            libfive.validate(b"[]")
        fake = [[[0.1, 0.1]] * 20] * 8
        with self.assertRaisesRegex(ValueError, "degenerate"):
            libfive.validate(json.dumps(fake).encode())

    def test_rejects_unreviewed_profile_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "unreviewed.so"
            path.write_bytes(b"not the pinned shared library")
            with self.assertRaisesRegex(ValueError, "reviewed build"):
                libfive._pinned_bytes(path, libfive.LIB_SHA256, 4096)

    @unittest.skipUnless(os.environ.get("LP_LIBFIVE_PROFILE"), "requires pinned libfive profile")
    def test_real_implicit_contours_reach_pen_renderer(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "proof"
            report = workforce_proof.qualify(
                ["libfive"], out=out, approved=True,
                extension_profiles=os.environ["LP_LIBFIVE_PROFILE"],
            )
            row = next(r for r in report["entries"] if r["name"] == "libfive")
            self.assertEqual(row["verification"], "verified_png", row)
            self.assertFalse(row["fallback"])
            self.assertEqual(row["contours"], 8)
            with Image.open(out / row["artifact"]) as reopened:
                reopened.load()
                self.assertEqual(reopened.size, (256, 256))
                self.assertGreater(len(reopened.getcolors()), 2)
