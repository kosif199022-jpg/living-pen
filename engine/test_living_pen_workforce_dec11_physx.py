import json
import os
from pathlib import Path
import tempfile
import unittest

from living_pen import workforce_dec11_physx as physx, workforce_proof


class PhysxProbeTest(unittest.TestCase):
    def test_registered_opt_in(self):
        inv = workforce_proof.inventory()
        entry = next(r for r in inv["entries"] if r["name"] == "PhysX")
        self.assertEqual(inv["candidate_count"], 173)
        self.assertEqual(entry["verification"], "probe_available")
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                physx.geometry("PhysX", Path(root), None)

    def test_rejects_faked_or_malformed_samples(self):
        free_fall = [[-3 + i/30, 3.5 - 9.81*i*(i+1)/(2*60**2)] for i in range(145)]
        def payload(rows):
            return json.dumps({"version": "5.12.0", "points": rows}).encode()
        with self.assertRaisesRegex(ValueError, "contact bounds mismatch"):
            physx.validate(payload(free_fall))
        with self.assertRaisesRegex(ValueError, "145"):
            physx.validate(payload(free_fall[:3]))
        planted = [row if i < 48 else [row[0], .3] for i, row in enumerate(free_fall)]
        with self.assertRaisesRegex(ValueError, "two measured"):
            physx.validate(payload(planted))
        free_fall[4][1] = float("nan")
        with self.assertRaisesRegex(ValueError, "coordinate"):
            physx.validate(payload(free_fall))

    @unittest.skipUnless(os.environ.get("LP_PHYSX_PROFILE"), "requires pinned PhysX WASM files")
    def test_physx_bounces_reach_native_pen_artifact(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out"
            report = workforce_proof.qualify(
                ["PhysX"], out=target, approved=True,
                extension_profiles=os.environ["LP_PHYSX_PROFILE"],
            )
            row = next(r for r in report["entries"] if r["name"] == "PhysX")
            self.assertEqual(row["verification"], "verified_png", row)
            self.assertFalse(row["fallback"])
            self.assertEqual(row["contacts"], [48, 127])
            self.assertEqual(row["points"], 145)
            with Image.open(target / row["artifact"]) as image:
                self.assertEqual(image.size, (256, 256))
                image.load()
                self.assertGreater(len(image.getcolors()), 1)
