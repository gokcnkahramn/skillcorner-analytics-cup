"""Phase 3b: relationship between the pose-based fatigue score and per-player
defensive (pressing) event frequency.

Decisions (see README "Phase 3b — decisions finalized"):
- Unit of analysis: per-player (not per-team).
- Defense indicator: per-player, per-5-minute-block frequency of
  pressing-related event_subtypes (pressure, recovery_press, pressing,
  counter_press) in `dynamic_events.csv`.
- Expectation: pressing frequency drops as fatigue increases (negative
  correlation) — this link hasn't been established yet in the literature
  (see the 2024+ review), we're testing it here.
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd
from scipy.stats import pearsonr, spearmanr

from src.data_loading import MATCHES_DIR
from src.fatigue_features import BLOCK_MINUTES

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

    rows = []
    for match_id in POSE_MATCH_IDS + [m for m in all_match_ids() if m not in POSE_MATCH_IDS]:
        pose_df, fps, kind = _load_pose_source(match_id)
        fatigue_df = compute_fatigue_index(pose_df, fps=fps)
        result = correlate_fatigue_with_pressing(fatigue_df, match_id)
        result["match_id"] = match_id
        result["type"] = kind
        rows.append(result)
        print(f"{match_id} ({kind}): n={result['n']}, Pearson r={result['pearson_r']:.3f} (p={result['pearson_p']:.4f}), "
              f"Spearman rho={result['spearman_rho']:.3f} (p={result['spearman_p']:.4f})")

    res = pd.DataFrame(rows)
    out_path = out_dir / "faz3b_pressing_correlation_all_matches.csv"
    res.to_csv(out_path, index=False)

    print(f"\n{'=' * 70}\nSUMMARY\n{'=' * 70}")
    for kind in ["real", "synthetic"]:
        sub = res[res["type"] == kind]
        neg = (sub["pearson_r"] < 0).sum()
        sig_neg = ((sub["pearson_r"] < 0) & (sub["pearson_p"] < 0.05)).sum()
        print(f"\n--- {kind} ({len(sub)} matches) ---")
        print(f"  Mean Pearson r: {sub['pearson_r'].mean():.3f}")
        print(f"  Mean Spearman rho: {sub['spearman_rho'].mean():.3f}")
        print(f"  Negative direction (expected): {neg}/{len(sub)}, statistically significant negative (p<0.05): {sig_neg}/{len(sub)}")

    print(f"\nAll results: {out_path}")
