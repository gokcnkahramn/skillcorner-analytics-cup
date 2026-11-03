"""Phase 3a validation: runs 2 tests (substitute freshness pattern +
tracking-only speed cross-validation) on both the 2 real pose matches and the
18 synthetic (simulated) matches produced by Technique 4, reporting the
results in a single consolidated table.

Also runs the substitute-freshness test a SECOND time using tracking-only
`speed_ratio` (compute_speed_index) directly as the "freshness" score,
instead of the pose-based fatigue_score — see research_notes/PLANNING_NOTES.md.
Motivation: the pose-based freshness test is near chance on the 18 synthetic
matches (Faz 2a.5/2a.6: pose-simulation retrieval carries no per-player
identity/history). speed_ratio is REAL measured tracking data, not
simulated, so it isn't subject to that structural limitation — if it scores
meaningfully better on synthetic matches, it's a more defensible primary
freshness signal for the 18-match scope, with pose-fatigue reserved for the
2 real matches where it's reliable.

Run:
    python -m src.validate_fatigue_index
"""

from __future__ import annotations

import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd
from scipy.stats import pearsonr, spearmanr

from src.apply_pose_simulation import POSE_MATCH_IDS, SIMULATED_DIR, all_match_ids
from src.data_loading import ROOT
from src.fatigue_features import (
    compute_fatigue_index,
    compute_speed_index,
    get_late_entry_player_ids,
    substitute_vs_starter_gap,
    trajectory_since_entry,
)
from src.pose_simulation import load_pose_wide

PROCESSED_DIR = ROOT / "data" / "processed"
TECHNIQUE = "4_adaptive_hybrid_knn"
OUT_DIR = ROOT / "reports" / "fatigue_validation"


def _load_pose_source(match_id: int) -> tuple[pd.DataFrame, float, str]:
    if match_id in POSE_MATCH_IDS:
        return load_pose_wide(match_id), 25.0, "real"
    path = SIMULATED_DIR / TECHNIQUE / f"{match_id}_pose_simulated.parquet"
    return pd.read_parquet(path), 10.0, "synthetic"


def validate_match(match_id: int) -> dict:
    pose_df, fps, kind = _load_pose_source(match_id)
    fatigue_df = compute_fatigue_index(pose_df, fps=fps)

    phase1_df = pd.read_parquet(PROCESSED_DIR / f"{match_id}_player_frames.parquet")
    speed_df = compute_speed_index(phase1_df, fps=10)

    merged = fatigue_df.merge(speed_df, on=["player_id", "block_start_min"])
    merged = merged.dropna(subset=["fatigue_score", "speed_ratio"])
    if len(merged) >= 5:
        r, p_r = pearsonr(merged["fatigue_score"], merged["speed_ratio"])
        rho, p_rho = spearmanr(merged["fatigue_score"], merged["speed_ratio"])
    else:
        r = p_r = rho = p_rho = float("nan")

    sub_ids = get_late_entry_player_ids(match_id)
    gap = substitute_vs_starter_gap(fatigue_df, sub_ids)

    # substitute_vs_starter_gap assumes LOWER score = fresher (true for
    # fatigue_score). For speed_ratio it's the opposite (higher = fresher,
    # closer to/above baseline), so we negate it here to reuse the same
    # "lower is fresher" convention and keep n_subs_lower's meaning
    # consistent (a correctly-signed freshness hit) across both signals.
    speed_df = speed_df.assign(inverted_speed_ratio=-speed_df["speed_ratio"])
    gap_speed = substitute_vs_starter_gap(speed_df, sub_ids, score_col="inverted_speed_ratio")
    traj = trajectory_since_entry(fatigue_df, sub_ids, max_blocks=4)
    traj_str = ", ".join(f"{int(row['mean']*1000)}" for _, row in traj.iterrows()) if len(traj) else "-"

    return {
        "match_id": match_id,
        "type": kind,
        "fps": fps,
        "n_player_blocks": len(fatigue_df),
        "pearson_r": r,
        "pearson_p": p_r,
        "spearman_rho": rho,
        "spearman_p": p_rho,
        "n_subs": gap.get("n_subs", 0),
        "n_subs_lower": gap.get("n_subs_lower", 0),
        "sub_avg": gap.get("sub_avg", float("nan")),
        "starter_avg": gap.get("starter_avg", float("nan")),
        "diff_avg": gap.get("diff_avg", float("nan")),
        # speed-based freshness hit count/diff, already sign-flipped to the
        # same "lower/negative = fresher" convention as the pose-based test
        "n_subs_speed": gap_speed.get("n_subs", 0),
        "n_subs_fresher_speed": gap_speed.get("n_subs_lower", 0),
        "diff_avg_speed": gap_speed.get("diff_avg", float("nan")),
        "trend_first4blocks_x1000": traj_str,
    }


