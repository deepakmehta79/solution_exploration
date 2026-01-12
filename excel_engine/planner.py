"""Planning layer for converting questions into execution plans."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PlanStep:
    operation: str
    params: Dict[str, Any]


@dataclass
class Plan:
    steps: List[PlanStep] = field(default_factory=list)
    explanation: str = ""
    assumptions: List[str] = field(default_factory=list)


class Planner:
    def build_plan(self, question: str, context: Dict[str, Any]) -> Plan:
        raise NotImplementedError


class RuleBasedPlanner(Planner):
    """A deterministic planner that uses simple heuristics for demo purposes."""

    def build_plan(self, question: str, context: Dict[str, Any]) -> Plan:
        lowered = question.lower()
        plan = Plan()
        sheet_names = [name.lower() for name in context.get("sheet_names", [])]
        sheet_lookup = dict(zip(sheet_names, context.get("sheet_names", [])))

        def detect_sheet() -> Optional[str]:
            for name in sheet_names:
                if name in lowered:
                    return sheet_lookup[name]
            return context.get("active_sheet") or context.get("default_sheet")

        def find_column(sheet: str, keyword: str) -> Optional[str]:
            for col in context.get("sheet_columns", {}).get(sheet, []):
                if keyword in col.lower():
                    return col
            return None

        if "what sheets" in lowered or "list sheets" in lowered:
            plan.steps.append(PlanStep("list_sheets", {}))
            plan.explanation = "List available sheets and metadata."
            return plan

        if "profile" in lowered or "missing" in lowered:
            sheet = detect_sheet()
            if sheet:
                plan.steps.append(PlanStep("profile_sheet", {"sheet": sheet}))
                plan.explanation = f"Profile {sheet}."
                return plan

        top_match = re.search(r"top (\\d+) (\\w+) by (\\w+)", lowered)
        if top_match:
            count = int(top_match.group(1))
            group_by = top_match.group(2)
            metric = top_match.group(3)
            sheet = detect_sheet()
            if sheet:
                plan.steps.append(
                    PlanStep(
                        "aggregate_top",
                        {
                            "sheet": sheet,
                            "group_by": [group_by],
                            "metric": metric,
                            "count": count,
                        },
                    )
                )
                plan.explanation = f"Return top {count} {group_by} by {metric}."
                return plan

        if "plot" in lowered or "trend" in lowered:
            sheet = detect_sheet()
            x_axis = context.get("date_column")
            y_axis = context.get("metric_column")
            if sheet:
                x_axis = x_axis or find_column(sheet, "date") or find_column(sheet, "week")
                y_axis = y_axis or find_column(sheet, "demand") or find_column(sheet, "revenue")
                if not x_axis or not y_axis:
                    columns = context.get("sheet_columns", {}).get(sheet, [])
                    if columns and not x_axis:
                        x_axis = columns[0]
                    if len(columns) > 1 and not y_axis:
                        y_axis = columns[1]
            if sheet and x_axis and y_axis:
                plan.steps.append(
                    PlanStep(
                        "plot",
                        {
                            "sheet": sheet,
                            "kind": "line",
                            "x": x_axis,
                            "y": y_axis,
                            "title": question,
                        },
                    )
                )
                plan.explanation = "Plot trend based on context."
                return plan

        if "break that down by" in lowered and context.get("active_df"):
            group_by = lowered.split("break that down by")[-1].strip().split()[0]
            plan.steps.append(
                PlanStep(
                    "group_by_last",
                    {
                        "group_by": [group_by],
                        "metric": context.get("last_metric", "value"),
                    },
                )
            )
            plan.explanation = f"Group previous result by {group_by}."
            return plan

        plan.explanation = "Unable to confidently interpret the request."
        plan.assumptions.append(
            "Provide a sheet name or a clearer metric to continue."
        )
        return plan


class LLMPlanner(Planner):
    """Placeholder for a future LLM-backed planner implementation."""

    def __init__(self, client: Any) -> None:
        self.client = client

    def build_plan(self, question: str, context: Dict[str, Any]) -> Plan:
        raise NotImplementedError("LLM planner is not wired in this demo.")
