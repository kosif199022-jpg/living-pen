"""Deterministic raster and guard tests for the offline DXOpal probe."""
import base64
import json
from pathlib import Path
import tempfile
import unittest

from living_pen import workforce_dec8_dxopal as dx

def fixture():
    data = bytearray(bytes((0, 0, 0, 255)) * (224*144))
    for i in range(17):
        x = 12 + i*12
        y = 48 + (3*(i-8)**2)//4 + i%3
        for row in range(y-1, y+2):
            for col in range(x-1, x+2):
                p = (row*224 + col)*4
                data[p:p+4] = bytes((255, 0, 0, 255))
    return dict(version="1.6.0", chromium="131.0.6778.0", w=224, h=144,
                rgba=base64.b64encode(data).decode("ascii"), errors=[])

def raw(doc):
    return json.dumps(doc).encode()

class TestDXOpalProbe(unittest.TestCase):
    def test_checks_entire_raster_and_returns_native_centers(self):
        points, count, digest, browser = dx.validate(raw(fixture()))
        self.assertEqual(len(points),17)
        self.assertEqual(count,153)
        self.assertEqual(points[0],[round(12/223,8),round(96/143,8)])
        self.assertEqual(browser,"131.0.6778.0")
        self.assertEqual(digest,"0dc97d9e379530fae2c43e120d6534e7d083300d20ddcae3c647e8e5c0864810")

    def test_rejects_tampered_far_background(self):
        doc=fixture()
        pixels=bytearray(base64.b64decode(doc["rgba"]))
        pixels[-4:]=b"\xff\0\0\xff"
        doc["rgba"]=base64.b64encode(pixels).decode()
        with self.assertRaisesRegex(ValueError,"background oracle"):
            dx.validate(raw(doc))

    def test_rejects_error_report_or_missing_engine(self):
        with self.assertRaisesRegex(ValueError,"mismatch"):
            dx.validate(raw({**fixture(),"errors":["runtime failure"]}))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(FileNotFoundError,"dxopal.min.js"):
                dx.geometry("DXOpal",Path(d),Path(d))

    def test_rejects_substituted_engine_before_launch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"dec8-dxopal"
            p.mkdir()
            (p/"dxopal.min.js").write_text("console.log('not the runtime')")
            with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
                dx.geometry("DXOpal",Path(d),Path(d))

if __name__=="__main__":
    unittest.main()
