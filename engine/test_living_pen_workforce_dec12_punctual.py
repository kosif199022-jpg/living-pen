import unittest
from PIL import Image, ImageDraw

from living_pen import workforce_dec12_punctual as punctual
from living_pen.workforce_proof import inventory


class PunctualProofTest(unittest.TestCase):
    def test_registered_once(self):
        rows = [r for r in inventory()["entries"] if r["name"] == "Punctual"]
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["registered_probe"])

    def test_proof_rejects_empty_wrong_color_and_off_center(self):
        pic = Image.new("RGB", (256, 256))
        with self.assertRaisesRegex(ValueError, "area"):
            punctual.trace(pic)
        ink = ImageDraw.Draw(pic)
        for x,y,rgb in punctual.CIRCLES:
            for py in range(int(y)-28,int(y)+29):
                for px in range(int(x)-28,int(x)+29):
                    if (px-x)**2+(py-y)**2 <= 26.8**2:
                        pic.putpixel((px,py),rgb)
        paths, metrics = punctual.trace(pic)
        self.assertEqual([len(p) for p in paths], [65,65,65])
        self.assertTrue(all(p[0]==p[-1] for p in paths))
        self.assertEqual(len(metrics), 3)
        pic.paste((0,0,0), (0, 0, 112, 145))
        ink.ellipse((44,89,96,141),fill=punctual.CIRCLES[0][2])
        with self.assertRaisesRegex(ValueError, "contour"):
            punctual.trace(pic)
