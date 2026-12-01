"""Regenerate the corpus-overview figure for the 63 core papers.
Panels (a)-(c): core papers only, from coding/coding.py.
Panels (d)-(f): every cited study with a deployment / security / privacy finding (core + supporting).

Usage (from the repository root):  python figures/plot_fig4.py [output_basename]
Writes <output_basename>.pdf and .png (default: figures/fig4_overview)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "coding"))
from collections import Counter
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from coding import P, NEW, GROUP
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"], "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})
ALL = P + NEW
N = len(ALL)
ROWS = ["CoT distillation", "Reasoning FT", "RL", "Neuro-symbolic", "Decomposition", "Search", "Verification", "Collaboration", "Retrieval", "Latent / efficient", "Safety evaluation"]
COLS = ["Arithmetic", "Commonsense", "Scientific", "General", "Code", "Medical", "Legal", "Knowledge-intensive", "Technical", "Safety", "Other"]
rowc, colc, cell, fam, yr = Counter(), Counter(), Counter(), Counter(), Counter()
for lab, y, p, s, d, f in ALL:
    ms = set([p] + s)
    for m in ms: rowc[m] += 1
    for x in d: colc[x] += 1
    for m in ms:
        for x in d: cell[(m, x)] += 1
    for x in f: fam[x] += 1
    yr[(y, GROUP[p])] += 1

fig = plt.figure(figsize=(7.6, 8.4))
gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.0], hspace=0.62)
top = gs[0].subgridspec(1, 3, width_ratios=[2.1, 0.9, 0.95], wspace=0.5)
bot = gs[1].subgridspec(2, 2, width_ratios=[1, 1], height_ratios=[1.15, 0.85], wspace=0.75, hspace=0.95)

# (a) heatmap
ax = fig.add_subplot(top[0])
import numpy as np
M = np.array([[cell[(r, c)] for c in COLS] for r in ROWS])
ax.imshow(np.where(M == 0, np.nan, M), cmap="Blues", vmin=-3, vmax=M.max() + 2, aspect="auto")
ax.set_facecolor("#f4f8fc")
for i in range(len(ROWS)):
    for j in range(len(COLS)):
        if M[i, j]: ax.text(j, i, M[i, j], ha="center", va="center", fontsize=6.5, color="white" if M[i, j] > 10 else "black")
ax.set_yticks(range(len(ROWS)), [f"{r} ({rowc[r]})" for r in ROWS])
ax.set_xticks(range(len(COLS)), [f"{c} ({colc[c]})" for c in COLS], rotation=45, ha="right", rotation_mode="anchor")
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
ax.set_title("(a) Method family × domain (papers per cell)", fontsize=8)

# (b) model families
ax = fig.add_subplot(top[1])
fams = sorted(fam.items(), key=lambda kv: (kv[1], kv[0] != "Other"))
ax.barh([k for k, _ in fams], [v for _, v in fams], color="#4c72b0", height=0.65)
for i, (_, v) in enumerate(fams): ax.text(v + 0.4, i, v, va="center", fontsize=6.5)
ax.set_xlabel("Papers"); ax.set_title("(b) Model families", fontsize=8)

# (c) papers by year, 2026 partial
ax = fig.add_subplot(top[2])
G = ["Training-time", "Inference-time", "Knowledge", "Latent/efficient", "Safety evaluation (C2)"]
GC = ["#4c72b0", "#dd8452", "#55a868", "#8172b3", "#c44e52"]
years = [2023, 2024, 2025, 2026]
bottom = np.zeros(4)
for g, c in zip(G, GC):
    v = np.array([yr[(y, g)] for y in years])
    ax.bar(range(4), v, bottom=bottom, color=c, width=0.7, label=g,
           hatch=["", "", "", "///"], edgecolor="white", linewidth=0.3)
    bottom += v
for i, t in enumerate(bottom): ax.text(i, t + 0.5, int(t), ha="center", fontsize=6.5)
ax.set_xticks(range(4), ["2023", "2024", "2025", "2026*"], fontsize=6.5)
ax.set_ylabel("Papers"); ax.set_ylim(0, bottom.max() + 22)
ax.set_title("(c) Papers by year", fontsize=8)
ax.legend(fontsize=5.6, frameon=False, loc="upper left", bbox_to_anchor=(-0.05, 1.0), handlelength=1.2)
ax.text(0.5, -0.17, "*2026: January–August only", transform=ax.transAxes, ha="center", fontsize=5.8, style="italic")

def stacked(ax, rows, core_c, sup_c, title, xmax, legend=False):
    rows = rows[::-1]
    y = range(len(rows))
    core = [r[1] for r in rows]; sup = [r[2] for r in rows]
    ax.barh(y, core, color=core_c, height=0.65, label="Core papers")
    ax.barh(y, sup, left=core, color=sup_c, height=0.65, label="Supporting studies")
    for i, (c, s) in enumerate(zip(core, sup)): ax.text(c + s + 0.15, i, c + s, va="center", fontsize=6.5)
    ax.set_yticks(list(y), [r[0] for r in rows]); ax.set_xlim(0, xmax); ax.set_xlabel("Studies")
    ax.set_title(title, fontsize=8)
    ax.xaxis.get_major_locator().set_params(integer=True)
    if legend: ax.legend(fontsize=6, frameon=False, loc="lower right")

# (d) deployment choices: (label, core, supporting)
D = [("Token budgets / length control", 10, 3), ("Quantization", 2, 9), ("Reasoning distillation", 6, 4),
     ("Edge–cloud escalation", 4, 6), ("Latent / looped reasoning", 4, 4), ("Retrieval grounding", 3, 4),
     ("Pruning", 1, 6), ("Test-time compute", 3, 3), ("On-device execution / export", 0, 6),
     ("Federated training", 3, 2), ("Memory / KV cache", 0, 4), ("Speculative decoding", 0, 2)]
ax = fig.add_subplot(bot[:, 0])
stacked(ax, D, "#5b3f8c", "#c9b8e3", "(d) Deployment choices studied\n(31 of 63 core papers; 46 supporting studies)", 15, True)
E = [("Jailbreaks and safety loss", 7, 9), ("Backdoors and data poisoning", 0, 7), ("Compression-activated attacks", 0, 4),
     ("Routing and evaluator attacks", 0, 3), ("Reasoning-cost inflation", 0, 3), ("Hidden latent misalignment", 0, 2), ("Retrieval poisoning", 0, 2)]
ax = fig.add_subplot(bot[0, 1])
stacked(ax, E, "#9b2222", "#eab3b3", "(e) Security attacks and safety studied\n(7 of 63 core papers; 28 supporting studies)", 18)
F = [("Federated or DP training", 3, 1), ("Privacy-aware escalation", 0, 2), ("Side channels and latent states", 0, 2),
     ("Data extraction from retrieval", 0, 2), ("Trace leakage", 0, 2), ("Regulation-aware reasoning", 1, 0)]
ax = fig.add_subplot(bot[1, 1])
stacked(ax, F, "#1f6f78", "#a9d6da", "(f) Privacy attacks and protection\n(4 of 63 core papers; 8 supporting studies)", 5)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig4_overview")
fig.savefig(out + ".pdf", bbox_inches="tight"); fig.savefig(out + ".png", dpi=300, bbox_inches="tight")
print("core papers:", N, dict(sorted(Counter(y for _, y, *_ in ALL).items())))
