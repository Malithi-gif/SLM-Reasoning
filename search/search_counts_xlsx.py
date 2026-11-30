#!/usr/bin/env python3
"""Make arXiv and Semantic Scholar search-count workbooks in the same layout as
ACL_Anthology_search_counts_Jan2023-Aug2026.xlsx.

Runs the 69 searches (3 SLM terms x 23 strand terms), each matching titles and
abstracts, for papers dated 1 January 2023 to 31 August 2026.

    pip install openpyxl
    python3 search_counts_xlsx.py                  # both sources
    python3 search_counts_xlsx.py --sources arxiv  # one source
Optional: set S2_API_KEY for a faster Semantic Scholar rate limit.
Run time: roughly 20-60 minutes per source (arXiv asks for 3 s between calls).
"""
import argparse, datetime as dt, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from collections import OrderedDict

SLM = ["small language model", "compact language model", "lightweight language model"]
STRANDS = [("Reasoning", "REASONING", ["reasoning", "chain-of-thought distillation", "reasoning fine-tuning",
            "inference-time reasoning", "self-refinement", "reinforcement learning for reasoning",
            "retrieval-augmented reasoning", "latent reasoning", "looped transformer"]),
           ("Deployment", "DEPLOYMENT", ["quantization", "pruning", "on-device", "edge–cloud", "latency", "energy",
            "token budget"]),
           ("Security and privacy", "SECURITY AND PRIVACY", ["backdoor", "poisoning", "jailbreak", "privacy",
            "leakage", "federated", "differential privacy"])]
START, END = dt.date(2023, 1, 1), dt.date(2026, 8, 31)
UA = "slm-review-search-counts/1.0 (academic literature review)"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

def api(term):  # the en dash label is searched as a hyphen
    return term.replace("–", "-")

def get(url, headers=None, tries=8):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(15 * (i + 1)); continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i < tries - 1:
                time.sleep(15 * (i + 1)); continue
            raise

# ---------- arXiv ----------
NS = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
def arxiv_query(slm, term):
    def ta(p): return f'ti:"{p}" OR abs:"{p}"'
    s = f'({ta(slm)} OR {ta(slm + "s")})'
    return f'{s} AND ({ta(api(term))}) AND submittedDate:[{START:%Y%m%d}0000 TO {END:%Y%m%d}2359]'

def arxiv_search(slm, term):
    q, out, start = arxiv_query(slm, term), OrderedDict(), 0
    while True:
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": q, "start": start, "max_results": 500, "sortBy": "submittedDate", "sortOrder": "ascending"})
        root = ET.fromstring(get(url))
        total = int(root.find("os:totalResults", NS).text)
        entries = root.findall("a:entry", NS)
        for e in entries:
            pid = re.sub(r"v\d+$", "", e.find("a:id", NS).text.rsplit("/abs/", 1)[-1])
            d = dt.date.fromisoformat(e.find("a:published", NS).text[:10])
            out[pid] = {"id": pid, "year": d.year, "month": MONTHS[d.month - 1],
                        "title": " ".join(e.find("a:title", NS).text.split()), "link": f"https://arxiv.org/abs/{pid}"}
        start += len(entries)
        time.sleep(3.2)
        if not entries or start >= total:
            if start < total:
                print(f"  WARNING arXiv returned {start} of {total} results", file=sys.stderr)
            break
    return q, out

# ---------- Semantic Scholar ----------
def s2_query(slm, term):
    return f'("{slm}" | "{slm}s") + "{api(term)}"'

