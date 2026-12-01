"""Generates presentation-only figures (for the video/slides, not bound by the
README's 2-figure limit) summarizing the project's key quantitative results.
Reads existing report CSVs/tracking data — no new modeling, and every figure
is anonymized: no player names are ever shown, only position groups / team
colors / match-level aggregates (tracking data itself has no names, only
player_id, so this is the natural default, not a special case).

Run as a standalone step, or automatically as part of `python run_pipeline.py`:
    python -m src.make_presentation_figures

Output: reports/figures/{technique_comparison, freshness_test,
defense_correlation, substitution_timing, marking_distance_pitch}.png
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mplsoccer import Pitch

from src.data_loading import ROOT

OUT_DIR = ROOT / "reports" / "figures"
VALIDATION_DIR = ROOT / "reports" / "fatigue_validation"
PROCESSED_DIR = ROOT / "data" / "processed"

REAL_COLOR = "#2E6F9E"
SYNTHETIC_COLOR = "#E08E45"
GOOD_COLOR = "#3B9C5B"
BAD_COLOR = "#C0463C"
TEAM_A_COLOR = "#2E6F9E"
TEAM_B_COLOR = "#C0463C"

plt.rcParams.update({
    "font.size": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#888888",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def fig_technique_comparison():
    """Trade-off scatter: pose error vs. deep-flexion preservation, 4 techniques."""
    techniques = ["1. Motion Matching", "2. Kernel k-NN", "3. RF regression", "4. Adaptive hybrid\n(production)"]
    mpjpe = [28.1, 20.8, 20.2, 23.7]
    flexion = [100, 0.3, 0.01, 78]
    colors = ["#A9A9A9", "#A9A9A9", "#A9A9A9", GOOD_COLOR]
    markers = ["o", "o", "o", "*"]
    sizes = [160, 160, 160, 420]

    offsets = {
        "1. Motion Matching": (0, 14, "center", "bottom"),
        "2. Kernel k-NN": (14, -14, "left", "top"),
        "3. RF regression": (-14, 14, "right", "bottom"),
        "4. Adaptive hybrid\n(production)": (-16, 0, "right", "center"),
    }

    fig, ax = plt.subplots(figsize=(8, 6))
    for name, x, y, c, m, s in zip(techniques, mpjpe, flexion, colors, markers, sizes):
        ax.scatter(x, y, color=c, marker=m, s=s, zorder=3, edgecolor="white", linewidth=1)
        dx, dy, ha, va = offsets[name]
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points",
                    ha=ha, va=va, fontsize=11)

    ax.set_xlabel("Pose error — MPJPE (cm), lower is better")
    ax.set_ylabel("Deep knee-flexion retained (%), higher is better")
    ax.set_xlim(15, 35)
    ax.set_ylim(-18, 110)
    ax.axvspan(15, 24, color=GOOD_COLOR, alpha=0.06, zorder=0)
    ax.axhspan(70, 110, color=GOOD_COLOR, alpha=0.06, zorder=0)
    ax.set_title("Pose-simulation technique trade-off (18-match full scale)\n"
                  "best region: low error AND high flexion retained (top-left)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "technique_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def fig_freshness_test():
    """Dumbbell plot: real vs. synthetic accuracy, pose-based vs. speed-only."""
    v = pd.read_csv(VALIDATION_DIR / "fatigue_index_validation_all_matches.csv")
    rows = []
    for kind in ["real", "synthetic"]:
        sub = v[v["type"] == kind]
        rows.append(("Pose-based", kind, 100 * sub["n_subs_lower"].sum() / sub["n_subs"].sum()))
        rows.append(("Speed-only (tracking)", kind, 100 * sub["n_subs_fresher_speed"].sum() / sub["n_subs_speed"].sum()))
    df = pd.DataFrame(rows, columns=["signal", "type", "pct"])

    signals = list(df["signal"].unique())
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, signal in enumerate(signals):
        real_val = df[(df["signal"] == signal) & (df["type"] == "real")]["pct"].iloc[0]
        synth_val = df[(df["signal"] == signal) & (df["type"] == "synthetic")]["pct"].iloc[0]
        ax.plot([synth_val, real_val], [i, i], color="#999999", linewidth=2, zorder=1)
        ax.scatter(synth_val, i, color=SYNTHETIC_COLOR, s=180, zorder=3,
                   label="Synthetic (18 matches)" if i == 0 else None)
        ax.scatter(real_val, i, color=REAL_COLOR, s=180, zorder=3,
                   label="Real (2 matches)" if i == 0 else None)
        ax.annotate(f"{synth_val:.1f}%", (synth_val, i), xytext=(0, -18),
                    textcoords="offset points", ha="center", fontsize=10)
        ax.annotate(f"{real_val:.1f}%", (real_val, i), xytext=(0, 12),
                    textcoords="offset points", ha="center", fontsize=10)

    ax.axvline(50, color="#999999", linestyle="--", linewidth=1, zorder=0)
    ax.text(50, -0.7, "chance", rotation=90, fontsize=9,
            color="#999999", ha="right", va="bottom")
    ax.set_yticks(range(len(signals)))
    ax.set_yticklabels(signals)
    ax.set_ylim(-0.6, len(signals) - 0.3)
    ax.set_xlim(40, 95)
    ax.set_xlabel("Substitutes scored 'fresher' than starters (%)")
    ax.set_title("Substitute-freshness test: pose-based vs. tracking-only speed_ratio")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "freshness_test.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def fig_defense_correlation():
    """Per-match strip plot: each dot is one match's Pearson r, not just the mean."""
    pressing = pd.read_csv(VALIDATION_DIR / "phase3b_pressing_correlation_all_matches.csv")
    marking = pd.read_csv(VALIDATION_DIR / "phase3c_marking_distance_correlation_all_matches.csv")

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=False)
    rng_seed = 7

    for ax, df, title, expected_sign in [
        (axes[0], pressing, "Pressing frequency\n(expected: negative)", -1),
        (axes[1], marking, "Marking distance to nearest opponent\n(expected: positive)", 1),
    ]:
        for i, kind in enumerate(["real", "synthetic"]):
            sub = df[df["type"] == kind]
            jitter = pd.Series(range(len(sub))).apply(
                lambda k: i + ((k % 5) - 2) * 0.03
            ).to_numpy()
            colors = [GOOD_COLOR if (r * expected_sign) > 0 else BAD_COLOR for r in sub["pearson_r"]]
            ax.scatter(jitter, sub["pearson_r"], color=colors, s=50, alpha=0.8, zorder=3)
            mean_r = sub["pearson_r"].mean()
            ax.scatter([i], [mean_r], color="black", marker="_", s=600, zorder=4, linewidth=2.5)

        ax.axhline(0, color="#444444", linewidth=1, zorder=1)
        ax.set_xticks([0, 1])
        ax.set_xticklabels([f"Real\n(2 matches)", f"Synthetic\n(18 matches)"])
        ax.set_ylabel("Pearson r (fatigue vs. indicator), per match")
        ax.set_title(title)
        ax.set_xlim(-0.5, 1.5)

    fig.suptitle("Fatigue vs. defensive indicators — one dot per match, black bar = mean", fontsize=13, y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "defense_correlation.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def fig_substitution_timing():
    """Match-minute timeline: each substitution case plotted at its exit minute."""
    cases = pd.read_csv(VALIDATION_DIR / "phase4_substitution_case_studies.csv")
    cases = cases.sort_values(["match_id", "exit_minute"]).reset_index(drop=True)
    higher = (cases["diff"] > 0).sum()
    total = len(cases)

    match_ids = sorted(cases["match_id"].unique())
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for row_i, mid in enumerate(match_ids):
        sub = cases[cases["match_id"] == mid].sort_values("exit_minute").reset_index(drop=True)
        ax.axhline(row_i, color="#dddddd", linewidth=8, zorder=0)
        colors = [GOOD_COLOR if d > 0 else BAD_COLOR for d in sub["diff"]]
        ax.scatter(sub["exit_minute"], [row_i] * len(sub), color=colors, s=160,
                   zorder=3, edgecolor="white", linewidth=1)

    ax.set_yticks(range(len(match_ids)))
    ax.set_yticklabels([f"Match {i+1}" for i in range(len(match_ids))])
    ax.set_xlim(0, 95)
    ax.set_ylim(-0.6, len(match_ids) - 0.1)
    ax.set_xlabel("Match minute of substitution")
    ax.scatter([], [], color=GOOD_COLOR, s=120, label="Subbed-off player scored higher (expected)")
    ax.scatter([], [], color=BAD_COLOR, s=120, label="Scored lower/equal")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    fig.suptitle(f"Substitution timing (anonymized) — {higher}/{total} = {100*higher/total:.1f}% in the expected direction",
                 fontsize=12.5, y=1.08)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "substitution_timing.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def fig_marking_distance_pitch():
    """One real tracking frame rendered on an actual pitch: both teams' positions
    plus the marking-distance line (each player to their nearest opponent) for a
    single illustrative player — a literal picture of the Phase 3c metric.
    No player names are used anywhere (tracking data only carries player_id)."""
    from scipy.spatial.distance import cdist

    match_id = 1925299
    df = pd.read_parquet(PROCESSED_DIR / f"{match_id}_player_frames.parquet")
    on = df[df["is_on_pitch"]].dropna(subset=["x", "y", "team_id"])
    counts = on.groupby("frame")["player_id"].nunique()
    frame_id = counts[counts >= 20].index[len(counts[counts >= 20]) // 2]
    snap = on[on["frame"] == frame_id].reset_index(drop=True)

    teams = snap["team_id"].unique()
    a = snap[snap["team_id"] == teams[0]]
    b = snap[snap["team_id"] == teams[1]]
    dist = cdist(a[["x", "y"]].to_numpy(), b[["x", "y"]].to_numpy())
    nearest_dist = dist.min(axis=1)
    # pick the player whose marking distance is closest to the typical (median)
    # value across the pitch, so the illustration is representative, not an outlier
    highlight_idx = np.abs(nearest_dist - np.median(nearest_dist)).argmin()
    nearest_b_idx = dist[highlight_idx].argmin()

    pitch = Pitch(pitch_type="skillcorner", pitch_length=105, pitch_width=68,
                  pitch_color="#F7F7F2", line_color="#444444")
    fig, ax = pitch.draw(figsize=(10, 7))

    pitch.scatter(a["x"], a["y"], color=TEAM_A_COLOR, s=240, ax=ax, zorder=3, edgecolor="white")
    pitch.scatter(b["x"], b["y"], color=TEAM_B_COLOR, s=240, ax=ax, zorder=3, edgecolor="white")

    p1 = a.iloc[highlight_idx]
    p2 = b.iloc[nearest_b_idx]
    pitch.lines(p1["x"], p1["y"], p2["x"], p2["y"], ax=ax, color="black",
                linestyle="--", linewidth=2, zorder=2)
    mid_x, mid_y = (p1["x"] + p2["x"]) / 2, (p1["y"] + p2["y"]) / 2
    marking_m = ((p1["x"] - p2["x"]) ** 2 + (p1["y"] - p2["y"]) ** 2) ** 0.5
    ax.annotate(f"{marking_m:.1f} m", (mid_x, mid_y), xytext=(0, 10),
                textcoords="offset points", ha="center", fontsize=12, fontweight="bold")

    pitch.scatter([], [], color=TEAM_A_COLOR, s=120, ax=ax, label="Team A")
    pitch.scatter([], [], color=TEAM_B_COLOR, s=120, ax=ax, label="Team B")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, frameon=False)
    ax.set_title("Marking distance — the Phase 3c defensive indicator\n"
                  "(dashed line: a player to their nearest opponent, this snapshot)", fontsize=13)
    fig.savefig(OUT_DIR / "marking_distance_pitch.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig_technique_comparison()
    fig_freshness_test()
    fig_defense_correlation()
    fig_substitution_timing()
    fig_marking_distance_pitch()
    print(f"Saved 5 figures under {OUT_DIR}")
