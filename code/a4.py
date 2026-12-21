import io, urllib.request
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import mapclassify
from pathlib import Path
from matplotlib.patches import Patch

REG = "FA24-BED-001"
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
FIG = Path(__file__).resolve().parent.parent / "figures"
FIG.mkdir(exist_ok=True)
AEA = "+proj=aea +lat_1=25 +lat_2=35 +lat_0=30 +lon_0=70 +datum=WGS84 +units=m"
NOTE = "Source: PSLM 2019-20 · Albers equal-area projection"
LABEL = "Food-insecure households (%, FIES 4 or more)"

hh = pd.read_csv(BASE + "pslm_hh_subset.csv")
codes = pd.read_csv(BASE + "geo/pslm2019_district_codes.csv")
raw = urllib.request.urlopen(BASE + "geo/pak_districts_pslm2019.gpkg").read()
world = gpd.read_file(io.BytesIO(raw))

# Q1: weighted district shares
n_file = hh.groupby("dist_code").size().rename("n")
d = hh.dropna(subset=["fies_raw"]).copy()
d["fi"] = (d.fies_raw >= 4).astype(float)

def share(g):
    return 100 * np.average(g.fi, weights=g.hhweight)

s = d.groupby("dist_code")[["fi", "hhweight"]].apply(share).rename("share")
dist = pd.concat([s, n_file], axis=1).reset_index()
m = world.merge(dist, on="dist_code", how="left").to_crs(AEA)
print("Districts:", len(dist), "| map units with a value:", m.share.notna().sum(), "of", len(m))
print("Districts with fewer than 50 households:", (dist.n < 50).sum())
print(dist[dist.n < 50].merge(codes[["dist_code", "pslm_name"]]))

# Q2: quantile and Fisher-Jenks maps
have = m.share.notna()
schemes = {"Quantile": mapclassify.Quantiles(m.share[have], k=5),
           "Fisher-Jenks": mapclassify.FisherJenks(m.share[have], k=5)}
colors = plt.cm.YlOrRd(np.linspace(0.1, 0.9, 5))
small = m[m.n < 50]

def class_map(ax, name):
    sc = schemes[name]
    m[~have].plot(ax=ax, color="lightgrey", edgecolor="white", linewidth=0.3)
    m[have].plot(ax=ax, color=colors[sc.yb], edgecolor="white", linewidth=0.3)
    pts = small.representative_point()
    ax.scatter(pts.x, pts.y, marker="x", color="black", s=22)
    edges = [m.share.min()] + list(sc.bins)
    keys = [Patch(color=colors[i], label=f"{edges[i]:.1f} to {edges[i+1]:.1f}%") for i in range(5)]
    keys.append(Patch(color="lightgrey", label="not surveyed"))
    keys.append(plt.Line2D([], [], marker="x", ls="", color="black", label="fewer than 50 households"))
    ax.legend(handles=keys, title="Food insecure (%)", loc="upper left", fontsize=8, frameon=False)
    ax.set_title(name + " breaks")
    ax.set_axis_off()
    print(name, "breaks:", [round(float(v), 1) for v in edges])

fig, axes = plt.subplots(1, 2, figsize=(16, 8))
for ax, name in zip(axes, schemes):
    class_map(ax, name)
    print(name, "districts per class:", list(schemes[name].counts))
fig.suptitle(f"Food-insecure households by district, Pakistan, 2019-20\n{NOTE}")
plt.tight_layout()
plt.savefig(FIG / "q2_quantile_vs_fisherjenks.svg")
plt.close()

# Q3: provinces
d = d.merge(world[["dist_code", "pslm_prov"]].dropna(), on="dist_code")
prov = d.groupby("pslm_prov")[["fi", "hhweight"]].apply(share)
names = {1: "Khyber Pakhtunkhwa", 2: "Punjab (incl. Islamabad)", 3: "Sindh", 4: "Balochistan"}
print(prov.rename(index=names).round(1))

m["prov_share"] = m.pslm_prov.map(prov)
vmax = m.share.max()
fig, axes = plt.subplots(1, 2, figsize=(16, 8))
for ax, col, name in zip(axes, ["prov_share", "share"], ["Province", "District"]):
    m.plot(column=col, ax=ax, cmap="YlOrRd", vmin=0, vmax=vmax, edgecolor=("face" if col == "prov_share" else "white"),
           linewidth=0.3, missing_kwds={"color": "lightgrey"})
    ax.set_title(name + " shares")
    ax.set_axis_off()
