from pathlib import Path
from fastapi.testclient import TestClient
from app.database import SpecDatabase
from app.extractor_agent import extract_product_spec
from app.ingestion import read_unstructured_file
from app.main import app


SAMPLE_SPEC = Path("sample_data/01_wear_parts/wm_4482_tooth_tip.txt")
INCOMPLETE_SPEC = Path("sample_data/05_sensors_electrical/el_9402_telematics_sensor_incomplete.txt")


def test_ingestion_and_extraction():
    raw_text = read_unstructured_file(str(SAMPLE_SPEC))
    assert "WM-4482-HD" in raw_text

    result = extract_product_spec(raw_text)
    assert result.spec.part_id == "WM-4482-HD"
    assert result.spec.component_name == "Heavy-Duty Ground Engaging Tooth Tip"
    assert "CAT 320D" in result.spec.compatible_models
    assert result.spec.service_interval_hours == 250
    assert result.needs_review is False


def test_incomplete_data_flags_human_review():
    raw_text = read_unstructured_file(str(INCOMPLETE_SPEC))
    result = extract_product_spec(raw_text)
    assert result.spec.part_id == "EL-9402-SN"
    assert result.needs_review is True
    assert "No compatible machine models found" in result.validation_warnings


def test_sqlite_and_human_approval(tmp_path):
    db = SpecDatabase(str(tmp_path / "test.db"))
    result = extract_product_spec("Part ID: WM-101\nComponent Name: Bucket Pin")
    db.upsert_result(result)

    flagged = db.list_specs(needs_review=True)
    assert len(flagged) == 1
    assert flagged[0]["part_id"] == "WM-101"

    assert db.approve_spec("WM-101") is True
    assert len(db.list_specs(needs_review=True)) == 0


def test_fastapi_extract_and_rag_query(tmp_path, monkeypatch):
    from app import main as main_module
    monkeypatch.setattr(main_module, "db", SpecDatabase(str(tmp_path / "api.db")))
    client = TestClient(app)

    sample_text = SAMPLE_SPEC.read_text(encoding="utf-8")
    res = client.post("/extract", json={"raw_text": sample_text})
    assert res.status_code == 200
    assert res.json()["spec"]["part_id"] == "WM-4482-HD"

    q_res = client.post("/query", json={"question": "Which part is compatible with CAT 320D?"})
    assert q_res.status_code == 200
    assert len(q_res.json()["matches"]) >= 1
