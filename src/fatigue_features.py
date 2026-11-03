"""Phase 3a: deriving fatigue indicators from pose (real or Technique 4 simulated).

Decisions (see README "Phase 3a — decisions finalized"):
- Features: trunk lean, knee flexion (min of left/right), ankle ground-contact
  ratio. Stride frequency is NOT in this module — only reliable in 25fps real
  pose, not in 10fps simulated data; will be addressed in a separate
  validation script.
- Normalization: ABSOLUTE DEVIATION ratio relative to the player's own first
  15 minutes (baseline). Direction (increase/decrease) isn't used, because a
  2024+ literature review showed the direction of change with fatigue is
  inconsistent/individual-dependent for both trunk lean and knee flexion —
  "how far it has drifted from its fresh state" (direction-independent) is a
  more defensible fatigue indicator.
- Time resolution: 5-minute blocks (Mohr/Krustrup convention).
- Composite index: equal-weighted average of the normalized deviations.

Simplification note: Technique 4's 18-match output only keeps 11 joints (no
heel/toe) — so ground contact is defined SOLELY by ankle (lAnkle/rAnkle)
height; the forefoot/heel distinction mentioned in the original plan isn't
made here (to stay consistent across all 20 matches).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_loading import MATCHES_DIR

ANKLE_CONTACT_THRESHOLD_M = 0.08
BLOCK_MINUTES = 5
BASELINE_MINUTES = 15

REQUIRED_JOINTS = ("midHip", "neck", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle")


def _angle_from_vertical(vec: np.ndarray) -> np.ndarray:
    """vec: (n, 3) (dx, dy, dz) -> deviation angle from the vertical (z) axis, degrees."""
    norm = np.linalg.norm(vec, axis=1)
    cos_a = vec[:, 2] / (norm + 1e-9)
    return np.degrees(np.arccos(np.clip(cos_a, -1, 1)))


def _joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """a,b,c: (n,3) — angle at b (e.g. hip-knee-ankle -> knee angle), degrees."""
    v1, v2 = a - b, c - b
    cos_a = (v1 * v2).sum(axis=1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
    return np.degrees(np.arccos(np.clip(cos_a, -1, 1)))


def add_pose_fatigue_raw_features(df: pd.DataFrame) -> pd.DataFrame:
    """Adds per-frame raw features: trunk_lean_deg, knee_flexion_min_deg,
    ankle_contact (bool). df must have {joint}_x/_y/_z columns for
    REQUIRED_JOINTS (both real pose_wide and Technique 4 simulated output
    match this format)."""
    df = df.copy()

    def xyz(j):
        return df[[f"{j}_x", f"{j}_y", f"{j}_z"]].to_numpy()

    trunk_vec = xyz("neck") - xyz("midHip")
    df["trunk_lean_deg"] = _angle_from_vertical(trunk_vec)

    knee_l = _joint_angle(xyz("lHip"), xyz("lKnee"), xyz("lAnkle"))
    knee_r = _joint_angle(xyz("rHip"), xyz("rKnee"), xyz("rAnkle"))
    df["knee_flexion_min_deg"] = np.minimum(knee_l, knee_r)

    ankle_z_min = np.minimum(df["lAnkle_z"].to_numpy(), df["rAnkle_z"].to_numpy())
    df["ankle_contact"] = ankle_z_min < ANKLE_CONTACT_THRESHOLD_M

    return df


def assign_time_blocks(df: pd.DataFrame, fps: float, block_minutes: int = BLOCK_MINUTES) -> pd.DataFrame:
    """Adds a block index and block-start-minute from the `frame` column
    (game clock, continuous count including periods)."""
    df = df.copy()
    frames_per_block = fps * 60 * block_minutes
    df["block"] = (df["frame"] // frames_per_block).astype(int)
    df["block_start_min"] = df["block"] * block_minutes
    return df


def compute_fatigue_index(
    df: pd.DataFrame, fps: float, player_col: str = "player_id",
    block_minutes: int = BLOCK_MINUTES, baseline_minutes: int = BASELINE_MINUTES,
) -> pd.DataFrame:
    """Phase 3a main function: composite fatigue score per player x 5min-block.

    Args:
        df: a table with `frame`, `player_id`, and {j}_x/_y/_z columns for
            REQUIRED_JOINTS (real pose_wide or Technique 4 simulated output).
        fps: the frequency of df's time axis (25 for real pose, 10 for
            Technique 4 simulated output — produced on the tracking clock).

    Returns:
        Columns: player_id, block, block_start_min, n_frames,
        trunk_lean_mean_deg, knee_flexion_mean_deg, ankle_contact_ratio,
        trunk_lean_dev, knee_flexion_dev, ankle_contact_dev, fatigue_score
    """
    df = add_pose_fatigue_raw_features(df)
    df = assign_time_blocks(df, fps=fps, block_minutes=block_minutes)

    # IMPORTANT: the baseline must be the first 15 minutes since the player's
    # OWN entry onto the pitch, not the first 15 minutes of ABSOLUTE match
    # time — otherwise a late-entering substitute would have no baseline data
    # at all (NaN score). This is also required for the "fresh entry" test to
    # work correctly.
    first_frame = df.groupby(player_col)["frame"].transform("min")
    df["minutes_since_entry"] = (df["frame"] - first_frame) / fps / 60

    blocked = df.groupby([player_col, "block", "block_start_min"], as_index=False).agg(
        n_frames=("frame", "size"),
        trunk_lean_mean_deg=("trunk_lean_deg", "mean"),
        knee_flexion_mean_deg=("knee_flexion_min_deg", "mean"),
        ankle_contact_ratio=("ankle_contact", "mean"),
        minutes_since_entry_mean=("minutes_since_entry", "mean"),
    )

    baseline = (
        df[df["minutes_since_entry"] < baseline_minutes]
        .groupby(player_col)[["trunk_lean_deg", "knee_flexion_min_deg", "ankle_contact"]]
        .mean()
        .rename(columns={
            "trunk_lean_deg": "baseline_trunk_lean_mean_deg",
            "knee_flexion_min_deg": "baseline_knee_flexion_mean_deg",
            "ankle_contact": "baseline_ankle_contact_ratio",
        })
    )
    blocked = blocked.merge(baseline, on=player_col, how="left")

    def rel_dev(value_col, baseline_col):
        base = blocked[baseline_col]
        return (blocked[value_col] - base).abs() / base.replace(0, np.nan)

    blocked["trunk_lean_dev"] = rel_dev("trunk_lean_mean_deg", "baseline_trunk_lean_mean_deg")
    blocked["knee_flexion_dev"] = rel_dev("knee_flexion_mean_deg", "baseline_knee_flexion_mean_deg")
    # ankle_contact_ratio is already a 0-1 ratio — a RELATIVE deviation from
    # baseline blows up when baseline is near zero (observed: max ~3.1).
    # Using the ABSOLUTE difference instead (already naturally on a 0-1 scale,
    # more stable).
    blocked["ankle_contact_dev"] = (
        blocked["ankle_contact_ratio"] - blocked["baseline_ankle_contact_ratio"]
    ).abs()

    blocked["fatigue_score"] = blocked[
        ["trunk_lean_dev", "knee_flexion_dev", "ankle_contact_dev"]
    ].mean(axis=1, skipna=True)

    # Which block in the player's own sequence (0=first observed block) — for
    # examining late-entering substitutes' "post-entry trend" (warm-up/settling effect).
    blocked = blocked.sort_values([player_col, "block"])
    blocked["blocks_since_entry"] = blocked.groupby(player_col).cumcount()

    return blocked.drop(columns=[c for c in blocked.columns if c.startswith("baseline_")])


def compute_speed_index(
    df: pd.DataFrame, fps: float, player_col: str = "player_id",
    block_minutes: int = BLOCK_MINUTES, baseline_minutes: int = BASELINE_MINUTES,
) -> pd.DataFrame:
    """Independent tracking-only (pose-free) cross-validation indicator: speed
    ratio relative to the player's own first 15 minutes (same baseline logic).

    A simple interpretation of the Mohr/Krustrup convention's "decline in
    high-intensity running as the match progresses" finding. For the Phase 1
    table (`speed_mps`, 10fps).

    Returns:
        Columns: player_id, block, block_start_min, speed_mean_mps, speed_ratio
        (1.0 = same as baseline, <1.0 = slower than baseline)
    """
    df = df[df["is_on_pitch"]].copy()
    df = assign_time_blocks(df, fps=fps, block_minutes=block_minutes)

    first_frame = df.groupby(player_col)["frame"].transform("min")
    df["minutes_since_entry"] = (df["frame"] - first_frame) / fps / 60

    blocked = df.groupby([player_col, "block", "block_start_min"], as_index=False).agg(
        n_frames=("frame", "size"),
        speed_mean_mps=("speed_mps", "mean"),
    )

    baseline = (
        df[df["minutes_since_entry"] < baseline_minutes]
        .groupby(player_col)["speed_mps"].mean()
        .rename("baseline_speed_mps")
    )
    blocked = blocked.merge(baseline, on=player_col, how="left")
    blocked["speed_ratio"] = blocked["speed_mean_mps"] / blocked["baseline_speed_mps"]

    return blocked.drop(columns=["baseline_speed_mps"])


def get_late_entry_player_ids(match_id: int, min_start_frame: int = 100) -> list[int]:
    """Extracts, from match.json, the id list of players who entered the
    pitch later rather than right at the start of the match (substitutes)."""
    path = MATCHES_DIR / str(match_id) / f"{match_id}_match.json"
    with path.open(encoding="utf-8") as f:
        m = json.load(f)
    subs = []
    for p in m["players"]:
        total = (p.get("playing_time") or {}).get("total") or {}
        start_frame = total.get("start_frame")
        if start_frame is not None and start_frame > min_start_frame:
            subs.append(p["id"])
    return subs


def substitute_vs_starter_gap(
    fatigue_df: pd.DataFrame, sub_ids: list[int], player_col: str = "player_id",
    score_col: str = "fatigue_score",
) -> dict:
    """Compares substitutes' score in their first block on the pitch against
    the average of full-match players (already on the pitch in block 0) at
    the same minute. A negative 'diff_avg' = substitutes are fresher (expected).

    score_col: which column to treat as the "freshness" score. Defaults to
    the pose-based fatigue_score, but this works equally with any per-block
    score sharing the same (player_col, block, block_start_min) structure —
    e.g. compute_speed_index's tracking-only `speed_ratio`, to test whether a
    pose-free signal is a better/worse freshness indicator (see
    src/validate_fatigue_index.py).
    """
    first_block_per_player = fatigue_df.groupby(player_col)["block_start_min"].min()
    starter_ids = first_block_per_player[first_block_per_player == 0].index.tolist()

    rows = []
    for pid in sub_ids:
        sub_rows = fatigue_df[fatigue_df[player_col] == pid].sort_values("block")
        if len(sub_rows) == 0:
            continue
        first = sub_rows.iloc[0]
        same_minute_starters = fatigue_df[
            fatigue_df[player_col].isin(starter_ids) & (fatigue_df["block_start_min"] == first.block_start_min)
        ]
        if len(same_minute_starters) == 0:
            continue
        rows.append({
            "player_id": pid,
            "entry_minute": first.block_start_min,
            "sub_score": first[score_col],
            "starter_avg": same_minute_starters[score_col].mean(),
        })
    if not rows:
        return {"n_subs": 0}

    cmp = pd.DataFrame(rows)
    cmp["diff"] = cmp["sub_score"] - cmp["starter_avg"]
    return {
        "n_subs": len(cmp),
        "n_subs_lower": int((cmp["diff"] < 0).sum()),
        "sub_avg": cmp["sub_score"].mean(),
        "starter_avg": cmp["starter_avg"].mean(),
        "diff_avg": cmp["diff"].mean(),
    }


def trajectory_since_entry(fatigue_df: pd.DataFrame, sub_ids: list[int], max_blocks: int = 6) -> pd.DataFrame:
    """Returns the average score trend for substitutes over the first
    `max_blocks` blocks after entering the pitch (to see the warm-up/settling effect)."""
    sub_rows = fatigue_df[fatigue_df["player_id"].isin(sub_ids) & (fatigue_df["blocks_since_entry"] < max_blocks)]
    return sub_rows.groupby("blocks_since_entry")["fatigue_score"].agg(["mean", "count"]).reset_index()