for p, g in m.dropna(subset=["pslm_prov"]).dissolve("pslm_prov").iterrows():
    pt = g.geometry.representative_point()
    axes[0].annotate(f"{prov[p]:.1f}%", (pt.x, pt.y), ha="center", fontsize=10, weight="bold")
axes[0].legend(handles=[Patch(color="lightgrey", label="not surveyed")], loc="upper left", frameon=False)
fig.colorbar(plt.cm.ScalarMappable(plt.Normalize(0, vmax), "YlOrRd"), ax=axes, orientation="horizontal",
             shrink=0.4, label=LABEL)
fig.suptitle(f"Food-insecure households by province and district, Pakistan, 2019-20\n{NOTE}")
plt.savefig(FIG / "q3_province_vs_district.svg", bbox_inches="tight")
plt.close()
for p in prov.index:
    g = m[m.pslm_prov == p].sort_values("share")
    print(names[p], "\n", g.iloc[[0, 1, -2, -1]][["district", "share", "n"]].to_string(index=False))

# Q4: focus district
N = int(REG[-3:])
k = (N - 1) % 126 + 1
code = codes.iloc[k - 1].dist_code
i = m[have].index.get_loc(m.index[m.dist_code == code][0])
row = m[m.dist_code == code].iloc[0]
print("k =", k, "|", row.district, "| share", round(row.share, 1), "| households", int(row.n))
for name, sc in schemes.items():
    print(name, "class:", sc.yb[i] + 1)

# 95% intervals, allowing for clustering of households within PSUs
def interval(g):
    p = np.average(g.fi, weights=g.hhweight)
    z = (g.hhweight * (g.fi - p)).groupby(g.psu).sum()
    se = np.sqrt(len(z) / (len(z) - 1) * ((z - z.mean()) ** 2).sum()) / g.hhweight.sum()
    return pd.Series({"share": 100 * p, "half": 196 * se})

ci = d.groupby("dist_code")[["fi", "hhweight", "psu"]].apply(interval)
ci = ci.join(world.set_index("dist_code").district).join(n_file).sort_values("share")
ci["lo"] = (ci.share - ci.half).clip(lower=0)
ci["hi"] = (ci.share + ci.half).clip(upper=100)
print(ci.loc[[code]])
print("median half-width:", round(ci.half.median(), 1))

# Q5: redesign, every district with its interval
cls = pd.Series(schemes["Quantile"].yb, index=m.dist_code[have])
spans = sum(((ci.lo <= b) & (ci.hi >= b)).astype(int) for b in schemes["Quantile"].bins[:4])
print("intervals crossing at least one quantile break:", int((spans > 0).sum()))

half = int(np.ceil(len(ci) / 2))
fig, axes = plt.subplots(1, 2, figsize=(14, 14), sharex=True)
for ax, part in zip(axes, [ci.iloc[half:], ci.iloc[:half]]):
    y = np.arange(len(part))
    ax.hlines(y, part.lo, part.hi, color="grey", lw=1)
    ax.scatter(part.share, y, c=colors[cls[part.index]], edgecolor="black", linewidth=0.4, zorder=3)
    ax.set_yticks(y, [f"{r.district} ({r.n})" for r in part.itertuples()], fontsize=8)
    for t, c in zip(ax.get_yticklabels(), part.index):
        if c == code:
            t.set_fontweight("bold")
    for b in schemes["Quantile"].bins[:4]:
        ax.axvline(b, color="black", ls=":", lw=0.7)
    ax.set_xlabel(LABEL)
    ax.set_ylim(-1, len(part))
keys = [Patch(color=colors[j], label=f"quantile class {j+1}") for j in range(5)]
fig.legend(handles=keys, loc="lower center", ncol=5, frameon=False)
fig.suptitle("District food insecurity with 95% confidence intervals, Pakistan, 2019-20\n"
             "Source: PSLM 2019-20 · households in brackets · dotted lines are quantile breaks · not a map, so no projection")
plt.tight_layout(rect=(0, 0.02, 1, 0.98))
plt.savefig(FIG / "q5_redesign_intervals.svg")
plt.close()
