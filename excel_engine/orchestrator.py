"""Orchestrates planning, validation, execution, and response packaging."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from excel_engine.operations import (
    OperationResult,
    filter_rows,
    groupby_aggregate,
    join_sheets,
    list_sheets,
    plot_chart,
    profile_sheet,
    sort_rows,
)
from excel_engine.planner import Plan, Planner, RuleBasedPlanner
from excel_engine.validator import PlanValidator


@dataclass
class ExecutionLog:
    plan: Dict[str, Any]
    steps_executed: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class EngineResponse:
    data: pd.DataFrame | None
    message: str
    artifacts: List[str]
    plan: Dict[str, Any]
    issues: List[str]


class ExcelExplorationEngine:
    def __init__(self, planner: Optional[Planner] = None, row_limit: int = 200) -> None:
        self.planner = planner or RuleBasedPlanner()
        self.row_limit = row_limit
        self.workbook: Dict[str, pd.DataFrame] = {}
        self.context: Dict[str, Any] = {}
        self.last_result: Optional[pd.DataFrame] = None
        self.log: List[ExecutionLog] = []

    def load_workbook(self, path: str | Path) -> None:
        self.workbook = pd.read_excel(path, sheet_name=None)
        self.context["default_sheet"] = next(iter(self.workbook), None)
        self.context["active_sheet"] = self.context["default_sheet"]
        self.context["sheet_names"] = list(self.workbook.keys())
        self.context["sheet_columns"] = {
            name: list(df.columns) for name, df in self.workbook.items()
        }
        self._infer_context()

    def _infer_context(self) -> None:
        sheet = self.context.get("default_sheet")
        if not sheet:
            return
        df = self.workbook[sheet]
        date_candidates = [
            col for col in df.columns if "date" in col.lower() or "time" in col.lower()
        ]
        metric_candidates = [
            col
            for col in df.columns
            if any(token in col.lower() for token in ["revenue", "sales", "amount"])
        ]
        if date_candidates:
            self.context["date_column"] = date_candidates[0]
        if metric_candidates:
            self.context["metric_column"] = metric_candidates[0]

    def answer(self, question: str) -> EngineResponse:
        plan = self.planner.build_plan(question, self.context)
        validator = PlanValidator(self.workbook)
        issues = validator.validate_plan(
            [{"operation": step.operation, "params": step.params} for step in plan.steps]
        )
        if issues:
            return EngineResponse(
                data=None,
                message="Validation failed for the requested plan.",
                artifacts=[],
                plan=self._plan_to_dict(plan),
                issues=[issue.message for issue in issues],
            )

        results: Optional[OperationResult] = None
        artifacts: List[str] = []
        executed: List[Dict[str, Any]] = []
        for step in plan.steps:
            if step.operation == "list_sheets":
                results = list_sheets(self.workbook)
            elif step.operation == "profile_sheet":
                sheet = step.params["sheet"]
                results = profile_sheet(self.workbook[sheet])
            elif step.operation == "aggregate_top":
                sheet = step.params["sheet"]
                metric = step.params["metric"]
                group_by = step.params["group_by"]
                count = step.params["count"]
                df = self.workbook[sheet]
                grouped = df.groupby(group_by).agg({metric: "sum"}).reset_index()
                results = sort_rows(grouped, [metric], ascending=False)
                results.data = results.data.head(count)
                self.context["last_metric"] = metric
            elif step.operation == "group_by_last":
                if self.last_result is None:
                    return EngineResponse(
                        data=None,
                        message="No previous result to group.",
                        artifacts=[],
                        plan=self._plan_to_dict(plan),
                        issues=["There is no previous result to group."],
                    )
                group_by = step.params["group_by"]
                metric = step.params["metric"]
                if metric not in self.last_result.columns:
                    numeric_cols = self.last_result.select_dtypes(include="number").columns
                    if numeric_cols.any():
                        metric = numeric_cols[0]
                results = groupby_aggregate(
                    self.last_result, group_by, {metric: "sum"}
                )
            elif step.operation == "plot":
                sheet = step.params["sheet"]
                output_path = str(Path("artifacts") / f"plot_{len(self.log)}.png")
                Path("artifacts").mkdir(exist_ok=True)
                results = plot_chart(
                    self.workbook[sheet],
                    step.params["kind"],
                    step.params["x"],
                    step.params["y"],
                    step.params["title"],
                    output_path,
                )
                self.context["last_metric"] = step.params["y"]
            else:
                return EngineResponse(
                    data=None,
                    message="Unsupported operation requested.",
                    artifacts=[],
                    plan=self._plan_to_dict(plan),
                    issues=[f"Unsupported operation {step.operation}."],
                )

            if results:
                artifacts.extend(results.artifacts)
                executed.append(
                    {
                        "operation": step.operation,
                        "params": step.params,
                        "message": results.message,
                    }
                )

        if results and results.data is not None:
            preview = results.data.head(self.row_limit)
        else:
            preview = results.data if results else None

        if results and results.data is not None:
            self.last_result = results.data
            self.context["active_df"] = "last_result"

        self.log.append(
            ExecutionLog(plan=self._plan_to_dict(plan), steps_executed=executed)
        )

        return EngineResponse(
            data=preview,
            message=results.message if results else plan.explanation,
            artifacts=artifacts,
            plan=self._plan_to_dict(plan),
            issues=[],
        )

    def _plan_to_dict(self, plan: Plan) -> Dict[str, Any]:
        return {
            "steps": [
                {"operation": step.operation, "params": step.params}
                for step in plan.steps
            ],
            "explanation": plan.explanation,
            "assumptions": plan.assumptions,
        }

    def export_log(self, path: str | Path) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([entry.plan for entry in self.log], handle, indent=2)
