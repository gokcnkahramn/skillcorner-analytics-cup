"""Faz 2 (Bileşen 1: tracking -> pose simülasyonu) için tüm başarı
metriklerini tek komutla çalıştırıp özetleyen rapor.

Çalıştırma:
    python -m src.report_faz2

Çıktı: konsola özet + data/opendata/../reports/ altına grafikli bir Excel
raporu (src/export_excel_report.py).
"""

from __future__ import annotations

import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from src.apply_pose_simulation import POSE_MATCH_IDS, SIMULATED_DIR, all_match_ids
from src.data_loading import ROOT
from src.validate_pose_simulation import evaluate_sequential, evaluate_single_frame

PROCESSED_DIR = ROOT / "data" / "processed"
TECHNIQUE_COMPARISON_DIR = ROOT / "reports" / "technique_comparison"


def _knee_angle(df: pd.DataFrame, side: str) -> np.ndarray:
    hip = df[[f"{side}Hip_x", f"{side}Hip_y", f"{side}Hip_z"]].to_numpy()
    knee = df[[f"{side}Knee_x", f"{side}Knee_y", f"{side}Knee_z"]].to_numpy()
    ankle = df[[f"{side}Ankle_x", f"{side}Ankle_y", f"{side}Ankle_z"]].to_numpy()
    v1, v2 = hip - knee, ankle - knee
    cosang = (v1 * v2).sum(axis=1) / (
        np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9
    )
    return np.degrees(np.arccos(np.clip(cosang, -1, 1)))


def section(title: str) -> None:
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def compute_faz2a() -> dict:
    """Faz 2a metriklerini hesaplar (print etmeden) — hem konsol hem Excel
    çıktısı bu tek sonuçtan üretilir."""
    per_direction = []
    for train_id, test_id in [(1925299, 1996435), (1996435, 1925299)]:
        r = evaluate_single_frame(train_id, test_id, sample_n=20_000)
        seq = evaluate_sequential(train_id, test_id, n_segments=50, segment_len=100)
        ratio = r["overall_mpjpe_cm"] / r["overall_skillcorner_p90_cm"]
        per_direction.append({
            "yön": f"{train_id}->{test_id}",
            "per_joint": r["per_joint"],
            "bone_consistency": r["bone_consistency"],
            "mpjpe_cm": r["overall_mpjpe_cm"],
            "pa_mpjpe_cm": r["overall_pa_mpjpe_cm"],
            "skillcorner_p90_cm": r["overall_skillcorner_p90_cm"],
            "oran": ratio,
            "ayak_kaymasi_sim": seq["sim_foot_skating_ratio"],
            "ayak_kaymasi_gercek": seq["real_foot_skating_ratio"],
            "library_usage": seq["library_usage"],
        })

    summary_df = pd.DataFrame([
        {k: v for k, v in d.items() if k not in ("per_joint", "bone_consistency", "library_usage")}
        for d in per_direction
    ])
    return {"per_direction": per_direction, "summary_df": summary_df}


def print_faz2a(data: dict) -> None:
    section("FAZ 2a — Çapraz-maç doğrulama (motion matching, Bileşen 1)")
    for d in data["per_direction"]:
        print(f"\n--- {d['yön']} ---")
        print(f"  MPJPE (ham pozisyon hatası):         {d['mpjpe_cm']:6.2f} cm")
        print(f"  PA-MPJPE (poz şekli, hizalanmış):     {d['pa_mpjpe_cm']:6.2f} cm")
        print(f"  SkillCorner kendi p90_mae_cm ort.:    {d['skillcorner_p90_cm']:6.2f} cm")
        print(f"  Oran (MPJPE / SkillCorner p90):        {d['oran']:6.2f}x")
        bc = d["bone_consistency"]
        print(f"  Kemik uzunluğu (pred/real std oranı, ~1 ideal): "
              f"{bc['pred_std_vs_real_std'].mean():.2f} (ort., 4 kemik)")
        bone_bias = (bc["pred_mean_cm"] - bc["real_mean_cm"]).abs().mean()
        print(f"  Kemik uzunluğu sistematik sapma:      {bone_bias:.2f} cm (ort. |fark|)")
        print(f"  Ayak kayması oranı (simüle):          {d['ayak_kaymasi_sim']:.3f}")
        print(f"  Ayak kayması oranı (gerçek, referans): {d['ayak_kaymasi_gercek']:.3f}")
        u = d["library_usage"]
        print(f"  Kütüphane çeşitliliği: {u['n_unique_used']}/{u['n_queries']} "
              f"benzersiz kare (normalize entropi: {u['normalized_entropy']:.3f})")

    print("\n--- Özet tablo (iki yön) ---")
    print(data["summary_df"].to_string(index=False))


