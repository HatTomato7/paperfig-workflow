"""Plot frozen values and their supplied lower/upper bounds."""
import csv
import io
import json
import math
from collections import defaultdict
from hashlib import sha256

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator


COLUMNS = ["group", "day", "estimate", "lower", "upper"]


def plot(csv_path, style_path, out):
    raw = csv_path.read_bytes()
    style_bytes = style_path.read_bytes()
    style = json.loads(style_bytes)
    if style["version"] not in {1, 2} or style["interval_mark"] not in {"band", "whiskers"}:
        raise ValueError("Unsupported style")
    if style["version"] == 2 and style["interval_mark"] != "band":
        raise ValueError("The print style expects supplied limits rendered as bands")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if reader.fieldnames != COLUMNS:
        raise ValueError(f"Expected {COLUMNS}. Got {reader.fieldnames}")
    groups = defaultdict(list)
    seen = set()
    for row in reader:
        if None in row or any(not row[c] or not row[c].strip() for c in COLUMNS):
            raise ValueError(f"Malformed or missing value on line {reader.line_num}")
        group = row["group"]
        day, estimate, lo, hi = (float(row[c]) for c in COLUMNS[1:])
        if not all(map(math.isfinite, (day, estimate, lo, hi))) or day < 0 or not lo <= estimate <= hi:
            raise ValueError(f"Invalid day or interval on line {reader.line_num}")
        key = group, day
        if key in seen:
            raise ValueError(f"Duplicate group/day {key}")
        seen.add(key)
        groups[group].append([day, estimate, lo, hi])
    if not groups or set(groups) != set(style["groups"]):
        raise ValueError("CSV groups must agree with style")

    print_layout = style["version"] == 2
    font = "Arial" if print_layout else "DejaVu Sans"
    settings = {"font.family": font, "font.size": 7 if print_layout else 10, "svg.fonttype": "none",
                "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42}
    if print_layout:
        settings.update({"axes.linewidth": .6, "axes.edgecolor": "#484f51", "text.color": "#22282a",
                         "axes.labelcolor": "#22282a", "xtick.color": "#484f51", "ytick.color": "#484f51",
                         "xtick.direction": "out", "ytick.direction": "out",
                         "xtick.major.width": .6, "ytick.major.width": .6,
                         "xtick.major.size": 2.4, "ytick.major.size": 2.4,
                         "svg.hashsalt": "paperfig-results", "legend.frameon": False})
    with plt.rc_context(settings):
        if print_layout:
            fig, axes = plt.subplots(1, 2, figsize=tuple(mm / 25.4 for mm in style["size_mm"]),
                                     gridspec_kw={"width_ratios": style["panel_ratios"]})
            fig.subplots_adjust(left=.087, right=.974, bottom=.177, top=.79, wspace=.32)
        else:
            fig, axes = plt.subplots(1, 2, figsize=(8, 3.75), layout="constrained")
            fig.suptitle("Synthetic salinity sensor validation", x=.08, ha="left", weight="bold", fontsize=15)
        summary = {}
        for group, ink in style["groups"].items():
            records = sorted(groups[group])
            days, estimates, lo, hi = map(list, zip(*records))
            options = dict(color=ink["color"], marker=ink["marker"], linestyle=ink["line"],
                           lw=style["line_pt"] if print_layout else 1.75,
                           ms=style["marker_pt"] if print_layout else 5)
            if print_layout:
                options.update(markeredgewidth=.7, markerfacecolor=ink["marker_fill"],
                               solid_capstyle="round")
            axes[0].plot(days, estimates, label=group, zorder=3, **options)
            if style["interval_mark"] == "band":
                axes[0].fill_between(days, lo, hi, color=ink["color"],
                                     alpha=style["band_alpha"] if print_layout else .14,
                                     **({"linewidth": 0} if print_layout else {}))
            else:
                axes[0].errorbar(days, estimates,
                                 yerr=[[v-a for v,a in zip(estimates,lo)], [b-v for v,b in zip(estimates,hi)]],
                                 fmt="none", ecolor=ink["color"], elinewidth=1, capsize=4, alpha=.8)
            axes[1].plot(days, [row[3]-row[2] for row in records], **options)
            summary[group] = {"rows":len(records), "first":records[0], "last":records[-1],
                              "representative":records[len(records)//2],
                              "estimate_range":[min(estimates),max(estimates)],
                              "bound_range":[min(lo),max(hi)]}
        for index, (ax, letter, subtitle, ylabel) in enumerate(zip(
            axes, "ab" if print_layout else "AB",
            ("Salinity estimates", "Interval width") if print_layout
            else ("Estimates and supplied limits", "Width of supplied limits"),
            (f"Salinity ({style['unit']})", f"Upper − lower ({style['unit']})"),
        )):
            ax.set_title(f"{letter}   {subtitle}", loc="left", weight="bold", fontsize=8.5 if print_layout else 10)
            ax.set(xlabel="Day", ylabel=ylabel, xticks=sorted({day for _,day in seen}))
            if print_layout:
                ax.yaxis.set_major_locator(MultipleLocator(style["y_step"][index]))
                ax.margins(x=.055)
            else:
                ax.grid(axis="y", color="#dce5e8", linewidth=.7)
            ax.set_axisbelow(True)
        if print_layout:
            handles, labels = axes[0].get_legend_handles_labels()
            fig.legend(handles, labels, ncol=len(labels), loc="lower left", bbox_to_anchor=(.085,.900),
                       borderaxespad=0, handlelength=2.4, columnspacing=1.4)
            fig.text(.974, .927, "Synthetic data  ·  Bands show supplied limits", ha="right",
                     va="center", fontsize=7, color="#596263")
        else:
            axes[0].legend(frameon=False, loc="upper left")
        axes[1].set_ylim(bottom=0)
        for suffix in ("svg","pdf","png"):
            meta = {"Title":"Synthetic salinity sensor validation"}
            if suffix == "svg":
                meta["Date"] = None
            if suffix == "pdf":
                meta["CreationDate"] = None
            fig.savefig(out / f"results.{suffix}", dpi=300 if print_layout else 240, metadata=meta)
        limits = [list(ax.get_ylim()) for ax in axes]
        plt.close(fig)
    audit = {"csv_sha256":sha256(raw).hexdigest(), "style_sha256":sha256(style_bytes).hexdigest(),
             "matplotlib":matplotlib.__version__, "font":font, "axes":"linear",
             "y_limits":limits, "columns":COLUMNS, "units":{"day":"d","values":style["unit"]},
             "row_count":len(seen), "missing":0, "duplicate_keys":0,
             "interval_definition":style["interval_definition"], "groups":summary}
    if print_layout:
        audit.update(size_mm=style["size_mm"], plotted_rows={group: sorted(values) for group, values in groups.items()},
                     interval_widths={group: [row[3] - row[2] for row in sorted(values)]
                                      for group, values in groups.items()})
    (out / "audit.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
