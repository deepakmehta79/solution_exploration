"""CLI for the Excel Exploration Engine."""

from __future__ import annotations

import argparse
import textwrap

from excel_engine.orchestrator import ExcelExplorationEngine


def run_cli() -> None:
    parser = argparse.ArgumentParser(
        description="Explore Excel workbooks with natural language questions."
    )
    parser.add_argument("workbook", help="Path to the Excel workbook")
    args = parser.parse_args()

    engine = ExcelExplorationEngine()
    engine.load_workbook(args.workbook)

    print("Workbook loaded. Ask questions or type 'exit'.")
    while True:
        question = input("> ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        response = engine.answer(question)
        if response.issues:
            print("Issues:")
            for issue in response.issues:
                print(f"- {issue}")
        print(textwrap.fill(response.message, width=80))
        if response.data is not None:
            print(response.data)
        if response.artifacts:
            print("Artifacts:")
            for artifact in response.artifacts:
                print(f"- {artifact}")


if __name__ == "__main__":
    run_cli()
