"""Faz 2a doğrulama: bir maçtan öğrenilen motion-matching kütüphanesini,
diğer maçın GERÇEK pose'u bilinmiyormuş gibi davranarak test eder (cross-match).

Tek bir MAE yerine, literatürden gelen 4 farklı test açısı kullanılıyor
(bkz. pose_metrics.py docstring'i):
1. MPJPE (cm) — ham pozisyon hatası, SkillCorner'ın kendi p90_mae_cm'iyle
   karşılaştırılıyor.
2. PA-MPJPE (cm) — Procrustes hizalı, "saf poz şekli" hatası.
3. Kemik uzunluğu tutarlılığı — motion matching'in başka bir oyuncudan kare
   "ödünç alma" riskini ortaya çıkarır.
4. Ayak kayması oranı + kütüphane çeşitliliği — ayrı, ardışık-segment tabanlı
   bir örneklemle ölçülüyor (bunlar zamansal sürekliliğe ihtiyaç duyar).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.pose_loading import JOINTS
from src.pose_metrics import (
    bone_length_cm,
    foot_skating_ratio,
    library_usage_stats,
    mpjpe_cm,
    pa_mpjpe_cm,
)
from src.pose_simulation import (
    FEATURE_COLS,
    add_kinematics_and_phase,
    build_motion_library,
    load_pose_wide,
    query_pose,
)

BONES = [("lHip", "lKnee"), ("lKnee", "lAnkle"), ("rHip", "rKnee"), ("rKnee", "rAnkle")]


def _real_joint_array(row) -> np.ndarray:
    return np.array([
        [getattr(row, f"{j}_x"), getattr(row, f"{j}_y"), getattr(row, f"{j}_z")]
        for j in JOINTS
    ])


def evaluate_single_frame(
    train_match_id: int, test_match_id: int, sample_n: int = 20_000, seed: int = 0
) -> dict:
    lib = build_motion_library(train_match_id)

    test_df = load_pose_wide(test_match_id)
    test_df = add_kinematics_and_phase(test_df)
    valid = test_df[FEATURE_COLS[:3] + ["heading"]].notna().all(axis=1)
    test_df = test_df.loc[valid].reset_index(drop=True)

    rng = np.random.default_rng(seed)
    if len(test_df) > sample_n:
        idx = rng.choice(len(test_df), size=sample_n, replace=False)
        test_df = test_df.iloc[idx].reset_index(drop=True)

    mpjpe_all = np.full((len(test_df), len(JOINTS)), np.nan)
    pa_mpjpe_all = np.full((len(test_df), len(JOINTS)), np.nan)
    real_mae_all = np.full((len(test_df), len(JOINTS)), np.nan)
    bone_errors = {b: {"real": [], "pred": []} for b in BONES}

    for i, row in enumerate(test_df.itertuples(index=False)):
        pred = query_pose(
            lib, speed=row.speed, accel=row.accel, turning_rate=row.turning_rate,
            phase=row.phase, root_x=row.x, root_y=row.y, heading=row.heading,
        )
        real = _real_joint_array(row)
        mpjpe_all[i] = mpjpe_cm(pred, real)
        pa_mpjpe_all[i] = pa_mpjpe_cm(pred, real)
        for j, joint in enumerate(JOINTS):
            real_mae_all[i, j] = getattr(row, f"{joint}_mae")

        pred_by_joint = dict(zip(JOINTS, pred))
        real_by_joint = dict(zip(JOINTS, real))
        for a, b in BONES:
            bone_errors[(a, b)]["real"].append(
                np.linalg.norm(real_by_joint[a] - real_by_joint[b]) * 100
            )
            bone_errors[(a, b)]["pred"].append(
                np.linalg.norm(pred_by_joint[a] - pred_by_joint[b]) * 100
            )

    per_joint = pd.DataFrame({
        "joint": JOINTS,
        "mpjpe_cm": np.nanmean(mpjpe_all, axis=0),
        "pa_mpjpe_cm": np.nanmean(pa_mpjpe_all, axis=0),
        "skillcorner_p90_mae_cm": np.nanmean(real_mae_all, axis=0),
    }).sort_values("mpjpe_cm")

    bone_summary = []
    for (a, b), d in bone_errors.items():
        real_len = np.array(d["real"])
        pred_len = np.array(d["pred"])
        bone_summary.append({
            "bone": f"{a}-{b}",
            "real_mean_cm": real_len.mean(), "real_std_cm": real_len.std(),
            "pred_mean_cm": pred_len.mean(), "pred_std_cm": pred_len.std(),
            "pred_std_vs_real_std": pred_len.std() / real_len.std() if real_len.std() > 0 else np.nan,
        })
    bone_df = pd.DataFrame(bone_summary)

    return {
        "per_joint": per_joint,
        "bone_consistency": bone_df,
        "overall_mpjpe_cm": np.nanmean(mpjpe_all),
        "overall_pa_mpjpe_cm": np.nanmean(pa_mpjpe_all),
        "overall_skillcorner_p90_cm": np.nanmean(real_mae_all),
    }


def evaluate_sequential(
    train_match_id: int, test_match_id: int, n_segments: int = 50,
    segment_len: int = 100, seed: int = 0,
) -> dict:
    """Ayak kayması + kütüphane çeşitliliği için ardışık segment örneklemi."""
    lib = build_motion_library(train_match_id)

    test_df = load_pose_wide(test_match_id)
    test_df = add_kinematics_and_phase(test_df)
    valid = test_df[FEATURE_COLS[:3] + ["heading"]].notna().all(axis=1)
    test_df = test_df.loc[valid].reset_index(drop=True)

    rng = np.random.default_rng(seed)
    players = test_df["player_id"].unique()

    all_skate_l, all_skate_r = [], []
    real_skate_l_list, real_skate_r_list = [], []
    all_indices = []

    for _ in range(n_segments):
        pid = rng.choice(players)
        pdf = test_df[test_df["player_id"] == pid].sort_values("frame")
        seg_ids = pdf["segment_id"].unique()
        long_segs = [
            sid for sid in seg_ids
            if (pdf["segment_id"] == sid).sum() >= segment_len
        ]
        if not long_segs:
            continue
        sid = rng.choice(long_segs)
        seg = pdf[pdf["segment_id"] == sid].reset_index(drop=True)
        start = rng.integers(0, len(seg) - segment_len + 1)
        seg = seg.iloc[start:start + segment_len]

        pred_ankle_l, pred_ankle_r = [], []
        for row in seg.itertuples(index=False):
            if "phase_sin" in lib.feature_cols:
                ph = row.phase
                q = np.array([
                    row.speed, row.accel, row.turning_rate,
                    0.0 if pd.isna(ph) else np.sin(2 * np.pi * ph),
                    0.0 if pd.isna(ph) else np.cos(2 * np.pi * ph),
                ])
            else:
                q = np.array([row.speed, row.accel, row.turning_rate])
            q_std = (q - lib.feature_mean) / lib.feature_std
            _, idx = lib.tree.query(q_std, k=1)
            all_indices.append(idx)
            local = lib.local_pose[idx].reshape(len(JOINTS), 3)
            from src.pose_simulation import _rotate
            fx, fy, fz = local[:, 0], local[:, 1], local[:, 2]
            dx, dy = _rotate(fx, fy, -row.heading)
            world = np.stack([dx + row.x, dy + row.y, fz], axis=1)
            by_joint = dict(zip(JOINTS, world))
            pred_ankle_l.append(by_joint["lAnkle"])
            pred_ankle_r.append(by_joint["rAnkle"])

        all_skate_l.append(foot_skating_ratio(np.array(pred_ankle_l), fps=25))
        all_skate_r.append(foot_skating_ratio(np.array(pred_ankle_r), fps=25))

        # gerçek pose için de aynı segmentte (karşılaştırma referansı)
        real_ankle_l = seg[["lAnkle_x", "lAnkle_y", "lAnkle_z"]].to_numpy()
        real_ankle_r = seg[["rAnkle_x", "rAnkle_y", "rAnkle_z"]].to_numpy()
        real_skate_l_list.append(foot_skating_ratio(real_ankle_l, fps=25))
        real_skate_r_list.append(foot_skating_ratio(real_ankle_r, fps=25))

    usage = library_usage_stats(np.array(all_indices), lib.local_pose.shape[0])

    return {
        "sim_foot_skating_ratio": float(np.nanmean(all_skate_l + all_skate_r)),
        "real_foot_skating_ratio": float(np.nanmean(real_skate_l_list + real_skate_r_list)),
        "library_usage": usage,
    }


if __name__ == "__main__":
    pd.set_option("display.width", 120)
    for train_id, test_id in [(1925299, 1996435), (1996435, 1925299)]:
        print(f"=== {train_id} -> {test_id} ===")
        r = evaluate_single_frame(train_id, test_id)
        print(r["per_joint"].to_string(index=False))
        print()
        print(f"Genel MPJPE: {r['overall_mpjpe_cm']:.2f} cm")
        print(f"Genel PA-MPJPE (poz şekli, hizalanmış): {r['overall_pa_mpjpe_cm']:.2f} cm")
        print(f"SkillCorner kendi p90_mae_cm ortalaması: {r['overall_skillcorner_p90_cm']:.2f} cm")
        print()
        print("Kemik uzunluğu tutarlılığı (pred_std/real_std ~1 ideal, >>1 kötü):")
        print(r["bone_consistency"].to_string(index=False))
        print()

        seq = evaluate_sequential(train_id, test_id)
        print(f"Simüle ayak kayması oranı: {seq['sim_foot_skating_ratio']:.3f}")
        print(f"Kütüphane kullanım istatistikleri: {seq['library_usage']}")
        print()
