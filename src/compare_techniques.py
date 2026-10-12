"""Compares pose-simulation techniques with a shared metric + statistics
battery, saving each technique's data and results SEPARATELY.

Techniques (see reports/2024 pose simulation techniques.md):
1. Motion Matching (nearest 1 neighbor) — the original Phase 2a method
2. Kernel-weighted k-NN regression (Nadaraya-Watson, k=15)
3. Learned regression (Random Forest)
4. Adaptive hybrid k-NN (speed-based k blending)

For each technique: MPJPE + PA-MPJPE are computed on a SEQUENTIAL
(bootstrap-compatible) sample; for each match-direction, a block-bootstrap
BCa 95% CI is computed, and the two directions are pooled with HKSJ k=2
meta-analysis (src/stats_validation.py).

Run:
    python -m src.compare_techniques
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from src.data_loading import ROOT
from src.pose_loading import JOINTS
from src.pose_metrics import pa_mpjpe_cm
from src.pose_regression_model import build_regression_model, query_pose_regression
from src.pose_simulation import (
    FEATURE_COLS_WITH_PHASE,
    add_kinematics_and_phase,
    build_motion_library,
    load_pose_wide,
    query_pose,
    query_pose_adaptive_hybrid,
    query_pose_kernel_weighted,
)
from src.export_excel_report import write_technique_report
from src.stats_validation import BootstrapResult, format_report, hksj_pool_k2, moving_block_bootstrap_bca

OUT_DIR = ROOT / "reports" / "technique_comparison"
MATCH_PAIRS = [(1925299, 1996435), (1996435, 1925299)]
N_FRAMES = 15_000
SEED = 0


def _sequential_eval_sample(test_match_id: int, n_frames: int, seed: int = 0) -> pd.DataFrame:
    """A test sample that preserves sequential order for bootstrapping: long
    segments are concatenated in random order until n_frames is reached
    (each segment itself stays in order)."""
    df = load_pose_wide(test_match_id)
    df = add_kinematics_and_phase(df)
    valid = df[FEATURE_COLS_WITH_PHASE[:3] + ["heading"]].notna().all(axis=1)
    df = df.loc[valid].reset_index(drop=True)

    rng = np.random.default_rng(seed)
    seg_lengths = df.groupby(["player_id", "segment_id"]).size()
    long_segs = seg_lengths[seg_lengths >= 500].index.tolist()
    rng.shuffle(long_segs)

    chunks = []
    total = 0
    for pid, sid in long_segs:
        seg = df[(df["player_id"] == pid) & (df["segment_id"] == sid)].sort_values("frame")
        chunks.append(seg)
        total += len(seg)
        if total >= n_frames:
            break
    out = pd.concat(chunks, ignore_index=True)
    return out.iloc[:n_frames].reset_index(drop=True)


def _real_pose_array(df: pd.DataFrame) -> np.ndarray:
    cols = [f"{j}_{ax}" for j in JOINTS for ax in ("x", "y", "z")]
    return df[cols].to_numpy().reshape(len(df), len(JOINTS), 3)


def _frame_mpjpe(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    """(N, n_joints, 3), (N, n_joints, 3) -> (N,) mean error per frame (cm)."""
    return np.linalg.norm(pred - real, axis=-1).mean(axis=-1) * 100


def _frame_pa_mpjpe(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    out = np.empty(len(pred))
    for i in range(len(pred)):
        out[i] = np.nanmean(pa_mpjpe_cm(pred[i], real[i]))
    return out


def evaluate_motion_matching(train_id: int, test_id: int) -> tuple[np.ndarray, np.ndarray]:
    lib = build_motion_library(train_id)
    test_df = _sequential_eval_sample(test_id, N_FRAMES, SEED)
    real = _real_pose_array(test_df)

    preds = np.stack([
        query_pose(lib, row.speed, row.accel, row.turning_rate, row.phase, row.x, row.y, row.heading)
        for row in test_df.itertuples(index=False)
    ])
    return _frame_mpjpe(preds, real), _frame_pa_mpjpe(preds, real)


def evaluate_kernel_weighted(train_id: int, test_id: int) -> tuple[np.ndarray, np.ndarray]:
    lib = build_motion_library(train_id)
    test_df = _sequential_eval_sample(test_id, N_FRAMES, SEED)
    real = _real_pose_array(test_df)

    preds = np.stack([
        query_pose_kernel_weighted(
            lib, row.speed, row.accel, row.turning_rate, row.phase, row.x, row.y, row.heading
        )
        for row in test_df.itertuples(index=False)
    ])
    return _frame_mpjpe(preds, real), _frame_pa_mpjpe(preds, real)


def evaluate_regression(train_id: int, test_id: int) -> tuple[np.ndarray, np.ndarray]:
    reg = build_regression_model(train_id)
    test_df = _sequential_eval_sample(test_id, N_FRAMES, SEED)
    real = _real_pose_array(test_df)

    preds = np.stack([
        query_pose_regression(
            reg, row.speed, row.accel, row.turning_rate, row.phase, row.x, row.y, row.heading
        )
        for row in test_df.itertuples(index=False)
    ])
    return _frame_mpjpe(preds, real), _frame_pa_mpjpe(preds, real)


def evaluate_adaptive_hybrid(train_id: int, test_id: int) -> tuple[np.ndarray, np.ndarray]:
    lib = build_motion_library(train_id)
    test_df = _sequential_eval_sample(test_id, N_FRAMES, SEED)
    real = _real_pose_array(test_df)

    preds = np.stack([
        query_pose_adaptive_hybrid(
            lib, row.speed, row.accel, row.turning_rate, row.phase, row.x, row.y, row.heading
        )
        for row in test_df.itertuples(index=False)
    ])
    return _frame_mpjpe(preds, real), _frame_pa_mpjpe(preds, real)


TECHNIQUES = {
    "1_motion_matching": evaluate_motion_matching,
    "2_kernel_weighted_knn": evaluate_kernel_weighted,
    "3_learned_regression_rf": evaluate_regression,
    "4_adaptive_hybrid_knn": evaluate_adaptive_hybrid,
}


def _build_result_dict(name: str, fold_bca_mpjpe, fold_bca_pa, summary: pd.DataFrame) -> dict:
    return {
        "name": name,
        "fold_bca_mpjpe": fold_bca_mpjpe,
        "fold_bca_pa": fold_bca_pa,
        "pooled_mpjpe": hksj_pool_k2([f for _, f in fold_bca_mpjpe]),
        "pooled_pa": hksj_pool_k2([f for _, f in fold_bca_pa]),
        "summary": summary,
    }


def run_technique(name: str, eval_fn) -> dict:
    out_dir = OUT_DIR / name
    summary_path = out_dir / "summary.csv"
    if summary_path.exists():
        print(f"\n{'=' * 70}\nTECHNIQUE: {name} — already exists, skipping ({summary_path})\n{'=' * 70}")
        summary = pd.read_csv(summary_path)
        # n_boot/block_length are for display only; the actual values are not
        # stored in summary.csv, so we assume the fixed configuration from
        # the original run (see the moving_block_bootstrap_bca call below).
        fold_bca_mpjpe = [
            (row["direction"], BootstrapResult(row["mpjpe_point"], row["mpjpe_ci_low"], row["mpjpe_ci_high"], 2000, 50))
            for _, row in summary.iterrows()
        ]
        fold_bca_pa = [
            (row["direction"], BootstrapResult(row["pa_mpjpe_point"], row["pa_mpjpe_ci_low"], row["pa_mpjpe_ci_high"], 2000, 50))
            for _, row in summary.iterrows()
        ]
        result = _build_result_dict(name, fold_bca_mpjpe, fold_bca_pa, summary)
        print(format_report(f"{name} — MPJPE (from cache)", fold_bca_mpjpe, result["pooled_mpjpe"]))
        print()
        print(format_report(f"{name} — PA-MPJPE (from cache)", fold_bca_pa, result["pooled_pa"]))
        return result

    print(f"\n{'=' * 70}\nTECHNIQUE: {name}\n{'=' * 70}")
    fold_bca_mpjpe, fold_bca_pa = [], []
    raw_series = {}

    for train_id, test_id in MATCH_PAIRS:
        t0 = time.time()
        mpjpe_series, pa_series = eval_fn(train_id, test_id)
        label = f"{train_id}->{test_id}"
        raw_series[label] = {"mpjpe": mpjpe_series, "pa_mpjpe": pa_series}

        bca_mpjpe = moving_block_bootstrap_bca(mpjpe_series, block_length=50, n_boot=2000, seed=SEED)
        bca_pa = moving_block_bootstrap_bca(pa_series, block_length=50, n_boot=2000, seed=SEED)
        fold_bca_mpjpe.append((label, bca_mpjpe))
        fold_bca_pa.append((label, bca_pa))
        print(f"  {label} done ({time.time() - t0:.1f}s): "
              f"MPJPE={bca_mpjpe.point_estimate:.2f}cm, PA-MPJPE={bca_pa.point_estimate:.2f}cm")

    pooled_mpjpe = hksj_pool_k2([f for _, f in fold_bca_mpjpe])
    pooled_pa = hksj_pool_k2([f for _, f in fold_bca_pa])

    print()
    print(format_report(f"{name} — MPJPE", fold_bca_mpjpe, pooled_mpjpe))
    print()
    print(format_report(f"{name} — PA-MPJPE", fold_bca_pa, pooled_pa))

    # Save this technique's data SEPARATELY
    out_dir.mkdir(parents=True, exist_ok=True)
    for label, series in raw_series.items():
        pd.DataFrame(series).to_csv(out_dir / f"frame_errors_{label.replace('->', '_to_')}.csv", index=False)

    summary = pd.DataFrame([
        {
            "direction": label,
            "mpjpe_point": f.point_estimate, "mpjpe_ci_low": f.ci_low, "mpjpe_ci_high": f.ci_high,
        }
        for label, f in fold_bca_mpjpe
    ]).merge(
        pd.DataFrame([
            {"direction": label, "pa_mpjpe_point": f.point_estimate,
             "pa_mpjpe_ci_low": f.ci_low, "pa_mpjpe_ci_high": f.ci_high}
            for label, f in fold_bca_pa
        ]), on="direction",
    )
    summary.to_csv(out_dir / "summary.csv", index=False)

    xlsx_path = write_technique_report(name, summary, raw_series, out_dir / "results.xlsx")
    print(f"  Excel report: {xlsx_path}")

    return _build_result_dict(name, fold_bca_mpjpe, fold_bca_pa, summary)


if __name__ == "__main__":
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    results = [run_technique(name, fn) for name, fn in TECHNIQUES.items()]

    print(f"\n{'=' * 70}\nTECHNIQUE COMPARISON SUMMARY (HKSJ pooled)\n{'=' * 70}")
    comparison = pd.DataFrame([
        {
            "technique": r["name"],
            "mpjpe_pooled": r["pooled_mpjpe"].pooled_estimate,
            "mpjpe_ci_low": r["pooled_mpjpe"].ci_low,
            "mpjpe_ci_high": r["pooled_mpjpe"].ci_high,
            "pa_mpjpe_pooled": r["pooled_pa"].pooled_estimate,
            "pa_mpjpe_ci_low": r["pooled_pa"].ci_low,
            "pa_mpjpe_ci_high": r["pooled_pa"].ci_high,
        }
        for r in results
    ])
    print(comparison.to_string(index=False))
    comparison.to_csv(OUT_DIR / "technique_comparison_summary.csv", index=False)
    print(f"\nAll outputs: {OUT_DIR}")
    print(f"Total time: {time.time() - t0:.1f}s")
