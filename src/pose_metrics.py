"""Faz 2a için literatür-temelli çoklu doğrulama metrikleri.

Tek bir MAE sayısı yerine, pose-tahmin ve hareket-sentezi literatüründe
standart olan birkaç farklı test açısı kullanılıyor:

- MPJPE / PA-MPJPE: Human3.6M pose-tahmin benchmark'ının standardı
  (Ionescu ve ark. — bkz. reports/Tracking pose yorgunluk literatürü.md,
  AMASS/Human3.6M referansı). PA-MPJPE, Procrustes hizalamasıyla root/heading
  seçimimizden bağımsız "saf poz şekli" hatasını ölçer.
- Kemik uzunluğu tutarlılığı: motion matching'in farklı vücut ölçülerine sahip
  bir oyuncudan kare "ödünç alma" riskini ortaya çıkarır — literatürde adı
  konmamış ama yöntemin doğal bir zayıflık noktası.
- Ayak kayması (foot skating) oranı: PFNN (Holden ve ark. 2017) ve Motion
  Matching literatüründe hareket sentezinin fiziksel gerçekçiliğini ölçen
  standart artefakt testi.
- Kütüphane çeşitliliği: üretken modeller literatüründeki "diversity" fikrinin
  basit hali — motion matching'in sürekli aynı birkaç kareyi mi döndürdüğünü
  (mode collapse benzeri bir durum) kontrol eder.
"""

from __future__ import annotations

import numpy as np


def procrustes_align(pred: np.ndarray, real: np.ndarray) -> np.ndarray:
    """Umeyama (1991): pred'i (ölçek+rotasyon+öteleme ile) real'e en iyi
    hizalayan dönüşümü uygular. pred, real: (n_joints, 3)."""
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
    """Her eklem için düz Öklid hatası (cm). pred, real: (n_joints, 3), metre."""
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
    """İki ekleme ait (n, 3) dizi arasındaki mesafe (cm) — 'kemik uzunluğu'."""
    return np.linalg.norm(a - b, axis=-1) * 100


def foot_skating_ratio(
    ankle_xyz: np.ndarray, fps: float, z_threshold_m: float = 0.08,
    disp_threshold_cm: float = 2.5,
) -> float:
    """Ardışık frame'lerden oluşan (n, 3) bir ayak bileği dizisinde,
    'yerde temas halindeyken yatay kayma' oranını hesaplar.

    PFNN / motion-matching literatüründeki standart ayak-kayması testi:
    ayak bileği zemine yakınken (düşük z) yatay konum değişmemeli.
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
    """Motion-matching sorgularının kütüphanenin ne kadarını kullandığını
    ölçer — çok düşük bir oran, çeşitlilik eksikliğine (sürekli aynı birkaç
    kareye dönme) işaret eder."""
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
