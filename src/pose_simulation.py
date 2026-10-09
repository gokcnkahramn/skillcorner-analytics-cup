"""Faz 2a: Bileşen 1 — Tracking'den pose simülasyonu (motion matching).

Literatür temelli tasarım (bkz. reports/Tracking pose yorgunluk literatürü.md):
- Bruderlin & Calvert (1989): hız = adım uzunluğu x adım frekansı -> hız/ivme/
  dönüş hızı, hareket durumunu tanımlayan temel özellikler olarak kullanılıyor.
- PFNN (2017): faz + hareket kontrolleri -> poz. Burada faz, ayak bileği dikey
  salınımından (lAnkle_z - rAnkle_z) çıkarılıyor ve k-NN özelliklerine ekleniyor.
- Motion Matching (oyun motorları): öğrenmesiz, en-yakın-komşu tabanlı klip
  eşleştirme. Gerçek pose kareleri bir "kütüphane" olarak kullanılıp, tracking
  özelliklerine en yakın gerçek pozun root'a göre yerel hali geri döndürülüyor.
- Dijkhuis ve ark. / PSV99 bireysel normalizasyon fikri: burada değil, Faz 3'te
  (yorgunluk kompozit indeksinde) kullanılacak.

Root referansı olarak midHip değil, oyuncunun tracking x,y'si kullanılıyor —
çünkü sadece tracking'i olan 18 maçta elimizde olacak tek şey bu.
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

MIN_SPEED_FOR_PHASE = 0.3  # m/s altı: duruyor kabul edilir, faz tanımsız
MIN_SEGMENT_LEN = 15  # ~0.6s @25fps, faz çıkarımı için asgari ardışık frame


def load_pose_wide(match_id: int) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / f"{match_id}_pose_wide.parquet")


def _segment_ids(frame: np.ndarray, period: np.ndarray) -> np.ndarray:
    """Ardışık (frame diff==1, aynı period) bloklara artan bir segment id verir."""
    new_seg = (np.diff(frame, prepend=frame[0] - 2) != 1) | (
        np.diff(period, prepend=period[0]) != 0
    )
    return np.cumsum(new_seg)


def _phase_for_segment(z_diff: np.ndarray, speed: np.ndarray) -> np.ndarray:
    """lAnkle_z - rAnkle_z sinyalinden 0-1 arası gait fazı çıkarır."""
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
    local_pose: np.ndarray  # (n, n_joints*3), root(x,y)-ve heading'e göre hizalanmış
    source_match_ids: list[int]


# Faz 2a (cross-match doğrulama, iki tarafta da gerçek pose/faz bilgisi var):
FEATURE_COLS_WITH_PHASE = ["speed", "accel", "turning_rate", "phase_sin", "phase_cos"]
# Faz 2b (tracking-only 18 maça genelleme): hedef maçta gerçek faz bilgisi YOK.
# phase_sin/cos'u 0'a sabitlemek, kütüphanedeki "faz tanımsız" (duruyor/yavaş)
# örnekleriyle yapay olarak örtüşüp hızlı/dinamik kareleri sistematik dışlardı
# (standardizasyon bias'ı) — bu yüzden genelleme modunda faz boyutları tamamen
# dışarıda bırakılıyor, sadece hız/ivme/dönüş hızına göre eşleştiriliyor.
FEATURE_COLS_NO_PHASE = ["speed", "accel", "turning_rate"]
FEATURE_COLS = FEATURE_COLS_WITH_PHASE  # geriye uyumluluk (Faz 2a scripti)


def _rotate(dx: np.ndarray, dy: np.ndarray, angle: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    c, s = np.cos(-angle), np.sin(-angle)
    return dx * c - dy * s, dx * s + dy * c


def _local_pose_matrix(df: pd.DataFrame) -> np.ndarray:
    """Her satır için, tracking (x,y) root'una göre, hareket yönüne hizalanmış
    (forward/lateral/height) yerel eklem koordinatları. Shape: (n, n_joints*3)."""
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
    """Bir veya birden fazla pose-maçından ortak bir motion kütüphanesi kurar.

    feature_cols=FEATURE_COLS_NO_PHASE verilirse (Faz 2b), faz boyutları
    tamamen dışarıda bırakılır — bkz. modül üstü not.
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
    """TEKNİK 1 — Motion Matching: en yakın TEK gerçek pozu kopyalar.
    Returns: (n_joints, 3) dünya koordinatlı array.

    lib.feature_cols FEATURE_COLS_NO_PHASE ise phase parametresi yok sayılır.
    """
    q_std = _query_vector(lib, speed, accel, turning_rate, phase)
    _, idx = lib.tree.query(q_std, k=1)
    return _local_to_world(lib.local_pose[idx], root_x, root_y, heading)


