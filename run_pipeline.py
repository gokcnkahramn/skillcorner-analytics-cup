"""Runs the entire analysis pipeline (Phase 1 — Phase 4) in order, with one command.

`python setup_data.py` must have downloaded the raw data first.

Each step has its own "skip if already done" logic (see the relevant module's
docstring) — it can be interrupted and re-run, and expensive steps that are
already complete (e.g. RF training) are not repeated.

Total time (from scratch, with an empty `data/processed/`): ~1-1.5 hours. This
is expected — "out of the box" doesn't mean fast, it means it runs start to
finish without manual intervention.

The final step runs `src.substitution_simulator` with no match_id, which
defaults to the 2 real-pose matches — a smoke test that the coach-facing
tool works end to end. For any OTHER match, run it manually afterwards:
    python -m src.substitution_simulator <match_id>

Run:
    python run_pipeline.py
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS: list[tuple[str, list[str]]] = [
    ("Phase 1 — tracking table (20 matches)", [sys.executable, "-m", "src.data_loading", "all"]),
    ("Phase 2a prep — pose data (1925299)", [sys.executable, "-m", "src.pose_loading", "1925299"]),
    ("Phase 2a prep — pose data (1996435)", [sys.executable, "-m", "src.pose_loading", "1996435"]),
    ("Phase 2b — 4 techniques x 18 matches pose simulation", [sys.executable, "-m", "src.apply_pose_simulation"]),
    ("Phase 2a/2b validation — 4-technique comparison", [sys.executable, "-m", "src.compare_techniques"]),
    ("Phase 2 report — deep metrics + Excel", [sys.executable, "-m", "src.report_phase2"]),
    ("Figure — real vs simulated skeleton comparison", [sys.executable, "-m", "src.visualize_skeleton_comparison"]),
    ("Phase 3a — fatigue index validation (20 matches)", [sys.executable, "-m", "src.validate_fatigue_index"]),
    ("Phase 3b — fatigue x pressing correlation (20 matches)", [sys.executable, "-m", "src.defense_correlation"]),
    ("Phase 4 — substitution case studies", [sys.executable, "-m", "src.substitution_case_studies"]),
    ("Phase 4b — substitution simulator (default: 2 real-pose matches)", [sys.executable, "-m", "src.substitution_simulator"]),
    ("Presentation figures (anonymized, football-style charts)", [sys.executable, "-m", "src.make_presentation_figures"]),
]


def main() -> None:
    t0 = time.time()
    for i, (label, cmd) in enumerate(STEPS, start=1):
        print(f"\n{'=' * 70}\n[{i}/{len(STEPS)}] {label}\n{'=' * 70}")
        t1 = time.time()
        result = subprocess.run(cmd, cwd=ROOT)
        if result.returncode != 0:
            print(f"\nERROR: step {i} ({label}) failed (exit code {result.returncode}).",
                  file=sys.stderr)
            sys.exit(result.returncode)
        print(f"[{i}/{len(STEPS)}] done ({time.time() - t1:.1f}s)")

    print(f"\n{'=' * 70}\nPipeline complete. Total time: {(time.time() - t0) / 60:.1f} minutes\n{'=' * 70}")
    print("\nTo get substitution recommendations for another match:\n"
          "    python -m src.substitution_simulator <match_id>")


if __name__ == "__main__":
    main()
