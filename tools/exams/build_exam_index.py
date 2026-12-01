"""Build the exam-occurrence index for the static site.

Reads  (scratch dir, arg 1): exams_all.json, occurrences.json, badge_links.json
Writes (repo root, arg 2):
  exam-index.js                    window.EXAM_INDEX=<minified json>;
  data/exam-index.pretty.json      same object, indented
  data/exams_all.json, data/occurrences.json, data/badge_links.json
                                   copies of the inputs, absolute PDF paths replaced by source keys
  data/sources.json                source key -> file name / project-relative path
  data/exam-pages.json             {source key: [page, ...]} pages that must be rendered
Page references are always (source key, 0-based page index in that source PDF).

Usage: python build_exam_index.py <scratch_dir> <repo_dir>
"""
import json
import os
import sys

scratch, repo = sys.argv[1], sys.argv[2]

SRC_KEYS = {
    "בחינות מועצה בביקורת מתקדמת.pdf": "adv",
    "יסודות הביקורת - בחינות מועצה ופתרונות.pdf": "found",
    "2009 סתיו.pdf": "f2009s",
    "2010 אביב.pdf": "f2010a",
    "2010 סתיו.pdf": "f2010s",
}


def load(name):
    with open(os.path.join(scratch, name), encoding="utf-8") as f:
        return json.load(f)


def key_of(path):
    return SRC_KEYS[path.replace("\\", "/").rsplit("/", 1)[-1]]


def rel_path(path):
    """Path relative to the project folder (= parent of the repo folder)."""
    project = os.path.dirname(os.path.abspath(repo))
    return os.path.relpath(path, project).replace("\\", "/")


exams_all = load("exams_all.json")
occs = load("occurrences.json")
badges = load("badge_links.json")
ex = {e["id"]: e for e in exams_all}

sources = {}
for e in exams_all:
    sources[key_of(e["src"]["file"])] = rel_path(e["src"]["file"])


def clean_num(x):
    if x is None:
        return None
    return int(x) if float(x) == int(x) else x


def session_rank(e):
    if e.get("special"):
        return 1
    return 0 if e["session"] in ("סתיו", "חורף") else 2


def part_key(p):
    if p is None:
        return (1, 0, "")
    try:
        return (0, float(p), "")
    except ValueError:
        return (0, 0, p)


def sort_key(i):
    o = occ_by_idx[i]
    e = ex[o["e"]]
    return (-e["year"], session_rank(e), 0 if e["kind"] == "מתקדם" else 1,
            o.get("q") if o.get("q") is not None else 10**6, part_key(o.get("p")))


exams_out = {}
for e in exams_all:
    exams_out[e["id"]] = {"l": e["label"], "k": e["kind"], "y": e["year"], "s": key_of(e["src"]["file"])}

out_occ = []
occ_id_to_idx = {}
pages = {k: set() for k in sources}
for o in occs:
    e = ex[o["exam_id"]]
    skey = key_of(e["src"]["file"])
    r = {"e": o["exam_id"]}
    q = None
    if o["question"] is not None:
        q = next((x for x in e["questions"] if x["no"] == o["question"]), None)
    if o["question"] is not None:
        r["q"] = o["question"]
    if o["part"] is not None:
        r["p"] = str(o["part"])
    pt = clean_num(o["pct"])
    if pt is not None:
        r["pt"] = pt
    qp = clean_num(o["q_pct"])
    if qp is None and q is not None:
        qp = clean_num(q.get("pct"))
    if qp is not None:
        r["qp"] = qp
    r["sid"] = o["sid"]
    r["sec"] = o["section"]
    if q is not None:
        if q.get("q_pages"):
            r["qg"] = list(q["q_pages"])
        if q.get("sol_pages"):
            r["sg"] = list(q["sol_pages"])
    c = o["cite"]
    if c:
        r["cp"] = c["page"]
        if c.get("rect"):
            r["cr"] = [round(v, 4) for v in c["rect"]]
    r["c"] = o["confidence"][0]
    occ_id_to_idx[o["id"]] = len(out_occ)
    out_occ.append(r)
    for rng in (r.get("qg"), r.get("sg")):
        if rng:
            pages[skey].update(range(rng[0], rng[1] + 1))
    if "cp" in r:
        pages[skey].add(r["cp"])

occ_by_idx = out_occ

rows = {}
for k, v in badges.items():
    idxs = [occ_id_to_idx[i] for i in v["occ"]]
    if idxs:
        rows[k] = sorted(idxs, key=sort_key)

std = {}
for i, r in enumerate(out_occ):
    std.setdefault(r["sid"], []).append(i)
for sid in std:
    std[sid].sort(key=sort_key)

index = {"v": 1, "exams": exams_out, "occ": out_occ, "rows": rows, "std": std}
with open(os.path.join(repo, "exam-index.js"), "w", encoding="utf-8", newline="") as f:
    f.write("window.EXAM_INDEX=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";")
os.makedirs(os.path.join(repo, "data"), exist_ok=True)
with open(os.path.join(repo, "data", "exam-index.pretty.json"), "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=1)


def scrub(x):
    """Replace {'file': <abs path>, ...} values by source keys."""
    if isinstance(x, dict):
        return {k: (key_of(v) if k == "file" and isinstance(v, str) else scrub(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [scrub(v) for v in x]
    return x


for name, obj in (("exams_all.json", exams_all), ("occurrences.json", occs), ("badge_links.json", badges)):
    with open(os.path.join(repo, "data", name), "w", encoding="utf-8") as f:
        json.dump(scrub(obj), f, ensure_ascii=False)
with open(os.path.join(repo, "data", "sources.json"), "w", encoding="utf-8") as f:
    json.dump(sources, f, ensure_ascii=False, indent=1)
with open(os.path.join(repo, "data", "exam-pages.json"), "w", encoding="utf-8") as f:
    json.dump({k: sorted(v) for k, v in pages.items()}, f)
print({k: len(v) for k, v in pages.items()}, len(out_occ), len(rows), len(std))
