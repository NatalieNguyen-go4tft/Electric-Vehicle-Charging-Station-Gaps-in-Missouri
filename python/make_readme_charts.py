"""Static figures for the README. Output: docs/img/*.png"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#b8b7b2"
os.makedirs("docs/img", exist_ok=True)
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

u = pd.read_csv("NP_out/county_fair_share_gap.csv")
picks = set(pd.read_csv("NP_out/priority_counties.csv")["Unit"])
top = u[u["pop"] >= 50_000].nlargest(8, "deficit").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 4.5))
y = range(len(top))
ax.barh([i + 0.2 for i in y], top["expected"], 0.38, color=GRAY, label="Fair-share ports")
ax.barh([i - 0.2 for i in y], top["ports"], 0.38, color=[ORANGE if n in picks else BLUE for n in top["Unit"]],
        label="Existing ports (orange = selected county)")
ax.set_yticks(list(y), top["Unit"])
ax.set_title("Largest charging-port shortfalls (population 50,000+)", loc="left")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig("docs/img/county_port_shortfall.png", dpi=160)

s = pd.read_csv("NP_out/county_sensitivity_results.csv").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 2.6))
bars = ax.barh(s["Unit"], s["all_runs"] * 100, 0.6, color=ORANGE)
ax.bar_label(bars, fmt="%.0f%%", padding=4)
ax.set_xlim(0, 110)
ax.set_title("Share of 216 sensitivity runs that select each county", loc="left")
fig.tight_layout()
fig.savefig("docs/img/county_selection_frequency.png", dpi=160)
