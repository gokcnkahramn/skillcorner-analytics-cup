"""Faz 1: match.json + tracking verisinden oyuncu x frame tablosu üretimi.

Çıktı tablosu (bkz. build_player_frame_table): her satır bir oyuncunun bir
tracking frame'indeki durumu. Bileşen 1 (pose simülasyonu) ve Bileşen 2
(savunma/yorgunluk analizi) için ortak girdi budur.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MATCHES_DIR = ROOT / "data" / "opendata" / "data" / "matches"

TRACKING_FPS = 10


def match_json_path(match_id: int) -> Path:
    return MATCHES_DIR / str(match_id) / f"{match_id}_match.json"


def tracking_path(match_id: int) -> Path:
    return MATCHES_DIR / str(match_id) / f"{match_id}_tracking_extrapolated.jsonl"


def load_match_json(match_id: int) -> dict[str, Any]:
    with match_json_path(match_id).open(encoding="utf-8") as f:
        return json.load(f)


def player_pitch_sequences(match_json: dict[str, Any]) -> pd.DataFrame:
    """Her oyuncunun sahada olduğu frame aralıklarını (period bazlı) çıkarır.

    match.json'daki players[].playing_time.sequences alanı bazı maçlarda yok;
    her maçta tutarlı olarak var olan by_period alanı kullanılıyor (her period
    için tek bir start_frame/end_frame aralığı — aynı period içinde çıkıp
    tekrar girme durumunu ayırmaz, ama bu veri setinde nadir bir durum).

    Returns:
        Kolonlar: player_id, team_id, period, start_frame, end_frame
    """
    rows = []
    for player in match_json["players"]:
        by_period = (player.get("playing_time") or {}).get("by_period") or []
        for seq in by_period:
            if seq.get("start_frame") is None or seq.get("end_frame") is None:
                continue
            rows.append(
                {
                    "player_id": player["id"],
                    "team_id": player["team_id"],
                    "period": seq["name"].replace("period_", ""),
                    "start_frame": seq["start_frame"],
                    "end_frame": seq["end_frame"],
                }
            )
    df = pd.DataFrame(rows)
    df["period"] = df["period"].astype(int)
    return df


def iter_tracking_frames(match_id: int) -> Iterator[dict[str, Any]]:
    with tracking_path(match_id).open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def load_tracking_long(match_id: int) -> pd.DataFrame:
    """Tracking jsonl'ı oyuncu-frame bazlı uzun formata çevirir.

    Returns:
        Kolonlar: frame, period, timestamp, player_id, x, y, is_detected,
        ball_x, ball_y.
    """
    rows = []
    for rec in iter_tracking_frames(match_id):
        frame = rec["frame"]
        period = rec["period"]
        timestamp = rec["timestamp"]
        ball = rec.get("ball_data") or {}
        ball_x, ball_y = ball.get("x"), ball.get("y")
        for p in rec.get("player_data") or []:
            rows.append(
                {
                    "frame": frame,
                    "period": period,
                    "timestamp": timestamp,
                    "player_id": p["player_id"],
                    "x": p["x"],
                    "y": p["y"],
                    "is_detected": p.get("is_detected"),
                    "ball_x": ball_x,
                    "ball_y": ball_y,
                }
            )
    df = pd.DataFrame(rows)
    df["period"] = df["period"].astype("Int64")
    return df


def _assign_on_pitch(
    tracking: pd.DataFrame, sequences: pd.DataFrame
) -> pd.DataFrame:
    """Her (player_id, frame) satırına is_on_pitch, aktif sequence'in
    start/end_frame'i (frames_to_substitution ve oyun-saati bazlı dakika
    hesabı için) ekler.

    Not: minutes_played_so_far'ı tracking SATIR SAYISINI sayarak değil,
    frame aritmetiğiyle (oyun saati) hesaplamak gerekiyor — tracking
    verisinde uzun duruşlarda (VAR, sakatlık vb.) tüm oyuncuların birden
    kaybolduğu, oyun saatinin aktığı ama satırın olmadığı boşluklar var
    (bu maçta ~22 dakikalık toplam boşluk tespit edildi). Satır sayımı
    official minutes_played ile ~22 dakika fark yaratıyordu.
    """
    tracking = tracking.sort_values(["player_id", "frame"]).reset_index(drop=True)
    tracking["is_on_pitch"] = False
    tracking["team_id"] = pd.array([pd.NA] * len(tracking), dtype="Int64")
    tracking["seq_start_frame"] = pd.array([pd.NA] * len(tracking), dtype="Int64")
    tracking["seq_end_frame"] = pd.array([pd.NA] * len(tracking), dtype="Int64")
    tracking["seq_prior_minutes"] = np.nan

    sequences = sequences.sort_values(["player_id", "start_frame"]).copy()
    seq_duration_min = (sequences["end_frame"] - sequences["start_frame"]) / TRACKING_FPS / 60
    sequences["prior_minutes"] = (
        seq_duration_min.groupby(sequences["player_id"]).cumsum() - seq_duration_min
    )

    for player_id, seqs in sequences.groupby("player_id"):
        mask_player = tracking["player_id"] == player_id
        if not mask_player.any():
            continue
        idx = tracking.index[mask_player]
        frames = tracking.loc[idx, "frame"].to_numpy()
        on_pitch = np.zeros(len(frames), dtype=bool)
        seq_start = np.full(len(frames), np.nan)
        seq_end = np.full(len(frames), np.nan)
        prior_minutes = np.full(len(frames), np.nan)
        team_id = seqs["team_id"].iloc[0]
        for _, seq in seqs.iterrows():
            in_range = (frames >= seq["start_frame"]) & (frames <= seq["end_frame"])
            on_pitch |= in_range
            seq_start[in_range] = seq["start_frame"]
            seq_end[in_range] = seq["end_frame"]
            prior_minutes[in_range] = seq["prior_minutes"]
        tracking.loc[idx, "is_on_pitch"] = on_pitch
        tracking.loc[idx, "team_id"] = team_id
        tracking.loc[idx, "seq_start_frame"] = seq_start
        tracking.loc[idx, "seq_end_frame"] = seq_end
        tracking.loc[idx, "seq_prior_minutes"] = prior_minutes

    tracking["frames_to_substitution"] = tracking["seq_end_frame"] - tracking["frame"]
    tracking["minutes_played_so_far"] = tracking["seq_prior_minutes"] + (
        tracking["frame"] - tracking["seq_start_frame"]
    ) / TRACKING_FPS / 60

    not_on_pitch = ~tracking["is_on_pitch"]
    tracking.loc[not_on_pitch, "frames_to_substitution"] = pd.NA
    tracking.loc[not_on_pitch, "minutes_played_so_far"] = np.nan
    return tracking.drop(columns=["seq_start_frame", "seq_end_frame", "seq_prior_minutes"])


def _add_kinematics(tracking: pd.DataFrame) -> pd.DataFrame:
    """Oyuncu bazlı hız (m/s) ve ivme (m/s^2) ekler.

    Sadece aynı period içinde ve ardışık frame'ler arasında hesaplanır;
    period değişimi veya frame atlaması olan noktalarda NaN bırakılır.
    """
    tracking = tracking.sort_values(["player_id", "frame"]).reset_index(drop=True)
    g = tracking.groupby("player_id", sort=False)

    dx = g["x"].diff()
    dy = g["y"].diff()
    dframe = g["frame"].diff()
    same_period = g["period"].diff().eq(0)
    dt = dframe / TRACKING_FPS

    valid = same_period & (dframe == 1)
    dist = np.hypot(dx, dy)
    speed = dist / dt
    speed = speed.where(valid)

    tracking["speed_mps"] = speed
    accel = g["speed_mps"].diff()
    # ivme için de ardışıklık şartı (bir önceki satırın da geçerli olması)
    tracking["accel_mps2"] = (accel / dt).where(valid)
    return tracking


def build_player_frame_table(match_id: int) -> pd.DataFrame:
    """Faz 1 ana fonksiyonu: tek bir maç için oyuncu x frame tablosu üretir.

    Returns:
        Kolonlar: match_id, frame, period, timestamp, player_id, team_id, x, y,
        is_detected, ball_x, ball_y, is_on_pitch, frames_to_substitution,
        speed_mps, accel_mps2, minutes_played_so_far
    """
    match_json = load_match_json(match_id)
    sequences = player_pitch_sequences(match_json)
    tracking = load_tracking_long(match_id)

    tracking = _assign_on_pitch(tracking, sequences)
    tracking = _add_kinematics(tracking)

    tracking.insert(0, "match_id", match_id)
    return tracking


def all_match_ids() -> list[int]:
    return sorted(int(p.name) for p in MATCHES_DIR.iterdir() if p.is_dir())


def build_and_write(match_id: int, out_dir: Path) -> Path:
    df = build_player_frame_table(match_id)
    out_path = out_dir / f"{match_id}_player_frames.parquet"
    df.to_parquet(out_path, index=False)
    return out_path


if __name__ == "__main__":
    import sys
    import time

    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    arg = sys.argv[1] if len(sys.argv) > 1 else "1925299"
    match_ids = all_match_ids() if arg == "all" else [int(arg)]

    for mid in match_ids:
        t0 = time.time()
        path = build_and_write(mid, out_dir)
        print(f"{mid}: {path.name} ({time.time() - t0:.1f}s)")
