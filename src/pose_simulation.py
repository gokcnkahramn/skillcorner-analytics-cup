"""Phase 2a: Component 1 — pose simulation from tracking data (motion matching).

Literature-grounded design (see reports/Tracking pose fatigue literature.md):
- Bruderlin & Calvert (1989): speed = stride length x stride frequency ->
  speed/acceleration/turning rate are used as the core features describing
  movement state.
- PFNN (2017): phase + movement controls -> pose. Here, phase is extracted
  from the vertical ankle oscillation (lAnkle_z - rAnkle_z) and added to the
  k-NN features.
- Motion Matching (game engines): learning-free, nearest-neighbor-based clip
  matching. Real pose frames are used as a "library", and the real pose
  closest to the tracking features is returned in its root-relative local form.
- Dijkhuis et al. / PSV99's individual-normalization idea: not used here,
  will be used in Phase 3 (the fatigue composite index) instead.

The root reference is the player's tracking x,y, not midHip — because that's
all we'll have for the 18 tracking-only matches.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import find_peaks
from scipy.spatial import cKDTree

from src.pose_loading import JOINTS, POSE_FPS

pd.set_option("future.no_silent_downcasting", True)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"

MIN_SPEED_FOR_PHASE = 0.3  # below this (m/s): treated as standing still, phase undefined
MIN_SEGMENT_LEN = 15  # ~0.6s @25fps, minimum consecutive frames for phase extraction


def load_pose_wide(match_id: int) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / f"{match_id}_pose_wide.parquet")


def _segment_ids(frame: np.ndarray, period: np.ndarray) -> np.ndarray:
    """Assigns an increasing segment id to consecutive (frame diff==1, same period) blocks."""
    new_seg = (np.diff(frame, prepend=frame[0] - 2) != 1) | (
        np.diff(period, prepend=period[0]) != 0
    )
    return np.cumsum(new_seg)


def _phase_for_segment(z_diff: np.ndarray, speed: np.ndarray) -> np.ndarray:
    """Extracts a 0-1 gait phase from the lAnkle_z - rAnkle_z signal."""
    phase = np.full(len(z_diff), np.nan)
    peaks, _ = find_peaks(z_diff, distance=5)
    if len(peaks) < 2:
        return phase
    for a, b in zip(peaks[:-1], peaks[1:]):
        span = np.arange(a, b + 1)
        phase[span] = (span - a) / (b - a)
    phase[speed < MIN_SPEED_FOR_PHASE] = np.nan
    return phase


def add_kinematics_and_phase(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["player_id", "frame"]).reset_index(drop=True)
    out_frames = []
    for player_id, g in df.groupby("player_id", sort=False):
        g = g.sort_values("frame").reset_index(drop=True)
        seg = _segment_ids(g["frame"].to_numpy(), g["period"].fillna(-1).to_numpy())
        g["segment_id"] = seg

        dt = 1 / POSE_FPS
        dx = g["x"].diff()
        dy = g["y"].diff()
        new_seg_mask = g["segment_id"].diff().fillna(0) != 0
        speed = np.hypot(dx, dy) / dt
        speed[new_seg_mask] = np.nan
        heading = np.arctan2(dy, dx)
        heading[new_seg_mask] = np.nan

        accel = speed.diff() / dt
        next_is_new_seg = new_seg_mask.shift(-1).fillna(False).astype(bool)
        accel[new_seg_mask | next_is_new_seg] = np.nan

        dheading = np.angle(np.exp(1j * heading.diff()))
        turning_rate = pd.Series(dheading, index=g.index) / dt
        turning_rate[new_seg_mask] = np.nan

        g["speed"] = speed
        g["accel"] = accel
        g["heading"] = heading
        g["turning_rate"] = turning_rate

        phase = np.full(len(g), np.nan)
        z_diff = (g["lAnkle_z"] - g["rAnkle_z"]).to_numpy()
        spd = speed.to_numpy()
        for sid in g["segment_id"].unique():
            mask = (g["segment_id"] == sid).to_numpy()
            if mask.sum() < MIN_SEGMENT_LEN:
                continue
            idx = np.where(mask)[0]
            phase[idx] = _phase_for_segment(z_diff[idx], spd[idx])
        g["phase"] = phase

        out_frames.append(g)
    return pd.concat(out_frames, ignore_index=True)


@dataclass
class MotionLibrary:
    tree: cKDTree
    feature_mean: np.ndarray
    feature_std: np.ndarray
    feature_cols: list[str]
    local_pose: np.ndarray  # (n, n_joints*3), aligned to root(x,y) and heading
    source_match_ids: list[int]


# Phase 2a (cross-match validation, real pose/phase info exists on both sides):
FEATURE_COLS_WITH_PHASE = ["speed", "accel", "turning_rate", "phase_sin", "phase_cos"]
# Phase 2b (tracking-only generalization to 18 matches): the target match has
# NO real phase info. Pinning phase_sin/cos to 0 would artificially overlap
# with the library's "phase undefined" (standing/slow) samples and
# systematically exclude fast/dynamic frames (standardization bias) — so in
# generalization mode the phase dimensions are left out entirely, matching
# is done on speed/accel/turning_rate only.
FEATURE_COLS_NO_PHASE = ["speed", "accel", "turning_rate"]
FEATURE_COLS = FEATURE_COLS_WITH_PHASE  # backward compatibility (Phase 2a script)


def _rotate(dx: np.ndarray, dy: np.ndarray, angle: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    c, s = np.cos(-angle), np.sin(-angle)
    return dx * c - dy * s, dx * s + dy * c


def _local_pose_matrix(df: pd.DataFrame) -> np.ndarray:
    """For each row, local joint coordinates relative to the tracking (x,y)
    root, aligned to the movement direction (forward/lateral/height).
    Shape: (n, n_joints*3)."""
    n = len(df)
    out = np.full((n, len(JOINTS) * 3), np.nan)
    heading = df["heading"].to_numpy()
    root_x = df["x"].to_numpy()
    root_y = df["y"].to_numpy()
    for i, j in enumerate(JOINTS):
        dx = df[f"{j}_x"].to_numpy() - root_x
        dy = df[f"{j}_y"].to_numpy() - root_y
        dz = df[f"{j}_z"].to_numpy()
        fx, fy = _rotate(dx, dy, heading)
        out[:, 3 * i] = fx
        out[:, 3 * i + 1] = fy
        out[:, 3 * i + 2] = dz
    return out


def _prepare_match_df(match_id: int) -> pd.DataFrame:
    df = load_pose_wide(match_id)
    df = add_kinematics_and_phase(df)
    valid = df[["speed", "accel", "turning_rate", "heading"]].notna().all(axis=1)
    df = df.loc[valid].reset_index(drop=True)
    phase = df["phase"].to_numpy()
    df["phase_sin"] = np.where(np.isnan(phase), 0.0, np.sin(2 * np.pi * phase))
    df["phase_cos"] = np.where(np.isnan(phase), 0.0, np.cos(2 * np.pi * phase))
    return df


def build_motion_library(
    match_ids: int | list[int], feature_cols: list[str] = FEATURE_COLS_WITH_PHASE
) -> MotionLibrary:
    """Builds a shared motion library from one or more pose matches.

    If feature_cols=FEATURE_COLS_NO_PHASE is given (Phase 2b), the phase
    dimensions are left out entirely — see the module-level note.
    """
    if isinstance(match_ids, int):
        match_ids = [match_ids]

    dfs = [_prepare_match_df(mid) for mid in match_ids]
    local_poses = [_local_pose_matrix(df) for df in dfs]
    df = pd.concat(dfs, ignore_index=True)
    local_pose = np.concatenate(local_poses, axis=0)

    features = df[feature_cols].to_numpy(dtype=float)
    mean = features.mean(axis=0)
    std = features.std(axis=0)
    std[std == 0] = 1.0
    features_std = (features - mean) / std

    tree = cKDTree(features_std)
    return MotionLibrary(tree, mean, std, feature_cols, local_pose, match_ids)


def _query_vector(lib: MotionLibrary, speed, accel, turning_rate, phase) -> np.ndarray:
    values = {"speed": speed, "accel": accel, "turning_rate": turning_rate}
    if "phase_sin" in lib.feature_cols:
        values["phase_sin"] = 0.0 if phase is None or np.isnan(phase) else np.sin(2 * np.pi * phase)
        values["phase_cos"] = 0.0 if phase is None or np.isnan(phase) else np.cos(2 * np.pi * phase)
    q = np.array([values[c] for c in lib.feature_cols])
    return (q - lib.feature_mean) / lib.feature_std


def _local_to_world(local_flat: np.ndarray, root_x: float, root_y: float, heading: float) -> np.ndarray:
    local = local_flat.reshape(len(JOINTS), 3)
    fx, fy, fz = local[:, 0], local[:, 1], local[:, 2]
    dx, dy = _rotate(fx, fy, -heading)
    return np.stack([dx + root_x, dy + root_y, fz], axis=1)


def query_pose(
    lib: MotionLibrary, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
) -> np.ndarray:
    """TECHNIQUE 1 — Motion Matching: copies the nearest SINGLE real pose.
    Returns: (n_joints, 3) array in world coordinates.

    If lib.feature_cols is FEATURE_COLS_NO_PHASE, the phase parameter is ignored.
    """
    q_std = _query_vector(lib, speed, accel, turning_rate, phase)
    _, idx = lib.tree.query(q_std, k=1)
    return _local_to_world(lib.local_pose[idx], root_x, root_y, heading)


def query_pose_kernel_weighted(
    lib: MotionLibrary, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
    k: int = 15, bandwidth: float = 1.0,
) -> np.ndarray:
    """TECHNIQUE 2 — Kernel-weighted k-NN regression (Nadaraya-Watson).

    Instead of motion matching's "copy a single frame" approach, this takes a
    Gaussian-kernel-weighted average of the k nearest neighbors' poses in the
    standardized feature space — smooths out noise/outliers, at the cost of
    realism (a real pose's natural internal consistency). Source: reports/2024
    pose simulation techniques.md — "classical statistical regression" family
    (GP/kernel regression, interpreted practically as Motion Matching +
    GP-smoothing).
    """
    q_std = _query_vector(lib, speed, accel, turning_rate, phase)
    dist, idx = lib.tree.query(q_std, k=k)
    dist = np.atleast_1d(dist)
    idx = np.atleast_1d(idx)
    weights = np.exp(-0.5 * (dist / bandwidth) ** 2)
    weights = weights / weights.sum() if weights.sum() > 0 else np.ones_like(weights) / len(weights)

    local_avg = (lib.local_pose[idx] * weights[:, None]).sum(axis=0)
    return _local_to_world(local_avg, root_x, root_y, heading)


def query_pose_kernel_weighted_batch(
    lib: MotionLibrary, features_raw: np.ndarray, root_xy: np.ndarray, heading: np.ndarray,
    k: int = 15, bandwidth: float = 1.0,
) -> np.ndarray:
    """Vectorized version of query_pose_kernel_weighted (see query_pose_batch).

    Processed in chunks for large N to avoid memory blowup (see the note in
    query_pose_adaptive_hybrid_batch)."""
    n_total = len(features_raw)
    if n_total > _BATCH_CHUNK_SIZE:
        chunks = []
        for start in range(0, n_total, _BATCH_CHUNK_SIZE):
            end = min(start + _BATCH_CHUNK_SIZE, n_total)
            chunks.append(query_pose_kernel_weighted_batch(
                lib, features_raw[start:end], root_xy[start:end], heading[start:end],
                k=k, bandwidth=bandwidth,
            ))
        return np.concatenate(chunks, axis=0)

    features_std = (features_raw - lib.feature_mean) / lib.feature_std
    dist, idx = lib.tree.query(features_std, k=k)  # (N,k), (N,k)

    weights = np.exp(-0.5 * (dist / bandwidth) ** 2)
    weights = weights / weights.sum(axis=1, keepdims=True)

    n = len(idx)
    neighbor_local = lib.local_pose[idx.reshape(-1)].reshape(n, k, len(JOINTS) * 3)
    local_avg = (neighbor_local * weights[:, :, None]).sum(axis=1)  # (N, n_joints*3)

    local = local_avg.reshape(n, len(JOINTS), 3)
    fx, fy, fz = local[:, :, 0], local[:, :, 1], local[:, :, 2]
    c = np.cos(heading)[:, None]
    s = np.sin(heading)[:, None]
    world_x = fx * c - fy * s + root_xy[:, 0:1]
    world_y = fx * s + fy * c + root_xy[:, 1:2]
    return np.stack([world_x, world_y, fz], axis=2)


def _speed_zscore(lib: MotionLibrary, features_std: np.ndarray) -> np.ndarray:
    """Z-score of the standardized speed.

    The first attempt defined "dynamism" as the magnitude of
    acceleration+turning-rate, but this turned out to be wrong: deep knee
    flexion doesn't occur at moments of sudden acceleration/turning, it
    occurs during **every running stride's normal swing phase** (even at
    constant speed) — a biomechanically expected pattern. With the
    accel/turning criterion, at most ~55% of real flexion could be preserved
    (it plateaued regardless of the threshold), while with the raw SPEED
    criterion ~85% is preserved — because walking/standing can be safely
    smoothed at low speed, but at high speed (running/sprinting, whether
    accelerating or not) every stride has a natural flexion cycle.
    """
    speed_idx = lib.feature_cols.index("speed")
    return features_std[..., speed_idx]


def query_pose_adaptive_hybrid(
    lib: MotionLibrary, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
    k_min: int = 1, k_max: int = 15, speed_z_threshold: float = 0.1, bandwidth: float = 1.0,
) -> np.ndarray:
    """TECHNIQUE 4 — Hybrid: k adapts based on speed (above or below average).

    At above-average speed (running/sprinting) k -> k_min (like Motion
    Matching, preserves realism/flexion dynamics); at below-average speed
    (walking/standing) k -> k_max (like Technique 2, smooths noise).
    Experimentally (see src/optimize_hybrid_threshold.py) this finds a point
    with both lower MPJPE than Technique 1 AND ~85% retention of real deep
    flexion — much better than the first accel/turning-based attempt.
    """
    q_std = _query_vector(lib, speed, accel, turning_rate, phase)
    z_speed = _speed_zscore(lib, q_std)
    frac = np.clip(z_speed / speed_z_threshold, 0, 1)
    k = int(np.clip(round(k_max - (k_max - k_min) * frac), k_min, k_max))

    dist, idx = lib.tree.query(q_std, k=k)
    dist = np.atleast_1d(dist)
    idx = np.atleast_1d(idx)
    weights = np.exp(-0.5 * (dist / bandwidth) ** 2)
    weights = weights / weights.sum() if weights.sum() > 0 else np.ones_like(weights) / len(weights)

    local_avg = (lib.local_pose[idx] * weights[:, None]).sum(axis=0)
    return _local_to_world(local_avg, root_x, root_y, heading)


_BATCH_CHUNK_SIZE = 150_000  # to avoid memory blowup (N x k_max x 87 intermediate array)


def query_pose_adaptive_hybrid_batch(
    lib: MotionLibrary, features_raw: np.ndarray, root_xy: np.ndarray, heading: np.ndarray,
    k_min: int = 1, k_max: int = 15, speed_z_threshold: float = 0.1, bandwidth: float = 1.0,
) -> np.ndarray:
    """Vectorized version of query_pose_adaptive_hybrid.

    A single k_max-NN query is run, then masked per row to only use the
    first k_row (<=k_max) neighbors — since cKDTree doesn't natively support
    a per-row variable k, this is a trick that produces the same result in
    one query.

    For large N (e.g. >150K rows), a single (N, k_max, 87) intermediate array
    can blow up memory (observed: 15GB at 1.56M rows) — so rows are
    processed in chunks.
    """
    n_total = len(features_raw)
    if n_total > _BATCH_CHUNK_SIZE:
        chunks = []
        for start in range(0, n_total, _BATCH_CHUNK_SIZE):
            end = min(start + _BATCH_CHUNK_SIZE, n_total)
            chunks.append(query_pose_adaptive_hybrid_batch(
                lib, features_raw[start:end], root_xy[start:end], heading[start:end],
                k_min=k_min, k_max=k_max, speed_z_threshold=speed_z_threshold, bandwidth=bandwidth,
            ))
        return np.concatenate(chunks, axis=0)

    features_std = (features_raw - lib.feature_mean) / lib.feature_std
    dist, idx = lib.tree.query(features_std, k=k_max)  # (N, k_max)

    z_speed = _speed_zscore(lib, features_std)  # (N,)
    frac = np.clip(z_speed / speed_z_threshold, 0, 1)
    k_row = np.clip(np.round(k_max - (k_max - k_min) * frac), k_min, k_max).astype(int)

    col_idx = np.arange(k_max)[None, :]
    mask = (col_idx < k_row[:, None]).astype(float)  # (N, k_max)

    weights = np.exp(-0.5 * (dist / bandwidth) ** 2) * mask
    weights = weights / weights.sum(axis=1, keepdims=True)

    n = len(idx)
    neighbor_local = lib.local_pose[idx.reshape(-1)].reshape(n, k_max, len(JOINTS) * 3)
    local_avg = (neighbor_local * weights[:, :, None]).sum(axis=1)

    local = local_avg.reshape(n, len(JOINTS), 3)
    fx, fy, fz = local[:, :, 0], local[:, :, 1], local[:, :, 2]
    c = np.cos(heading)[:, None]
    s = np.sin(heading)[:, None]
    world_x = fx * c - fy * s + root_xy[:, 0:1]
    world_y = fx * s + fy * c + root_xy[:, 1:2]
    return np.stack([world_x, world_y, fz], axis=2)


def query_pose_batch(
    lib: MotionLibrary, features_raw: np.ndarray, root_xy: np.ndarray, heading: np.ndarray
) -> np.ndarray:
    """Vectorized version of query_pose — processes thousands/millions of rows at once.

    Args:
        features_raw: (N, len(lib.feature_cols)) — column order matches lib.feature_cols
        root_xy: (N, 2)
        heading: (N,)

    Returns:
        (N, len(JOINTS), 3) joint positions in world coordinates
    """
    features_std = (features_raw - lib.feature_mean) / lib.feature_std
    _, idx = lib.tree.query(features_std, k=1)

    n = len(idx)
    local = lib.local_pose[idx].reshape(n, len(JOINTS), 3)
    fx, fy, fz = local[:, :, 0], local[:, :, 1], local[:, :, 2]
    c = np.cos(heading)[:, None]
    s = np.sin(heading)[:, None]
    world_x = fx * c - fy * s + root_xy[:, 0:1]
    world_y = fx * s + fy * c + root_xy[:, 1:2]
    return np.stack([world_x, world_y, fz], axis=2)
