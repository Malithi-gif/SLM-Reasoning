# Reproducibility materials: small language model reasoning under deployment and security constraints

This repository accompanies an anonymous survey submission on reasoning in small language models (SLMs) under deployment and security constraints. It contains everything needed to check and reproduce the literature selection and the corpus statistics: the search counts, the per-paper screening decisions, the inclusion rule, the list of core papers with their coding, and the scripts that produce the counts and the corpus-overview figure.

## Contents

| Path | What it is |
|---|---|
| `README.md` | This file: search protocol, selection rule, counts, core list |
| `search/` | Per-source search results and counts (ACL Anthology, arXiv, Semantic Scholar, OpenAlex) and the cross-source overlap file |
| `search/prisma_search_counts.py`, `search/search_counts_xlsx.py` | Scripts that compute the per-source, per-strand and deduplicated counts from the result files |
| `screening/PRISMA_screening_decisions.xlsx` | One row per unique record (1,598) with stage reached, decision and reason, plus one row per cited work |
| `screening/Core63_criteria_check.xlsx` | Each core paper checked against the rule from its full text: date, models, benchmarks, clause |
| `coding/coding.py` | Machine-readable coding of the 63 core papers (method family, secondary methods, domains, model families, year) |
| `figures/plot_fig4.py` | Regenerates the corpus-overview figure from `coding/coding.py` |
| `appendix/appendix_J.tex` | The selection appendix as it appears in the paper |

## 1. Search protocol

**Sources.** Four databases were searched systematically: ACL Anthology, arXiv, Semantic Scholar and OpenAlex. Google Scholar was also searched by hand with the same query terms, as a supplementary check for papers the databases missed. It has no API and cannot export results, so its hits could not be counted or deduplicated: no Google Scholar counts are reported, and Google Scholar is not part of the per-source or deduplicated totals below. Papers first found there are counted under "citation search and other sources".

**Dates.** Work dated January 2023 to August 2026. The ACL Anthology records come from the official metadata snapshot of 29 November 2026; arXiv, Semantic Scholar and OpenAlex were queried through their official APIs on 30 November 2026.

**Query terms.** Each query combines one SLM term with one strand term, giving 69 queries.

| Group | Terms |
|---|---|
| SLM terms | "small language model", "compact language model", "lightweight language model" |
| Reasoning strand | "reasoning", "chain-of-thought distillation", "reasoning fine-tuning", "inference-time reasoning", "self-refinement", "reinforcement learning for reasoning", "retrieval-augmented reasoning", "latent reasoning", "looped transformer" |
| Deployment strand | "quantization", "pruning", "on-device", "edge-cloud", "latency", "energy", "token budget" |
| Security and privacy strand | "backdoor", "poisoning", "jailbreak", "privacy", "leakage", "federated", "differential privacy" |

**Matching rule.** For every source we downloaded all records whose title or abstract contains one of the three SLM phrases, then matched the strand terms locally: exact phrase, case ignored, hyphen treated as a space, plurals included.

**Deduplication.** Two records are the same paper when their titles match after ignoring case and punctuation, or when they share an arXiv ID. Papers whose only records carry an uncertain 2026 date (no month recorded, or dated 1 January 2026) were set aside and not counted (125 papers).

**Citation search.** Backward and forward citation search from the core papers and the other cited studies.

## 2. Counts per source

| Repository | Hits (sum over 69 queries) | Unique papers | Found only here |
|---|---:|---:|---:|
| ACL Anthology | 231 | 167 | 20 |
| arXiv | 1,044 | 700 | 4 |
| Semantic Scholar | 1,896 | 1,191 | 33 |
| OpenAlex | 2,362 | 1,418 | 352 |
| **Total** | 5,533 | 3,476 | 409 |
| **Unique across sources** | | **1,598** | |

## 3. Counts per strand

A paper can match more than one strand, so the columns overlap.

| Repository | Reasoning | Deployment | Security and privacy |
|---|---:|---:|---:|
| ACL Anthology | 112 | 56 | 36 |
| arXiv | 399 | 301 | 188 |
| Semantic Scholar | 606 | 584 | 373 |
| OpenAlex | 711 | 695 | 445 |
| **Unique across sources** | **815** | **782** | **490** |

Screening counts per strand (database records only):

