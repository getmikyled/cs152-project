import re
from pathlib import Path
import pymupdf
from pygments.lexer import combined

EXTRACTED_TEXT = "extracted_text"
COMBINED_CLAIMS = "combined_claims"

def extract_claim_id(pdf_path: Path) -> str:
    """Extracts the claim ID."""
    match = re.search(r"CLM\d+", str(pdf_path), re.IGNORECASE)
    if match:
        return match.group(0).upper()
    return "UNKNOWN_CLAIM"

def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extracts text from the PDF."""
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
        # Group PDF output by claim ID
        claim_id = extract_claim_id(pdf_path)
        claim_output_dir = text_output_dir / claim_id
        claim_output_dir.mkdir(parents=True, exist_ok=True)

        output_path = claim_output_dir / f"{pdf_path.stem}.txt"
        if output_path.exists():
            print(f"Skipping already extracted PDF: {pdf_path.name} ({claim_id})")
            output_files.append(output_path)
            continue

        extracted_text = extract_text_from_pdf(pdf_path)
        output_path.write_text(extracted_text, encoding="utf-8")
        output_files.append(output_path)

        print(f"Processed: {pdf_path.name} ({claim_id})")
        print(f"Saved text to: {output_path}")

    return output_files

def combine_claim_texts(processed_dir: Path) -> list[Path]:
    extracted_text_dir = processed_dir / EXTRACTED_TEXT
    combined_output_dir = processed_dir / COMBINED_CLAIMS
    combined_output_dir.mkdir(parents=True, exist_ok=True)
    combined_files = []

    if extracted_text_dir.exists():
        claim_dirs = sorted(path for path in extracted_text_dir.iterdir() if path.is_dir())
        if claim_dirs:
            for claim_dir in claim_dirs:
                text_files = sorted(claim_dir.glob(".txt"))

                if text_files:
                    output_path = combined_output_dir / f"{claim_dir.name}.txt"
                    if not output_path.exists():
                        combined_parts = [f"CLAIM ID: {claim_dir.name}"]

                        for text_file in text_files:
                            document_text = text_file.read_text(encoding="utf-8")
                            combined_parts.append(
                                "\n".join([
                                    "",
                                    "=" * 80,
                                    f"DOCUMENT: {text_file.stem}",
                                    "=" * 80,
                                    document_text
                                ])
                            )
                        output_path.write_text("\n".join(combined_parts).strip(), encoding="utf-8")
                        combined_files.append(output_path)
                        print(f"Combined claim text created: {output_path}")
                    else:
                        print(f"Skipping already combined claim text: {output_path}")
                        combined_files.append(output_path)
                        continue
            return combined_files

        else:
            print(f"No claim folders found in {extracted_text_dir}")
            return combined_files
    else:
        print(f"No extracted text found in {extracted_text_dir}")
        return combined_files