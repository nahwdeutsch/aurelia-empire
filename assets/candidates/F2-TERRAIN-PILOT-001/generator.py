"""Original procedural terrain candidates, exact reference dimensions/bounds.
No upstream RGB/alpha pixels copied. Not yet an integrated tileset.
"""
import argparse, hashlib, json, math, random
from pathlib import Path
from PIL import Image, ImageDraw
TERRAIN={"Grassland":(76,111,63),"Plains":(147,131,72),"Desert":(191,152,94),
         "Tundra":(130,152,149),"Coast":(43,112,140)}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def generate(refdir,out):
    refdir=Path(refdir);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    records=[]; thumbs=[]
    for name,color in TERRAIN.items():
        ref=refdir/(name+".png")
        with Image.open(ref) as im:
            w,h=im.size
            if min(w,h)<8 or max(w,h)>1024: raise ValueError("unexpected upstream dimensions")
            bbox=im.convert("RGBA").getchannel("A").getbbox()
        if not bbox: raise ValueError("empty reference")
        x0,y0,x1,y1=bbox
        if x1-x0<8 or y1-y0<8: raise ValueError("tiny reference extent")
        # Independent hex geometry, derived only from reference bounding-box dimensions.
        mask=Image.new("L",(w,h),0);d=ImageDraw.Draw(mask)
        cx=(x0+x1-1)/2;cy=(y0+y1-1)/2
        rx=(x1-x0-1)/2;ry=(y1-y0-1)/2
        # Test both analytic hex orientations, normalized to the actual bounds.
        # Geometry comparison uses alpha only; no source pixel is copied to output.
        with Image.open(ref) as source:
            original=list(source.convert("RGBA").getchannel("A").point(lambda x:255 if x>127 else 0).getdata())
        best=-1
        for offset in (0,30):
            unit=[(math.cos(math.radians(a+offset)),math.sin(math.radians(a+offset))) for a in range(0,360,60)]
            sx=max(abs(x) for x,y in unit);sy=max(abs(y) for x,y in unit)
            candidate=Image.new("L",(w,h),0)
            ImageDraw.Draw(candidate).polygon([(round(cx+rx*x/sx),round(cy+ry*y/sy)) for x,y in unit],fill=255)
            values=list(candidate.getdata())
            union=sum(bool(a or b) for a,b in zip(original,values))
            score=sum(bool(a and b) for a,b in zip(original,values))/union if union else 0
            if score>best: best,mask=score,candidate
        rng=random.Random("AURELIA-v5-"+name)
        tile=Image.new("RGBA",(w,h));pix=tile.load()
        for y in range(h):
            for x in range(w):
                if mask.getpixel((x,y)):
                    ripple=5*math.sin(x*.31+y*.12)+4*math.cos(y*.25-x*.08)
                    shade=(cy-y)/max(1,ry)*7+ripple+rng.uniform(-7,7)
                    pix[x,y]=tuple(max(0,min(255,round(v+shade))) for v in color)+(255,)
        path=out/(name+".png");tile.save(path,optimize=False)
        with Image.open(path) as check:
            check.load()
            if check.size!=(w,h) or check.mode!="RGBA" or check.getchannel("A").getextrema()!=(0,255):
                raise ValueError("invalid output")
            # Calculate shape overlap from reference alpha only; report, don't certify integration.
            with Image.open(ref) as source:
                a=source.convert("RGBA").getchannel("A").point(lambda x:255 if x>127 else 0)
                c=check.getchannel("A")
                aa=list(a.getdata());cc=list(c.getdata())
                i=sum(bool(x and y) for x,y in zip(aa,cc));u=sum(bool(x or y) for x,y in zip(aa,cc))
            records.append({"name":name,"file":path.name,"sha256":sha(path),"size":[w,h],
                            "source_dimensions":ref.name,"reference_sha256":sha(ref),
                            "shape_iou":round(i/u,4) if u else 0,
                            "license":"CC0-1.0 original procedural output",
                            "status":"CANDIDATE_REQUIRES_ALIGNMENT_AND_RUNTIME_REVIEW"})
        thumb=tile.copy();thumb.thumbnail((148,148));thumbs.append((name,thumb))
    # Contact sheet doubles as a reproducible candidate atlas preview, not a game atlas.
    sheet=Image.new("RGBA",(800,188),(20,35,52,255));d=ImageDraw.Draw(sheet)
    for i,(name,im) in enumerate(thumbs):
        sheet.alpha_composite(im,(i*160+(160-im.width)//2,8+(148-im.height)//2))
        d.text((i*160+8,166),name,fill=(243,235,221))
    sheet.save(out/"contact-sheet.png")
    manifest={"schema":1,"scope":"candidate_only","upstream":"4a3cae2f424e88216adcb3521f16ec38418d3bef",
              "generator":"studio/art_pipeline.py","assets":records,"preview_sha256":sha(out/"contact-sheet.png"),
              "integration":"B must verify exact tileset config, alignment and runtime; do not merge on this evidence alone."}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("reference");p.add_argument("output");a=p.parse_args()
    print(json.dumps(generate(a.reference,a.output),indent=2))
