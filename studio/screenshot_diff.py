"""Compare same-sized, same-scenario actual screenshots; not aesthetic approval."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageChops
def compare(base,candidate,out,threshold=0.01):
    with Image.open(base) as b, Image.open(candidate) as c:
        b=b.convert("RGB");c=c.convert("RGB")
        if b.size!=c.size: raise ValueError("dimensions differ; do not rescale golden evidence")
        diff=ImageChops.difference(b,c)
        pixels=list(diff.getdata())
        changed=sum(max(p)>8 for p in pixels)
        fraction=changed/len(pixels)
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        diff.save(out/"diff.png")
        result={"width":b.width,"height":b.height,"changed_fraction":fraction,
                "threshold":threshold,"within_threshold":fraction<=threshold,
                "scope":"pixel difference only; semantic/aesthetic review required"}
        (out/"diff.json").write_text(json.dumps(result,indent=2)+"\n")
        return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("baseline");p.add_argument("candidate");p.add_argument("output")
    p.add_argument("--threshold",type=float,default=.01);a=p.parse_args()
    if not 0<=a.threshold<=1: p.error("threshold must be 0..1")
    print(json.dumps(compare(a.baseline,a.candidate,a.output,a.threshold)))
