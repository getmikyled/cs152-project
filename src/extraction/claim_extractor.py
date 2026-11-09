import json
from pathlib import Path
import pandas as pd

from src.config.settings import AppSettings, validate_openai_settings
from src.validation.claim_schema import ClaimRecord, get_claim_schema, save_claim_schema

# Return the JSON path used to store extracted claim records.
def get_claim_records_path(output_dir: Path) -> Path:
    return output_dir / "claim_records.json"

# Load previously extracted claim records from cache
def load_existing_claim_records(output_dir: Path) -> dict[str, ClaimRecord]:
    records_path = get_claim_records_path(output_dir)

    if not records_path.exists():
        return {}

    saved_record = json.loads(records_path.read_text(encoding="utf-8"))
    cache = {}

    for saved_record in saved_record:
        claim_record = ClaimRecord.model_validate(saved_record)

        if claim_record.claim_id:
            cache[claim_record.claim_id] = claim_record

    return cache

# Prompt Engineering. Build prompt message for structured claim extraction.
def build_extraction_prompt(claim_text: str) -> list[tuple[str, str]]:
    system_message = (
        "You extract structured claim data from document text. Return only a "
        "valid JSON object. Do not include markdown, explanations, or extra "
        "text. If a field is missing, use null."
    )
    user_message = f"""
    Extract the following fields from the claim document text:
    - claim_id
    - policy_number
    - patient_name
    - hospital_name
    - diagnosis
    - admission_date
    - discharge_date
    - claim_type
    - total_claim_amount
    - approved_amount
    - claim_status
    
    For amount fields, return numbers only. For example, Rs. 187,500/- should be 
    187500.
    
    Claim document text:
    {claim_text}
    """.strip()

    return [
        ("system", system_message),
        ("user", user_message),
    ]
