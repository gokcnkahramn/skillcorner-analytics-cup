"""Writes Phase 2 results to a chart-enabled Excel workbook.

Uses native openpyxl charts (not images) — data in Excel can be clicked
and inspected/updated directly.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.worksheet import Worksheet

HEADER_FONT = Font(bold=True)


def _write_df(ws: Worksheet, df: pd.DataFrame, start_row: int = 1, start_col: int = 1) -> tuple[int, int]:
    """Writes a DataFrame to the sheet, returns (first_row, last_row) including header."""
    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True), start=start_row):
        for c_idx, value in enumerate(row, start=start_col):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            if r_idx == start_row:
                cell.font = HEADER_FONT
    end_row = start_row + len(df)
    return start_row, end_row


def _autosize(ws: Worksheet, n_cols: int, width: int = 16) -> None:
    for i in range(1, n_cols + 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = width


def _phase2a_summary_sheet(wb: Workbook, summary_df: pd.DataFrame) -> None:
    ws = wb.create_sheet("Phase2a Summary")
    start, end = _write_df(ws, summary_df)
    _autosize(ws, len(summary_df.columns))

    chart = BarChart()
    chart.title = "Phase 2a: Error Metrics (cm) — by Direction"
    chart.y_axis.title = "cm"
    chart.x_axis.title = "Validation Direction"

    cols = {"mpjpe_cm": 2, "pa_mpjpe_cm": 3, "skillcorner_p90_cm": 4}
    for col_name, col_idx in cols.items():
        data = Reference(ws, min_col=col_idx, min_row=start, max_row=end)
        chart.add_data(data, titles_from_data=True)
    cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end)
    chart.set_categories(cats)
    chart.width, chart.height = 20, 10
    ws.add_chart(chart, f"A{end + 3}")

    chart2 = BarChart()
    chart2.title = "Phase 2a: Foot Skating Ratio — Simulated vs Real"
    chart2.y_axis.title = "ratio (0-1)"
    for col_name, col_idx in {"foot_skating_sim": 6, "foot_skating_real": 7}.items():
        data = Reference(ws, min_col=col_idx, min_row=start, max_row=end)
        chart2.add_data(data, titles_from_data=True)
    chart2.set_categories(cats)
    chart2.width, chart2.height = 20, 10
    ws.add_chart(chart2, f"A{end + 25}")


def _phase2a_joints_sheet(wb: Workbook, per_direction: list[dict]) -> None:
    ws = wb.create_sheet("Phase2a Joints")

    dfs = [d["per_joint"].set_index("joint") for d in per_direction]
    combined = sum(dfs) / len(dfs)
    combined = combined.reset_index().sort_values("mpjpe_cm")
    combined.columns = ["joint", "mpjpe_cm_avg", "pa_mpjpe_cm_avg", "skillcorner_p90_cm_avg"]

    start, end = _write_df(ws, combined)
    _autosize(ws, len(combined.columns))

    chart = BarChart()
    chart.type = "bar"  # horizontal
    chart.title = "Average Error by Joint (mean of both directions, cm)"
    chart.y_axis.title = "cm"
    for col_idx in (2, 3, 4):
        data = Reference(ws, min_col=col_idx, min_row=start, max_row=end)
        chart.add_data(data, titles_from_data=True)
    cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end)
    chart.set_categories(cats)
    chart.width, chart.height = 22, 26
    ws.add_chart(chart, f"F{start}")


def _phase2a_bones_sheet(wb: Workbook, per_direction: list[dict]) -> None:
    ws = wb.create_sheet("Phase2a Bones")
    row_cursor = 1
    chart_anchor_col = "H"
    for d in per_direction:
        ws.cell(row=row_cursor, column=1, value=d["direction"]).font = HEADER_FONT
        row_cursor += 1
        start, end = _write_df(ws, d["bone_consistency"], start_row=row_cursor)

        chart = BarChart()
        chart.title = f"Bone Length: Real vs Simulated (cm) — {d['direction']}"
        chart.y_axis.title = "cm"
        for col_idx in (2, 4):  # real_mean_cm, pred_mean_cm
            data = Reference(ws, min_col=col_idx, min_row=start, max_row=end)
            chart.add_data(data, titles_from_data=True)
        cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end)
        chart.set_categories(cats)
        chart.width, chart.height = 16, 8
        ws.add_chart(chart, f"{chart_anchor_col}{start}")

        row_cursor = end + 2
    _autosize(ws, 6)


def _phase2b_sheet(wb: Workbook, phase2b_summary: pd.DataFrame) -> None:
    ws = wb.create_sheet("Phase2b Matches")
    df = phase2b_summary.copy()
    df["match_id"] = df["match_id"].astype(str)
    start, end = _write_df(ws, df)
    _autosize(ws, len(df.columns))

    chart = LineChart()
    chart.title = "Phase 2b: Median Knee Angle — by Match (consistency check)"
    chart.y_axis.title = "degrees"
    chart.x_axis.title = "match_id"
    data = Reference(ws, min_col=3, min_row=start, max_row=end)
    chart.add_data(data, titles_from_data=True)
    cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end)
    chart.set_categories(cats)
    chart.y_axis.scaling.min = 120
    chart.y_axis.scaling.max = 150
    chart.width, chart.height = 24, 10
    ws.add_chart(chart, f"A{end + 3}")

    chart2 = BarChart()
    chart2.title = "Phase 2b: Row Count — by Match"
    chart2.y_axis.title = "row count"
    data2 = Reference(ws, min_col=2, min_row=start, max_row=end)
    chart2.add_data(data2, titles_from_data=True)
    chart2.set_categories(cats)
    chart2.width, chart2.height = 24, 10
    ws.add_chart(chart2, f"A{end + 26}")


def write_technique_report(
    name: str, summary_df: pd.DataFrame, raw_series: dict[str, dict[str, np.ndarray]],
    out_path: Path, n_bins: int = 150,
) -> Path:
    """Writes a single pose-simulation technique's (e.g. motion matching /
    kernel-weighted kNN / RF regression) results to its own Excel file.

    raw_series: {"{train}->{test}": {"mpjpe": array, "pa_mpjpe": array}}
    """
    wb = Workbook()
    wb.remove(wb.active)

    ws = wb.create_sheet("Summary")
    start, end = _write_df(ws, summary_df)
    _autosize(ws, len(summary_df.columns))

    chart = BarChart()
    chart.title = f"{name}: MPJPE / PA-MPJPE Point Estimate and 95% BCa CI Bounds (cm)"
    chart.y_axis.title = "cm"
    for col_name in ("mpjpe_ci_low", "mpjpe_point", "mpjpe_ci_high",
                     "pa_mpjpe_ci_low", "pa_mpjpe_point", "pa_mpjpe_ci_high"):
        col_idx = summary_df.columns.get_loc(col_name) + 1
        data = Reference(ws, min_col=col_idx, min_row=start, max_row=end)
        chart.add_data(data, titles_from_data=True)
    cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end)
    chart.set_categories(cats)
    chart.width, chart.height = 22, 11
    ws.add_chart(chart, f"A{end + 3}")

    ws2 = wb.create_sheet("Frame Series (binned)")
    row_cursor = 1
    for label, series in raw_series.items():
        ws2.cell(row=row_cursor, column=1, value=label).font = HEADER_FONT
        row_cursor += 1

        mpjpe = np.asarray(series["mpjpe"])
        pa = np.asarray(series["pa_mpjpe"])
        bins = np.array_split(np.arange(len(mpjpe)), n_bins)
        binned = pd.DataFrame({
            "bin": range(len(bins)),
            "mpjpe_avg": [mpjpe[b].mean() for b in bins],
            "pa_mpjpe_avg": [pa[b].mean() for b in bins],
        })
        start2, end2 = _write_df(ws2, binned, start_row=row_cursor)

        line = LineChart()
        line.title = f"{label}: Error Trend Across Frames (reduced to {n_bins} bins)"
        line.y_axis.title = "cm"
        for col_idx in (2, 3):
            data = Reference(ws2, min_col=col_idx, min_row=start2, max_row=end2)
            line.add_data(data, titles_from_data=True)
        cats2 = Reference(ws2, min_col=1, min_row=start2 + 1, max_row=end2)
        line.set_categories(cats2)
        line.width, line.height = 22, 9
        ws2.add_chart(line, f"F{row_cursor}")

        row_cursor = end2 + 20

    _autosize(ws2, 3)
    wb.save(out_path)
    return out_path


def write_phase2b_only_report(technique: str, phase2b_summary: pd.DataFrame, out_path: Path) -> Path:
    """Writes a single technique's 18-match generalization (Phase 2b) sanity
    check to its own Excel file (see _phase2b_sheet)."""
    wb = Workbook()
    wb.remove(wb.active)
    _phase2b_sheet(wb, phase2b_summary)
    wb.save(out_path)
    return out_path


def write_report(phase2a: dict, phase2b_summary: pd.DataFrame, out_path: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)  # remove the default empty sheet

    _phase2a_summary_sheet(wb, phase2a["summary_df"])
    _phase2a_joints_sheet(wb, phase2a["per_direction"])
    _phase2a_bones_sheet(wb, phase2a["per_direction"])
    _phase2b_sheet(wb, phase2b_summary)

    wb.save(out_path)
    return out_path
