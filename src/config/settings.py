import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Place for storing all reusable project settings in one place
@dataclass(frozen=True)
class AppSettings:
    project_root: Path
    raw_data_dir: Path
    processed_data_dir: Path
    output_data_dir: Path
    ollama_base_url: str
    embedding_model: str
    chat_model: str
    retrieval_distance_threshold: float

# Load AppSettings
def load_settings() -> AppSettings:
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

    return AppSettings(
        project_root=project_root,
        raw_data_dir=project_root / "data" / "raw",
        processed_data_dir=project_root / "data" / "processed",
        output_data_dir=project_root / "data" / "output",
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        embedding_model=os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
        chat_model=os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:3b"),
        retrieval_distance_threshold=float(
            os.getenv("RETRIEVAL_DISTANCE_THRESHOLD", "1.25")
        )
    )

def validate_ollama_settings(settings: AppSettings) -> bool:
    import urllib.request

    try:
        with urllib.request.urlopen(settings.ollama_base_url, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False


def create_chat_model(settings: AppSettings):
    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=settings.chat_model,
        base_url=settings.ollama_base_url,
        temperature=0,
    )


def invoke_chat(settings: AppSettings, messages):
    return create_chat_model(settings).invoke(messages)


def response_text(response) -> str:
    content = response.content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(str(part.get("text", "")))
            else:
                parts.append(str(part))
        return "".join(parts).strip()
    return str(content).strip()
