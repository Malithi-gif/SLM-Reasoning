import os
from collections import Counter, defaultdict
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = {
    "ACL Anthology": "ACL_Anthology.xlsx",
    "arXiv": "arXiv_search_counts.xlsx",
    "Semantic Scholar": "SemanticScholar.xlsx",
    "OpenAlex": "OpenAlex.xlsx",
}
OVERLAP = "Summary_for_all.xlsx"
STRANDS = ["Reasoning", "Deployment", "Security and privacy"]


def read(file, sheet):
    rows = list(load_workbook(os.path.join(HERE, file), read_only=True, data_only=True)[sheet].iter_rows(values_only=True))
    return [dict(zip(rows[0], r)) for r in rows[1:] if r and r[0] is not None]


print(f"{'Source':<18}{'Hits':>7}{'Papers':>8}   Reasoning  Deployment  Security")
total = 0
for name, file in SOURCES.items():
    matches = read(file, "All matches")
    strands = defaultdict(set)
    for m in matches:
        strands[m["Paper ID"]].add(m["Strand"])
    papers = {}
    for p in read(file, "Papers"):
        papers.setdefault(p.get("Title key") or str(p["Title"]).lower(), p["Paper ID"])
    counts = [sum(s in strands[pid] for pid in papers.values()) for s in STRANDS]
    total += len(papers)
    print(f"{name:<18}{len(matches):>7}{len(papers):>8}   {counts[0]:>9}  {counts[1]:>10}  {counts[2]:>8}")
print(f"{'Total':<18}{'':>7}{total:>8}")

unique = read(OVERLAP, "Unique papers")
n = Counter(int(u["Number of sources"]) for u in unique)
print(f"\nUnique across sources: {len(unique)} (duplicates removed: {total - len(unique)})")
print("Found by 1 / 2 / 3 / 4 sources:", n[1], n[2], n[3], n[4])
for s in STRANDS:
    print(f"{s}: {sum(1 for u in unique if u.get(s) not in (None, 0, '0', ''))}")
