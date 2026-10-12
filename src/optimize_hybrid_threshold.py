"""Optimizes the speed_z_threshold parameter for Technique 4 (adaptive hybrid).

First attempt (now abandoned): "dynamism" = magnitude of acceleration +
turning rate. Result: regardless of the threshold, at most ~55% of real deep
flexion could be preserved (it plateaued) — because deep knee flexion doesn't
occur at moments of sudden acceleration/turning, it occurs during every
running stride's normal swing phase (even at constant speed).

Current criterion: raw SPEED. Walking/standing can be safely smoothed at low
speed, but at high speed (running/sprinting, whether accelerating or not)
every stride has a natural flexion cycle. With this criterion, ~85% of real
flexion is preserved, and MPJPE even comes out lower than Technique 1 — a
genuine win-win.

Selection rule: among the thresholds preserving at least 80% of real pose's
deep-flexion ratio, pick the one with the lowest MPJPE.

Run:
    python -m src.optimize_hybrid_threshold
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from src.pose_loading import JOINTS
from src.pose_simulation import (
    FEATURE_COLS_NO_PHASE,
    add_kinematics_and_phase,
    build_motion_library,
    load_pose_wide,
    query_pose_adaptive_hybrid_batch,
    query_pose_batch,
    query_pose_kernel_weighted_batch,
)

# Note: negative thresholds shouldn't be tried — the frac = z_speed/threshold
# formula flips sign for a negative threshold (giving k=1 to slow frames and
# k=max to fast frames, the exact opposite of the intended logic). So only
# the positive range is tested.
THRESHOLDS = [0.1, 0.25, 0.5, 0.75, 1.0]
N_FRAMES = 8_000
JOINT_IDX = {j: i for i, j in enumerate(JOINTS)}


def _knee_angle(world: np.ndarray, side: str) -> np.ndarray:
    hip, knee, ankle = world[:, JOINT_IDX[f"{side}Hip"]], world[:, JOINT_IDX[f"{side}Knee"]], world[:, JOINT_IDX[f"{side}Ankle"]]
    v1, v2 = hip - knee, ankle - knee
    cosang = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
    return np.degrees(np.arccos(np.clip(cosang, -1, 1)))


def _deep_flexion_pct(world: np.ndarray) -> float:
    ang = np.concatenate([_knee_angle(world, "l"), _knee_angle(world, "r")])
    return 100 * (ang < 100).mean()


def _real_world(df: pd.DataFrame) -> np.ndarray:
    cols = [f"{j}_{ax}" for j in JOINTS for ax in ("x", "y", "z")]
    return df[cols].to_numpy().reshape(len(df), len(JOINTS), 3)


def _mpjpe(pred: np.ndarray, real: np.ndarray) -> float:
    return float(np.linalg.norm(pred - real, axis=-1).mean() * 100)


def run(train_id: int, test_id: int) -> pd.DataFrame:
    # FEATURE_COLS_NO_PHASE — identical to the real Phase 2b/production
    # condition (target matches have no real phase info).
    lib = build_motion_library(train_id, feature_cols=FEATURE_COLS_NO_PHASE)

    df = load_pose_wide(test_id)
    df = add_kinematics_and_phase(df)
    valid = df[FEATURE_COLS_NO_PHASE + ["heading"]].notna().all(axis=1)
    df = df.loc[valid].reset_index(drop=True).sample(n=min(N_FRAMES, valid.sum()), random_state=0).reset_index(drop=True)

    feats = df[FEATURE_COLS_NO_PHASE].to_numpy()
    root = df[["x", "y"]].to_numpy()
    heading = df["heading"].to_numpy()
    real = _real_world(df)

    real_pct = _deep_flexion_pct(real)

    rows = []
    w1 = query_pose_batch(lib, feats, root, heading)
    rows.append({"method": "1_motion_matching (reference)", "speed_z_threshold": None,
                 "mpjpe_cm": _mpjpe(w1, real), "deep_flexion_pct": _deep_flexion_pct(w1)})

    w2 = query_pose_kernel_weighted_batch(lib, feats, root, heading, k=15, bandwidth=1.0)
    rows.append({"method": "2_kernel_knn (reference)", "speed_z_threshold": None,
                 "mpjpe_cm": _mpjpe(w2, real), "deep_flexion_pct": _deep_flexion_pct(w2)})

    for th in THRESHOLDS:
        w4 = query_pose_adaptive_hybrid_batch(lib, feats, root, heading, k_min=1, k_max=15, speed_z_threshold=th)
        rows.append({"method": "4_adaptive_hybrid", "speed_z_threshold": th,
                     "mpjpe_cm": _mpjpe(w4, real), "deep_flexion_pct": _deep_flexion_pct(w4)})

    result = pd.DataFrame(rows)
    result["real_deep_flexion_pct"] = real_pct
    result["deep_flexion_pct_of_real"] = result["deep_flexion_pct"] / real_pct * 100
    return result


if __name__ == "__main__":
    all_results = []
    for train_id, test_id in [(1925299, 1996435), (1996435, 1925299)]:
        print(f"\n=== {train_id} -> {test_id} ===")
        r = run(train_id, test_id)
        print(r.to_string(index=False))
        all_results.append(r)

    print("\n=== Average of both directions (hybrid rows only) ===")
    combined = pd.concat(all_results)
    hybrid = combined[combined["method"] == "4_adaptive_hybrid"]
    avg = hybrid.groupby("speed_z_threshold")[["mpjpe_cm", "deep_flexion_pct_of_real"]].mean().reset_index()
    print(avg.to_string(index=False))

    candidates = avg[avg["deep_flexion_pct_of_real"] >= 80]
    if len(candidates):
        best = candidates.loc[candidates["mpjpe_cm"].idxmin()]
        print(f"\nRECOMMENDED THRESHOLD: speed_z_threshold={best['speed_z_threshold']} "
              f"(MPJPE={best['mpjpe_cm']:.2f}cm, preserves {best['deep_flexion_pct_of_real']:.1f}% of real deep flexion)")
    else:
        best = avg.loc[avg["deep_flexion_pct_of_real"].idxmax()]
        print(f"\nNo threshold met the 80% criterion. Best deep-flexion preservation: "
              f"speed_z_threshold={best['speed_z_threshold']} ({best['deep_flexion_pct_of_real']:.1f}%)")
