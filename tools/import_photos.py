"""Turn folders of finished photos into web images and data/sets.js.

Usage:  python tools/import_photos.py
Edit SETS / FEATURED below to add a gallery, then run again.
Writes assets/img/full/*.jpg (2048px long edge) and assets/img/thumb/*.jpg (900px),
with all EXIF/GPS metadata removed. Existing outputs are reused.
"""
import hashlib, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = None
SRC = r"C:\Users\agadd\OneDrive\Desktop\FinishedPhotos"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL, THUMB = 2048, 900

# slug, folder, title, place, blurb, cover file (None = first)
SETS = [
    ("birds-of-bad-decisions", "Birds of Bad Decisions", "Birds of Bad Decisions", "Live music", "", "_IMG2501.jpg"),
    ("urban-mcminnville", "Urban Album - McMinville, OR", "Urban Album", "McMinnville, OR", "", "IMGP1120.jpg"),
    ("wildlife", "Wildlife", "Wildlife", "Oregon", "", "_IMG26005.jpg"),
    ("nature", "nature", "Nature", "Oregon", "", "IMGP1073.jpg"),
    ("pets", "pets", "Pets", "", "", "IMGP1354.jpg"),
    ("black-and-white", "B&W", "Black & White", "", "", "IMGP1869.jpg"),
]
FEATURED = "Sample Portfolio"   # carousel source
SKIP = re.compile(r" - Copy\.", re.I)


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s


def load(path):
    if path.lower().endswith(".jxl"):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "x.png")
            subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", out], check=True)
            im = Image.open(out); im.load()
            return im.convert("RGB"), None, None
    im = Image.open(path)
    taken = None
    try:
        exif = im.getexif()
        taken = exif.get_ifd(0x8769).get(36867) or exif.get(306)
    except Exception:
        pass
    icc = im.info.get("icc_profile")
    im = ImageOps.exif_transpose(im).convert("RGB")
    return im, icc, taken


def process(job):
    src, key = job
    full = os.path.join(ROOT, "assets", "img", "full", key + ".jpg")
    thumb = os.path.join(ROOT, "assets", "img", "thumb", key + ".jpg")
    im, icc, taken = load(src)
    w, h = im.size
    if not (os.path.exists(full) and os.path.exists(thumb)):
        for out, edge, q in ((full, FULL, 84), (thumb, THUMB, 80)):
            c = im.copy(); c.thumbnail((edge, edge), Image.LANCZOS)
            kw = dict(quality=q, progressive=True, optimize=True)
            if icc: kw["icc_profile"] = icc
            c.save(out, "JPEG", **kw)   # no exif= -> metadata stripped
    fw, fh = Image.open(full).size
    m = re.search(r"(20[12]\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}\.jxl$", os.path.basename(src), re.I)
    date = None
    if taken:
        date = str(taken)[:7].replace(":", "-")
    elif m:
        date = f"{m.group(1)}-{m.group(2)}"
    return key, fw, fh, date


def main():
    for d in ("full", "thumb"):
        os.makedirs(os.path.join(ROOT, "assets", "img", d), exist_ok=True)
    keys = {}      # (basename, size) -> key
    used = set()

    def key_for(path):
        base = os.path.splitext(os.path.basename(path))[0]
        digest = hashlib.md5(open(path, "rb").read(1 << 20)).hexdigest()[:6]
        ident = (base, os.path.getsize(path), digest)
        if ident in keys:
            return keys[ident]
        k = slugify(base) or "photo"
        while k in used:
            k = slugify(base) + "-" + digest
        used.add(k); keys[ident] = k
        return k

    def files(folder):
        d = os.path.join(SRC, folder)
        out = []
        names = os.listdir(d)
        jpg_bases = {os.path.splitext(f)[0].lower() for f in names if f.lower().endswith((".jpg", ".jpeg"))}
        for f in sorted(names):
            if f.lower().endswith(".jxl") and os.path.splitext(f)[0].lower() in jpg_bases:
                continue  # same photo already exported as JPEG
            p = os.path.join(d, f)
            if os.path.isfile(p) and f.lower().endswith((".jpg", ".jpeg", ".jxl")) and not SKIP.search(f):
                out.append(p)
        return out

    plan = [(slug, [(p, key_for(p)) for p in files(folder)]) for slug, folder, *_ in SETS]
    feat = [(p, key_for(p)) for p in files(FEATURED)]
    jobs = {k: p for _, items in plan for p, k in items}
    jobs.update({k: p for p, k in feat})
    with ProcessPoolExecutor() as ex:
        info = {k: (w, h, d) for k, w, h, d in ex.map(process, [(p, k) for k, p in jobs.items()])}

    def photo(k):
        w, h, _ = info[k]
        return {"src": f"assets/img/full/{k}.jpg", "thumb": f"assets/img/thumb/{k}.jpg", "w": w, "h": h}

    sets = []
    order = []
    for (slug, folder, title, place, blurb, cover), (_, items) in zip(SETS, plan):
        ks = [k for _, k in items]
        dates = sorted(d for d in (info[k][2] for k in ks) if d)
        ck = slugify(os.path.splitext(cover)[0]) if cover else ks[0]
        sets.append({"slug": slug, "title": title, "date": dates[-1] if dates else "",
                     "place": place, "blurb": blurb,
                     "cover": f"assets/img/thumb/{ck}.jpg",
                     "photos": [photo(k) for k in ks]})
    sets.sort(key=lambda x: x["date"], reverse=True)
    featured = [photo(k) for _, k in feat]
    with open(os.path.join(ROOT, "data", "sets.js"), "w", encoding="utf-8") as f:
        f.write("// Generated by tools/import_photos.py. Edit titles there, or here by hand.\n")
        f.write("window.SETS = " + json.dumps(sets, indent=2, ensure_ascii=False) + ";\n\n")
        f.write("// Photos for the home page carousel (Sample Portfolio).\n")
        f.write("window.FEATURED = " + json.dumps(featured, indent=2) + ";\n")
    print(len(jobs), "images;", ", ".join(f"{s['title']} {len(s['photos'])}" for s in sets), f"; featured {len(featured)}")


if __name__ == "__main__":
    main()
