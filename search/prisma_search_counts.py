import argparse, datetime as dt, gzip, os, re
from search_counts_xlsx import START, END, get, queries, save

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def clean(text):
    text = re.sub(r"[-–—_/]", " ", text.lower())
    return " " + " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split()) + " "


def field(entry, name):
    m = re.search(r"\b" + name + r'\s*=\s*(\{(?:[^{}]|\{[^{}]*\})*\}|"[^"]*"|\w+)', entry, re.S | re.I)
    return re.sub(r'[{}"]', "", m.group(1)).strip() if m else ""


def load_acl(folder):
    path = os.path.join(folder, "anthology+abstracts.bib.gz")
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(get("https://aclanthology.org/anthology+abstracts.bib.gz"))
    papers = []
    for entry in re.split(r"\n@", gzip.open(path, "rt", encoding="utf-8", errors="replace").read()):
        m = re.match(r"\s*@?(\w+)\{([^,]+),", entry)
        if not m or m.group(1).lower() == "proceedings" or not field(entry, "year").isdigit():
            continue
        year = int(field(entry, "year"))
        month = field(entry, "month")[:3].lower()
        month = MONTHS.index(month) + 1 if month in MONTHS else 1
        if START <= dt.date(year, month, 1) <= END:
            title = " ".join(field(entry, "title").split())
            papers.append({"id": m.group(2), "year": year, "title": title, "link": field(entry, "url"),
                           "text": clean(title + " " + field(entry, "abstract"))})
    return papers


def acl_search(papers, slm, term):
    s, s_plural, t = clean(slm), clean(slm + "s"), clean(term)
    return {p["id"]: p for p in papers if (s in p["text"] or s_plural in p["text"]) and t in p["text"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    papers = load_acl(args.out)
    results = {(slm, strand, term): acl_search(papers, slm, term) for slm, strand, term in queries()}
    save(results, os.path.join(args.out, "ACL_Anthology.xlsx"))
