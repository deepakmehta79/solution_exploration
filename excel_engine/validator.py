"""Plan validation and safety checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

import pandas as pd


@dataclass
class ValidationIssue:
    message: str
    is_error: bool = True


class PlanValidator:
    def __init__(self, workbook: Dict[str, pd.DataFrame]) -> None:
        self.workbook = workbook

    def validate_sheet(self, sheet: str) -> List[ValidationIssue]:
        if sheet not in self.workbook:
            return [ValidationIssue(f"Unknown sheet: {sheet}.")]
        return []

    def validate_columns(
        self, sheet: str, columns: Iterable[str]
    ) -> List[ValidationIssue]:
        issues: List[ValidationIssue] = []
        if sheet not in self.workbook:
            issues.append(ValidationIssue(f"Unknown sheet: {sheet}."))
            return issues
        missing = [
            col
            for col in columns
            if col is not None and col not in self.workbook[sheet].columns
        ]
        if missing:
            issues.append(ValidationIssue(f"Missing columns in {sheet}: {missing}."))
        return issues

    def validate_plan(self, steps: Iterable[Dict[str, object]]) -> List[ValidationIssue]:
        issues: List[ValidationIssue] = []
        for step in steps:
            op = step.get("operation")
            params = step.get("params", {})
            if op in {"profile_sheet", "aggregate_top", "plot"}:
                sheet = params.get("sheet")
                if isinstance(sheet, str):
                    issues.extend(self.validate_sheet(sheet))
            if op == "plot":
                sheet = params.get("sheet")
                if isinstance(sheet, str):
                    issues.extend(
                        self.validate_columns(sheet, [params.get("x"), params.get("y")])
                    )
            if op == "aggregate_top":
                sheet = params.get("sheet")
                if isinstance(sheet, str):
                    group_by = params.get("group_by") or []
                    metric = params.get("metric")
                    issues.extend(
                        self.validate_columns(sheet, list(group_by) + [metric])
                    )
        return issues
