import json
from pathlib import Path
from app.database import SpecDatabase
from app.extractor_agent import extract_product_spec
from app.ingestion import chunk_text, read_unstructured_file
from app.rag_retriever import SimpleRAGRetriever


def main() -> None:
    data_dir = Path("sample_data")
    out_dir = Path("sample_output")
    out_dir.mkdir(exist_ok=True)

    db = SpecDatabase("product_specs.db")
    retriever = SimpleRAGRetriever()

    files = sorted(
        p for p in data_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".txt", ".pdf"}
    )
    print(f"Found {len(files)} product specification files across sections.\n")

    results = []
    for file_path in files:
        # Skip the legacy top-level duplicate if folder dataset exists
        if file_path.parent == data_dir and file_path.name == "cat_wear_part_spec.txt":
            continue
        section = file_path.parent.name
        raw_text = read_unstructured_file(str(file_path))
        result = extract_product_spec(raw_text)
        db.upsert_result(result)
        retriever.add_document(result.spec.part_id, chunk_text(raw_text))

        record = result.model_dump()
        record["section"] = section
        record["source_file"] = str(file_path)
        results.append(record)

        status = "REVIEW" if result.needs_review else "OK"
        print(
            f"[{status:<6}] {result.spec.part_id:<12} | {section:<22} | "
            f"{result.spec.component_name[:38]:<38} | conf={result.confidence:.2f}"
        )
        if result.validation_warnings:
            print(f"         Warnings: {', '.join(result.validation_warnings)}")

    out_json = out_dir / "extracted_specs.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")

    trusted = db.list_specs(needs_review=False)
    flagged = db.list_specs(needs_review=True)
    print("\n--- Summary ---")
    print(f"Total processed : {len(results)}")
    print(f"Trusted (OK)    : {len(trusted)}")
    print(f"Needs Review    : {len(flagged)}")
    print(f"Saved JSON to   : {out_json}")

    print("\n--- RAG Query Demo ---")
    sample_queries = [
        "Which parts are compatible with CAT 330?",
        "What component needs replacement every 500 operating hours?",
    ]
    for q in sample_queries:
        print(f"\nQ: {q}")
        for hit in retriever.search(q, top_k=2):
            print(f"  - {hit['doc_id']} (score={hit['score']}): {hit['text'][:110]}...")


if __name__ == "__main__":
    main()
