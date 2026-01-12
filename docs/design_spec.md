# GenAI-Powered Excel Exploration Engine Design Spec

## Architecture overview

**Planner–executor separation**

1. **Planner (LLM or deterministic)**
   - Converts user questions into a structured plan (JSON-like steps).
   - Outputs explicit operations, parameters, assumptions.
   - The `RuleBasedPlanner` provides a deterministic fallback for demo/testing.

2. **Validator + Orchestrator**
   - Validates sheet names, column names, and chart parameters.
   - Enforces row limits for previews and blocks unsupported operations.
   - Executes each step in order, logging traceability.

3. **Operation library**
   - Deterministic primitives for listing, profiling, filtering, aggregating, joining, and plotting.
   - Each operation returns data, narrative summary, and artifacts.

4. **Interface layer**
   - CLI-based chat loop for file upload + question answering.
   - Future extensibility to Streamlit or web UI.

## User flows

1. **Upload workbook**
   - User points CLI to a local Excel file.
   - Engine loads sheets into a `workbook` dict.

2. **Ask questions**
   - User submits a natural language question.
   - Planner translates it to a plan.

3. **Validation and execution**
   - Validator checks referenced sheets/columns.
   - Orchestrator executes plan steps and builds response.

4. **Response**
   - Data preview (row-limited).
   - Optional artifacts (plot image path).
   - Narrative message + assumptions.

## Operation primitives

| Operation | Purpose | Parameters |
| --- | --- | --- |
| `list_sheets` | Workbook discovery | `sample_size` |
| `profile_sheet` | Missing values, dtypes, ranges | `sheet` |
| `filter_rows` | Filter rows | `filters` | 
| `sort_rows` | Sort rows | `by`, `ascending` |
| `groupby_aggregate` | Aggregation | `group_by`, `metrics` |
| `derive_column` | Derived column | `column`, `expression` |
| `join_sheets` | Cross-sheet join | `left`, `right`, `on`, `how` |
| `plot_chart` | Visualization | `kind`, `x`, `y`, `title` |

## Plan schema

```json
{
  "steps": [
    {
      "operation": "profile_sheet",
      "params": {"sheet": "Orders"}
    }
  ],
  "explanation": "Profile the Orders sheet",
  "assumptions": ["Defaulted to Orders as the active sheet"]
}
```

## Trust and safety boundaries

- **Deterministic results**: all numeric outputs come from executed pandas operations.
- **Validation guardrails**: invalid sheet or column references fail safely.
- **Row limits**: previews are capped at `row_limit` rows.
- **Explainability**: execution log preserved for debugging.

## Error handling

- Unsupported operations or ambiguous requests return human-readable issues.
- Suggestions include asking for a sheet name or column clarification.

## Reproducibility

- Execution log stored as structured plans.
- `export_log` writes JSON to disk for traceability.

## Success criteria

- Scenario benchmark returns correct, traceable results.
- Errors are user-friendly and actionable.
- Plans are deterministic and reproducible.
