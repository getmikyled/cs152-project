from pathlib import Path
from pydantic import BaseModel, Field
import json


class LectureRecord(BaseModel):
    document_id: str | None = Field(default=None, description="Id derived from the lecture file name")
    document_type: str | None = Field(
        default=None,
        description="slides, notes, or mixed",
    )
    course_code: str | None = Field(default=None, description="Course code such as CS157A")
    course_title: str | None = Field(default=None, description="Name of the course")
    lecture_title: str | None = Field(default=None, description="Title of the lecture")
    instructor: str | None = Field(default=None, description="Instructor named in the document")
    topics: str | None = Field(
        default=None,
        description="Comma-separated topics covered in the slides or notes",
    )
    key_points: str | None = Field(
        default=None,
        description="Short summary of the main points a student should remember",
    )


def get_lecture_schema() -> dict:
    return LectureRecord.model_json_schema()


def save_lecture_schema(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "lecture_schema.json"
    output_path.write_text(json.dumps(get_lecture_schema(), indent=2), encoding="utf-8")

    print(f"Lecture schema saved to {output_path}")
    return output_path