def query_pose_kernel_weighted(
    lib: MotionLibrary, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
    k: int = 15, bandwidth: float = 1.0,
) -> np.ndarray:
    """TEKNİK 2 — Çekirdek-ağırlıklı k-NN regresyonu (Nadaraya-Watson).

    Motion matching'in "tek kareyi kopyala" yaklaşımı yerine, standardize
    özellik uzayında en yakın k komşunun pozunu Gauss çekirdeğiyle ağırlıklı
    ortalamasını alır — gürültüyü/aykırı değerleri yumuşatır, karşılığında
    gerçekçilik (tam bir gerçek pozun doğal tutarlılığı) kaybedebilir.
    Kaynak: reports/2024 pose simülasyon teknikleri.md — "Klasik istatistiksel
    regresyon" ailesi (GP/çekirdek regresyonu, Motion Matching + GP-düzeltme
    olarak pratikte uygulanabilir yorumu).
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
    """query_pose_kernel_weighted'ın vektörize hali (bkz. query_pose_batch)."""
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
    """Standardize edilmiş hızın z-skoru.

    İlk denemede "dinamiklik" ivme+dönüş-hızı büyüklüğü olarak tanımlanmıştı,
    ama bu yanlış çıktı: derin diz fleksiyonu ani ivme/dönüş anlarında değil,
    **her koşu adımının normal salınım fazında** (sabit hızda koşarken bile)
    oluşuyor — biyomekanik olarak beklenen bir şey. İvme/dönüş kriteriyle
    gerçek fleksiyonun en fazla ~%55'i korunabilirken (eşik ne olursa olsun
    platoya ulaşıyordu), ham HIZ kriteriyle ~%85'i korunuyor — çünkü yürüme/
    durma düşük hızda güvenle yumuşatılabilir ama yüksek hızda (koşu/sprint,
    ivmeleniyor olsun olmasın) her adımda doğal fleksiyon döngüsü var.
    """
    speed_idx = lib.feature_cols.index("speed")
    return features_std[..., speed_idx]


def query_pose_adaptive_hybrid(
    lib: MotionLibrary, speed: float, accel: float, turning_rate: float,
    phase: float | None, root_x: float, root_y: float, heading: float,
    k_min: int = 1, k_max: int = 15, speed_z_threshold: float = 0.1, bandwidth: float = 1.0,
) -> np.ndarray:
    """TEKNİK 4 — Hibrit: k, hıza (ortalamanın üstünde mi) göre uyarlanıyor.

    Ortalama-üstü hızda (koşu/sprint) k -> k_min (Motion Matching gibi,
    gerçekçiliği/fleksiyon dinamiğini korur); ortalama-altı hızda (yürüme/
    durma) k -> k_max (Teknik 2 gibi, gürültüyü yumuşatır). Deneysel olarak
    (bkz. src/optimize_hybrid_threshold.py) bu, hem Teknik 1'den düşük MPJPE
    hem de gerçek derin-fleksiyonun ~%85'ini koruyan bir nokta buluyor —
    ivme/dönüş-tabanlı ilk denemeden çok daha iyi.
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


def query_pose_adaptive_hybrid_batch(
    lib: MotionLibrary, features_raw: np.ndarray, root_xy: np.ndarray, heading: np.ndarray,
    k_min: int = 1, k_max: int = 15, speed_z_threshold: float = 0.1, bandwidth: float = 1.0,
) -> np.ndarray:
    """query_pose_adaptive_hybrid'ın vektörize hali.

    Tek bir k_max-NN sorgusu yapılıp, her satır için sadece ilk k_row (<=k_max)
    komşu kullanılacak şekilde maskeleniyor — cKDTree satır-bazlı değişken k'yı
    native desteklemediği için bu, aynı sonucu tek sorguda üreten bir numara.
    """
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
    """query_pose'un vektörize hali — binlerce/milyonlarca satırı tek seferde işler.

    Args:
        features_raw: (N, len(lib.feature_cols)) — kolon sırası lib.feature_cols ile aynı
        root_xy: (N, 2)
        heading: (N,)

    Returns:
        (N, len(JOINTS), 3) dünya koordinatlı eklem pozisyonları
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
