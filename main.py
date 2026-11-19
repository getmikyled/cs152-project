from pathlib import Path

from src.ingestion.pdf_loader import combine_lecture_texts, process_pdfs
from src.preprocessing.text_cleaner import clean_combined_lectures
from src.preprocessing.text_chunker import chunk_cleaned_lectures, validate_chunk_files
from src.rag.chunk_loader import load_all_chunks, save_chunk_manifest
from src.config.settings import load_settings
from src.rag.vector_store import build_vector_store, search_vector_store, print_search_results
from src.rag.qa_pipeline import print_rag_answers, run_rag_question, save_rag_responses
from src.validation.lecture_schema import save_lecture_schema
from src.validation.data_quality import validate_lecture_records, save_data_quality_report
from src.validation.data_dictionary import save_data_dictionary
from src.extraction.lecture_extractor import (
    extract_lecture_records,
    save_lecture_records,
    save_lecture_records_csv
)
from src.validation.processing_summary import (
    build_processing_summary, 
    save_processing_summary
)
from src.agents.simple_agent import (
    print_agent_response,
    run_document_agent,
    save_agent_responses
)
from src.agents.llm_agent import (
    print_llm_agent_response,
    run_llm_document_agent,
    save_llm_agent_responses
)


def run_document_pipeline(include_sample_questions: bool = True):
    """Process lecture PDFs through retrieval and structured records."""
    settings = load_settings()

    project_root = Path(__file__).resolve().parent
    processed_dir = settings.processed_data_dir
    raw_dirs = []
    for candidate in (
        settings.raw_data_dir,
        project_root / "src" / "data" / "raw",
    ):
        resolved = candidate.resolve()
        if candidate.exists() and resolved not in raw_dirs:
            raw_dirs.append(resolved)

    output_dir = settings.output_data_dir

    # Step 1: Extract tect from each pdf and save one text file per document:
    print("Starting PDF ingestion...")
    output_files = []
    for raw_dir in raw_dirs:
        output_files.extend(process_pdfs(raw_dir=raw_dir, processed_dir=processed_dir))
    print(f"PDF ingestion completed. Files created: {len(output_files)}")

    # Step 2: Combine lecture text files that belong to the same document
    print("Combining lecture documents...")
    combined_files = combine_lecture_texts(processed_dir=processed_dir)
    print(f"Lecture document combination completed. Files created: {len(combined_files)}")

    # Step 3: Clean the combined lecture text so it is easier to chunk and query
    print("Cleaning combined lecture text")
    cleaned_files = clean_combined_lectures(processed_dir=processed_dir)
    print(f"Text cleaning completed. Files created: {len(cleaned_files)}")

    # Step 4: Split cleaned lecture files into smaller chunks for RAG retrieval
    print("Creating RAG-ready text chunks...")
    chunk_files = chunk_cleaned_lectures(processed_dir=processed_dir)
    print(f"Text chunking completed. Files created: {len(chunk_files)}")

    # Step 5: Validate chunk quality before embeddings..
    print("Validating text chunks...")
    report_files = validate_chunk_files(processed_dir=processed_dir)
    print(f"Chunk validation completed. Reports created: {len(report_files)}")

    # Step 6: Load chunk JSON files as the input for embeddings and vector store
    print("Loading chunks for RAG...")
    chunks = load_all_chunks(processed_dir=processed_dir)
    manifest_path = save_chunk_manifest(processed_dir=processed_dir, chunks=chunks)
    print(f"Rag chunk loading completed. Manifest created: {manifest_path is not None}")

    # Step 7: Converting chunks to embeddings and storing in chroma db
    print("Building Vector Store")
    vector_store_created = build_vector_store(settings=settings, chunks=chunks)
    print(f"Vector store created. Created or Updated : {vector_store_created}")

    rag_answers_path = output_dir / "rag_answers.json"
    if not rag_answers_path.exists():
        rag_answers_path = None

    if include_sample_questions:
        rag_answers_path = _run_sample_questions(
            settings=settings,
            output_dir=output_dir,
        )

    # Step 11: Save the structured extraction schema for lecture records
    lecture_schema_path = save_lecture_schema(output_dir=output_dir)

    # Step 12: Extract structured lecture records from cleaned text
    print("Extracting structured lecture records...")
    lecture_records = extract_lecture_records(settings=settings)
    lecture_records_path = save_lecture_records(
        output_dir=output_dir,
        lecture_records=lecture_records
    )

    # Step 13: Export lecture records as a CSV dataset
    print("Exporting lecture records to csv...")
    lecture_dataset_path = save_lecture_records_csv(
        output_dir=output_dir,
        lecture_records=lecture_records
    )

    # Step 14: Validate extracted records before calling the CSV ML-ready
    print("Running data quality checks...")
    data_quality_report = validate_lecture_records(lecture_records=lecture_records)
    data_quality_report_path = save_data_quality_report(
        output_dir=output_dir,
        report=data_quality_report
    )

    # Step 15: Create a data dictionary for the ML ready CSV columns
    print("Creating data dictionary...")
    data_dictionary_path = save_data_dictionary(
        output_dir=output_dir,
        lecture_records=lecture_records
    )

    # Step 16: Save one final summary of the pipeline outputs and quality status
    print("Saving processing summary")
    processing_summary = build_processing_summary(
        lecture_count=len(lecture_records),
        data_quality_report=data_quality_report,
        output_files={
            "rag_answers": rag_answers_path,
            "lecture_schema": lecture_schema_path,
            "lecture_records": lecture_records_path,
            "lecture_dataset": lecture_dataset_path,
            "data_quality_report": data_quality_report_path,
            "data_dictionary": data_dictionary_path
        }
    )
    save_processing_summary(output_dir=output_dir, summary=processing_summary)


