import json
from pathlib import Path
from src.validation.lecture_schema import LectureRecord

REQUIRED_FIELDS = [
    "document_id",
    "lecture_title",
    "topics",
]
ALLOWED_DOCUMENT_TYPES = {"slides", "notes", "mixed", "unknown"}

# Validate one extracted lecture record for basic study-data readiness
def validate_lecture_record(record: LectureRecord) -> list[str]:
    issues = []
    for field_name in REQUIRED_FIELDS:
        value = getattr(record, field_name)

        if value is None or value == "":
            issues.append(f"Missing required field: {field_name}")

    if record.document_type and record.document_type.lower() not in ALLOWED_DOCUMENT_TYPES:
        issues.append("document_type must be slides, notes, mixed, or unknown")

    return issues

# Validate all extracted lecture records and build a summary report
def validate_lecture_records(lecture_records: list[LectureRecord]) -> dict:
    seen_document_ids = set()
    record_issues = []
     
    for index, record in enumerate(lecture_records, start = 1):
        issues = validate_lecture_record(record)

        if record.document_id:
            if record.document_id in seen_document_ids:
                issues.append(f"Duplicate document_id found: {record.document_id}")
            seen_document_ids.add(record.document_id)

        if issues:
            record_issues.append(
                {
                    "row_number": index,
                    "document_id": record.document_id,
                    "issues": issues
                }
            )
    invalid_records = len(record_issues)
    total_records = len(lecture_records)

    return {
        "total_records": total_records,
        "valid_records": total_records - invalid_records,
        "invalid_records": invalid_records,
        "issues": record_issues,
        "is_ml_ready": invalid_records == 0 and total_records > 0
    }

# Save data quality report
def save_data_quality_report(output_dir: Path, report: dict) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "data_quality_report.json"
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Data quality report saved to {output_path}")
    return output_path