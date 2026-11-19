import re
from pathlib import Path
import pymupdf

EXTRACTED_TEXT = "extracted_text"
COMBINED_LECTURES = "combined_lectures"

def infer_document_type(file_names: list[str]) -> str:
    """Classify source files as slides, notes, mixed, or unknown."""
    kinds = set()

    for file_name in file_names:
        lowered = file_name.lower()
        if any(token in lowered for token in ("slide", "slides", "deck", "ppt")):
            kinds.add("slides")
        elif any(token in lowered for token in ("note", "notes", "handout")):
            kinds.add("notes")

    if kinds == {"slides"}:
        return "slides"
    if kinds == {"notes"}:
        return "notes"
    if len(kinds) > 1:
        return "mixed"
    return "unknown"


def extract_document_id(pdf_path: Path) -> str:
    """
    Build a stable id for a lecture PDF.

    Slides and notes that share a course code and lecture number are grouped
    together. Other filenames keep a readable id derived from the file name.
    """
    stem = pdf_path.stem
    document_match = re.search(r"CLM\d+", stem, re.IGNORECASE)
    if document_match:
        return document_match.group(0).upper()

    course = re.search(r"([A-Za-z]{2,5})\s*-?\s*(\d{2,4}[A-Za-z]?)", stem)
    lecture = re.search(
        r"(?:lecture|lec|week|unit|chapter|ch)[\s_-]*(\d+)",
        stem,
        re.IGNORECASE,
    )

    if course and lecture:
        course_code = f"{course.group(1)}{course.group(2)}".upper()
        return f"{course_code}_L{int(lecture.group(1)):02d}"

    if course:
        return f"{course.group(1)}{course.group(2)}".upper()

    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_")
    return cleaned.upper() or "UNKNOWN_DOCUMENT"


# Extract text from PDF
def extract_text_from_pdf(pdf_path: Path) -> str:
    text_by_page = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text()
            text_by_page.append(f"\n {page_number} ---\n{page_text}")

    return "\n".join(text_by_page).strip()


def process_pdfs(raw_dir: Path, processed_dir: Path) -> list[Path]:
    """Process the PDFs."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    text_output_dir = processed_dir / EXTRACTED_TEXT
    pdf_files = sorted(raw_dir.rglob("*.pdf"))
    output_files = []

    if not pdf_files:
        print(f"No PDF files found in {raw_dir}")
        return output_files

    for pdf_path in pdf_files:
        document_id = extract_document_id(pdf_path)
        document_output_dir = text_output_dir / document_id
        document_output_dir.mkdir(parents=True, exist_ok=True)

        output_path = document_output_dir / f"{pdf_path.stem}.txt"
        if output_path.exists():
            print(f"Skipping already extracted PDF: {pdf_path.name} ({document_id})")
            output_files.append(output_path)
            continue

        extracted_text = extract_text_from_pdf(pdf_path)
        output_path.write_text(extracted_text, encoding="utf-8")
        output_files.append(output_path)

        print(f"Processed: {pdf_path.name} ({document_id})")
        print(f"Saved text to: {output_path}")

    return output_files

# Combine lecture texts that share a document id
def combine_lecture_texts(processed_dir: Path) -> list[Path]:
    extracted_text_dir = processed_dir / "extracted_text"
    combined_output_dir = processed_dir / COMBINED_LECTURES
    if not combined_output_dir.exists() and (processed_dir / "combined_claims").exists():
        combined_output_dir = processed_dir / "combined_claims"
    combined_output_dir.mkdir(parents=True, exist_ok=True)
    combined_files = []

    if not extracted_text_dir.exists():
        print(f"No extracted text folder found in {extracted_text_dir}")
        return combined_files

    document_dirs = sorted(path for path in extracted_text_dir.iterdir() if path.is_dir())

    if not document_dirs:
        print(f"No lecture folders found in {extracted_text_dir}")
        return combined_files

    for document_dir in document_dirs:
        text_files = sorted(document_dir.glob("*.txt"))

        if not text_files:
            continue

        output_path = combined_output_dir / f"{document_dir.name}.txt"

        if output_path.exists():
            print(f"Skipping already combined lecture text: {output_path}")
            combined_files.append(output_path)
            continue

        document_type = infer_document_type([path.name for path in text_files])
        combined_parts = [
            f"DOCUMENT ID: {document_dir.name}",
            f"DOCUMENT TYPE: {document_type}",
        ]

        for text_file in text_files:
            # Keep document boundaries
            document_text = text_file.read_text(encoding="utf-8")
            combined_parts.append(
                "\n".join(
                    [
                        "",
                        "=" * 80,
                        f"DOCUMENT: {text_file.with_suffix('').name}",
                        "=" * 80,
                        document_text,
                    ]
                )
            )

        output_path.write_text("\n".join(combined_parts).strip(), encoding="utf-8")
        combined_files.append(output_path)
        print(f"Combined lecture text created: {output_path}")

    return combined_files