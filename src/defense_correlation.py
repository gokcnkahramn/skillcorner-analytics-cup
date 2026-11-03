"""Phase 3b/3c: relationship between the pose-based fatigue score and two
per-player defensive indicators — pressing event frequency (Phase 3b) and
marking distance (Phase 3c).

Phase 3b decisions (see README "Phase 3b — decisions finalized"):
- Unit of analysis: per-player (not per-team).
- Defense indicator: per-player, per-5-minute-block frequency of
  pressing-related event_subtypes (pressure, recovery_press, pressing,
  counter_press) in `dynamic_events.csv`.
- Expectation: pressing frequency drops as fatigue increases (negative
  correlation) — this link hasn't been established yet in the literature
  (see the 2024+ review), we're testing it here.

Phase 3c decisions (added later — see research_notes/PLANNING_NOTES.md,
"Faz 5 — savunma hipotezinin genişletilmesi"): pressing frequency alone only
touches the "pressure" dimension of the competition's suggested Defensive
Positioning theme ("team shape, spacing, pressure, compactness, marking,
defensive decision-making"). Marking distance (each player's distance to
their nearest opponent) directly addresses the "marking" and "team
shape/compactness" dimensions, which the project otherwise doesn't cover.
- Unit of analysis: per-player, same as Phase 3b.
- Defense indicator: per-player, per-5-minute-block MEAN distance (meters)
  to the nearest opponent, computed directly from Phase 1 tracking (x, y,
  team_id) — no pose needed at all. Unlike pressing (sparse, event-based)
  this is a continuous measurement available at every on-pitch frame, so it
  is NOT subject to the pose-simulation structural limitations documented in
  Faz 2a.5/2a.6 (identity/history-free retrieval) — it should be equally
  reliable on all 20 matches, not just the 2 real-pose ones.
- Expectation: marking distance GROWS as fatigue increases (positive
  correlation) — a fatigued defender closes down less tightly. Note the
  opposite sign convention from pressing (negative = expected there).
- Caveat: this is NOT filtered by ball possession (no reliable possession
  flag per frame in the provided data) — it measures general proximity to
  the nearest opponent at all times, not marking specifically during
  defensive phases. This is a known simplification, stated honestly rather
  than implied to be possession-aware.
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import pearsonr, spearmanr

from src.data_loading import MATCHES_DIR, TRACKING_FPS
from src.fatigue_features import BLOCK_MINUTES, assign_time_blocks

PRESSING_SUBTYPES = ("pressure", "recovery_press", "pressing", "counter_press")


def load_pressing_events(match_id: int) -> pd.DataFrame:
    path = MATCHES_DIR / str(match_id) / f"{match_id}_dynamic_events.csv"
    df = pd.read_csv(path, usecols=["event_subtype", "player_id", "minute_start"])
    df = df[df["event_subtype"].isin(PRESSING_SUBTYPES)].copy()
    df = df.dropna(subset=["player_id"])
    df["player_id"] = df["player_id"].astype(int)
    return df


def compute_pressing_frequency(match_id: int, block_minutes: int = BLOCK_MINUTES) -> pd.DataFrame:
    """Count of pressing-related events per player x 5-minute-block.

    Returns:
        Columns: player_id, block_start_min, pressing_count
    """
    events = load_pressing_events(match_id)
    events["block_start_min"] = (events["minute_start"] // block_minutes) * block_minutes
    freq = events.groupby(["player_id", "block_start_min"], as_index=False).size()
    freq = freq.rename(columns={"size": "pressing_count"})
    return freq


def correlate_fatigue_with_pressing(fatigue_df: pd.DataFrame, match_id: int) -> dict:
    """fatigue_df: output of compute_fatigue_index (for the same match_id).

    Unmatched (player, block) pairs are assumed to have pressing_count=0
    (meaning no pressing event was recorded in that block).
    """
    freq = compute_pressing_frequency(match_id)
    merged = fatigue_df.merge(freq, on=["player_id", "block_start_min"], how="left")
    merged["pressing_count"] = merged["pressing_count"].fillna(0)

    valid = merged.dropna(subset=["fatigue_score"])
    if len(valid) < 5:
        return {"n": len(valid), "pearson_r": float("nan"), "pearson_p": float("nan"),
                "spearman_rho": float("nan"), "spearman_p": float("nan")}

    r, p_r = pearsonr(valid["fatigue_score"], valid["pressing_count"])
    rho, p_rho = spearmanr(valid["fatigue_score"], valid["pressing_count"])
    return {
        "n": len(valid), "pearson_r": r, "pearson_p": p_r,
        "spearman_rho": rho, "spearman_p": p_rho,
        "mean_pressing_count": valid["pressing_count"].mean(),
    }


def _nearest_opponent_dist(frame_df: pd.DataFrame) -> pd.Series:
    """For one frame's rows (all on-pitch players), returns each player's
    distance (m) to the nearest player on the OTHER team_id."""
    teams = frame_df["team_id"].unique()
    out = pd.Series(np.nan, index=frame_df.index)
    if len(teams) != 2:
        return out  # e.g. a frame with only one team detected — skip

    a_idx = frame_df.index[frame_df["team_id"] == teams[0]]
    b_idx = frame_df.index[frame_df["team_id"] == teams[1]]
    a_xy = frame_df.loc[a_idx, ["x", "y"]].to_numpy()
    b_xy = frame_df.loc[b_idx, ["x", "y"]].to_numpy()

    dist = cdist(a_xy, b_xy)
    out.loc[a_idx] = dist.min(axis=1)
    out.loc[b_idx] = dist.min(axis=0)
    return out


def compute_marking_distance(match_id: int, block_minutes: int = BLOCK_MINUTES) -> pd.DataFrame:
    """Per-player, per-5-minute-block mean distance (m) to the nearest
    opponent — computed from Phase 1 tracking only (see module docstring).

    Runs a per-frame groupby (~500K+ rows per match at 10fps), so this is
    noticeably slower than compute_pressing_frequency (event-based, sparse) —
    expect on the order of a minute or more per match across 20 matches.

    Returns:
        Columns: player_id, block_start_min, marking_distance_m
    """
    from src.apply_pose_simulation import PROCESSED_DIR

    df = pd.read_parquet(PROCESSED_DIR / f"{match_id}_player_frames.parquet")
    df = df[df["is_on_pitch"]].dropna(subset=["x", "y", "team_id"]).copy()

    df["marking_distance_m"] = df.groupby("frame", sort=False, group_keys=False).apply(_nearest_opponent_dist)
    df = assign_time_blocks(df, fps=TRACKING_FPS, block_minutes=block_minutes)

    out = df.groupby(["player_id", "block_start_min"], as_index=False)["marking_distance_m"].mean()
    return out


def correlate_fatigue_with_marking_distance(fatigue_df: pd.DataFrame, match_id: int) -> dict:
    """fatigue_df: output of compute_fatigue_index (for the same match_id).

    Expected direction is POSITIVE (opposite of correlate_fatigue_with_pressing):
    a more fatigued player is expected to mark more loosely (larger distance
    to the nearest opponent).
    """
    md = compute_marking_distance(match_id)
    merged = fatigue_df.merge(md, on=["player_id", "block_start_min"], how="left")

    valid = merged.dropna(subset=["fatigue_score", "marking_distance_m"])
    if len(valid) < 5:
        return {"n": len(valid), "pearson_r": float("nan"), "pearson_p": float("nan"),
                "spearman_rho": float("nan"), "spearman_p": float("nan")}

    r, p_r = pearsonr(valid["fatigue_score"], valid["marking_distance_m"])
    rho, p_rho = spearmanr(valid["fatigue_score"], valid["marking_distance_m"])
    return {
        "n": len(valid), "pearson_r": r, "pearson_p": p_r,
        "spearman_rho": rho, "spearman_p": p_rho,
        "mean_marking_distance_m": valid["marking_distance_m"].mean(),
    }


def _load_pose_source(match_id: int):
    from src.apply_pose_simulation import POSE_MATCH_IDS, SIMULATED_DIR
    from src.pose_simulation import load_pose_wide

    if match_id in POSE_MATCH_IDS:
        return load_pose_wide(match_id), 25.0, "real"
    path = SIMULATED_DIR / "4_adaptive_hybrid_knn" / f"{match_id}_pose_simulated.parquet"
    return pd.read_parquet(path), 10.0, "synthetic"


if __name__ == "__main__":
    from src.apply_pose_simulation import POSE_MATCH_IDS, all_match_ids
    from src.data_loading import ROOT
    from src.fatigue_features import compute_fatigue_index

    out_dir = ROOT / "reports" / "fatigue_validation"
    out_dir.mkdir(parents=True, exist_ok=True)

    pressing_rows, marking_rows = [], []
    for match_id in POSE_MATCH_IDS + [m for m in all_match_ids() if m not in POSE_MATCH_IDS]:
        pose_df, fps, kind = _load_pose_source(match_id)
        fatigue_df = compute_fatigue_index(pose_df, fps=fps)

        pr = correlate_fatigue_with_pressing(fatigue_df, match_id)
        pr["match_id"] = match_id
        pr["type"] = kind
        pressing_rows.append(pr)

        mr = correlate_fatigue_with_marking_distance(fatigue_df, match_id)
        mr["match_id"] = match_id
        mr["type"] = kind
        marking_rows.append(mr)

        print(f"{match_id} ({kind}): pressing r={pr['pearson_r']:.3f} (p={pr['pearson_p']:.4f}), "
              f"marking-distance r={mr['pearson_r']:.3f} (p={mr['pearson_p']:.4f})")

    pressing_res = pd.DataFrame(pressing_rows)
    pressing_path = out_dir / "faz3b_pressing_correlation_all_matches.csv"
    pressing_res.to_csv(pressing_path, index=False)

    marking_res = pd.DataFrame(marking_rows)
    marking_path = out_dir / "faz3c_marking_distance_correlation_all_matches.csv"
    marking_res.to_csv(marking_path, index=False)

    print(f"\n{'=' * 70}\nSUMMARY — Phase 3b (pressing frequency, expected NEGATIVE)\n{'=' * 70}")
    for kind in ["real", "synthetic"]:
        sub = pressing_res[pressing_res["type"] == kind]
        neg = (sub["pearson_r"] < 0).sum()
        sig_neg = ((sub["pearson_r"] < 0) & (sub["pearson_p"] < 0.05)).sum()
        print(f"\n--- {kind} ({len(sub)} matches) ---")
        print(f"  Mean Pearson r: {sub['pearson_r'].mean():.3f}")
        print(f"  Mean Spearman rho: {sub['spearman_rho'].mean():.3f}")
        print(f"  Negative direction (expected): {neg}/{len(sub)}, statistically significant negative (p<0.05): {sig_neg}/{len(sub)}")

    print(f"\n{'=' * 70}\nSUMMARY — Phase 3c (marking distance, expected POSITIVE)\n{'=' * 70}")
    for kind in ["real", "synthetic"]:
        sub = marking_res[marking_res["type"] == kind]
        pos = (sub["pearson_r"] > 0).sum()
        sig_pos = ((sub["pearson_r"] > 0) & (sub["pearson_p"] < 0.05)).sum()
        print(f"\n--- {kind} ({len(sub)} matches) ---")
        print(f"  Mean Pearson r: {sub['pearson_r'].mean():.3f}")
        print(f"  Mean Spearman rho: {sub['spearman_rho'].mean():.3f}")
        print(f"  Positive direction (expected): {pos}/{len(sub)}, statistically significant positive (p<0.05): {sig_pos}/{len(sub)}")

    print(f"\nPressing results: {pressing_path}")
    print(f"Marking-distance results: {marking_path}")
