from pathlib import Path
import json
import threading

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from main import main as run_full_pipeline
from main import run_document_pipeline
from src.agents.document_tools import (
    get_lecture_by_id,
    load_lecture_dataset,
    normalize_lecture_record
)

from src.agents.llm_agent import load_agent_audit_trail, run_llm_document_agent
from src.api.schemas import AgentQuestionRequest, PipelineRunResponse, RagQuestionRequest
from src.config.settings import load_settings
from src.api.documents import (
    delete_uploaded_pdf,
    list_lecture_documents,
    save_uploaded_pdf,
)
from src.rag.qa_pipeline import run_rag_question

pipeline_lock = threading.Lock()

app = FastAPI(
    title="AI Document Intelligence API",
    description="FastAPI layer for asking questions about lecture slides and notes.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Loading the JSON file
def read_json_artifact(file_path: Path) -> dict | None:
    if not file_path.exists():
        return None
    return json.loads(file_path.read_text(encoding="utf-8"))

# Get the output file status
def get_output_file_status() -> dict:
    settings = load_settings()
    output_dir = settings.output_data_dir
    output_files = {
        "rag_answers": output_dir / "rag_answers.json",
        "lecture_records": output_dir / "lecture_records.json",
        "lecture_dataset": output_dir / "lecture_dataset.csv",
        "data_quality_report": output_dir / "data_quality_report.json",
        "data_dictionary" : output_dir / "data_dictionary.csv",
        "processing_summary": output_dir / "processing_summary.json",
        "agent_audit_trail": output_dir / "agent_audit_trail.json"
    }

    return {
        name:{
            "exists": file_path.exists(),
            "path": str(file_path)
        }
        for name, file_path in output_files.items()
    }

@app.get("/")
def api_home() -> dict:
    return {
        "service": "AI Document Intelligence API",
        "docs": "/docs",
        "health": "/health",
        "pipeline_status": "/pipeline/status"
    }

@app.get("/pipeline/status")
def get_pipeline_status() -> dict:
    settings = load_settings()
    summary_path = settings.output_data_dir / "processing_summary.json"
    summary = read_json_artifact(summary_path)

    return {
        "project_root": str(settings.project_root),
        "output_files": get_output_file_status(),
        "processing_summary": summary
    }

# Run the full document intelligence pipeline from the API
@app.post("/pipeline/run", response_model=PipelineRunResponse)
def run_pipeline() -> PipelineRunResponse:
    try:
        run_full_pipeline()
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex

    return PipelineRunResponse(
        success=True,
        message="Pipeline completed successfully."
    )

@app.post("/rag/ask")
def ask_rag_question(request: RagQuestionRequest) -> dict:
    settings = load_settings()
    response = run_rag_question(
        settings=settings,
        question=request.question,
        top_k= request.top_k,
        use_cache=request.use_cache
    )

    if response is None:
        raise HTTPException(status_code = 503, detail="Rag response was not created")

    return response

# Ask the LLM document agent through the api
@app.post("/agent/ask")
def ask_agent(request: AgentQuestionRequest) -> dict:
    settings = load_settings()
    return run_llm_document_agent(
        settings=settings,
        user_request=request.question
    )

def _run_locked_pipeline() -> None:
    if not pipeline_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="A document is already being processed.")
    try:
        run_document_pipeline(include_sample_questions=False)
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex
    finally:
        pipeline_lock.release()


@app.get("/documents")
def get_documents() -> dict:
    settings = load_settings()
    documents = list_lecture_documents(settings)
    return {
        "document_count": len(documents),
        "documents": documents,
    }


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)) -> dict:
    settings = load_settings()
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The PDF file is empty.")
    try:
        saved = save_uploaded_pdf(settings, file.filename or "", content)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex)) from ex

    _run_locked_pipeline()
    return {
        "success": True,
        "message": f"Added {saved['name']} and ran the document pipeline.",
        "document": saved,
    }


@app.delete("/documents/{filename}")
def delete_document(filename: str) -> dict:
    settings = load_settings()
    try:
        deleted = delete_uploaded_pdf(settings, filename)
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex)) from ex
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Document was not found.") from None

    _run_locked_pipeline()
    return {
        "success": True,
        "message": f"Deleted {deleted['name']} and updated the document pipeline.",
        "document": deleted,
    }


# List extracted lecture records
@app.get("/lectures")
def get_lectures() -> dict:
    settings = load_settings()
    dataframe = load_lecture_dataset(settings=settings)

    if dataframe is None:
        raise HTTPException(status_code=404, detail="lecture_dataset.csv was not found")

    records = [
        normalize_lecture_record(record)
        for record in dataframe.to_dict(orient="records")
    ]

    return {
        "row_count": len(records),
        "records": records
    }

# Get one lecture record by document id
@app.get("/lectures/{document_id}")
def get_lecture(document_id: str) -> dict:
    settings = load_settings()
    record = get_lecture_by_id(settings=settings, document_id=document_id)

    if isinstance(record, list):
        detail = "Lecture was not found."
        if record and isinstance(record[0], dict) and record[0].get("error"):
            detail = str(record[0]["error"])
        raise HTTPException(status_code=404, detail=detail)

    if isinstance(record, dict) and record.get("error"):
        raise HTTPException(status_code=404, detail=str(record["error"]))

    return record

# Run audit trail
@app.get("/audit-trail")
def get_audit_trail() -> dict:
    settings = load_settings()
    entries = load_agent_audit_trail(settings=settings)

    return {
        "entry_count": len(entries),
        "entries": entries
    }