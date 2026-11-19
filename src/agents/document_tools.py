import json
from pathlib import Path
import pandas as pd
from src.config.settings import AppSettings
from src.rag.qa_pipeline import run_rag_question

MAX_QUERY_LIMIT = 20
DEFAULT_QUERY_LIMIT = 10


# Convert pandas missing values into JSON-friendly Python values
def normalize_record_value(value):
    if pd.isna(value):
        return None
    return value

# Normalize one lecture CSV record before returning it from an agent tool
def normalize_lecture_record(record: dict) -> dict:
    return {
        column_name: normalize_record_value(value)
        for column_name, value in record.items()
    }

# Load JSON File
def load_json_file(file_path: Path) -> dict | list:
    return json.loads(file_path.read_text(encoding="utf-8"))

# Load the lecture dataset
def load_lecture_dataset(settings: AppSettings) -> pd.DataFrame | None:
    dataset_path = settings.output_data_dir / "lecture_dataset.csv"

    if not dataset_path.exists():
        return None
    
    return pd.read_csv(dataset_path)

# Summarize Pipeline Outputs
def summarize_pipeline_outputs(settings: AppSettings) -> dict:
    summary_path = settings.output_data_dir / "processing_summary.json"
    
    if not summary_path.exists():
        return {"error": "processing_summary.json was not found"}
    
    return load_json_file(summary_path)

# Get data quality report status
def get_data_quality_status(settings: AppSettings) -> dict:
    report_path = settings.output_data_dir / "data_quality_report.json"
    
    if not report_path.exists():
        return {"error": "data_quality_report.json was not found"}
    
    return load_json_file(report_path)

# Filter lecture documents by slides, notes, or mixed
def filter_documents_by_type(settings: AppSettings, document_type: str) -> list[dict]:
    dataframe = load_lecture_dataset(settings=settings)

    if dataframe is None:
        return [{"error": "lecture_dataset.csv was not found"}]

    if "document_type" not in dataframe.columns:
        return [{"error": "document_type column was not found"}]

    filtered = dataframe[
        dataframe["document_type"].astype(str).str.lower() == document_type.lower()
    ]
    return [
        normalize_lecture_record(record)
        for record in filtered.to_dict(orient="records")
    ]

# Get selected lecture fields
def get_lecture_fields(settings: AppSettings, fields: list[str]) -> list[dict]:
    dataframe = load_lecture_dataset(settings=settings)

    if dataframe is None:
        return [{"error": "lecture_dataset.csv was not found"}]

    available_fields = set(dataframe.columns)
    selected_fields = [field for field in fields if field in available_fields]

    if not selected_fields:
        return [
            {
                "error": "No requested fields were found in lecture_dataset.csv",
                "available_fields": list(dataframe.columns)
            }
        ]

    return [
        normalize_lecture_record(record)
        for record in dataframe[selected_fields].to_dict(orient="records")
    ]

# Get one lecture record by document id
def get_lecture_by_id(settings: AppSettings, document_id: str) -> list[dict]:
    dataframe = load_lecture_dataset(settings=settings)
    if dataframe is None:
        return [{"error": "lecture_dataset.csv was not found"}]

    if "document_id" not in dataframe.columns:
        return [{"error": "document_id column was not found"}]

    filtered = dataframe[
        dataframe["document_id"].astype(str).str.lower() == document_id.lower()
    ]

    if filtered.empty:
        return [{"error": f"No lecture record found for document_id={document_id}"}]
    
    return normalize_lecture_record(filtered.iloc[0].to_dict())
        
# Get lecture records for a course
def get_documents_by_course(settings: AppSettings, course_code: str) -> list[dict]:
    dataframe = load_lecture_dataset(settings=settings)
    if dataframe is None:
        return [{"error": "lecture_dataset.csv was not found"}]

    if "course_code" not in dataframe.columns:
        return [{"error": "course_code column was not found"}]

    filtered = dataframe[
        dataframe["course_code"].astype(str).str.contains(course_code, case=False, na=False)
    ]

    if filtered.empty:
        return [{"error": f"No lecture records found for course_code={course_code}"}]

    return [
        normalize_lecture_record(record)
        for record in filtered.to_dict(orient="records")
    ]

