import sys, numpy as np, potrace
from PIL import Image, ImageFilter
src, outdir = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('L').crop((120, 215, 620, 600))
S = 4
im = im.resize((im.width*S, im.height*S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
a = np.array(im)
bm = potrace.Bitmap(a < 128)
path = bm.trace(turdsize=40, alphamax=1.0, opticurve=True, opttolerance=0.2)

def d_of(curve):
    p = curve.start_point
    out = [f"M{p.x/S:.2f} {p.y/S:.2f}"]
    for seg in curve.segments:
        if seg.is_corner:
            out.append(f"L{seg.c.x/S:.2f} {seg.c.y/S:.2f}L{seg.end_point.x/S:.2f} {seg.end_point.y/S:.2f}")
        else:
            out.append(f"C{seg.c1.x/S:.2f} {seg.c1.y/S:.2f} {seg.c2.x/S:.2f} {seg.c2.y/S:.2f} {seg.end_point.x/S:.2f} {seg.end_point.y/S:.2f}")
    return "".join(out) + "Z"

# split curves into mark (above text) vs wordmark by bbox
mark, word = [], []
for c in path:
    ys = [c.start_point.y] + [s.end_point.y for s in c.segments]
    xs = [c.start_point.x] + [s.end_point.x for s in c.segments]
    if (max(xs)-min(xs))/S > 480 or (max(ys)-min(ys))/S > 360: continue
    (word if min(ys)/S > 300 else mark).append(d_of(c))
def bbox(ds):
    import re
    nums = [float(n) for d in ds for n in re.findall(r'-?\d+\.?\d*', d)]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)
def svg(ds, pad=4):
    x0,y0,x1,y1 = bbox(ds)
    vb = f"{x0-pad:.1f} {y0-pad:.1f} {x1-x0+2*pad:.1f} {y1-y0+2*pad:.1f}"
    return vb, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="Redtail Works"><path fill="currentColor" fill-rule="evenodd" d="{"".join(ds)}"/></svg>\n'
vb, s = svg(mark); open(f"{outdir}/logo-mark.svg","w").write(s); print("mark", vb, len(mark), "curves")
vb, s = svg(mark+word); open(f"{outdir}/brand/logo-full.svg","w").write(s); print("full", vb)
vb, s = svg(word); open(f"{outdir}/brand/wordmark.svg","w").write(s); print("word", vb, len(word))
