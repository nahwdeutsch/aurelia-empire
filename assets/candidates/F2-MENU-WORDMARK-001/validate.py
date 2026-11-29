#!/usr/bin/env python3
"""Validate the candidate SVG and optionally rasterized PNG (Pillow)."""
from pathlib import Path
import xml.etree.ElementTree as ET
import sys
p=Path(__file__).parent
root=ET.parse(p/"wordmark.svg").getroot()
assert root.attrib["width"]=="1024" and root.attrib["height"]=="256"
assert root.attrib["viewBox"]=="0 0 1024 256"
assert len(list(root.iter("{http://www.w3.org/2000/svg}path")))==10
assert not list(root.iter("{http://www.w3.org/2000/svg}rect"))
assert not list(root.iter("{http://www.w3.org/2000/svg}image"))
if len(sys.argv)>1:
    from PIL import Image
    im=Image.open(sys.argv[1]).convert("RGBA")
    assert im.size==(1024,256)
    alpha=im.getchannel("A")
    assert alpha.getextrema()==(0,255)
    l,t,r,b=alpha.getbbox()
    assert l>=24 and t>=24 and r<=1000 and b<=232
    print("PNG dimensions, transparency, safe padding PASS")
print("SVG structure PASS")
