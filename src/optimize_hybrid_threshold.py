"""Teknik 4 (adaptif hibrit) için speed_z_threshold parametresini optimize eder.

İlk deneme (artık terk edildi): "dinamiklik" = ivme+dönüş-hızı büyüklüğü.
Sonuç: eşik ne olursa olsun gerçek derin-fleksiyonun en fazla ~%55'i
korunabiliyordu (platoya ulaşıyordu) — çünkü derin diz fleksiyonu ani ivme/
dönüş anlarında değil, her koşu adımının normal salınım fazında (sabit hızda
koşarken bile) oluşuyor.

Şu anki kriter: ham HIZ. Yürüme/durma düşük hızda güvenle yumuşatılabilir,
ama yüksek hızda (koşu/sprint, ivmeleniyor olsun olmasın) her adımda doğal
fleksiyon döngüsü var. Bu kriterle gerçek fleksiyonun ~%85'i korunuyor, aynı
zamanda MPJPE Teknik 1'den bile düşük çıkıyor — gerçek bir kazan-kazan.

Seçim kuralı: gerçek pose'un derin-fleksiyon oranının en az %80'ini koruyan
eşikler arasında, en düşük MPJPE'ye sahip olanı seç.

Çalıştırma:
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

# Not: Negatif eşikler denenmemeli — frac = z_speed/threshold formülü negatif
# threshold'da işareti ters çeviriyor (yavaş frame'lere k=1, hızlı frame'lere
# k=max veriyor, yani mantığın tam tersi). Bu yüzden sadece pozitif aralık test ediliyor.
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
    # FEATURE_COLS_NO_PHASE — gerçek Faz 2b/üretim koşuluyla birebir aynı
    # (hedef maçlarda gerçek faz bilgisi yok).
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
    rows.append({"yöntem": "1_motion_matching (referans)", "speed_z_threshold": None,
                 "mpjpe_cm": _mpjpe(w1, real), "deep_flexion_pct": _deep_flexion_pct(w1)})

    w2 = query_pose_kernel_weighted_batch(lib, feats, root, heading, k=15, bandwidth=1.0)
    rows.append({"yöntem": "2_kernel_knn (referans)", "speed_z_threshold": None,
                 "mpjpe_cm": _mpjpe(w2, real), "deep_flexion_pct": _deep_flexion_pct(w2)})

    for th in THRESHOLDS:
        w4 = query_pose_adaptive_hybrid_batch(lib, feats, root, heading, k_min=1, k_max=15, speed_z_threshold=th)
        rows.append({"yöntem": "4_adaptive_hybrid", "speed_z_threshold": th,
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

    print("\n=== İki yönün ortalaması (sadece hibrit satırları) ===")
    combined = pd.concat(all_results)
    hybrid = combined[combined["yöntem"] == "4_adaptive_hybrid"]
    avg = hybrid.groupby("speed_z_threshold")[["mpjpe_cm", "deep_flexion_pct_of_real"]].mean().reset_index()
    print(avg.to_string(index=False))

    candidates = avg[avg["deep_flexion_pct_of_real"] >= 80]
    if len(candidates):
        best = candidates.loc[candidates["mpjpe_cm"].idxmin()]
        print(f"\nÖNERİLEN EŞİK: speed_z_threshold={best['speed_z_threshold']} "
              f"(MPJPE={best['mpjpe_cm']:.2f}cm, gerçek derin-fleksiyonun %{best['deep_flexion_pct_of_real']:.1f}'ini koruyor)")
    else:
        best = avg.loc[avg["deep_flexion_pct_of_real"].idxmax()]
        print(f"\nHiçbir eşik %80 kriterini karşılamadı. En iyi derin-fleksiyon koruması: "
              f"speed_z_threshold={best['speed_z_threshold']} (%{best['deep_flexion_pct_of_real']:.1f})")
