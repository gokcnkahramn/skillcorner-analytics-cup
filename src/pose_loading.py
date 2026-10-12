"""Phase 2a: converts raw body pose data (data/opendata/data/bodypose/raw/{id}.jsonl)
into a wide-format table containing only rows with real joints.

Files are large (~3.2GB/match), so instead of loading everything into pandas
we use streaming parse + chunked parquet writing. Only rows with populated
joints are kept (~a third of the match) — this is already the subset we
need for the motion-matching library.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
BODYPOSE_DIR = ROOT / "data" / "opendata" / "data" / "bodypose"

POSE_FPS = 25

JOINTS: tuple[str, ...] = (
    "nose", "neck", "lEye", "rEye", "lEar", "rEar",
    "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
    "lThumb", "rThumb", "lPinky", "rPinky",
    "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle",
    "lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe",
)


def pose_raw_path(match_id: int) -> Path:
    return BODYPOSE_DIR / "raw" / f"{match_id}.jsonl"


def iter_pose_frames(match_id: int) -> Iterator[dict[str, Any]]:
    with pose_raw_path(match_id).open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def _flatten_player(frame: int, period: int | None, player: dict[str, Any]) -> dict[str, Any] | None:
    joints = player.get("joints")
    if not joints:
        return None
    row: dict[str, Any] = {
        "frame": frame,
        "period": period,
        "player_id": player["player_id"],
        "x": player["x"],
        "y": player["y"],
    }
    for j in JOINTS:
        joint = joints.get(j)
        if joint is None:
            row[f"{j}_x"] = None
            row[f"{j}_y"] = None
            row[f"{j}_z"] = None
            row[f"{j}_mae"] = None
        else:
            jx, jy, jz = joint["xyz"]
            row[f"{j}_x"] = jx
            row[f"{j}_y"] = jy
            row[f"{j}_z"] = jz
            row[f"{j}_mae"] = joint.get("p90_mae_cm")
    return row


def build_pose_wide_table(match_id: int, out_path: Path, chunk_size: int = 50_000) -> Path:
    """Reads the raw pose jsonl and writes only rows with populated joints to a wide parquet."""
    writer: pq.ParquetWriter | None = None
    buffer: list[dict[str, Any]] = []
    n_written = 0

    def flush():
        nonlocal writer, buffer, n_written
        if not buffer:
            return
        table = pa.Table.from_pylist(buffer)
        if writer is None:
            writer = pq.ParquetWriter(out_path, table.schema)
        writer.write_table(table)
        n_written += len(buffer)
        buffer = []

    for rec in iter_pose_frames(match_id):
        frame = rec["frame"]
        period = rec.get("period")
        for player in rec.get("player_data") or []:
            row = _flatten_player(frame, period, player)
            if row is not None:
                buffer.append(row)
        if len(buffer) >= chunk_size:
            flush()
    flush()
    if writer is not None:
        writer.close()
    print(f"{match_id}: {n_written} rows with populated joints written -> {out_path}")
    return out_path


if __name__ == "__main__":
    import sys
    import time

    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    match_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1925299
    t0 = time.time()
    build_pose_wide_table(match_id, out_dir / f"{match_id}_pose_wide.parquet")
    print(f"time: {time.time() - t0:.1f}s")
