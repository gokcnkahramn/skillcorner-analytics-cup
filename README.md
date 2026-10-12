# Defensive Fatigue & Substitution Timing

**PySport x SkillCorner Analytics Cup 2.0** — using Football data from the Australian A-League
2024/25, a two-part project that derives player fatigue from tracking data, relates it to
**defensive performance**, and produces a data-driven signal for "when should a substitution be made."

## Idea

**Component 1 — Pose Simulation (standalone open-source tool):** Body pose data exists for only
2 of the 20 matches. For the remaining 18, we generate a **simulated pose** from 2D tracking alone
(x, y, speed, acceleration) using motion-matching / kernel-regression techniques. The tool is
applicable to any tracking dataset (other leagues/sports).

**Component 2 — Fatigue Analysis Through Defense:** From simulated (or real) pose, we derive a
fatigue index based on trunk lean, knee flexion, and ground-contact time, relate it to per-player
pressing frequency, and compare it against real substitution timing.

This connects directly to the suggested **"Defensive Positioning"** theme: fatigue degrades
defending more than attacking (pressing, closing speed, marking distance). The entire method runs
on only the provided SkillCorner data (20 matches of tracking + 2 matches of body pose + event/
aggregate files).

## Method and Results

**Pose simulation — 4 techniques, cross-match validation:** One of the 2 pose matches was used to
build the library/model, the other as the test set (in both directions), with error reported via
BCa block-bootstrap + HKSJ k=2 meta-analysis. Motion Matching is realistic but high-error;
kernel-regression/RF are low-error but nearly destroy the knee-flexion signal (we caught this
early and diagnosed the root cause: deep flexion doesn't occur at sudden acceleration/turns, but
during every running stride). Solution: a **speed-adaptive hybrid** (smooth when static, preserve
real pose when dynamic) — achieving both low error and preserved flexion:

| Technique | MPJPE (18 matches, full scale) | Deep flexion retained |
|---|---|---|
| 1. Motion Matching | 28.1 cm | 100% (reference) |
| 2. Kernel-weighted k-NN | 20.8 cm | 0.3% |
| 3. RF regression | 20.2 cm | 0.01% |
| **4. Adaptive hybrid (production)** | **23.7 cm** | **78%** |

**Fatigue index validation:** Two independent tests (on both the 2 real and 18 synthetic matches):
(a) correlation with tracking-only speed, (b) freshly-entered substitutes showing "fresh" scores.
Both hold strongly on real pose data (83.3% accuracy on the substitute-freshness test); on
synthetic data the first test holds but the second is near chance — we diagnosed the root cause:
Technique 4's matching only looks at instantaneous kinematics, carrying no accumulated-fatigue or
identity information. So for fine-grained, player-level claims, the **2 real matches** are the
primary evidence; the 18 synthetic matches are used only at the aggregate/distribution level.

**Defense relationship (a link not yet established in the literature):** On real pose data, the
fatigue score shows a significant negative correlation with per-player pressing frequency
(mean Pearson r = -0.243, p<0.0001, in 2/2 matches); it weakens as expected on synthetic data
(r = -0.037).

**Substitution timing:** Players substituted off scored higher than same-position players who
stayed on the pitch in 15 of 18 cases (83.3%) — a result symmetric with the substitute-freshness
test. These findings are presented as a **"decision-support signal,"** not a definitive prediction.

**Substitution-recommender tool:** We turned this methodology into a general-purpose CLI tool:
`python -m src.substitution_simulator <match_id>` flags, for any match (real or simulated pose,
auto-detected), the most fatigued player per position group every 5 minutes.

![Real pose vs simulated pose (Technique 4) — cross-match comparison](reports/figures/pose_simulation_comparison.png)

## Honesty note

Both tests (tracking correlation, defense correlation) are weaker than expected on synthetic data
— we diagnosed why and reported it rather than hiding it. The main findings rest on the 2 real
pose matches; the 18-match generalization currently provides only supporting/aggregate signal.

## Setup and Running ("out of the box")

```bash
pip install -r requirements.txt
python setup_data.py      # clones SkillCorner/opendata + downloads body pose data
python run_pipeline.py    # runs Phases 1-4 + the substitution simulator (2 real matches) end to end
```

For a recommendation on another match: `python -m src.substitution_simulator <match_id>`.

All code is under `src/`, outputs under `reports/` (CSV + Excel + figure). Detailed methodology,
literature review, and development-process notes are in `research_notes/`.

## License

Code is MIT licensed (`LICENSE.md`). Data belongs to SkillCorner and is subject to separate terms.
