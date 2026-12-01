"""Phase 4: comparison against substitution timing — a descriptive case
analysis (not a formal statistical test, see the README Phase 4 decision).

Framework: compares the fatigue score of a player who was SUBSTITUTED OFF, in
their last block before coming off, against the average (at the same minute)
of players in the same position group who stayed on the pitch (not yet
substituted, not injured/carded).

Only run on the 2 real pose matches (see README: real data is the primary
evidence for fine-grained/player-level analyses).
"""

from __future__ import annotations

import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd

from src.data_loading import MATCHES_DIR
from src.fatigue_features import BLOCK_MINUTES

MIN_EARLY_MINUTES = 2.0  # must come off at least this long before full time to count as a "substitution"


def get_match_players(match_id: int) -> pd.DataFrame:
    path = MATCHES_DIR / str(match_id) / f"{match_id}_match.json"
    with path.open(encoding="utf-8") as f:
        m = json.load(f)
    match_end_frame = m["match_periods"][-1]["end_frame"]
    match_end_minute = match_end_frame / 600

    rows = []
    for p in m["players"]:
        pt = p.get("playing_time") or {}
        total = pt.get("total") or {}
        end_frame = total.get("end_frame")
        minutes_played = total.get("minutes_played")
        if end_frame is None or not minutes_played:
            continue
        rows.append({
            "player_id": p["id"],
            "short_name": p["short_name"],
            "position_group": (p.get("player_role") or {}).get("position_group"),
            "end_minute": end_frame / 600,
            "minutes_played": minutes_played,
            "injured": p.get("injured", False),
            "red_card": p.get("red_card", 0) > 0,
        })
    df = pd.DataFrame(rows)
    df["match_end_minute"] = match_end_minute
    return df


def get_subbed_off_players(match_id: int) -> pd.DataFrame:
    players = get_match_players(match_id)
    subbed = players[
        (players["match_end_minute"] - players["end_minute"] > MIN_EARLY_MINUTES)
        & (~players["injured"]) & (~players["red_card"])
    ].copy()
    return subbed


def case_study_table(fatigue_df: pd.DataFrame, match_id: int, block_minutes: int = BLOCK_MINUTES) -> pd.DataFrame:
    players = get_match_players(match_id)
    subbed = get_subbed_off_players(match_id)

    still_on_pitch_ids = set(players[players["match_end_minute"] - players["end_minute"] <= MIN_EARLY_MINUTES]["player_id"])
    pos_map = players.set_index("player_id")["position_group"].to_dict()

    rows = []
    for _, sub in subbed.iterrows():
        pid = sub["player_id"]
        # the block immediately before being subbed off
        last_block_min = (int(sub["end_minute"]) // block_minutes) * block_minutes
        own_rows = fatigue_df[(fatigue_df["player_id"] == pid) & (fatigue_df["block_start_min"] <= last_block_min)]
        if len(own_rows) == 0:
            continue
        own_score = own_rows.sort_values("block_start_min").iloc[-1]["fatigue_score"]

        pos = pos_map.get(pid)
        comparison_ids = [p for p, g in pos_map.items() if g == pos and p in still_on_pitch_ids and p != pid]
        comp_rows = fatigue_df[
            fatigue_df["player_id"].isin(comparison_ids) & (fatigue_df["block_start_min"] == last_block_min)
        ]
        comp_mean = comp_rows["fatigue_score"].mean() if len(comp_rows) else float("nan")

        rows.append({
            "player_id": pid, "player": sub["short_name"], "position": pos,
            "exit_minute": round(sub["end_minute"], 1), "block_minute": last_block_min,
            "player_score": own_score, "same_position_on_pitch_avg": comp_mean,
            "diff": own_score - comp_mean if pd.notna(comp_mean) else float("nan"),
            "n_comparison": len(comp_rows["player_id"].unique()) if len(comp_rows) else 0,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from src.apply_pose_simulation import POSE_MATCH_IDS
    from src.fatigue_features import compute_fatigue_index
    from src.pose_simulation import load_pose_wide

    all_cases = []
    for match_id in POSE_MATCH_IDS:
        pose_df = load_pose_wide(match_id)
        fatigue_df = compute_fatigue_index(pose_df, fps=25)
        cases = case_study_table(fatigue_df, match_id)
        cases.insert(0, "match_id", match_id)
        all_cases.append(cases)
        print(f"\n=== {match_id} ===")
        print(cases.to_string(index=False))

    combined = pd.concat(all_cases, ignore_index=True)
    valid = combined.dropna(subset=["diff"])
    print(f"\n{'=' * 70}\nSUMMARY (2 matches combined)\n{'=' * 70}")
    print(f"Total cases: {len(combined)}, comparable (matching position group found): {len(valid)}")
    print(f"Cases where the substituted player's score is HIGHER (expected) than those remaining: "
          f"{(valid['diff'] > 0).sum()}/{len(valid)}")
    print(f"Mean diff: {valid['diff'].mean():.4f}")

    out_path_dir = __import__("src.data_loading", fromlist=["ROOT"]).ROOT / "reports" / "fatigue_validation"
    out_path_dir.mkdir(parents=True, exist_ok=True)
    combined.to_csv(out_path_dir / "phase4_substitution_case_studies.csv", index=False)
    print(f"\nSaved: {out_path_dir / 'phase4_substitution_case_studies.csv'}")