def available_techniques() -> list[str]:
    if not SIMULATED_DIR.exists():
        return []
    return sorted(p.name for p in SIMULATED_DIR.iterdir() if p.is_dir())


def compute_faz2b(technique: str) -> pd.DataFrame:
    targets = [m for m in all_match_ids() if m not in POSE_MATCH_IDS]
    tech_dir = SIMULATED_DIR / technique
    rows = []
    for mid in targets:
        path = tech_dir / f"{mid}_pose_simulated.parquet"
        if not path.exists():
            continue
        df = pd.read_parquet(path)
        knee_l = _knee_angle(df, "l")
        knee_r = _knee_angle(df, "r")
        knee_all = np.concatenate([knee_l, knee_r])
        rows.append({
            "match_id": mid,
            "n_rows": len(df),
            "knee_angle_median_deg": np.nanmedian(knee_all),
            "knee_angle_std_deg": np.nanstd(knee_all),
            "knee_angle_iqr_deg": np.nanpercentile(knee_all, 75) - np.nanpercentile(knee_all, 25),
            "deep_flexion_lt100deg_pct": 100 * np.nanmean(knee_all < 100),
            "knee_angle_in_range_pct": (
                ((knee_l >= 10) & (knee_l <= 180)).mean()
                + ((knee_r >= 10) & (knee_r <= 180)).mean()
            ) / 2 * 100,
            "ankle_z_median_m": df[["lAnkle_z", "rAnkle_z"]].median().mean(),
        })
    return pd.DataFrame(rows)


def print_faz2b(technique: str, summary: pd.DataFrame, n_targets: int) -> None:
    section(f"FAZ 2b — 18 maça genelleme: mantık/tutarlılık kontrolü [{technique}]")
    missing = n_targets - len(summary)
    print(f"Hedef maç sayısı: {n_targets}, eksik dosya: {missing}")
    if len(summary) == 0:
        print("Bu teknik için henüz data/processed/pose_simulated/ altında üretilmiş veri yok "
              "— önce `python -m src.apply_pose_simulation` çalıştırılmalı.")
        return
    print(f"\n{len(summary)} maç kontrol edildi, toplam {summary['n_rows'].sum():,} satır")
    print(summary.to_string(index=False))
    plausible = (summary["knee_angle_in_range_pct"] > 99).all()
    print(f"\nTüm maçlarda diz açısı fizyolojik aralıkta (>%99 satır 10-180°): "
          f"{'EVET' if plausible else 'HAYIR — kontrol et'}")


if __name__ == "__main__":
    from src.export_excel_report import write_faz2b_only_report, write_report

    t0 = time.time()
    targets_n = len([m for m in all_match_ids() if m not in POSE_MATCH_IDS])

    # Faz 2a'nın derin metrik bataryası (MPJPE/PA-MPJPE/kemik/ayak kayması/çeşitlilik)
    # sadece Teknik 1 (motion matching) için hesaplanıyor — Teknik 2/3'ün bu
    # metriklerle karşılaştırması için src/compare_techniques.py kullanılmalı.
    faz2a = compute_faz2a()
    print_faz2a(faz2a)

    techniques = available_techniques()
    if not techniques:
        print("\n[UYARI] data/processed/pose_simulated/ altında hiçbir teknik verisi yok — "
              "önce `python -m src.apply_pose_simulation` çalıştırılmalı.")

    faz2b_by_technique: dict[str, pd.DataFrame] = {}
    for tech in techniques:
        summary = compute_faz2b(tech)
        print_faz2b(tech, summary, targets_n)
        faz2b_by_technique[tech] = summary

        out_dir = TECHNIQUE_COMPARISON_DIR / tech
        out_dir.mkdir(parents=True, exist_ok=True)
        summary.to_csv(out_dir / "faz2b_full_scale_sanity_check.csv", index=False)
        if len(summary):
            xlsx_path = write_faz2b_only_report(
                tech, summary, out_dir / "faz2b_full_scale_sanity_check.xlsx"
            )
            print(f"  -> {xlsx_path}")

    print(f"\nToplam süre: {time.time() - t0:.1f}s")

    # Teknik 1'in tam raporu (Faz2a derin metrikler + kendi Faz2b'si), geriye
    # dönük uyumluluk için tek bir birleşik Excel'de de tutuluyor.
    out_path = ROOT / "reports" / "faz2_motion_matching_detayli_rapor.xlsx"
    tech1_faz2b = faz2b_by_technique.get("1_motion_matching", pd.DataFrame())
    if len(tech1_faz2b):
        write_report(faz2a, tech1_faz2b, out_path)
        print(f"Birleşik rapor (Teknik 1): {out_path}")
