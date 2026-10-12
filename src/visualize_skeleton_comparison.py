"""Real pose vs Technique 4 (adaptive hybrid) simulation — skeleton comparison.

Two panels: (1) a calm/walking moment, (2) a sprint/deep-flexion moment —
visually showing exactly why Technique 4 is preferred in the second case
(flexion preservation). Consistent with the cross-match methodology: the
simulation is produced using the library built from the OTHER pose match,
not the test match's own data (not self-prediction).

Run:
    python -m src.visualize_skeleton_comparison

Output: reports/figures/pose_simulation_comparison.png
"""

from __future__ import annotations

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.data_loading import ROOT
from src.pose_loading import JOINTS
from src.pose_simulation import (
    FEATURE_COLS_NO_PHASE,
    add_kinematics_and_phase,
    build_motion_library,
    load_pose_wide,
    query_pose_adaptive_hybrid,
)

# dataviz skill — validated categorical palette, first two slots (blue/orange)
COLOR_REAL = "#2a78d6"
COLOR_SIM = "#eb6834"
COLOR_SURFACE = "#fcfcfb"
COLOR_INK = "#0b0b0b"
COLOR_MUTED = "#898781"
COLOR_GRID = "#e1e0d9"

# see data/opendata/src/data/pose_loading.py (SkillCorner's own skeleton definition)
SKELETON: tuple[tuple[str, str], ...] = (
    ("nose", "neck"), ("nose", "lEye"), ("nose", "rEye"),
    ("lEye", "lEar"), ("rEye", "rEar"),
    ("neck", "lShoulder"), ("neck", "rShoulder"), ("neck", "midHip"),
    ("lShoulder", "lElbow"), ("lElbow", "lWrist"),
    ("rShoulder", "rElbow"), ("rElbow", "rWrist"),
    ("lWrist", "lThumb"), ("lWrist", "lPinky"),
    ("rWrist", "rThumb"), ("rWrist", "rPinky"),
    ("midHip", "lHip"), ("midHip", "rHip"),
    ("lHip", "lKnee"), ("lKnee", "lAnkle"),
    ("rHip", "rKnee"), ("rKnee", "rAnkle"),
    ("lAnkle", "lHeel"), ("lAnkle", "lBigToe"), ("lBigToe", "lSmallToe"),
    ("rAnkle", "rHeel"), ("rAnkle", "rBigToe"), ("rBigToe", "rSmallToe"),
)

JOINT_IDX = {j: i for i, j in enumerate(JOINTS)}
TRAIN_ID, TEST_ID = 1925299, 1996435
OUT_PATH = ROOT / "reports" / "figures" / "pose_simulation_comparison.png"


def _knee_angle(joints_xyz: np.ndarray, side: str) -> float:
    hip, knee, ankle = joints_xyz[JOINT_IDX[f"{side}Hip"]], joints_xyz[JOINT_IDX[f"{side}Knee"]], joints_xyz[JOINT_IDX[f"{side}Ankle"]]
    v1, v2 = hip - knee, ankle - knee
    cosang = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9)
    return np.degrees(np.arccos(np.clip(cosang, -1, 1)))


def _real_joints(row) -> np.ndarray:
    return np.array([[getattr(row, f"{j}_x"), getattr(row, f"{j}_y"), getattr(row, f"{j}_z")] for j in JOINTS])


def _to_side_view(joints_xyz: np.ndarray, root_x: float, root_y: float, heading: float) -> np.ndarray:
    """World (x,y,z) -> local (forward, lateral, height). For visualization,
    (forward, height) gives a "side view" — a human skeleton viewed from
    above (x,y) looks meaningless/flat, since the height axis (z) is lost."""
    dx = joints_xyz[:, 0] - root_x
    dy = joints_xyz[:, 1] - root_y
    c, s = np.cos(-heading), np.sin(-heading)
    forward = dx * c - dy * s
    lateral = dx * s + dy * c
    height = joints_xyz[:, 2]
    return np.stack([forward, lateral, height], axis=1)


def _fully_detected_mask(df) -> np.ndarray:
    """Flags rows where ALL 29 joints are populated, for visualization —
    otherwise broken/single-point skeletons (most joints NaN, only 1-2
    points left) can get selected (we learned this the hard way).

    This isn't enough on its own: some rows have no NaN joints at all, but
    ALL of them have collapsed to the same point (within a few cm) — a
    low-confidence failure mode of SkillCorner's pose model. To catch this,
    we also check whether the head-to-foot height difference
    (nose_z - ankle_z) corresponds to a plausible human height (>1.0m).
    """
    cols = [f"{j}_{ax}" for j in JOINTS for ax in ("x", "y", "z")]
    has_all = df[cols].notna().all(axis=1).to_numpy()
    height_span = (df["nose_z"] - ((df["lAnkle_z"] + df["rAnkle_z"]) / 2)).to_numpy()
    plausible_height = height_span > 1.0
    return has_all & plausible_height


