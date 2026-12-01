"""Report that runs and summarizes all success metrics for Phase 2
(Component 1: tracking -> pose simulation) with a single command.

Run:
    python -m src.report_phase2

Output: a console summary + a chart-enabled Excel report under
data/opendata/../reports/ (src/export_excel_report.py).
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


def compute_phase2a() -> dict:
    """Computes Phase 2a metrics (without printing) — both the console and
    Excel output are generated from this single result."""
    per_direction = []
    for train_id, test_id in [(1925299, 1996435), (1996435, 1925299)]:
        r = evaluate_single_frame(train_id, test_id, sample_n=20_000)
        seq = evaluate_sequential(train_id, test_id, n_segments=50, segment_len=100)
        ratio = r["overall_mpjpe_cm"] / r["overall_skillcorner_p90_cm"]
        per_direction.append({
            "direction": f"{train_id}->{test_id}",
            "per_joint": r["per_joint"],
            "bone_consistency": r["bone_consistency"],
            "mpjpe_cm": r["overall_mpjpe_cm"],
            "pa_mpjpe_cm": r["overall_pa_mpjpe_cm"],
            "skillcorner_p90_cm": r["overall_skillcorner_p90_cm"],
            "ratio": ratio,
            "foot_skating_sim": seq["sim_foot_skating_ratio"],
            "foot_skating_real": seq["real_foot_skating_ratio"],
            "library_usage": seq["library_usage"],
        })

    summary_df = pd.DataFrame([
        {k: v for k, v in d.items() if k not in ("per_joint", "bone_consistency", "library_usage")}
        for d in per_direction
    ])
    return {"per_direction": per_direction, "summary_df": summary_df}


def print_phase2a(data: dict) -> None:
    section("PHASE 2a — Cross-match validation (motion matching, Component 1)")
    for d in data["per_direction"]:
        print(f"\n--- {d['direction']} ---")
        print(f"  MPJPE (raw position error):            {d['mpjpe_cm']:6.2f} cm")
        print(f"  PA-MPJPE (pose shape, aligned):         {d['pa_mpjpe_cm']:6.2f} cm")
        print(f"  SkillCorner's own p90_mae_cm avg:       {d['skillcorner_p90_cm']:6.2f} cm")
        print(f"  Ratio (MPJPE / SkillCorner p90):        {d['ratio']:6.2f}x")
        bc = d["bone_consistency"]
        print(f"  Bone length (pred/real std ratio, ~1 ideal): "
              f"{bc['pred_std_vs_real_std'].mean():.2f} (avg, 4 bones)")
        bone_bias = (bc["pred_mean_cm"] - bc["real_mean_cm"]).abs().mean()
        print(f"  Bone length systematic bias:            {bone_bias:.2f} cm (avg |diff|)")
        print(f"  Foot skating ratio (simulated):         {d['foot_skating_sim']:.3f}")
        print(f"  Foot skating ratio (real, reference):   {d['foot_skating_real']:.3f}")
        u = d["library_usage"]
        print(f"  Library diversity: {u['n_unique_used']}/{u['n_queries']} "
              f"unique frames (normalized entropy: {u['normalized_entropy']:.3f})")

    print("\n--- Summary table (both directions) ---")
    print(data["summary_df"].to_string(index=False))


def available_techniques() -> list[str]:
    if not SIMULATED_DIR.exists():
        return []
    return sorted(p.name for p in SIMULATED_DIR.iterdir() if p.is_dir())


def compute_phase2b(technique: str) -> pd.DataFrame:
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


def print_phase2b(technique: str, summary: pd.DataFrame, n_targets: int) -> None:
    section(f"PHASE 2b — Generalization to 18 matches: sanity/consistency check [{technique}]")
    missing = n_targets - len(summary)
    print(f"Target match count: {n_targets}, missing files: {missing}")
    if len(summary) == 0:
        print("No data has been generated for this technique under "
              "data/processed/pose_simulated/ yet — run "
              "`python -m src.apply_pose_simulation` first.")
        return
    print(f"\nChecked {len(summary)} matches, {summary['n_rows'].sum():,} total rows")
    print(summary.to_string(index=False))
    plausible = (summary["knee_angle_in_range_pct"] > 99).all()
    print(f"\nKnee angle within physiological range in all matches (>99% rows 10-180°): "
          f"{'YES' if plausible else 'NO — needs review'}")


if __name__ == "__main__":
    from src.export_excel_report import write_phase2b_only_report, write_report

    t0 = time.time()
    targets_n = len([m for m in all_match_ids() if m not in POSE_MATCH_IDS])

    # Phase 2a's deep metric battery (MPJPE/PA-MPJPE/bone/foot skating/diversity)
    # is computed only for Technique 1 (motion matching) — use
    # src/compare_techniques.py to compare Techniques 2/3 against these metrics.
    phase2a = compute_phase2a()
    print_phase2a(phase2a)

    techniques = available_techniques()
    if not techniques:
        print("\n[WARNING] No technique data under data/processed/pose_simulated/ — "
              "run `python -m src.apply_pose_simulation` first.")

    phase2b_by_technique: dict[str, pd.DataFrame] = {}
    for tech in techniques:
        summary = compute_phase2b(tech)
        print_phase2b(tech, summary, targets_n)
        phase2b_by_technique[tech] = summary

        out_dir = TECHNIQUE_COMPARISON_DIR / tech
        out_dir.mkdir(parents=True, exist_ok=True)
        summary.to_csv(out_dir / "phase2b_full_scale_sanity_check.csv", index=False)
        if len(summary):
            xlsx_path = write_phase2b_only_report(
                tech, summary, out_dir / "phase2b_full_scale_sanity_check.xlsx"
            )
            print(f"  -> {xlsx_path}")

    print(f"\nTotal time: {time.time() - t0:.1f}s")

    # Technique 1's full report (Phase2a deep metrics + its own Phase2b) is
    # also kept in a single combined Excel file for backward compatibility.
    out_path = ROOT / "reports" / "phase2_motion_matching_detailed_report.xlsx"
    tech1_phase2b = phase2b_by_technique.get("1_motion_matching", pd.DataFrame())
    if len(tech1_phase2b):
        write_report(phase2a, tech1_phase2b, out_path)
        print(f"Combined report (Technique 1): {out_path}")
