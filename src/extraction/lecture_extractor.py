import json
from pathlib import Path
import pandas as pd

from src.config.settings import AppSettings, invoke_chat, response_text, validate_ollama_settings
from src.validation.lecture_schema import LectureRecord

# Return the JSON path used to store extracted lecture records.
def get_lecture_records_path(output_dir: Path) -> Path:
    return output_dir / "lecture_records.json"

# Load previously extracted lecture records from cache
def load_existing_lecture_records(output_dir: Path) -> dict[str, LectureRecord]:
    records_path = get_lecture_records_path(output_dir)

    if not records_path.exists():
        return {}

    saved_records = json.loads(records_path.read_text(encoding="utf-8"))
    cache = {}

    for saved_record in saved_records:
        lecture_record = LectureRecord.model_validate(saved_record)

        if lecture_record.document_id:
            cache[lecture_record.document_id] = lecture_record

    return cache

# Build the prompt for structured lecture extraction.
def build_extraction_prompt(lecture_text: str) -> list[tuple[str, str]]:
    system_message = (
        "You extract structured study data from lecture slides and notes. "
        "Return only a valid JSON object. Do not include markdown, explanations, "
        "or extra text. If a field is missing, use null."
    )
    user_message = f"""
    Extract the following fields from lecture slides or notes:
    - document_id
    - document_type
    - course_code
    - course_title
    - lecture_title
    - instructor
    - topics
    - key_points

    document_type must be "slides", "notes", or "mixed".
    Use the DOCUMENT TYPE line when it is slides or notes. Use mixed when the
    text clearly contains both. Slide decks are usually short bullet pages.
    Notes are usually fuller prose.
    topics must be one comma-separated string.
    key_points must be one short paragraph of the ideas a student should remember.
    Do not invent facts that are not in the document.

    Lecture document text:
    {lecture_text}
    """.strip()

    return [
        ("system", system_message),
        ("user", user_message),
    ]

# Parse the model response as JSON
def parse_json_response(response_text: str) -> dict:
    cleaned_text = response_text.strip()
    if cleaned_text.startswith("```json"):
        cleaned_text = cleaned_text.removeprefix("```json").removesuffix("```")
    elif cleaned_text.startswith("```"):
        cleaned_text = cleaned_text.removeprefix("```").removesuffix("```")

    payload = json.loads(cleaned_text.strip())
    for field_name in ("topics", "key_points"):
        value = payload.get(field_name)
        if isinstance(value, list):
            payload[field_name] = ", ".join(str(item) for item in value)

    document_type = payload.get("document_type")
    if isinstance(document_type, str):
        payload["document_type"] = document_type.strip().lower()

    return payload

# Extract one validated LectureRecord from cleaned lecture text

def extract_lecture_record_from_text(
        settings: AppSettings,
        lecture_text: str
) -> LectureRecord | None:
    if not validate_ollama_settings(settings):
        print("Ollama is not running. Skipping structured extraction.")
        return None

    response = invoke_chat(settings, build_extraction_prompt(lecture_text))
    extracted_data = parse_json_response(response_text(response))

    return LectureRecord.model_validate(extracted_data)

# Extract structured records from all cleaned text files
def extract_lecture_records(settings: AppSettings) -> list[LectureRecord]:
    cleaned_lectures_dir = settings.processed_data_dir / "cleaned_lectures"
    if not cleaned_lectures_dir.exists():
        cleaned_lectures_dir = settings.processed_data_dir / "cleaned_claims"
    existing_records = load_existing_lecture_records(settings.output_data_dir)
    lecture_records = []

    if not cleaned_lectures_dir.exists():
        print(f"No cleaned lectures folder found in {cleaned_lectures_dir}")
        return lecture_records

    cleaned_files = sorted(cleaned_lectures_dir.glob("*.txt"))

    if not cleaned_files:
        print(f"No cleaned lecture files found in {cleaned_lectures_dir}")
        return lecture_records

    for cleaned_file in cleaned_files:
        document_id = cleaned_file.stem

        if document_id in existing_records:
            print(f"Using cached structured record for {document_id}")
            lecture_records.append(existing_records[document_id])
            continue

        lecture_text = cleaned_file.read_text(encoding="utf-8")
        lecture_record = extract_lecture_record_from_text(
            settings=settings,
            lecture_text=lecture_text)

        if lecture_record:
            lecture_record.document_id = document_id
            lecture_records.append(lecture_record)
            print(f"Extracted structured record for: {cleaned_file.stem}")

    return lecture_records

# Save extracted lecture records into JSON
def save_lecture_records(output_dir: Path, lecture_records: list[LectureRecord]) -> Path | None:
    if not lecture_records:
        print("No lecture records available to save.")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = get_lecture_records_path(output_dir)
    records = [record.model_dump() for record in lecture_records]
    output_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"Lecture records saved to: {output_path}")
    return output_path

# Save lecture records as CSV
def save_lecture_records_csv(
        output_dir: Path,
        lecture_records: list[LectureRecord]
) -> Path | None:
    if not lecture_records:
        print("No lecture records available to save for CSV export.")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "lecture_dataset.csv"
    records = [record.model_dump() for record in lecture_records]
    dataframe = pd.DataFrame(records)
    dataframe.to_csv(output_path, index=False)

    print(f"Lecture dataset CSV saved to: {output_path}")
    return output_path