import json
from pathlib import Path

from src.config.settings import AppSettings
from src.ingestion.pdf_loader import extract_document_id
from src.preprocessing.text_chunker import validate_chunk_records
from src.rag.vector_store import create_chroma_collection, delete_document_vectors
from src.validation.data_quality import validate_lecture_record
from src.validation.lecture_schema import LectureRecord


def raw_directories(settings: AppSettings) -> list[Path]:
    directories = []
    for candidate in (
        settings.raw_data_dir,
        settings.project_root / "src" / "data" / "raw",
    ):
        resolved = candidate.resolve()
        if resolved not in directories:
            directories.append(resolved)
    return directories


def safe_pdf_name(filename: str) -> str:
    name = Path(filename or "").name
    if not name.lower().endswith(".pdf") or name.startswith("."):
        raise ValueError("Upload a PDF file.")
    return name


def list_lecture_documents(settings: AppSettings) -> list[dict]:
    documents = {}
    indexed_ids = _indexed_chunk_ids(settings)
    records = _lecture_records_by_id(settings)
    for raw_dir in raw_directories(settings):
        if not raw_dir.exists():
            continue
        for pdf_path in sorted(raw_dir.rglob("*.pdf")):
            document_id = extract_document_id(pdf_path)
            documents[pdf_path.name] = {
                "name": pdf_path.name,
                "document_id": document_id,
                **processing_status(
                    settings=settings,
                    pdf_path=pdf_path,
                    document_id=document_id,
                    indexed_ids=indexed_ids,
                    records=records,
                ),
            }
    return list(documents.values())