def _run_sample_questions(settings, output_dir: Path):
    sample_query = "What is this lecture about?"
    search_results = search_vector_store(settings=settings, query=sample_query)
    print_search_results(query=sample_query, results=search_results)

    print("Generating RAG Answers")
    sample_questions = [
        "What is this lecture about?",
        "Who is the instructor?",
        "What topics are covered?",
        "What is a database management system?",
        "Who is Bill Gates?",
    ]

    rag_responses = []
    for question in sample_questions:
        rag_answer = run_rag_question(settings=settings, question=question)
        print_rag_answers(rag_response=rag_answer)

        if rag_answer:
            rag_responses.append(rag_answer)

    print("Saving RAG answers.....")
    return save_rag_responses(output_dir=output_dir, rag_responses=rag_responses)


def main():
    """Run the document pipeline, then the course agent demos."""
    run_document_pipeline(include_sample_questions=True)
    settings = load_settings()
    output_dir = settings.output_data_dir

    print("Running simple document agent demos...")
    agent_requests = [
        "Give me a processing summary",
        "Is the dataset ML-ready?",
        "Show slide documents",
        "What topics are covered in the lecture?",
    ]
    agent_responses = []
    for agent_request in agent_requests:
        agent_response = run_document_agent(
            settings=settings,
            user_request=agent_request
        )
    print_agent_response(agent_response=agent_response)
    agent_responses.append(agent_response)

    print("Saving agent responses...")
    save_agent_responses(
        output_dir=output_dir,
        agent_responses=agent_responses
    )

    # Step 18: Run an LLM-based agent that selects from the safe project tools.
    print("Running LLM document agent demos...")
    llm_agent_requests = [
        "What is the lecture title?",
        "Is the dataset ML-ready?",
        "Who is the instructor?",
        "What topics are covered?",
        "Show documents that are slides",
        "Show notes for the course",
        "Delete the lecture notes",
    ]
    llm_agent_responses = []

    for llm_agent_request in llm_agent_requests:
        llm_agent_response = run_llm_document_agent(
            settings=settings,
            user_request=llm_agent_request,
        )
        print_llm_agent_response(agent_response=llm_agent_response)
        llm_agent_responses.append(llm_agent_response)

    print("Saving LLM agent responses...")
    save_llm_agent_responses(
        output_dir=output_dir,
        agent_responses=llm_agent_responses,
    )

if __name__ == "__main__":
    main()