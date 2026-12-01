"""Verify exam-index.js against data/ and exams/ images; crop 8 random citations to exams_verify/ (scratch dir arg).

Usage: python verify_exam_index.py <repo_dir> <out_dir>
"""
import json, os, random, sys, gzip
from PIL import Image
repo, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
s = open(os.path.join(repo, "exam-index.js"), encoding="utf-8").read()
assert s.startswith("window.EXAM_INDEX=") and s.endswith(";")
I = json.loads(s[len("window.EXAM_INDEX="):-1])
B = json.load(open(os.path.join(repo, "data", "badge_links.json"), encoding="utf-8"))
n = len(I["occ"])
assert all(k in B for k in I["rows"])
assert all(0 <= i < n for v in list(I["rows"].values()) + list(I["std"].values()) for i in v)
assert all(o["e"] in I["exams"] for o in I["occ"])
missing = []
for o in I["occ"]:
    src = I["exams"][o["e"]]["s"]
    pgs = set()
    for r in (o.get("qg"), o.get("sg")):
        if r: pgs.update(range(r[0], r[1] + 1))
    if "cp" in o: pgs.add(o["cp"])
    for p in pgs:
        if not os.path.exists(os.path.join(repo, "exams", src, f"{p}.webp")): missing.append((src, p))
bad_cr = [o for o in I["occ"] if "cr" in o and not all(0 <= v <= 1 for v in o["cr"])]
print("rows", len(I["rows"]), "occ", n, "std sids", len(I["std"]), "missing", len(set(missing)), "bad cr", len(bad_cr))
print("occ with cr", sum(1 for o in I["occ"] if "cr" in o), "js bytes", len(s.encode()), "gz", len(gzip.compress(s.encode())))
random.seed(11)
pick = random.sample([i for i, o in enumerate(I["occ"]) if "cr" in o], 8)
for i in pick:
    o = I["occ"][i]; src = I["exams"][o["e"]]["s"]
    im = Image.open(os.path.join(repo, "exams", src, f"{o['cp']}.webp")); W, H = im.size
    x0, y0, x1, y1 = o["cr"]
    im.crop((max(0, int(x0 * W) - 15), max(0, int(y0 * H) - 15), min(W, int(x1 * W) + 15), min(H, int(y1 * H) + 15))).save(os.path.join(out, f"crop_{i}.png"))
    print(i, o["e"], o["sid"], o["sec"], o["cp"])
sizes = sorted(((os.path.getsize(os.path.join(d, f)), os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(repo, "exams")) for f in fs), reverse=True)
tot = sum(x for x, _ in sizes); print("files", len(sizes), "total MB", tot / 1e6, "avg KB", tot / len(sizes) / 1024)
for x, p in sizes[:5]: print(x // 1024, p[len(repo):])
