# AI-Powered Unstructured Product Data Extractor & RAG Agent

An end-to-end Python pipeline that ingests unstructured heavy-equipment product specification documents (PDF/TXT), extracts structured attributes using an LLM & prompt engineering, validates data quality with **Pydantic** (including human-in-the-loop review flagging), stores trusted records in **SQLite**, and supports **RAG-based compatibility queries** via **FastAPI**.

---

## 1. Dataset Overview (5 Product Sections)

The included `sample_data/` folder contains **8 realistic industrial product specification files** organized across **5 equipment sections** (5 complete specs + 3 intentionally incomplete specs to demonstrate automated data-quality flagging and human review):

| Section | File | Status | Purpose |
| :--- | :--- | :--- | :--- |
| `01_wear_parts` | `wm_4482_tooth_tip.txt` | Complete (`OK`) | Ground engaging tooth tip |
| `01_wear_parts` | `wm_5104_side_cutter_incomplete.txt` | Incomplete (`REVIEW`) | Triggers `Missing service interval hours` |
| `02_hydraulics` | `hyd_2210_main_pump.txt` | Complete (`OK`) | High-pressure hydraulic pump |
| `02_hydraulics` | `hyd_3098_boom_hose_incomplete.txt` | Incomplete (`REVIEW`) | Triggers `Missing material specification` |
| `03_engine_filtration` | `eng_7741_fuel_filter.txt` | Complete (`OK`) | Fuel water separator filter |
| `03_engine_filtration` | `eng_8830_turbo_cartridge.txt` | Complete (`OK`) | Variable geometry turbocharger cartridge |
| `04_undercarriage` | `uc_6120_track_roller.txt` | Complete (`OK`) | Sealed & lubricated track roller |
| `05_sensors_electrical` | `el_9402_telematics_sensor_incomplete.txt` | Incomplete (`REVIEW`) | Triggers `No compatible machine models found` |

> **Tip:** You can also drop real public PDF spec sheets (e.g., from manufacturer brochures) into any of these folders—`pdfplumber` reads them automatically.

---

## 2. Architecture & Folder Structure

```text
ai_product_data_extractor/
├── app/
│   ├── __init__.py
│   ├── ingestion.py         # Unstructured PDF/TXT ingestion & chunking
│   ├── extractor_agent.py   # LLM prompt engineering & structured extraction
│   ├── rag_retriever.py     # Lightweight TF-cosine RAG retriever
│   ├── models.py            # Pydantic schema & validation rules
│   ├── database.py          # SQLite persistence & human-in-the-loop queue
│   └── main.py              # FastAPI REST endpoints
├── sample_data/             # 5-section heavy equipment dataset (8 files)
├── sample_output/
│   └── extracted_specs.json # Generated structured JSON output
├── tests/
│   └── test_pipeline.py     # Automated PyTest suite
├── run_pipeline.py          # Batch runner across all 5 sections + RAG demo
├── requirements.txt
└── README.md
```

---

## 3. Quick Start

1. **Install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **(Optional) Enable live Gemini LLM extraction:**
   ```bash
   export GEMINI_API_KEY="your-api-key-here"   # PowerShell: $env:GEMINI_API_KEY="your-api-key-here"
   ```
   *(If unset, the pipeline uses a deterministic fallback parser so everything runs offline.)*

3. **Run the batch pipeline across all 5 sections:**
   ```bash
   python run_pipeline.py
   ```

4. **Run automated tests:**
   ```bash
   pytest -v
   ```

5. **Start the FastAPI server:**
   ```bash
   uvicorn app.main:app --reload
   ```
   Open `http://127.0.0.1:8000/docs` to test `/extract`, `/specs`, `/specs/{part_id}/approve`, and `/query`.

---

## 4. Sample Pipeline Output

```text
Found 8 product specification files across sections.

[OK    ] WM-4482-HD   | 01_wear_parts          | Heavy-Duty Ground Engaging Tooth Tip   | conf=0.92
[REVIEW] WM-5104-SC   | 01_wear_parts          | Side Cutter Blade Kit (Left/Right)     | conf=0.92
         Warnings: Missing service interval hours
[OK    ] HYD-2210-CP  | 02_hydraulics          | High-Pressure Main Hydraulic Pump      | conf=0.92
[REVIEW] HYD-3098-HS  | 02_hydraulics          | Armored Hydraulic Boom Hose Assembly   | conf=0.92
         Warnings: Missing material specification
[OK    ] ENG-7741-FL  | 03_engine_filtration   | Ultra-High Efficiency Fuel Water Separ | conf=0.92
[OK    ] ENG-8830-TB  | 03_engine_filtration   | Variable Geometry Turbocharger Cartrid | conf=0.92
[OK    ] UC-6120-TR   | 04_undercarriage       | Heavy-Duty Sealed & Lubricated Track R | conf=0.92
[REVIEW] EL-9402-SN   | 05_sensors_electrical  | Pressure & Temperature Combo Telematic | conf=0.92
         Warnings: No compatible machine models found

--- Summary ---
Total processed : 8
Trusted (OK)    : 5
Needs Review    : 3
Saved JSON to   : sample_output/extracted_specs.json
```

---

## 5. Screenshots (Add After Running Locally)

Save your screenshots inside a `docs/screenshots/` folder and uncomment these lines:

```markdown
![Batch Pipeline Output](docs/screenshots/pipeline_output.png)
![FastAPI Swagger Docs](docs/screenshots/fastapi_docs.png)
![RAG Query Response](docs/screenshots/rag_query.png)
```
