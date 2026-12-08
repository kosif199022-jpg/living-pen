import json
import math
from pathlib import Path
import tempfile
import unittest
from living_pen import workforce_dec8_cindy as cindy, workforce_dec8_pencil as pencil, workforce_proof as proof

class Dec8(unittest.TestCase):
    def test_pencil_offline_contract(self):
        xy=[[0,0]]
        for i in range(36):
            a=math.radians(31*i)
            x,y=xy[-1]
            xy.append([x+(3+i*.5)*math.sin(a),y+(3+i*.5)*math.cos(a)])
        report={"points":xy,"coffee":"1.8.0-c","errors":[]}
        self.assertEqual(len(pencil.validate(report)),37)
        xy[-1][1]+=.025
        with self.assertRaises(ValueError):pencil.validate(report)
    def test_cindy_numeric_oracle(self):
        pts=[]
        for i in range(49):
            t=i/48;u=1-t
            xy=[u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(*cindy.CONTROL)]
            pts.append({"ctype":"list","value":[{"ctype":"number","value":{"real":v,"imag":0}} for v in xy]})
        data={"ctype":"list","value":pts}
        self.assertEqual(cindy.verify(json.dumps(data))[24],[.51875,.36375])
        pts[12]["value"][0]["value"]["real"]+=.001
        with self.assertRaises(ValueError):cindy.verify(json.dumps(data))
    def test_profile_missing_or_tampered(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(FileNotFoundError):pencil.geometry("Pencil Code",p,p)
            f=p/"dec8-cindy";f.mkdir();(f/"Cindy.js").write_text("throw Error('must not be executed')")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):cindy.geometry("CindyScript",p,p)
    def test_inventory_routes(self):
        for name in ("CindyScript","DXOpal","Pencil Code"):
            self.assertIn(name,proof.PROBES)
            self.assertIn(name,proof.DEC8_STROKES)
        self.assertEqual(proof.inventory()["candidate_count"],173)

if __name__=="__main__":unittest.main()
