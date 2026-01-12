"""Operation primitives for Excel exploration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Tuple

import matplotlib.pyplot as plt
import pandas as pd


@dataclass
class OperationResult:
    data: pd.DataFrame | None
    message: str
    artifacts: List[str]


def list_sheets(workbook: Mapping[str, pd.DataFrame], sample_size: int = 5) -> OperationResult:
    rows: List[Dict[str, Any]] = []
    for sheet_name, df in workbook.items():
        sample = df.head(sample_size).to_dict(orient="records")
        rows.append(
            {
                "sheet": sheet_name,
                "rows": len(df),
                "columns": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "sample": sample,
            }
        )
    result = pd.DataFrame(rows)
    return OperationResult(result, "Discovered workbook sheets.", [])


def profile_sheet(df: pd.DataFrame) -> OperationResult:
    profile_rows: List[Dict[str, Any]] = []
    for column in df.columns:
        series = df[column]
        missing = int(series.isna().sum())
        unique = int(series.nunique(dropna=True))
        row: Dict[str, Any] = {
            "column": column,
            "dtype": str(series.dtype),
            "missing": missing,
            "unique": unique,
        }
        if pd.api.types.is_numeric_dtype(series):
            row.update(
                {
                    "min": series.min(),
                    "max": series.max(),
                    "mean": series.mean(),
                }
            )
        profile_rows.append(row)
    profile = pd.DataFrame(profile_rows)
    return OperationResult(profile, "Profiled sheet columns.", [])


def filter_rows(df: pd.DataFrame, filters: Iterable[Tuple[str, str, Any]]) -> OperationResult:
    filtered = df.copy()
    for column, op, value in filters:
        if op == "eq":
            filtered = filtered[filtered[column] == value]
        elif op == "neq":
            filtered = filtered[filtered[column] != value]
        elif op == "lt":
            filtered = filtered[filtered[column] < value]
        elif op == "lte":
            filtered = filtered[filtered[column] <= value]
        elif op == "gt":
            filtered = filtered[filtered[column] > value]
        elif op == "gte":
            filtered = filtered[filtered[column] >= value]
        elif op == "contains":
            filtered = filtered[filtered[column].astype(str).str.contains(str(value), na=False)]
        else:
            raise ValueError(f"Unsupported filter operation: {op}")
    return OperationResult(filtered, "Filtered rows.", [])


def sort_rows(df: pd.DataFrame, by: List[str], ascending: bool = True) -> OperationResult:
    sorted_df = df.sort_values(by=by, ascending=ascending)
    return OperationResult(sorted_df, "Sorted rows.", [])


def groupby_aggregate(
    df: pd.DataFrame, group_by: List[str], metrics: Mapping[str, str]
) -> OperationResult:
    agg_df = df.groupby(group_by).agg(metrics).reset_index()
    return OperationResult(agg_df, "Aggregated data.", [])


def derive_column(df: pd.DataFrame, column: str, expression: str) -> OperationResult:
    derived = df.copy()
    derived[column] = derived.eval(expression)
    return OperationResult(derived, f"Derived column {column}.", [])


def join_sheets(
    left: pd.DataFrame,
    right: pd.DataFrame,
    on: List[str],
    how: str = "inner",
    suffixes: Tuple[str, str] = ("_left", "_right"),
) -> OperationResult:
    joined = left.merge(right, on=on, how=how, suffixes=suffixes)
    return OperationResult(joined, "Joined sheets.", [])


def plot_chart(
    df: pd.DataFrame,
    kind: str,
    x: str,
    y: str | None,
    title: str,
    output_path: str,
) -> OperationResult:
    fig, ax = plt.subplots()
    if kind == "line":
        ax.plot(df[x], df[y])
    elif kind == "bar":
        ax.bar(df[x], df[y])
    elif kind == "hist":
        ax.hist(df[x].dropna())
    else:
        raise ValueError(f"Unsupported chart type: {kind}")
    ax.set_title(title)
    ax.set_xlabel(x)
    if y:
        ax.set_ylabel(y)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)
    return OperationResult(df, f"Generated {kind} chart.", [output_path])
