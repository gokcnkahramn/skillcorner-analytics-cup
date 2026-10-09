"""Faz 2b: her 3 pose-simülasyon tekniğini (bkz. compare_techniques.py),
pose'u olmayan 18 maça uygulayıp simüle eklem pozisyonları üretir.

Her teknik için AYRI klasöre yazılır:
    data/processed/pose_simulated/{teknik_adı}/{match_id}_pose_simulated.parquet

Sadece Faz 3'teki (savunma/yorgunluk) biyomekanik göstergeler için gereken
11 eklem saklanıyor (29 değil) — disk/bellek maliyetini ~%60 azaltıyor:
midHip/neck/nose (gövde-baş), lHip/rHip/lKnee/rKnee (diz fleksiyonu),
lAnkle/rAnkle (yer teması), lShoulder/rShoulder (gövde eğimi).

Hedef maçta gerçek faz bilgisi olmadığı için FEATURE_COLS_NO_PHASE kullanılıyor
(bkz. pose_simulation.py modül notu) — her 3 teknik için de geçerli.

Çalıştırma:
    python -m src.apply_pose_simulation
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Callable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from src.data_loading import MATCHES_DIR, TRACKING_FPS
from src.pose_loading import JOINTS
from src.pose_regression_model import build_regression_model, query_pose_regression_batch
from src.pose_simulation import (
    FEATURE_COLS_NO_PHASE,
    build_motion_library,
    query_pose_adaptive_hybrid_batch,
    query_pose_batch,
    query_pose_kernel_weighted_batch,
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
SIMULATED_DIR = PROCESSED_DIR / "pose_simulated"

POSE_MATCH_IDS = [1925299, 1996435]

OUTPUT_JOINTS = (
    "midHip", "neck", "nose",
    "lHip", "rHip", "lKnee", "rKnee",
    "lAnkle", "rAnkle",
    "lShoulder", "rShoulder",
)
JOINT_IDX = {j: i for i, j in enumerate(JOINTS)}

BatchPredictFn = Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray]


def all_match_ids() -> list[int]:
    return sorted(int(p.name) for p in MATCHES_DIR.iterdir() if p.is_dir())


def _add_heading_turning_rate(df: pd.DataFrame) -> pd.DataFrame:
    """Faz 1 tablosuna (zaten speed_mps/accel_mps2 içeriyor) heading ve
    turning_rate ekler — aynı ardışıklık/period kısıtlarıyla (10fps)."""
    df = df.sort_values(["player_id", "frame"]).reset_index(drop=True)
    g = df.groupby("player_id", sort=False)

    dx = g["x"].diff()
    dy = g["y"].diff()
    dframe = g["frame"].diff()
    same_period = g["period"].diff().eq(0)
    valid_step = same_period & (dframe == 1)

    heading = np.arctan2(dy, dx).where(valid_step)
    df["heading"] = heading

    dheading = np.angle(np.exp(1j * g["heading"].diff()))
    turning_rate = pd.Series(dheading, index=df.index) / (1 / TRACKING_FPS)
    df["turning_rate"] = turning_rate.where(valid_step)
    return df


def simulate_match(predict_batch: BatchPredictFn, match_id: int) -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED_DIR / f"{match_id}_player_frames.parquet")
    df = _add_heading_turning_rate(df)

    feature_map = {"speed": "speed_mps", "accel": "accel_mps2", "turning_rate": "turning_rate"}
    needed_cols = [feature_map[c] for c in FEATURE_COLS_NO_PHASE] + ["heading"]
    valid = df[needed_cols].notna().all(axis=1)
    df = df.loc[valid].reset_index(drop=True)

    features_raw = df[[feature_map[c] for c in FEATURE_COLS_NO_PHASE]].to_numpy(dtype=float)
    root_xy = df[["x", "y"]].to_numpy(dtype=float)
    heading = df["heading"].to_numpy(dtype=float)

    world = predict_batch(features_raw, root_xy, heading)  # (N, 29, 3)

    out = df[["match_id", "frame", "period", "player_id", "team_id"]].copy()
    for j in OUTPUT_JOINTS:
        i = JOINT_IDX[j]
        out[f"{j}_x"] = world[:, i, 0]
        out[f"{j}_y"] = world[:, i, 1]
        out[f"{j}_z"] = world[:, i, 2]
    return out


# bkz. src/optimize_hybrid_threshold.py — grid-search sonucu seçildi (hız
# z-skoru kriteri; ivme/dönüş-tabanlı ilk deneme yetersiz kalıp terk edildi)
ADAPTIVE_SPEED_Z_THRESHOLD = 0.1


def _missing_matches(name: str, targets: list[int]) -> list[int]:
    out_dir = SIMULATED_DIR / name
    return [m for m in targets if not (out_dir / f"{m}_pose_simulated.parquet").exists()]


def run_technique(name: str, predict_batch: BatchPredictFn, targets: list[int]) -> None:
    out_dir = SIMULATED_DIR / name
    out_dir.mkdir(parents=True, exist_ok=True)
    missing = _missing_matches(name, targets)

    skipped = len(targets) - len(missing)
    if skipped:
        print(f"\n=== Teknik: {name} -> {skipped}/{len(targets)} dosya zaten mevcut, atlanıyor ===")
    if not missing:
        return

    print(f"=== Teknik: {name} -> {out_dir} ({len(missing)} dosya üretilecek) ===")
    for mid in missing:
        t0 = time.time()
        out = simulate_match(predict_batch, mid)
        out_path = out_dir / f"{mid}_pose_simulated.parquet"
        out.to_parquet(out_path, index=False)
        print(f"  {mid}: {len(out)} satır -> {out_path.name} ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    t0_all = time.time()
    targets = [m for m in all_match_ids() if m not in POSE_MATCH_IDS]
    print(f"{len(targets)} pose'suz maça uygulanacak: {targets}")

    # Lib/model sadece gerçekten eksik dosya varsa kuruluyor — zaten üretilmiş
    # teknikler için (örn. Teknik 1-3 tamamsa) hiçbir şey yeniden hesaplanmaz,
    # özellikle pahalı RF eğitimi (~13dk/maç-çifti) gereksiz yere tekrarlanmaz.
    need_lib = any(
        _missing_matches(n, targets)
        for n in ("1_motion_matching", "2_kernel_weighted_knn", "4_adaptive_hybrid_knn")
    )
    need_reg = bool(_missing_matches("3_learned_regression_rf", targets))

    lib = None
    if need_lib:
        print("\nKütüphane kuruluyor (faz hariç, iki pose-maçı)...")
        lib = build_motion_library(POSE_MATCH_IDS, feature_cols=FEATURE_COLS_NO_PHASE)
        print(f"  motion-matching kütüphanesi: {lib.local_pose.shape[0]} örnek")
    else:
        print("\nKütüphane gerekmiyor (Teknik 1/2/4 zaten tamam), atlanıyor.")

    reg = None
    if need_reg:
        print("RF regresyon modeli eğitiliyor (biraz sürebilir)...")
        t0 = time.time()
        reg = build_regression_model(POSE_MATCH_IDS, feature_cols=FEATURE_COLS_NO_PHASE)
        print(f"  RF modeli eğitildi ({time.time() - t0:.1f}s)")
    else:
        print("RF modeli gerekmiyor (Teknik 3 zaten tamam), atlanıyor.")

    run_technique("1_motion_matching", lambda f, r, h: query_pose_batch(lib, f, r, h) if lib else None, targets)
    run_technique(
        "2_kernel_weighted_knn",
        lambda f, r, h: query_pose_kernel_weighted_batch(lib, f, r, h, k=15, bandwidth=1.0) if lib else None,
        targets,
    )
    run_technique(
        "3_learned_regression_rf",
        lambda f, r, h: query_pose_regression_batch(reg, f, r, h) if reg else None,
        targets,
    )
    run_technique(
        "4_adaptive_hybrid_knn",
        lambda f, r, h: query_pose_adaptive_hybrid_batch(
            lib, f, r, h, k_min=1, k_max=15, speed_z_threshold=ADAPTIVE_SPEED_Z_THRESHOLD
        ) if lib else None,
        targets,
    )

    print(f"\nToplam süre: {time.time() - t0_all:.1f}s")
