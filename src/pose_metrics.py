"""Literature-grounded multi-metric validation for Phase 2a.

Instead of a single MAE number, several different test angles standard in
the pose-estimation and motion-synthesis literature are used:

- MPJPE / PA-MPJPE: the standard for the Human3.6M pose-estimation benchmark
  (Ionescu et al. — see reports/Tracking pose fatigue literature.md,
  AMASS/Human3.6M reference). PA-MPJPE uses Procrustes alignment to measure
  "pure pose shape" error, independent of our root/heading choice.
- Bone length consistency: reveals the risk of motion matching "borrowing" a
  frame from a player with different body proportions — not a named metric
  in the literature, but a natural weak point of the method.
- Foot skating ratio: the standard artifact test for physical realism of
  motion synthesis in the PFNN (Holden et al. 2017) and Motion Matching
  literature.
- Library diversity: a simplified version of the "diversity" idea from the
  generative-models literature — checks whether motion matching keeps
  returning the same few frames (a mode-collapse-like situation).
"""

from __future__ import annotations

import numpy as np


def procrustes_align(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    """Umeyama (1991): applies the transform (scale+rotation+translation)
    that best aligns pred to real. pred, real: (n_joints, 3)."""
    n = len(pred)
    mu_pred = pred.mean(axis=0)
    mu_real = real.mean(axis=0)
    pred_c = pred - mu_pred
    real_c = real - mu_real

    var_pred = (pred_c ** 2).sum() / n
    if var_pred < 1e-12:
        return pred

    sigma = (real_c.T @ pred_c) / n
    U, D, Vt = np.linalg.svd(sigma)
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[-1, -1] = -1
    R = U @ S @ Vt
    scale = np.trace(np.diag(D) @ S) / var_pred

    aligned = scale * (pred_c @ R.T) + mu_real
    return aligned


def mpjpe_cm(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    """Plain Euclidean error per joint (cm). pred, real: (n_joints, 3), meters."""
    return np.linalg.norm(pred - real, axis=-1) * 100


def pa_mpjpe_cm(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    valid = ~(np.isnan(pred).any(axis=1) | np.isnan(real).any(axis=1))
    if valid.sum() < 3:
        return np.full(len(pred), np.nan)
    aligned = pred.copy()
    aligned[valid] = procrustes_align(pred[valid], real[valid])
    out = np.full(len(pred), np.nan)
    out[valid] = np.linalg.norm(aligned[valid] - real[valid], axis=-1) * 100
    return out


def bone_length_cm(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Distance (cm) between (n, 3) arrays belonging to two joints — "bone length"."""
    return np.linalg.norm(a - b, axis=-1) * 100


def foot_skating_ratio(
    ankle_xyz: np.ndarray, fps: float, z_threshold_m: float = 0.08,
    disp_threshold_cm: float = 2.5,
) -> float:
    """Computes the "horizontal slide while in ground contact" ratio for a
    (n, 3) ankle array made of consecutive frames.

    The standard foot-skating test from the PFNN / motion-matching
    literature: the ankle's horizontal position shouldn't change while it's
    near the ground (low z).
    """
    if len(ankle_xyz) < 2:
        return float("nan")
    z = ankle_xyz[:, 2]
    in_contact = z[:-1] < z_threshold_m
    horiz_disp = np.linalg.norm(ankle_xyz[1:, :2] - ankle_xyz[:-1, :2], axis=1) * 100
    if in_contact.sum() == 0:
        return float("nan")
    skating = horiz_disp[in_contact] > disp_threshold_cm
    return float(skating.mean())


def library_usage_stats(indices: np.ndarray, library_size: int) -> dict:
    """Measures how much of the library the motion-matching queries actually
    used — a very low ratio indicates a lack of diversity (always returning
    the same few frames)."""
    unique, counts = np.unique(indices, return_counts=True)
    probs = counts / counts.sum()
    entropy = -(probs * np.log(probs)).sum()
    max_entropy = np.log(len(unique)) if len(unique) > 1 else 0.0
    return {
        "n_queries": len(indices),
        "n_unique_used": len(unique),
        "pct_library_used": len(unique) / library_size * 100,
        "most_reused_frame_pct": counts.max() / len(indices) * 100,
        "normalized_entropy": entropy / max_entropy if max_entropy > 0 else np.nan,
    }
