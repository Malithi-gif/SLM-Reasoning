# SLM Reasoning: Literature Selection and Corpus Data

This repository holds the materials behind the literature selection of an anonymous survey on reasoning in small language models (SLMs, at most 32B active parameters) under deployment and security constraints. You can use it to check how the papers were found and selected and to regenerate the corpus-overview figure.

## What is in this repository

| Folder / file | Contents |
|---|---|
| `PRISMA_diagram.pdf` | The PRISMA flow diagram of the study selection |
| `search/` | Search results per database (ACL Anthology, arXiv, Semantic Scholar, OpenAlex), the cross-database overlap file, and the scripts that compute the counts and rerun the searches |
| `screening/` | The screening decision for every record (stage, decision, reason) and a check of each core paper against the inclusion rule |
| `coding/` | `coding.py`: the coding of the 63 core papers (method, domains, model families, year) |
| `figures/` | `plot_fig4.py`: regenerates the corpus-overview figure from `coding/coding.py` |
| `63_Total_papers/` | The 63 core papers |

## How the papers were found

- **Databases:** ACL Anthology, arXiv, Semantic Scholar and OpenAlex, searched on 30 November 2026 for work dated January 2023 to August 2026.
- **Queries:** one SLM term ("small language model", "compact language model", "lightweight language model") combined with one strand term (reasoning, deployment, or security and privacy), giving 69 queries. Each query was matched against titles and abstracts.
- **Google Scholar:** searched by hand with the same terms as a supplementary check for missed papers. It cannot export results, so no Google Scholar counts are reported and it is not part of the totals below. Papers first found there count under "citation search and other sources".
- **Citation search:** backward and forward, from the core papers and the other cited studies.

## Selection in numbers

| Step | Papers |
|---|---:|
| Found in the four databases | 3,476 |
| After removing duplicates | 1,598 |
| Excluded on title and abstract | 986 |
| Added from citation search and other sources | 85 |
| Full texts assessed | 697 |
| Excluded at full text | 443 |
| Awaiting classification | 191 |
| **Core papers included** | **63** |

## Inclusion rule

A paper is a core paper if it was published between January 2023 and August 2026, is original research in English, tests at least one model with at most 32B active parameters, and meets at least one clause:

- **C1:** it improves multi-step reasoning on a reasoning benchmark against a baseline (keeping accuracy at lower cost also counts).
- **C2:** it measures the safety, security or privacy of a reasoning model.

Exclusion reasons: **R1** all models above 32B; **R2** meets neither C1 nor C2; **R3** not an eligible publication (survey, thesis, dataset, outside the dates, not in English, no full text); **R4** meets C1 or C2 but was not coded into the core.

One author screened all records and coded all core papers; every decision is in `screening/` so it can be checked.

## How to reproduce

Requirements: Python 3.10+ with `openpyxl`, `matplotlib` and `numpy`.

```bash
pip install openpyxl matplotlib numpy

# recompute the search counts
python search/compute_counts.py

# regenerate the corpus-overview figure (writes figures/fig4_overview.pdf and .png)
python figures/plot_fig4.py
```

Run both commands from the repository root.

## License

Code: MIT. Data and spreadsheets: CC BY 4.0.
