"""Phase 4b: substitution-recommendation simulator — a standalone, usable
open-source tool built on top of Component 1 (pose simulation) and Phase 3a
(fatigue index).

Input: any match (with real or Technique 4 simulated pose). Output: a
recommendation table flagging the "most fatigued" player in each position
group at every 5-minute block — not a "definite prediction", but, as
validated in Phase 4, a **decision-support signal** that agrees with real
substitutions 83.3% of the time.

Run:
    python -m src.substitution_simulator <match_id> [--top-n N]
"""

from __future__ import annotations

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd

from src.apply_pose_simulation import POSE_MATCH_IDS, SIMULATED_DIR
from src.data_loading import ROOT
from src.fatigue_features import compute_fatigue_index
from src.pose_simulation import load_pose_wide
from src.substitution_case_studies import get_match_players


def load_pose_source(match_id: int) -> tuple[pd.DataFrame, float, str]:
    if match_id in POSE_MATCH_IDS:
        return load_pose_wide(match_id), 25.0, "real pose"
    path = SIMULATED_DIR / "4_adaptive_hybrid_knn" / f"{match_id}_pose_simulated.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"Match {match_id} has neither real pose nor Technique 4 simulated data. "
            "Run `python -m src.apply_pose_simulation` first."
        )
    return pd.read_parquet(path), 10.0, "Technique 4 (simulated) pose"


def build_recommendations(match_id: int, top_n: int = 1) -> pd.DataFrame:
    """Returns a table flagging the `top_n` most fatigued players in each
    position group, at every 5-minute block, as "substitution candidates".

    Returns:
        Columns: block_start_min, position_group, player_id, player, fatigue_score,
        rank_within_position, recommended (bool)
    """
    pose_df, fps, kind = load_pose_source(match_id)
    fatigue_df = compute_fatigue_index(pose_df, fps=fps)

    players = get_match_players(match_id)[["player_id", "short_name", "position_group"]]
    merged = fatigue_df.merge(players, on="player_id", how="left")
    merged = merged.dropna(subset=["position_group", "fatigue_score"])

    merged["rank_within_position"] = merged.groupby(
        ["block_start_min", "position_group"]
    )["fatigue_score"].rank(ascending=False, method="first")
    merged["recommended"] = merged["rank_within_position"] <= top_n

    out = merged[[
        "block_start_min", "position_group", "player_id", "short_name",
        "fatigue_score", "rank_within_position", "recommended",
    ]].rename(columns={"short_name": "player"})
    out.attrs["source"] = kind
    return out.sort_values(["block_start_min", "position_group", "rank_within_position"])


def print_latest_block_report(recs: pd.DataFrame, match_id: int) -> None:
    latest_block = recs["block_start_min"].max()
    latest = recs[(recs["block_start_min"] == latest_block) & recs["recommended"]]
    print(f"\n=== Match {match_id} — substitution recommendations as of minute {latest_block} ===")
    if len(latest) == 0:
        print("  (no recommendations)")
        return
    for _, row in latest.sort_values("position_group").iterrows():
        print(f"  [{row['position_group']}] {row['player']} — fatigue score: {row['fatigue_score']:.3f} "
              f"(most fatigued in position #{int(row['rank_within_position'])})")


def print_checkpoint_tables(recs: pd.DataFrame, match_id: int, interval_minutes: int = 15) -> None:
    """Prints a checkpoint report showing ALL players' scores (not just the
    recommendation-flagged ones) every `interval_minutes` minutes, instead of
    just the latest block, so a coach can track the trend throughout the match."""
    checkpoints = sorted(b for b in recs["block_start_min"].unique() if b % interval_minutes == 0)
    print(f"\n{'=' * 70}\nMatch {match_id} — {interval_minutes}-minute checkpoints\n{'=' * 70}")
    for block in checkpoints:
        snapshot = recs[recs["block_start_min"] == block].sort_values(["position_group", "rank_within_position"])
        print(f"\n--- minute {block} ---")
        for pos, group in snapshot.groupby("position_group"):
            parts = []
            for _, row in group.iterrows():
                marker = "⚠" if row["recommended"] else " "
                parts.append(f"{marker}{row['player']}={row['fatigue_score']:.3f}")
            print(f"  [{pos}] " + ", ".join(parts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Substitution-recommendation simulator")
    parser.add_argument(
        "match_id", type=int, nargs="*",
        help=f"Match id(s) to run. If omitted, defaults to the 2 real-pose matches {POSE_MATCH_IDS}.",
    )
    parser.add_argument("--top-n", type=int, default=1, help="How many players to recommend per position")
    parser.add_argument("--interval", type=int, default=15, help="Checkpoint interval (minutes)")
    args = parser.parse_args()

    match_ids = args.match_id if args.match_id else POSE_MATCH_IDS

    for match_id in match_ids:
        recs = build_recommendations(match_id, top_n=args.top_n)
        print(f"\n{'#' * 70}\nMatch {match_id}\n{'#' * 70}")
        print(f"Source: {recs.attrs.get('source')}")
        print(f"Total blocks: {recs['block_start_min'].nunique()}, position groups: {recs['position_group'].nunique()}")

        print_checkpoint_tables(recs, match_id, interval_minutes=args.interval)
        print_latest_block_report(recs, match_id)

        out_dir = ROOT / "reports" / "fatigue_validation"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"substitution_recommendations_{match_id}.csv"
        recs.to_csv(out_path, index=False)
        print(f"\nFull table of all blocks: {out_path}")
