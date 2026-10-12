"""TECHNIQUE 3 — Learned regression (Random Forest): learns a parametric
function instead of motion matching's "copy" logic.

Source: reports/2024 pose simulation techniques.md — "pseudo-label
fine-tuning / self-training" family. The literature's methods (Suzuki et al.
2024, AthletePose3D) assume monocular video; there's no video here, so the
method was reframed as: learn a direct (motion features -> local pose)
regression from the 2 labeled (pose) matches, then apply it as a parametric
estimator to the 18 tracking-only matches — a simplified interpretation of
AthletePose3D's "fine-tuning with a small sport-specific dataset beats a
general model" finding (here, instead of fine-tuning a general model, a
small sport-specific regressor is trained from scratch).

Random Forest was chosen because: (a) it natively supports multi-output
(29*3=87 targets) regression, (b) unlike motion matching, its tree structure
keeps it from extrapolating meaninglessly outside the training data range,
(c) it can be trained in a reasonable time on millions of rows (with
subsampling).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestRegressor

from src.pose_loading import JOINTS
from src.pose_simulation import (
    FEATURE_COLS_WITH_PHASE,
    _local_pose_matrix,
    _prepare_match_df,
    _rotate,
)


@dataclass
class RegressionModel:
    model: RandomForestRegressor
    feature_cols: list[str]
    source_match_ids: list[int]


def build_regression_model(
    match_ids: int | list[int],
    feature_cols: list[str] = FEATURE_COLS_WITH_PHASE,
    max_train_rows: int = 300_000,
    n_estimators: int = 200,
    seed: int = 0,
) -> RegressionModel:
    """Learns a (features -> local pose) regression from 2 (or more) pose matches.

    max_train_rows: subsampling so the RF trains in a reasonable time —
    unlike the motion-matching library, there's no need to keep ALL the data
    here, just a generalizing function is learned.
    """
    if isinstance(match_ids, int):
        match_ids = [match_ids]

    dfs = [_prepare_match_df(mid) for mid in match_ids]
    local_poses = [_local_pose_matrix(df) for df in dfs]

    import pandas as pd
    df = pd.concat(dfs, ignore_index=True)
    local_pose = np.concatenate(local_poses, axis=0)

    rng = np.random.default_rng(seed)
    if len(df) > max_train_rows:
        idx = rng.choice(len(df), size=max_train_rows, replace=False)
        df = df.iloc[idx].reset_index(drop=True)
        local_pose = local_pose[idx]

    X = df[feature_cols].to_numpy(dtype=float)
    y = local_pose  # (n, 87)

    model = RandomForestRegressor(
        n_estimators=n_estimators, max_depth=18, n_jobs=-1,
        random_state=seed, min_samples_leaf=5,
    )
    model.fit(X, y)
    return RegressionModel(model, feature_cols, match_ids)


def query_pose_regression_batch(
    reg: RegressionModel, features_raw: np.ndarray, root_xy: np.ndarray, heading: np.ndarray,
) -> np.ndarray:
    """Vectorized version of query_pose_regression — RF.predict() processes
    all rows at once (see pose_simulation.query_pose_batch)."""
    local_flat = reg.model.predict(features_raw)  # (N, 87)
    n = len(local_flat)
    local = local_flat.reshape(n, len(JOINTS), 3)
    fx, fy, fz = local[:, :, 0], local[:, :, 1], local[:, :, 2]
    c = np.cos(heading)[:, None]
    s = np.sin(heading)[:, None]
    world_x = fx * c - fy * s + root_xy[:, 0:1]
    world_y = fx * s + fy * c + root_xy[:, 1:2]
    return np.stack([world_x, world_y, fz], axis=2)


def query_pose_regression(
    reg: RegressionModel, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
) -> np.ndarray:
    """TECHNIQUE 3 query: the RF's direct prediction (not retrieval)."""
    values = {"speed": speed, "accel": accel, "turning_rate": turning_rate}
    if "phase_sin" in reg.feature_cols:
        values["phase_sin"] = 0.0 if phase is None or np.isnan(phase) else np.sin(2 * np.pi * phase)
        values["phase_cos"] = 0.0 if phase is None or np.isnan(phase) else np.cos(2 * np.pi * phase)
    X = np.array([[values[c] for c in reg.feature_cols]])
    local_flat = reg.model.predict(X)[0]

    local = local_flat.reshape(len(JOINTS), 3)
    fx, fy, fz = local[:, 0], local[:, 1], local[:, 2]
    dx, dy = _rotate(fx, fy, -heading)
    return np.stack([dx + root_x, dy + root_y, fz], axis=1)
