from pathlib import Path
from typing import Any
import pandas as pd

from src.validation.lecture_schema import LectureRecord
from src.validation.data_quality import REQUIRED_FIELDS

# Get field type
def get_field_type(field_info: Any) -> str:
    return str(field_info.annotation).replace(" | None", "")

# Get the example value
def get_example_value(field_name: str, lecture_records: list[LectureRecord]) -> Any:
    for record in lecture_records:
        value = getattr(record, field_name)

        if value is not None and value != "":
            return value
        
    return None

# Build Data dictionary
def build_data_dictionary(lecture_records: list[LectureRecord]) -> list[dict]:
    dictionary_rows = []
    for field_name, field_info in LectureRecord.model_fields.items():
        dictionary_rows.append(
            {
                "column_name": field_name,
                "data_type": get_field_type(field_info),
                "required": field_name in REQUIRED_FIELDS,
                "description": field_info.description or "",
                "example": get_example_value(
                    field_name=field_name, 
                    lecture_records=lecture_records
                )
            }
        )
    return dictionary_rows

# Save the data dictionary
def save_data_dictionary(
        output_dir: Path, 
        lecture_records: list[LectureRecord]
) -> Path | None:
    if not lecture_records:
        print("No lecture records available for data dictionary creation.")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "data_dictionary.csv"
    dictionary_rows = build_data_dictionary(lecture_records=lecture_records)
    pd.DataFrame(dictionary_rows).to_csv(output_path, index=False)

    print(f"Data dictionary saved to {output_path}")
    return output_path
