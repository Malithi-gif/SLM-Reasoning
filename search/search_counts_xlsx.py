import argparse, datetime as dt, json, os, re, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from openpyxl import Workbook

SLM = ["small language model", "compact language model", "lightweight language model"]
STRANDS = {
    "Reasoning": ["reasoning", "chain-of-thought distillation", "reasoning fine-tuning", "inference-time reasoning",
                  "self-refinement", "reinforcement learning for reasoning", "retrieval-augmented reasoning",
                  "latent reasoning", "looped transformer"],
    "Deployment": ["quantization", "pruning", "on-device", "edge-cloud", "latency", "energy", "token budget"],
    "Security and privacy": ["backdoor", "poisoning", "jailbreak", "privacy", "leakage", "federated",
                             "differential privacy"],
}
START, END = dt.date(2023, 1, 1), dt.date(2026, 8, 31)
HEADERS = {"User-Agent": "slm-review-search-counts/1.0"}


def queries():
    for strand, terms in STRANDS.items():
        for term in terms:
            for slm in SLM:
                yield slm, strand, term


def get(url, headers=None):
    for i in range(8):
        try:
            req = urllib.request.Request(url, headers={**HEADERS, **(headers or {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == 7:
                raise
            time.sleep(15 * (i + 1))


def arxiv_search(slm, term):
    ns = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
    both = lambda p: f'ti:"{p}" OR abs:"{p}"'
    q = (f'({both(slm)} OR {both(slm + "s")}) AND ({both(term)}) '
         f'AND submittedDate:[{START:%Y%m%d}0000 TO {END:%Y%m%d}2359]')
    found, start = {}, 0
    while True:
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": q, "start": start, "max_results": 500})
        root = ET.fromstring(get(url))
        entries = root.findall("a:entry", ns)
        for e in entries:
            pid = re.sub(r"v\d+$", "", e.find("a:id", ns).text.split("/abs/")[-1])
            found[pid] = {"id": pid, "year": int(e.find("a:published", ns).text[:4]),
                          "title": " ".join(e.find("a:title", ns).text.split()),
                          "link": f"https://arxiv.org/abs/{pid}"}
        start += len(entries)
        time.sleep(3.2)
        if not entries or start >= int(root.find("os:totalResults", ns).text):
            return found


def s2_search(slm, term):
    key = os.environ.get("S2_API_KEY")
    found, token = {}, None
    while True:
        params = {"query": f'("{slm}" | "{slm}s") + "{term}"', "fields": "title,year",
                  "publicationDateOrYear": f"{START}:{END}"}
        if token:
            params["token"] = token
        url = "https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode(params)
        data = json.loads(get(url, {"x-api-key": key} if key else None))
        for d in data.get("data") or []:
            found[d["paperId"]] = {"id": d["paperId"], "year": d.get("year"), "title": d.get("title") or "",
                                   "link": f"https://www.semanticscholar.org/paper/{d['paperId']}"}
        token = data.get("token")
        time.sleep(1.2 if key else 3.5)
        if not token:
            return found


def title_key(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def save(results, path):
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["SLM term", "Strand", "Strand term", "Papers"])
    matches = wb.create_sheet("All matches")
    matches.append(["Paper ID", "Year", "Title", "SLM term", "Strand", "Strand term"])
    papers, strands = {}, {}
    for (slm, strand, term), found in results.items():
        summary.append([slm, strand, term, len(found)])
        for p in found.values():
            matches.append([p["id"], p["year"], p["title"], slm, strand, term])
            papers.setdefault(p["id"], p)
            strands.setdefault(p["id"], set()).add(strand)
    sheet = wb.create_sheet("Papers")
    sheet.append(["Paper ID", "Year", "Title", "Link", *STRANDS, "Title key"])
    for pid, p in papers.items():
        sheet.append([pid, p["year"], p["title"], p["link"], *[int(s in strands[pid]) for s in STRANDS],
                      title_key(p["title"])])
    wb.save(path)
    print(f"Saved {path}: {sum(len(f) for f in results.values())} hits, {len(papers)} papers, "
          f"{len({title_key(p['title']) for p in papers.values()})} distinct titles")


def run(name, search, out):
    results = {}
    for slm, strand, term in queries():
        results[(slm, strand, term)] = search(slm, term)
        print(f"{name:17} {slm:28} {term:36} {len(results[(slm, strand, term)])}", flush=True)
    save(results, os.path.join(out, f"{name}.xlsx"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="arxiv,s2")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if "arxiv" in args.sources:
        run("arXiv_search_counts", arxiv_search, args.out)
    if "s2" in args.sources:
        run("SemanticScholar", s2_search, args.out)