if __name__ == "__main__":
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    real_ids = POSE_MATCH_IDS
    synthetic_ids = [m for m in all_match_ids() if m not in POSE_MATCH_IDS]

    rows = []
    for match_id in real_ids + synthetic_ids:
        t1 = time.time()
        try:
            row = validate_match(match_id)
        except Exception as e:
            print(f"{match_id}: ERROR — {e}")
            continue
        rows.append(row)
        print(f"{match_id} ({row['type']}): r={row['pearson_r']:.3f}, rho={row['spearman_rho']:.3f}, "
              f"pose-freshness {row['n_subs_lower']}/{row['n_subs']}, "
              f"speed-freshness {row['n_subs_fresher_speed']}/{row['n_subs_speed']} "
              f"({time.time()-t1:.1f}s)")

    result = pd.DataFrame(rows)
    out_path = OUT_DIR / "fatigue_index_validation_all_matches.csv"
    result.to_csv(out_path, index=False)

    print(f"\n{'=' * 70}\nSUMMARY\n{'=' * 70}")
    for kind in ["real", "synthetic"]:
        sub = result[result["type"] == kind]
        print(f"\n--- {kind} ({len(sub)} matches) ---")
        print(f"  Mean Pearson r: {sub['pearson_r'].mean():.3f}")
        print(f"  Mean Spearman rho: {sub['spearman_rho'].mean():.3f}")
        print(f"  Matches with negative correlation (expected direction): {(sub['pearson_r'] < 0).sum()}/{len(sub)}")

        total_subs = sub["n_subs"].sum()
        total_lower = sub["n_subs_lower"].sum()
        pose_pct = 100 * total_lower / total_subs if total_subs else float("nan")
        print(f"  [pose-based] Total subs: {total_subs}, scored fresher: {total_lower} ({pose_pct:.1f}%)")
        print(f"  [pose-based] Mean diff (sub-starter): {sub['diff_avg'].mean():.4f}")

        total_subs_speed = sub["n_subs_speed"].sum()
        total_fresher_speed = sub["n_subs_fresher_speed"].sum()
        speed_pct = 100 * total_fresher_speed / total_subs_speed if total_subs_speed else float("nan")
        print(f"  [speed-only] Total subs: {total_subs_speed}, scored fresher: {total_fresher_speed} ({speed_pct:.1f}%)")
        print(f"  [speed-only] Mean diff (sub-starter, sign-flipped): {sub['diff_avg_speed'].mean():.4f}")

    print(f"\nAll results: {out_path}")
    print(
        "\nInterpretation guide: compare the [pose-based] vs [speed-only] 'scored fresher' % on "
        "synthetic matches. If speed-only is meaningfully higher, tracking-only speed_ratio is a "
        "more defensible primary freshness signal for the 18-match scope than pose-based "
        "fatigue_score — see research_notes/PLANNING_NOTES.md."
    )
    print(f"Total time: {time.time() - t0:.1f}s")
