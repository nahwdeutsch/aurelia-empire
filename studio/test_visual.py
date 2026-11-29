import tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
from studio.art_pipeline import TERRAIN,generate
from studio.screenshot_diff import compare
class Visual(unittest.TestCase):
    def test_art_determinism(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);r=p/"ref";r.mkdir()
            for name in TERRAIN:
                im=Image.new("RGBA",(64,48));ImageDraw.Draw(im).polygon([(0,24),(16,0),(48,0),(63,24),(48,47),(16,47)],fill="white")
                im.save(r/(name+".png"))
            a=generate(r,p/"one");b=generate(r,p/"two")
            self.assertEqual(a,b);self.assertEqual(len(a["assets"]),5)
            self.assertTrue(all(x["size"]==[64,48] for x in a["assets"]))
            self.assertEqual(len({x["sha256"] for x in a["assets"]}),5)
    def test_diff(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);a=p/"a.png";b=p/"b.png"
            Image.new("RGB",(20,20),"red").save(a);Image.new("RGB",(20,20),"red").save(b)
            self.assertEqual(compare(a,b,p/"out")["changed_fraction"],0)
            Image.new("RGB",(20,20),"blue").save(b)
            self.assertEqual(compare(a,b,p/"out")["changed_fraction"],1)
            Image.new("RGB",(21,20),"blue").save(b)
            with self.assertRaises(ValueError): compare(a,b,p/"out")
if __name__=="__main__":unittest.main()
