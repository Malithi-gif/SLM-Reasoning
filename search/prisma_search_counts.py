#!/usr/bin/env python3
"""Identification-stage counts for the PRISMA diagram (SLM reasoning survey).

Runs the 69 query combinations (3 SLM terms x 23 strand terms) against
arXiv (API), Semantic Scholar (bulk search API) and the ACL Anthology
(full metadata dump, phrase match on title + abstract), restricted to
1 Jan 2023 - 31 Aug 2026. Google Scholar has no API and blocks scripts,
so it is written out as a manual worksheet instead.

Standard library only. Usage:
    python3 prisma_search_counts.py [--out DIR] [--sources arxiv,s2,acl]
Optional: set S2_API_KEY for a higher Semantic Scholar rate limit.
Takes roughly 30-90 minutes (arXiv asks for 3 s between calls).
"""
import argparse, csv, datetime as dt, gzip, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

SLM = ["small language model", "compact language model", "lightweight language model"]
STRANDS = {
    "reasoning": ["reasoning", "chain-of-thought distillation", "reasoning fine-tuning", "inference-time reasoning",
                  "self-refinement", "reinforcement learning for reasoning", "retrieval-augmented reasoning",
                  "latent reasoning", "looped transformer"],
    "deployment": ["quantization", "pruning", "on-device", "edge-cloud", "latency", "energy", "token budget"],
    "security_privacy": ["backdoor", "poisoning", "jailbreak", "privacy", "leakage", "federated", "differential privacy"],
}
START, END = dt.date(2023, 1, 1), dt.date(2026, 8, 31)
UA = "prisma-search-counts/1.0 (academic literature review)"

def queries():
    for strand, terms in STRANDS.items():
        for t in terms:
            for s in SLM:
                yield strand, s, t

def get(url, headers=None, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(10 * (i + 1)); continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i < tries - 1:
                time.sleep(10 * (i + 1)); continue
            raise

def title_key(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:200]

# ---------------- arXiv ----------------
ATOM = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
def arxiv_query_string(s, t):
    return (f'all:"{s}" AND all:"{t}" AND submittedDate:[{START:%Y%m%d}0000 TO {END:%Y%m%d}2359]')

def arxiv_search(s, t):
    q = arxiv_query_string(s, t)
    recs, start, total = {}, 0, None
    while True:
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": q, "start": start, "max_results": 1000, "sortBy": "submittedDate", "sortOrder": "ascending"})
        root = ET.fromstring(get(url))
        total = int(root.find("os:totalResults", ATOM).text)
        entries = root.findall("a:entry", ATOM)
        for e in entries:
            aid = e.find("a:id", ATOM).text.rsplit("/abs/", 1)[-1]
            aid = re.sub(r"v\d+$", "", aid)
            recs[aid] = {"title": " ".join(e.find("a:title", ATOM).text.split()), "arxiv": aid}
        start += len(entries)
        time.sleep(3.1)
        if not entries or start >= total:
            break
    return q, total, recs

# ---------------- Semantic Scholar ----------------
def s2_search(s, t):
    q = f'"{s}" + "{t}"'
    base = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
    params = {"query": q, "fields": "title,externalIds,publicationDate,year",
              "publicationDateOrYear": f"{START:%Y-%m-%d}:{END:%Y-%m-%d}"}
    hdr = {"x-api-key": os.environ["S2_API_KEY"]} if os.environ.get("S2_API_KEY") else {}
    recs, total, token = {}, None, None
    while True:
        p = dict(params, **({"token": token} if token else {}))
        js = json.loads(get(base + "?" + urllib.parse.urlencode(p), hdr))
        if total is None:
            total = js.get("total", 0)
        for d in js.get("data", []) or []:
            ext = d.get("externalIds") or {}
            recs[d["paperId"]] = {"title": d.get("title"), "arxiv": ext.get("ArXiv"), "doi": (ext.get("DOI") or "").lower() or None}
        token = js.get("token")
        time.sleep(1.1 if hdr else 3.5)
        if not token:
            break
    return q, total, recs

# ---------------- ACL Anthology ----------------
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
def acl_load(cache):
    path = os.path.join(cache, "anthology+abstracts.bib.gz")
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(get("https://aclanthology.org/anthology+abstracts.bib.gz"))
    text = gzip.open(path, "rt", encoding="utf-8", errors="replace").read()
    papers = []
    for chunk in re.split(r"\n@", text):
        m = re.match(r"\s*@?(\w+)\{([^,]+),", chunk)
        if not m or m.group(1).lower() == "proceedings":
            continue
        def field(name):
            mm = re.search(r"\b" + name + r'\s*=\s*(\{(?:[^{}]|\{[^{}]*\})*\}|"[^"]*"|\w+)', chunk, re.S | re.I)
            return re.sub(r"[{}\"]", "", mm.group(1)).strip() if mm else ""
        try:
            year = int(field("year"))
        except ValueError:
            continue
        mon = MONTHS.get(field("month")[:3].lower(), 1)
        if not (START <= dt.date(year, mon, 1) <= END):
            continue
        papers.append({"key": m.group(2), "title": " ".join(field("title").split()),
                       "doi": field("doi").lower() or None, "url": field("url"),
                       "text": norm(field("title") + " " + field("abstract"))})
    return papers

def norm(s):
    s = s.lower().replace("–", "-").replace("—", "-")
    s = re.sub(r"[-_/]", " ", s)
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)) + " "

