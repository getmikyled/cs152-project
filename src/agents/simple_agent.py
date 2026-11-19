import json 
from pathlib import Path
import re

from src.agents.document_tools import (
    ask_lecture_documents,
    filter_documents_by_type,
    get_data_quality_status,
    summarize_pipeline_outputs,
    get_lecture_by_id
)

from src.config.settings import AppSettings

# Extract a document id from a user request
def extract_document_id(user_request: str) -> str | None:
    document_match = re.search(r"CLM\d+", user_request, re.IGNORECASE)
    if document_match:
        return document_match.group(0).upper()

    course = re.search(r"([A-Za-z]{2,5})\s*-?\s*(\d{2,4}[A-Za-z]?)", user_request)
    if course:
        return f"{course.group(1)}{course.group(2)}".upper()

    return None

# Detect agent intent. We are detecting which tool should handle which request
def detect_agent_intent(user_request: str) -> str:
    normalized_request = user_request.lower()

    if "quality" in normalized_request or "ml-ready" in normalized_request:
        return "data_quality"
    
    if "summary" in normalized_request or "processed" in normalized_request:
        return "pipeline_summary"
    
    if "slide" in normalized_request:
        return "filter_slides"

    if "note" in normalized_request:
        return "filter_notes"

    if "course" in normalized_request or "document id" in normalized_request:
        return "document_record_by_id"
    
    return "document_question"

# Run document agent
def run_document_agent(settings: AppSettings, user_request: str) -> dict:
    intent = detect_agent_intent(user_request)

    if intent == "data_quality":
        result = get_data_quality_status(settings=settings)
        tool_name = "get_data_quality_status"

    elif intent == "pipeline_summary":
        result = summarize_pipeline_outputs(settings=settings)
        tool_name = "summarize_pipeline_outputs"
    
    elif intent == "filter_slides":
        result = filter_documents_by_type(settings=settings, document_type="slides")
        tool_name = "filter_documents_by_type"

    elif intent == "filter_notes":
        result = filter_documents_by_type(settings=settings, document_type="notes")
        tool_name = "filter_documents_by_type"

    elif intent == "document_record_by_id":
        document_id = extract_document_id(user_request)

        if document_id:
            result = get_lecture_by_id(
                settings=settings,
                document_id=document_id
            )
            tool_name = "get_lecture_by_id"
        else:
            result = ask_lecture_documents(
                settings=settings,
                question=user_request
            )
            tool_name = "ask_lecture_documents"

    else:
        result = ask_lecture_documents(
            settings=settings,
            question=user_request
        )
        tool_name = "ask_lecture_documents"

    return {
        "user_request": user_request,
        "intent": intent,
        "tool_used": tool_name,
        "result": result,
    }

# Print agent response
def print_agent_response(agent_response: dict) -> None:
    print(f"\nAgent Request: {agent_response['user_request']}")
    print(f"Detected intent: {agent_response['intent']}")
    print(f"Tool used: {agent_response['tool_used']}")
    print(f"Result: {agent_response['result']}")

# Save agent responses
def save_agent_responses(
        output_dir: Path,
        agent_responses: list[dict]
) -> Path | None:
    if not agent_responses:
        print("No agent responses available to save")
        return None
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "agent_responses.json"
    output_path.write_text(json.dumps(agent_responses, indent=2), encoding="utf-8")

    print(f"Agent responses saved to: {output_path}")
    return output_path