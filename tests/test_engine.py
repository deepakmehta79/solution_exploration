import pandas as pd

from excel_engine.orchestrator import ExcelExplorationEngine


def build_workbook(path):
    customers = pd.DataFrame(
        {
            "customer": ["Acme", "Beta", "Acme", "Delta"],
            "revenue": [100, 200, 150, 50],
            "region": ["Ireland", "Ireland", "UK", "France"],
        }
    )
    demand = pd.DataFrame(
        {
            "week_date": pd.date_range("2024-01-01", periods=4, freq="W"),
            "region": ["Ireland", "UK", "Ireland", "France"],
            "demand": [10, 20, 15, 5],
        }
    )
    inventory = pd.DataFrame(
        {
            "product": ["Widget", "Gadget", "Widget"],
            "lead_time": [5, 7, 6],
            "country": ["Ireland", "Ireland", "UK"],
        }
    )
    with pd.ExcelWriter(path) as writer:
        customers.to_excel(writer, sheet_name="Customers", index=False)
        demand.to_excel(writer, sheet_name="Demand", index=False)
        inventory.to_excel(writer, sheet_name="Inventory", index=False)


def test_scenario_suite(tmp_path):
    workbook_path = tmp_path / "workbook.xlsx"
    build_workbook(workbook_path)

    engine = ExcelExplorationEngine()
    engine.load_workbook(workbook_path)

    scenarios = [
        "What sheets are in this file and what does each contain?",
        "Profile the sheet",
        "Top 2 customers by revenue",
        "Plot weekly demand trend by region",
        "Break that down by region",
        "List sheets",
        "What sheets are in this file?",
        "Show top 1 customers by revenue",
        "Profile missing values",
        "Plot trend",
    ]

    for question in scenarios:
        response = engine.answer(question)
        assert response.plan["steps"]
        assert response.message

    list_response = engine.answer("List sheets")
    assert list_response.data is not None
    assert "sheet" in list_response.data.columns

    top_response = engine.answer("Top 2 customers by revenue")
    assert top_response.data is not None
    assert "revenue" in top_response.data.columns