def _pick_frames(df):
    """Picks two representative frames: calm (low speed) and dynamic (high
    speed + plausible deep flexion).

    The flexion range is limited to 30-90° to filter out noisy/extreme pose
    predictions (e.g. anatomically rare/suspicious values like <20°), and
    only rows with all 29 joints populated are considered candidates.
    """
    full = _fully_detected_mask(df)
    df = df.loc[full].reset_index(drop=True)

    speed = df["speed"].to_numpy()
    median_speed = np.nanmedian(speed)
    calm_candidates = df.index[np.abs(speed - median_speed) < 0.1].tolist()

    best_dynamic_idx, best_dynamic_flex = None, 999
    high_speed_threshold = np.nanpercentile(speed, 90)
    for idx in df.index[df["speed"] > high_speed_threshold]:
        row = df.loc[idx]
        joints = _real_joints(row)
        flex = min(_knee_angle(joints, "l"), _knee_angle(joints, "r"))
        if 30 <= flex < best_dynamic_flex:
            best_dynamic_flex = flex
            best_dynamic_idx = idx

    calm_idx = calm_candidates[len(calm_candidates) // 2]
    return df, calm_idx, best_dynamic_idx


def _draw_skeleton(ax, side_view_joints: np.ndarray, color: str, label: str, linestyle: str = "-") -> None:
    """side_view_joints: (n_joints, 3) = (forward, lateral, height). For the
    side view, (forward, height) is plotted."""
    pos = {j: (side_view_joints[i, 0], side_view_joints[i, 2]) for i, j in enumerate(JOINTS)}
    for a, b in SKELETON:
        xa, ya = pos[a]
        xb, yb = pos[b]
        ax.plot([xa, xb], [ya, yb], color=color, linewidth=2, linestyle=linestyle, solid_capstyle="round")
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.scatter(xs, ys, s=18, color=color, zorder=5, label=label)


def _panel(ax, df, idx, lib, title: str) -> None:
    row = df.loc[idx]
    real = _real_joints(row)
    sim = query_pose_adaptive_hybrid(
        lib, row.speed, row.accel, row.turning_rate, row.phase, row.x, row.y, row.heading
    )
    # Convert both to the same (forward, lateral, height) frame for the side
    # view (root=player's tracking x,y at that moment, direction=heading) so
    # they're directly comparable.
    real_sv = _to_side_view(real, row.x, row.y, row.heading)
    sim_sv = _to_side_view(sim, row.x, row.y, row.heading)

    _draw_skeleton(ax, real_sv, COLOR_REAL, "Real pose", linestyle="-")
    _draw_skeleton(ax, sim_sv, COLOR_SIM, "Simulated (Technique 4)", linestyle="--")

    knee_real = min(_knee_angle(real, "l"), _knee_angle(real, "r"))
    knee_sim = min(_knee_angle(sim, "l"), _knee_angle(sim, "r"))

    ax.set_title(
        f"{title}\nspeed={row.speed:.1f} m/s — knee angle: real {knee_real:.0f}°, simulated {knee_sim:.0f}°",
        fontsize=10, color=COLOR_INK,
    )
    ax.set_facecolor(COLOR_SURFACE)
    ax.set_aspect("equal")
    ax.tick_params(colors=COLOR_MUTED, labelsize=7)
    for spine in ax.spines.values():
        spine.set_color(COLOR_GRID)
    ax.grid(True, color=COLOR_GRID, linewidth=0.5)
    ax.set_xlabel("forward distance (m, root=player position)", fontsize=8, color=COLOR_MUTED)
    ax.set_ylabel("height (m)", fontsize=8, color=COLOR_MUTED)

    all_x = np.concatenate([real_sv[:, 0], sim_sv[:, 0]])
    all_y = np.concatenate([real_sv[:, 2], sim_sv[:, 2]])
    cx = all_x.mean()
    half = max(all_x.max() - all_x.min(), all_y.max() - all_y.min()) / 2 + 0.3
    ax.set_xlim(cx - half, cx + half)
    ax.set_ylim(-0.1, max(all_y.max(), 1.9) + 0.3)


def main() -> None:
    print(f"Building library (train: {TRAIN_ID}, phase excluded — production condition)...")
    lib = build_motion_library(TRAIN_ID, feature_cols=FEATURE_COLS_NO_PHASE)

    df = load_pose_wide(TEST_ID)
    df = add_kinematics_and_phase(df)
    valid = df[FEATURE_COLS_NO_PHASE + ["heading"]].notna().all(axis=1)
    df = df.loc[valid].reset_index(drop=True)

    df, calm_idx, dynamic_idx = _pick_frames(df)
    print(f"Calm frame: {calm_idx}, dynamic frame: {dynamic_idx}")

    fig, axes = plt.subplots(1, 2, figsize=(11, 5.5), facecolor=COLOR_SURFACE)
    _panel(axes[0], df, calm_idx, lib, "Calm moment (low speed)")
    _panel(axes[1], df, dynamic_idx, lib, "Sprint / deep flexion moment")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False,
               fontsize=9, labelcolor=COLOR_INK, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle(
        f"Real Pose vs Simulated Pose (Technique 4) — cross-match ({TRAIN_ID}→{TEST_ID})",
        fontsize=12, color=COLOR_INK, y=1.02,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 1])

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=200, facecolor=COLOR_SURFACE, bbox_inches="tight")
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    main()
