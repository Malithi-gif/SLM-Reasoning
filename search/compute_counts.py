#!/usr/bin/env python3
"""Reproduce the search counts reported in the paper (per source, per strand, deduplicated).

Reads the four per-source result workbooks and the overlap workbook in this folder.
Usage (from the repository root):  python search/compute_counts.py

For each source it prints:
  hits     every (search, record) match, i.e. rows on the 'All matches' sheet
  records  unique records of that source
  titles   unique records after merging records that share a normalised title
           (the 'Title key' column; Semantic Scholar and OpenAlex keep some papers twice)
and, per strand, the number of unique records and of distinct titles.
"""
import os
from collections import Counter, defaultdict
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = [("ACL Anthology", "ACL_Anthology_search_counts.xlsx"), ("arXiv", "arXiv_search_counts.xlsx"),
           ("Semantic Scholar", "SemanticScholar_search_counts.xlsx"), ("OpenAlex", "OpenAlex_search_counts.xlsx")]
STRANDS = ["Reasoning", "Deployment", "Security and privacy"]


def sheet(path, name):
    ws = load_workbook(path, read_only=True, data_only=True)[name]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) if h is not None else "" for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if r and r[0] is not None]


def truthy(v):
    return v not in (None, 0, "", "0", "no", "No", False)


hdr = f"{'Source':<18}{'hits':>7}{'records':>9}{'titles':>8}   " + "  ".join(f"{s.split()[0]+' rec/tit':>17}" for s in STRANDS)
print(hdr)
tot = Counter()
for name, fn in SOURCES:
    path = os.path.join(HERE, fn)
    matches = sheet(path, "All matches")
    strands = defaultdict(set)                      # record id -> strands it was matched under
    for m in matches:
        strands[m["Paper ID"]].add(m["Strand"])
    papers = sheet(path, "Papers")
    first = {}                                      # title key -> first record with that title
    for p in papers:
        k = p.get("Title key") or str(p["Title"]).lower()
        first.setdefault(k, p)
    rec = [sum(1 for p in papers if s in strands[p["Paper ID"]]) for s in STRANDS]
    tit = [sum(1 for p in first.values() if s in strands[p["Paper ID"]]) for s in STRANDS]
    tot.update(hits=len(matches), records=len(papers), titles=len(first))
    print(f"{name:<18}{len(matches):>7}{len(papers):>9}{len(first):>8}   "
          + "  ".join(f"{f'{a} / {b}':>17}" for a, b in zip(rec, tit)))
print(f"{'Total':<18}{tot['hits']:>7}{tot['records']:>9}{tot['titles']:>8}")

uniq = sheet(os.path.join(HERE, "Overlap_summary_four_sources.xlsx"), "Unique papers")
n_src = Counter(int(u["Number of sources"]) for u in uniq)
print(f"\nUnique papers across the four sources: {len(uniq)}")
print("Found by 1 / 2 / 3 / 4 sources:", " / ".join(str(n_src[i]) for i in (1, 2, 3, 4)))
print("Unique papers per strand:", ", ".join(f"{s} {sum(1 for u in uniq if truthy(u.get(s)))}" for s in STRANDS))