def s2_search(slm, term):
    q, out, token = s2_query(slm, term), OrderedDict(), None
    hdr = {"x-api-key": os.environ["S2_API_KEY"]} if os.environ.get("S2_API_KEY") else {}
    while True:
        p = {"query": q, "fields": "title,year,publicationDate",
             "publicationDateOrYear": f"{START:%Y-%m-%d}:{END:%Y-%m-%d}"}
        if token: p["token"] = token
        js = json.loads(get("https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode(p), hdr))
        for d in js.get("data") or []:
            pd = d.get("publicationDate")
            out[d["paperId"]] = {"id": d["paperId"], "year": d.get("year"),
                                 "month": MONTHS[int(pd[5:7]) - 1] if pd else "(not recorded)",
                                 "title": d.get("title") or "", "link": f"https://www.semanticscholar.org/paper/{d['paperId']}"}
        token = js.get("token")
        time.sleep(1.2 if hdr else 3.5)
        if not token:
            break
    return q, out

SOURCES = {
    "arxiv": ("arXiv", arxiv_search, arxiv_query, [
        "Searched: the official arXiv API (export.arxiv.org), titles and abstracts (ti: OR abs:).",
        "Matching: exact phrase as arXiv's search engine treats it; the SLM term is searched as singular OR plural.",
        "Dates: submittedDate from 1 January 2023 to 31 August 2026 (first version); year and month from the first version.",
        "The arXiv API search can differ slightly from the arxiv.org search page.",
    ]),
    "s2": ("Semantic Scholar", s2_search, s2_query, [
        "Searched: the Semantic Scholar bulk search API (/graph/v1/paper/search/bulk), which matches titles and abstracts.",
        "Matching: quoted phrases; the SLM term is searched as singular OR plural. Semantic Scholar applies its own stemming.",
        "Dates: publicationDateOrYear 2023-01-01:2026-08-31. Papers with a year but no date are included for 2023-2026, so some 2026 papers may be from after August.",
        "Semantic Scholar also indexes arXiv and ACL papers, so it overlaps with those sheets.",
    ]),
}

# ---------- workbook (same layout as the ACL sheet) ----------
def build(source_key, records, run_utc, out_path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    label, _, qfun, notes = SOURCES[source_key]
    F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
    HDR, STR, ANS = (PatternFill("solid", fgColor=c) for c in ("1F4E79", "DDE7F3", "FFF5CC"))
    hf, grey = F(bold=True, color="FFFFFF"), F(color="595959")
    C = Alignment(horizontal="center", vertical="center", wrap_text=True)

    matches = [(r, slm, strand, term) for (slm, strand, term), recs in records.items() for r in recs.values()]
    papers = OrderedDict()
    for r, *_ in sorted(matches, key=lambda m: (m[0]["year"] or 0, m[0]["id"])):
        papers.setdefault(r["id"], r)
    nm, npap = len(matches) + 1, len(papers) + 1

    wb = Workbook(); s = wb.active; s.title = "Summary"
    for c, w in zip("ABCDE", (104, 22, None, 24, 14)):
        if w: s.column_dimensions[c].width = w
    s["A1"] = f"{label} search: how many papers (January 2023 – August 2026)"; s["A1"].font = F(bold=True, size=14)
    s["A3"] = "THE ANSWER"; s["A3"].font = F(bold=True)
    rows = [(4, "Results from the 69 searches, added up", "=E41", "Step 1 below. A paper found by 2 searches is counted 2 times here.", None),
            (5, "Minus: repeats (same paper found by more than one search)", "=B4-B6", "Results minus unique papers.", None),
            (6, "Unique papers", f"=COUNTA(Papers!$A$2:$A${npap})", "Each paper counted once. Full list on the Papers sheet.", ANS)]
    for r, a, b, c, fill in rows:
        s.cell(r, 1, a).font = F(bold=True); s.cell(r, 2, b).font = F(bold=True); s.cell(r, 2).alignment = C
        s.cell(r, 3, c).font = grey
        if fill: s.cell(r, 1).fill = s.cell(r, 2).fill = fill
    s["A9"] = "STEP 1. Papers found by each search"; s["A9"].font = F(bold=True)
    s["A10"] = "Each number = papers whose title or abstract contains BOTH the term on the left AND the term at the top."; s["A10"].font = grey
    for i, h in enumerate(["Search term"] + SLM + ["Row total"], 1):
        c = s.cell(11, i, h); c.font, c.fill, c.alignment = hf, HDR, C
    s.row_dimensions[11].height = 32.1
    r, subtot = 12, []
    for strand, cap, terms in STRANDS:
        s.cell(r, 1, cap).font = F(bold=True)
        for col in range(1, 6): s.cell(r, col).fill = STR
        r += 1; first = r
        for t in terms:
            s.cell(r, 1, t).font = F()
            for col in range(2, 5):
                L = "BCD"[col - 2]
                c = s.cell(r, col, f"=COUNTIFS('All matches'!$E$2:$E${nm},{L}$11,'All matches'!$G$2:$G${nm},$A{r})")
                c.font, c.alignment = F(), C
            c = s.cell(r, 5, f"=SUM(B{r}:D{r})"); c.font, c.alignment = F(bold=True), C
            r += 1
        s.cell(r, 1, f"{strand} subtotal").font = F(bold=True)
        for col in range(2, 6):
            L = "BCDE"[col - 2]
            c = s.cell(r, col, f"=SUM({L}{first}:{L}{r - 1})"); c.font, c.alignment = F(bold=True), C
        subtot.append(r); r += 1
    s.cell(r, 1, "ALL 69 SEARCHES, ADDED UP").font = F(bold=True); s.cell(r, 1).fill = ANS
    for col in range(2, 6):
        L = "BCDE"[col - 2]
        c = s.cell(r, col, "=" + "+".join(f"{L}{x}" for x in subtot)); c.font, c.fill, c.alignment = F(bold=True), ANS, C
    assert r == 41
    s["A43"] = "STEP 2. Unique papers in each strand"; s["A43"].font = F(bold=True)
    s["A44"] = "A paper can belong to more than one strand, so these three do not add up to the unique total."; s["A44"].font = grey
    for i, h in enumerate(["Strand", "Results (from Step 1)", "Unique papers"], 1):
        c = s.cell(45, i, h); c.font, c.fill, c.alignment = hf, HDR, C
    for i, (strand, sub, col) in enumerate(zip([x[0] for x in STRANDS], subtot, "GHI")):
        s.cell(46 + i, 1, strand).font = F()
        c = s.cell(46 + i, 2, f"=E{sub}"); c.font, c.alignment = F(), C
        c = s.cell(46 + i, 3, f"=SUM(Papers!${col}$2:${col}${npap})"); c.font, c.alignment = F(bold=True), C
    s["A50"] = "GOOD TO KNOW"; s["A50"].font = F(bold=True)
    allnotes = notes + [f"Run on {run_utc} (UTC). Counts from a later run can differ, because the index keeps growing.",
                        "Exact query strings are on the Queries sheet."]
    for i, n in enumerate(allnotes):
        s.cell(51 + i, 1, "•  " + n).font = F()

    def sheet(title, headers, widths):
        ws = wb.create_sheet(title)
        for i, (h, w) in enumerate(zip(headers, widths), 1):
            c = ws.cell(1, i, h); c.font, c.fill, c.alignment = hf, HDR, C
            ws.column_dimensions["ABCDEFGHI"[i - 1]].width = w
        ws.freeze_panes = "A2"
        return ws
    m = sheet("All matches", ["Paper ID", "Year", "Month", "Title", "SLM term", "Strand", "Strand term"], (24, 7, 13, 72, 26, 20, 34))
    for i, (rec, slm, strand, term) in enumerate(matches, 2):
        for j, v in enumerate([rec["id"], rec["year"], rec["month"], rec["title"], slm, strand, term], 1):
            m.cell(i, j, v).font = F()
    m.auto_filter.ref = f"A1:G{nm}"
    p = sheet("Papers", ["Paper ID", "Year", "Month", "Title", "Link", "Searches that found it", "Reasoning", "Deployment",
                         "Security and privacy"], (24, 7, 13, 72, 42, 12, 11, 12, 13))
    for i, rec in enumerate(papers.values(), 2):
        for j, v in enumerate([rec["id"], rec["year"], rec["month"], rec["title"], rec["link"]], 1):
            p.cell(i, j, v).font = F()
        p.cell(i, 6, f"=COUNTIF('All matches'!$A$2:$A${nm},A{i})").font = F()
        for col in "GHI":
            p[f"{col}{i}"] = (f"=IF(COUNTIFS('All matches'!$A$2:$A${nm},$A{i},'All matches'!$F$2:$F${nm},{col}$1)>0,1,0)")
            p[f"{col}{i}"].font = F()
    p.auto_filter.ref = f"A1:I{npap}"
    q = sheet("Queries", ["SLM term", "Strand", "Strand term", "Exact query sent", "Papers"], (26, 20, 34, 110, 10))
    i = 2
    for strand, _, terms in STRANDS:
        for t in terms:
            for slm in SLM:
                for j, v in enumerate([slm, strand, t, qfun(slm, t), len(records[(slm, strand, t)])], 1):
                    q.cell(i, j, v).font = F()
                i += 1
    wb.save(out_path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="arxiv,s2")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    for key in a.sources.split(","):
        label, search, _, _ = SOURCES[key]
        run_utc = dt.datetime.now(dt.timezone.utc).strftime("%d %B %Y %H:%M")
        records = OrderedDict()
        for strand, _, terms in STRANDS:
            for t in terms:
                for slm in SLM:
                    _, recs = search(slm, t)
                    records[(slm, strand, t)] = recs
                    print(f"{label:17} {slm:28} {t:38} {len(recs)}", flush=True)
        path = os.path.join(a.out, f"{label.replace(' ', '_')}_search_counts_Jan2023-Aug2026.xlsx")
        build(key, records, run_utc, path)
        print("Saved", path)

if __name__ == "__main__":
    main()
