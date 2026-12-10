import tempfile
import unittest
from pathlib import Path

from living_pen import workforce_dec09_nodebox as nodebox, workforce_proof


class NodeboxProbeTests(unittest.TestCase):
    def test_catalog_registers_nodebox(self):
        row = next(x for x in workforce_proof.inventory()["entries"] if x["name"] == "NodeBox")
        self.assertEqual(row["verification"], "probe_available")

    def test_oracle_rejects_bad_point_and_wrong_length(self):
        def bernstein(i):
            t=i/32
            v=[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3]
            return tuple(sum(p[a]*m for p,m in zip(nodebox.CONTROL,v)) for a in (0,1))
        rows=[" ".join(map(str,bernstein(i))) for i in range(33)]
        self.assertEqual(len(nodebox.validate(("\n".join(rows)+"\n").encode())),33)
        for bad in (rows[:32], ["nan 0.74"]+rows[1:], ["0.10 0.74"]+rows[1:]):
            with self.assertRaises(ValueError):
                nodebox.validate(("\n".join(bad)+"\n").encode())

    def test_classes_reject_extra_files_and_symlinks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"Probe.class").write_bytes(b"fixture")
            original=nodebox.class_digest(root)
            (root/"Probe.class").write_bytes(b"changed")
            self.assertNotEqual(nodebox.class_digest(root),original)
            (root/"Other.class").symlink_to(root/"Probe.class")
            with self.assertRaisesRegex(ValueError,"symlink"):
                nodebox.class_digest(root)