def _nonempty_file(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def _stage(name: str, complete: bool, detail: str = "") -> dict:
    return {"name": name, "complete": complete, "detail": detail}


def processing_status(
    settings: AppSettings,
    pdf_path: Path,
    document_id: str,
    indexed_ids: set[str],
    records: dict[str, LectureRecord],
) -> dict:
    processed_dir = settings.processed_data_dir
    extracted = _nonempty_file(
        processed_dir / "extracted_text" / document_id / f"{pdf_path.stem}.txt"
    )
    combined = any(
        _nonempty_file(processed_dir / folder / f"{document_id}.txt")
        for folder in ("combined_lectures", "combined_claims")
    )
    cleaned = any(
        _nonempty_file(processed_dir / folder / f"{document_id}.txt")
        for folder in ("cleaned_lectures", "cleaned_claims")
    )
    chunk_ids = _valid_chunk_ids(processed_dir / "chunks" / f"{document_id}_chunks.json")
    indexed = bool(chunk_ids) and chunk_ids <= indexed_ids
    record = records.get(document_id)
    field_issues = validate_lecture_record(record) if record else []
    missing_fields = [
        issue.removeprefix("Missing required field: ").replace("_", " ")
        for issue in field_issues
        if issue.startswith("Missing required field:")
    ]
    other_field_issues = [
        issue for issue in field_issues if not issue.startswith("Missing required field:")
    ]
    if record is None:
        field_detail = (
            "Missing: lecture title, topics. "
            "No lecture record was created, so both required fields are missing."
        )
    elif missing_fields or other_field_issues:
        parts = []
        if missing_fields:
            parts.append(
                "A processed lecture needs a lecture title and topics. "
                f"Missing: {', '.join(missing_fields)}."
            )
        parts.extend(other_field_issues)
        field_detail = " ".join(parts)
    else:
        field_detail = ""
    fields_complete = record is not None and not field_issues
    stages = [
        _stage("Extract text", extracted),
        _stage("Combine text", combined),
        _stage("Clean text", cleaned),
        _stage("Chunk text", bool(chunk_ids)),
        _stage("Search index", indexed),
        _stage("Lecture record", record is not None),
        _stage("Required fields", fields_complete, field_detail),
    ]
    missed = [stage["name"] for stage in stages if not stage["complete"]]
    return {
        "success": not missed,
        "stages": stages,
        "missed": missed,
        "notes": [stage["detail"] for stage in stages if stage["detail"] and not stage["complete"]],
    }


def _valid_chunk_ids(chunk_path: Path) -> set[str]:
    if not _nonempty_file(chunk_path):
        return set()
    try:
        chunk_records = json.loads(chunk_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    if not isinstance(chunk_records, list):
        return set()
    report = validate_chunk_records(chunk_records)
    if not report["is_valid"] or report["chunk_count"] == 0:
        return set()
    return {str(record.get("chunk_id")) for record in chunk_records if record.get("chunk_id")}


def _indexed_chunk_ids(settings: AppSettings) -> set[str]:
    try:
        collection = create_chroma_collection(
            settings.processed_data_dir,
            settings.embedding_model,
        )
        stored = collection.get(include=[])
    except Exception:
        return set()
    return set(stored.get("ids") or [])


def _lecture_records_by_id(settings: AppSettings) -> dict[str, LectureRecord]:
    records_path = settings.output_data_dir / "lecture_records.json"
    if not records_path.exists():
        return {}
    try:
        saved_records = json.loads(records_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    records = {}
    for saved_record in saved_records:
        record = LectureRecord.model_validate(saved_record)
        if record.document_id:
            records[record.document_id] = record
    return records


def find_pdfs(settings: AppSettings, filename: str) -> list[Path]:
    matches = []
    for raw_dir in raw_directories(settings):
        if not raw_dir.exists():
            continue
        for pdf_path in raw_dir.rglob("*.pdf"):
            if pdf_path.name == filename and pdf_path.resolve() not in matches:
                matches.append(pdf_path.resolve())
    return matches


def drop_cached_lecture_records(output_dir: Path, document_ids: set[str]) -> None:
    records_path = output_dir / "lecture_records.json"
    if not records_path.exists() or not document_ids:
        return

    records = json.loads(records_path.read_text(encoding="utf-8"))
    kept = [
        record
        for record in records
        if record.get("document_id") not in document_ids
    ]
    records_path.write_text(json.dumps(kept, indent=2), encoding="utf-8")


def _delete_if_file(path: Path) -> None:
    if path.is_file():
        path.unlink()


def clear_processed_document(
    processed_dir: Path,
    document_id: str,
    source_stems: list[str],
    remove_extracted_dir: bool,
) -> None:
    extracted_dir = processed_dir / "extracted_text" / document_id
    for stem in source_stems:
        _delete_if_file(extracted_dir / f"{stem}.txt")

    if remove_extracted_dir and extracted_dir.exists():
        for child in extracted_dir.glob("*"):
            if child.is_file():
                child.unlink()
        if not any(extracted_dir.iterdir()):
            extracted_dir.rmdir()

    for path in (
        processed_dir / "combined_lectures" / f"{document_id}.txt",
        processed_dir / "combined_claims" / f"{document_id}.txt",
        processed_dir / "cleaned_lectures" / f"{document_id}.txt",
        processed_dir / "cleaned_claims" / f"{document_id}.txt",
        processed_dir / "chunks" / f"{document_id}_chunks.json",
        processed_dir / "chunk_reports" / f"{document_id}_chunks_report.json",
    ):
        _delete_if_file(path)


def save_uploaded_pdf(settings: AppSettings, filename: str, content: bytes) -> dict:
    name = safe_pdf_name(filename)
    settings.raw_data_dir.mkdir(parents=True, exist_ok=True)
    destination = settings.raw_data_dir / name
    destination.write_bytes(content)
    document_id = extract_document_id(destination)
    clear_processed_document(
        processed_dir=settings.processed_data_dir,
        document_id=document_id,
        source_stems=[destination.stem],
        remove_extracted_dir=False,
    )
    delete_document_vectors(settings, document_id)
    drop_cached_lecture_records(settings.output_data_dir, {document_id})
    return {"name": name, "document_id": document_id}


def delete_uploaded_pdf(settings: AppSettings, filename: str) -> dict:
    name = safe_pdf_name(filename)
    matches = find_pdfs(settings, name)
    if not matches:
        raise FileNotFoundError(name)

    document_ids = {extract_document_id(path) for path in matches}
    stems_by_document = {
        document_id: [
            path.stem
            for path in matches
            if extract_document_id(path) == document_id
        ]
        for document_id in document_ids
    }

    for pdf_path in matches:
        pdf_path.unlink()

    remaining_ids = {
        document["document_id"]
        for document in list_lecture_documents(settings)
    }

    for document_id, stems in stems_by_document.items():
        clear_processed_document(
            processed_dir=settings.processed_data_dir,
            document_id=document_id,
            source_stems=stems,
            remove_extracted_dir=document_id not in remaining_ids,
        )
        delete_document_vectors(settings, document_id)

    drop_cached_lecture_records(settings.output_data_dir, document_ids)
    return {"name": name, "document_ids": sorted(document_ids)}