def normalize_query_operator(operator: str) -> str:
    operator_map = {
        "=": "equals",
        "==": "equals",
        "eq": "equals",
        "equals": "equals",
        "not_equals": "not_equals",
        "!=": "not_equals",
        ">": "greater_than",
        "gt": "greater_than",
        "greater_than": "greater_than",
        "<": "less_than",
        "lt": "less_than",
        "less_than": "less_than",
        ">=": "greater_than_or_equal",
        "gte": "greater_than_or_equal",
        "greater_than_or_equal": "greater_than_or_equal",
        "<=": "less_than_or_equal",
        "lte": "less_than_or_equal",
        "less_than_or_equal": "less_than_or_equal",
        "contains": "contains"
    }
    return operator_map.get(operator, "equals")

# Apply one validated filter rule to the lecture dataset
def apply_query_filter(dataframe: pd.DataFrame, filter_rule: dict) -> pd.DataFrame:
    column = filter_rule["column"]
    operator = normalize_query_operator(filter_rule.get("operator", "equals"))
    value = filter_rule.get("value")
    value_column = filter_rule.get("value_column")

    if column not in dataframe.columns:
        return dataframe

    series = dataframe[column]
    comparison_value = dataframe[value_column] if value_column in dataframe.columns else value

    if operator == "contains":
        return dataframe[
            series.astype(str).str.contains(str(comparison_value), case=False, na=False)
        ]

    if pd.api.types.is_numeric_dtype(series):
        numeric_value = pd.to_numeric(comparison_value, errors="coerce")

        if operator == "greater_than":
            return dataframe[series > numeric_value]
        if operator == "less_than":
            return dataframe[series < numeric_value]
        if operator == "greater_than_or_equal":
            return dataframe[series >= numeric_value]
        if operator == "less_than_or_equal":
            return dataframe[series <= numeric_value]
        if operator == "not_equals":
            return dataframe[series != numeric_value]

        return dataframe[series == numeric_value]

    normalized_series = series.astype(str).str.lower()
    normalized_value = comparison_value.astype(str).str.lower() if value_column in dataframe.columns else str(comparison_value).lower()

    if operator == "not_equals":
        return dataframe[normalized_series != normalized_value]

    return dataframe[normalized_series == normalized_value]

def query_lecture_dataset(settings: AppSettings, query_plan: dict) -> dict:
    """
    Execute a validated dynamic query plan against the lecture CSV.

    The model creates a query plan and Python applies it to lecture rows.
    """
    dataframe = load_lecture_dataset(settings=settings)

    if dataframe is None:
        return {"error": "lecture_dataset.csv was not found"}

    available_columns = list(dataframe.columns)
    guarded_query_plan = query_plan.copy()
    selected_columns = guarded_query_plan.get("select") or available_columns
    selected_columns = [
        column for column in selected_columns if column in available_columns
    ]

    if not selected_columns:
        selected_columns = available_columns

    filtered_dataframe = dataframe.copy()

    for filter_rule in guarded_query_plan.get("filters", []):
        if isinstance(filter_rule, dict):
            filtered_dataframe = apply_query_filter(
                dataframe=filtered_dataframe,
                filter_rule=filter_rule,
            )

    sort_by = guarded_query_plan.get("sort_by")

    if sort_by in available_columns:
        sort_order = str(guarded_query_plan.get("sort_order", "asc")).lower()
        filtered_dataframe = filtered_dataframe.sort_values(
            by=sort_by, 
            ascending=sort_order == "desc"
        )

    limit = guarded_query_plan.get("limit")

    if not isinstance(limit, int) or limit < 1:
        limit = DEFAULT_QUERY_LIMIT

    limit = min(limit, MAX_QUERY_LIMIT)
    guarded_query_plan["limit"] = limit
    filtered_dataframe = filtered_dataframe.head(limit)

    records = [
        normalize_lecture_record(record)
        for record in filtered_dataframe[selected_columns].to_dict(orient="records")
    ]

    return {
        "query_plan": guarded_query_plan,
        "row_count": len(records),
        "max_query_limit": MAX_QUERY_LIMIT,
        "records": records,
    }

def ask_lecture_documents(settings: AppSettings, question: str) -> dict | None:
    """
    Ask a natural-language question against the lecture slides and notes.

    This tool delegates to the RAG question-answering pipeline.
    """
    return run_rag_question(settings=settings, question=question)