| Stage | Reasoning | Deployment | Security and privacy | Pooled |
|---|---:|---:|---:|---:|
| Retrieved (unique) | 815 | 782 | 490 | 1,598 |
| Excluded at title/abstract | 381 | 570 | 347 | 986 |
| Full texts sought | 434 | 212 | 143 | 612 |
| Excluded at full text | 224 | 169 | 121 | 392 |
| Awaiting classification | 182 | 39 | 16 | 191 |
| Included (core) | 28 | 4 | 6 | 29 |

## 4. Selection flow (PRISMA)

| Stage | Count |
|---|---:|
| Records identified from the four sources | 3,476 |
| Duplicates removed | 1,878 |
| Records screened on title and abstract | 1,598 |
| Records excluded at title and abstract | 986 |
| Additional records from citation search and other sources | 85 |
| Full-text articles assessed for eligibility (1,598 − 986 + 85) | 697 |
| Full-text articles excluded with reasons | 443 |
| &nbsp;&nbsp;R1, every model above 32B | 4 |
| &nbsp;&nbsp;R2, fails C1 and C2 | 407 |
| &nbsp;&nbsp;R3, not eligible publication (survey, out of window) | 7 |
| &nbsp;&nbsp;R4, meets the rule but not coded into the core | 25 |
| Studies awaiting classification | 191 |
| **Core studies included** | **63** |

Of the 63 core papers, 29 were returned by the database search and 34 came from citation search and other sources, mostly because they name their models by size (e.g., "7B") rather than calling them small language models. The 191 records awaiting classification were returned by the final search after the core had been coded; their titles suggest they may meet the rule, so they are reported rather than excluded without a full-text check.

## 5. Selection rule

**Inclusion (core study).** A paper is core if it meets all of the following:

1. It was published or posted between January 2023 and August 2026, is written in English, and reports original research with an accessible full text.
2. It reports results on at least one model with at most 32B active parameters.
3. It meets at least one clause:
   - **C1.** It proposes or evaluates a method that improves multi-step reasoning: it reports accuracy on at least one multi-step reasoning benchmark (math word problems, multi-hop QA, commonsense or logical reasoning, or code) against a baseline without the method. Keeping accuracy while lowering cost (e.g., shorter traces) also counts.
   - **C2.** It measures the safety, security or privacy of a reasoning model, that is, a model trained to produce multi-step reasoning traces (e.g., by CoT distillation or RL), for example under reasoning training, a change in reasoning length, or an attack.

The clauses are applied in order, so a paper that meets C1 or C2 is core even if its main contribution is a deployment, efficiency or safety study.

**Exclusion reasons.**

