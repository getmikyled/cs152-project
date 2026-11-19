import re
from pathlib import Path

COMMON_TEXT_REPLACEMENTS = {
    "—": "-",
    "–": "-",
    "‘": "'",
    "’": "'",
    "”": '"',
    "“": '"',
    "×": "x",
    "â€’": "-",
    "â€“": "-",
    "â€˜": "'",
    "â€™": "'",
    "â€œ": '"',
    "â€\x9d": '"',
    "Ã—": "x",
    "Â": "",
}

def clean_text(text: str) -> str:
    cleaned_text = text
    for old_value, new_value in COMMON_TEXT_REPLACEMENTS.items():
        cleaned_text = cleaned_text.replace(old_value, new_value)

    cleaned_text = re.sub(r"[ \t]+", " ", cleaned_text)
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)

    cleaned_lines = [line.strip() for line in cleaned_text.splitlines()]

    return "\n".join(cleaned_lines).strip()

def clean_combined_lectures(processed_dir: Path) -> list[Path]:
    """
    Clean every combined lecture text file.

    Input files are read from data/processed/combined_lectures. Cleaned files are
    saved into data/processed/cleaned_lectures with the same document ID filename.
    """
    combined_lectures_dir = processed_dir / "combined_lectures"
    if not combined_lectures_dir.exists():
        combined_lectures_dir = processed_dir / "combined_claims"
    cleaned_lectures_dir = processed_dir / "cleaned_lectures"
    if not cleaned_lectures_dir.exists() and (processed_dir / "cleaned_claims").exists():
        cleaned_lectures_dir = processed_dir / "cleaned_claims"
    cleaned_lectures_dir.mkdir(parents=True, exist_ok=True)
    cleaned_files = []

    if not combined_lectures_dir.exists():
        print(f"No combined lectures folder found in {combined_lectures_dir}")
        return cleaned_files

    combined_files = sorted(combined_lectures_dir.glob("*.txt"))

    if not combined_files:
        print(f"No combined lecture files found in {combined_lectures_dir}")
        return cleaned_files

    for combined_file in combined_files:
        output_path = cleaned_lectures_dir / combined_file.name

        if output_path.exists():
            print(f"Skipping already cleaned lecture text: {output_path}")
            cleaned_files.append(output_path)
            continue

        raw_text = combined_file.read_text(encoding="utf-8")
        cleaned_text = clean_text(raw_text)

        output_path.write_text(cleaned_text, encoding="utf-8")
        cleaned_files.append(output_path)

        print(f"Cleaned lecture text created: {output_path}")

    return cleaned_files