def acl_search(papers, s, t):
    ps, pt = norm(s), norm(t)
    # allow plural "models"
    ps_pl = ps.rstrip() + "s "
    recs = {p["key"]: {"title": p["title"], "doi": p["doi"]} for p in papers
            if (ps in p["text"] or ps_pl in p["text"]) and pt in p["text"]}
    return f'title+abstract contains "{s}" and "{t}"', len(recs), recs

# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="prisma_search_output")
    ap.add_argument("--sources", default="arxiv,s2,acl")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    run = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    sources = a.sources.split(",")
    acl_papers = acl_load(a.out) if "acl" in sources else None
    rows, union = [], {src: {} for src in sources}
    for strand, s, t in queries():
        for src in sources:
            try:
                if src == "arxiv": q, n, recs = arxiv_search(s, t)
                elif src == "s2": q, n, recs = s2_search(s, t)
                else: q, n, recs = acl_search(acl_papers, s, t)
                err = ""
            except Exception as e:
                q, n, recs, err = "", "", {}, repr(e)
            union[src].update(recs)
            rows.append({"source": src, "strand": strand, "slm_term": s, "strand_term": t, "query": q,
                         "hits_reported": n, "records_retrieved": len(recs), "error": err})
            print(f"{src:6} {s!r:32} {t!r:40} hits={n} got={len(recs)} {err}", flush=True)
    with open(os.path.join(a.out, "per_query_counts.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    # de-duplicate: within each source by its own ID; across sources by arXiv ID, DOI or normalised title
    groups, idx = [], {}
    for src, recs in union.items():
        for rid, r in recs.items():
            keys = [k for k in (("ax:" + r["arxiv"]) if r.get("arxiv") else None,
                                ("doi:" + r["doi"]) if r.get("doi") else None,
                                ("t:" + title_key(r.get("title"))) if title_key(r.get("title")) else None) if k]
            g = next((idx[k] for k in keys if k in idx), None)
            if g is None:
                g = len(groups); groups.append(set())
            groups[g].add(src)
            for k in keys: idx.setdefault(k, g)
    summary = {"run_utc": run, "date_window": f"{START} to {END}",
               "per_source_unique_records": {src: len(r) for src, r in union.items()},
               "sum_of_per_source_unique": sum(len(r) for r in union.values()),
               "unique_across_sources": len(groups),
               "duplicates_removed": sum(len(r) for r in union.values()) - len(groups),
               "errors": sum(1 for r in rows if r["error"])}
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w"), indent=2)
    with open(os.path.join(a.out, "google_scholar_worksheet.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["slm_term", "strand_term", "google_scholar_query", "year_range", "about_N_results"])
        for _, s, t in queries():
            w.writerow([s, t, f'"{s}" "{t}"', "2023-2026", ""])
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