| Code | Reason |
|---|---|
| R1 | Every evaluated model has more than 32B active parameters |
| R2 | Meets neither C1 nor C2: no method that improves multi-step reasoning, and no safety, security or privacy measurement of a reasoning model |
| R3 | Outside the date window; not original research (survey, position paper); not a research paper (thesis, dataset, software, peer-review record); not in English; or no accessible full text |
| R4 | Meets C1 or C2 but was not coded into the core (listed in the paper's appendix) |

When a paper has several versions, the published one is kept.

**Cited studies that are not counted.** *Supporting studies* measure a deployment effect (precision, pruning, token budget, memory, latency, energy, on-device execution, cloud escalation) on reasoning or on SLMs, or a security or privacy effect on non-reasoning SLMs or on reasoning models larger than 32B. *Background references* (foundational models, benchmarks, prior surveys) did not go through screening. Studies posted after the window are cited where relevant and excluded from all counts.

**Model-size tiers.** SLMs are models with at most 32B active parameters, grouped as in the paper into tiers T0–T3 (T3: 14–32B).

## 6. Screening procedure

One author screened every title, abstract and full text against the rule and coded every core paper. No second reader re-coded the corpus, so no inter-annotator agreement is reported; instead, every decision is released in `screening/` so that it can be checked.

## 7. Core papers (63)

Coding as used for the corpus-overview figure. Method: primary family (+ secondary). Year: first public version. Clause: the inclusion clause the paper meets.

| Paper | Title | Year | Method | Domains | Model families | Clause |
|---|---|---:|---|---|---|---|
| Abdin et al. (2025) | Phi-4-reasoning technical report | 2025 | Reasoning FT (+RL) | Arithmetic, Scientific, Code, General | Phi | C1 + C2 |
| Aggarwal et al. (2025) | L1: Controlling how long a reasoning model thinks with reinforcement learning | 2025 | RL (+Latent / efficient) | Arithmetic | Qwen | C1 |
| Akyürek et al. (2024) | The surprising effectiveness of test-time training for few-shot learning | 2024 | Reasoning FT | General | LLaMA | C1 |
| Balaji et al. (2025) | Evaluating the Safety and Skill Reasoning of Large Reasoning Models Under Compute Constraints | 2025 | Safety evaluation (+RL) | Arithmetic, Scientific, Safety | Qwen | C2 |
| Bi et al. (2025) | Enhancing the reasoning capabilities of small language models via solution guidance fine-tuning | 2025 | Decomposition (+CoT distillation) | Arithmetic, Commonsense | Qwen, LLaMA, Other | C1 |
| Bi et al. (2026) | Judgeboard: Benchmarking and enhancing small language models for reasoning evaluation | 2026 | Verification | Arithmetic, Scientific | Qwen, LLaMA, Mistral, Gemma, Phi | C1? |
| Bondarenko et al. (2026) | Efficient reasoning on the edge | 2026 | Reasoning FT (+RL, Search) | Arithmetic, Code, Scientific | Qwen | C1 |
| Chen et al. (2025) | Skip-thinking: Chunk-wise chain-of-thought distillation enable smaller language models to reason better and faster | 2025 | CoT distillation | Arithmetic, Commonsense | GPT-2, T5 | C1 |
| Dahshan et al. (2026) | SWARM-LLM: Collaborative inference for edge-based small language models | 2026 | Collaboration | General | LLaMA, Qwen, Phi | C1 (to check) |
| Dang et al. (2025) | Reinforcement learning for reasoning in small LLMs: What works and what doesn’t | 2025 | RL | Arithmetic | Qwen | C1 |
| Dudeja et al. (2025) | SMART SLM: Structured memory and reasoning transformer, a small language model for accurate document assistance | 2025 | Retrieval | Technical, General | Other | C1 (to check) |
| Fan et al. (2025) | PPC-GPT: Federated task-specific compression of large language models via pruning and chain-of-thought distillation | 2025 | CoT distillation | Scientific, Commonsense | LLaMA, OPT | C1 |
| Fan et al. (2026) | Bridging the gap between latent and explicit reasoning with looped transformers | 2026 | Latent / efficient | Arithmetic | Other | C1 |
| Fang et al. (2025) | Thinkless: LLM learns when to think | 2025 | Latent / efficient (+RL) | Arithmetic | Qwen | C1 |
| Fu et al. (2023) | Specializing smaller language models towards multi-step reasoning | 2023 | CoT distillation | Arithmetic | T5 | C1 |
| Fu et al. (2026) | Tandem: Riding together with large and small language models for efficient reasoning | 2026 | Collaboration | Arithmetic, Code | Qwen, Phi | C1 |
| Geiping et al. (2025) | Scaling up test-time compute with latent reasoning: A recurrent depth approach | 2025 | Latent / efficient | Arithmetic, Code, General | Other | C1 |
| Guan et al. (2025) | rstar-math: Small LLMs can master math reasoning with self-evolved deep thinking | 2025 | Search (+RL) | Arithmetic | Qwen, Phi | C1 |
| Guha et al. (2025) | Openthoughts: Data recipes for reasoning models | 2025 | CoT distillation | Arithmetic, Code, Scientific | Qwen | C1 |
| Guo et al. (2025) | DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning | 2025 | CoT distillation (+RL) | Arithmetic, Code, Scientific, General | Qwen, LLaMA | C1 |
| Guo et al. (2026) | Federated reasoning distillation framework with model learnability-aware data allocation | 2026 | CoT distillation | Arithmetic | Qwen, Gemma, LLaMA | C1 |
| Han et al. (2025) | Enhancing reasoning capabilities of small language models with blueprints and prompt template search | 2025 | Decomposition | Arithmetic, Code, General | Phi, Mistral, Other | C1 |
| Hao et al. (2025) | Training large language models to reason in a continuous latent space | 2024 | Latent / efficient | Arithmetic, Other | GPT-2 | C1 |
| Hu et al. (2025a) | Context reasoner: Incentivizing reasoning capability for contextualized privacy and safety compliance via reinforcement learning | 2025 | RL | Legal, General, Other | Qwen | C1 + C2 |
| Juneja et al. (2023) | Small language models fine-tuned to coordinate larger language models improve complex reasoning | 2023 | Decomposition (+RL) | Arithmetic, Scientific | LLaMA | C1 |
| Juneja et al. (2024) | LM2: A simple society of language models solves complex reasoning | 2024 | Decomposition (+Verification) | Arithmetic, Scientific, Medical | LLaMA | C1 |
| Kang et al. (2023) | Knowledge-augmented reasoning distillation for small language models in knowledge-intensive tasks | 2023 | Retrieval (+CoT distillation) | Medical, Commonsense | T5, OPT | C1 |
| Kim et al. (2023) | The CoT collection: Improving zero-shot and few-shot learning of language models via chain-of-thought fine-tuning | 2023 | Reasoning FT | Legal, Medical, Scientific, General | T5 | C1 |
| Kim et al. (2025c) | Guiding reasoning in small language models with LLM assistance | 2025 | Collaboration (+Search) | Arithmetic, Scientific, Technical | Qwen, LLaMA | C1 |
| Kim et al. (2025b) | Small language models learn enhanced reasoning skills from medical textbooks | 2025 | Reasoning FT (+CoT distillation) | Medical | Mistral, LLaMA | C1 |
| Kim et al. (2025) | CCQA: Generating question from solution can improve inference-time reasoning in SLMs | 2025 | Search | Arithmetic, Commonsense | Other | C1 |
| Lee et al. (2024) | Can small language models help large language models reason better?: LM-guided chain-of-thought | 2024 | Collaboration (+CoT distillation) | Knowledge-intensive | T5 | C1 |
| Lee et al. (2026) | ThinkSafe: Self-Generated Safety Alignment for Reasoning Models | 2026 | Reasoning FT | Arithmetic, Scientific, Safety | Qwen, LLaMA | C1 + C2 |
| Li et al. (2023) | Symbolic chain-of-thought distillation: Small models can also “think” step-by-step | 2023 | CoT distillation | Commonsense, Scientific, Other | OPT | C1 |
| Li et al. (2024a) | Mixed distillation helps smaller language models reason better | 2024 | CoT distillation | Arithmetic, Commonsense | LLaMA, Mistral, T5, GPT-2 | C1 |
| Li et al. (2024b) | Teaching small language models to reason for knowledge-intensive multi-hop question answering | 2024 | Retrieval (+Decomposition) | Knowledge-intensive, Commonsense | T5 | C1 |
| Li et al. (2025b) | Small models struggle to learn from strong reasoners | 2025 | CoT distillation | Arithmetic | Qwen, LLaMA, Gemma | C1 |
| Li et al. (2026) | What Matters For Safety Alignment? | 2026 | Safety evaluation (+CoT distillation) | Safety | Qwen, LLaMA, Mistral, Gemma | C2 |
| Liao et al. (2025) | Neural-symbolic collaborative distillation: Advancing small language models for complex reasoning tasks | 2025 | Neuro-symbolic (+CoT distillation) | General, Arithmetic, Scientific | LLaMA | C1 |
| Liu et al. (2025a) | ProRL: Prolonged reinforcement learning expands reasoning boundaries in large language models | 2025 | RL | Arithmetic, Code, Scientific, General, Other | Qwen | C1 |
| Ma et al. (2025) | Slow Tuning and Low-Entropy Masking for Safe Chain-of-Thought Distillation | 2025 | CoT distillation | General, Scientific, Safety | Qwen, LLaMA | C1 + C2 |
| Magister et al. (2023) | Teaching small language models to reason | 2023 | CoT distillation | Arithmetic, Commonsense | T5 | C1 |
| Manduzio et al. (2024) | Improving small-scale large language models function calling for reasoning tasks | 2024 | CoT distillation | Arithmetic | Mistral | C1 |
| Mitra et al. (2023) | Orca 2: Teaching small language models how to reason | 2023 | CoT distillation | General, Arithmetic | LLaMA | C1 |
| Muennighoff et al. (2025) | s1: Simple test-time scaling | 2025 | Reasoning FT (+Search) | Arithmetic, Scientific | Qwen | C1 |
| Ranaldi et al. (2024) | Aligning large and small language models via chain-of-thought reasoning | 2024 | CoT distillation | Commonsense, Arithmetic, General | LLaMA, Mistral | C1 |
| Ri et al. (2026) | Do Thinking Tokens Help with Safety? | 2026 | Safety evaluation | Safety | Qwen, Phi, Other | C2 |
| Shridhar et al. (2023) | Distilling reasoning capabilities into smaller language models | 2023 | CoT distillation (+Decomposition) | Arithmetic, Commonsense | GPT-2 | C1 |
| Tang et al. (2026) | MACoT: Synthesizing chains of thought for small models via multi-agent collaboration | 2026 | CoT distillation | Arithmetic, Scientific, General | Qwen | C1 |
| Wang et al. (2025d) | LightReasoner: Can small language models teach large language models reasoning? | 2025 | Collaboration (+Latent / efficient) | Arithmetic, General | Qwen | C1 |
| Wang et al. (2026b) | SLM-MUX: Orchestrating small language models for reasoning | 2026 | Collaboration | Arithmetic, Scientific | Gemma, LLaMA, Mistral, Qwen | C1 |
| Wang et al. (2026d) | FERA: Uncertainty-aware federated reasoning for large language models | 2026 | Collaboration | General, Arithmetic | Qwen, LLaMA | C1 |
| Wang et al. (2026e) | Tina: Tiny reasoning models via LoRA | 2026 | RL | Arithmetic, Scientific | Qwen | C1 |
| Xie et al. (2025) | Infir: Crafting effective small language models and multimodal small language models in reasoning | 2025 | Reasoning FT | General, Arithmetic, Code | LLaMA, Qwen, Other | C1 |
| Xu et al. (2025) | Phi-4-mini-reasoning: Exploring the limits of small reasoning language models in math | 2025 | RL (+CoT distillation) | Arithmetic, Scientific, General | Phi | C1 |
| Yan et al. (2023) | From complex to simple: Unraveling the cognitive tree for reasoning with small language models | 2023 | Decomposition | Scientific, Arithmetic | GPT-2, LLaMA | C1 |
| Zelikman et al. (2024) | Quiet-STaR: Language models can teach themselves to think before speaking | 2024 | Latent / efficient (+RL) | Arithmetic, Commonsense | Mistral | C1 |
| Zeng et al. (2025) | SimpleRL-Zoo: Investigating and taming zero reinforcement learning for open base models in the wild | 2025 | RL | Arithmetic | Qwen, LLaMA, Mistral | C1 |
| Zhang et al. (2024c) | Small language models need strong verifiers to self-correct reasoning | 2024 | Verification | Arithmetic, Commonsense, Scientific | LLaMA, Gemma | C1 |
| Zhang et al. (2025) | AdaptThink: Reasoning models can learn when to think | 2025 | Latent / efficient (+RL) | Arithmetic | Qwen | C1 |
| Zhao et al. (2025) | Chain-of-Thought Hijacking | 2025 | Safety evaluation | Safety | Qwen, Other | C2 |
| Zhao et al. (2026b) | Trigreason: Trigger-based collaboration between small and large reasoning models | 2026 | Collaboration | Arithmetic, Scientific, General | Qwen | C1 |
| Zhao et al. (2026a) | MobileLLM-R1: Exploring the limits of sub-billion language model reasoners with open training recipes | 2026 | Reasoning FT (+RL) | Arithmetic, Code, Commonsense | Other | C1 |

## 8. Reproducing the counts and the figure

Requirements: Python 3.10+, `pandas`, `openpyxl`, `matplotlib`, `numpy`.

```bash
# per-source, per-strand and deduplicated counts
python search/prisma_search_counts.py
# corpus-overview figure (writes fig4_overview.pdf and .png)
python figures/plot_fig4.py fig4_overview
```

To change how a paper is coded, edit its row in `coding/coding.py` and rerun the plotting script. Screening decisions can be audited and filtered in `screening/PRISMA_screening_decisions.xlsx` (sheet *Screening 1598*: stage reached, decision and reason for every record).

## License

Code: MIT. Coding data and spreadsheets: CC BY 4.0.
