import json
import sqlite3
from typing import List, Optional
from app.models import ExtractionResult


class SpecDatabase:
    """Step 3b: SQLite persistence & human-in-the-loop review queue."""

    def __init__(self, db_path: str = "product_specs.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS product_specs (
                    part_id TEXT PRIMARY KEY,
                    component_name TEXT NOT NULL,
                    material TEXT,
                    dimensions TEXT,
                    compatible_models TEXT,
                    service_interval_hours INTEGER,
                    confidence REAL,
                    needs_review INTEGER NOT NULL,
                    validation_warnings TEXT
                )
                """
            )

    def upsert_result(self, result: ExtractionResult) -> None:
        s = result.spec
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO product_specs (
                    part_id, component_name, material, dimensions,
                    compatible_models, service_interval_hours,
                    confidence, needs_review, validation_warnings
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(part_id) DO UPDATE SET
                    component_name=excluded.component_name,
                    material=excluded.material,
                    dimensions=excluded.dimensions,
                    compatible_models=excluded.compatible_models,
                    service_interval_hours=excluded.service_interval_hours,
                    confidence=excluded.confidence,
                    needs_review=excluded.needs_review,
                    validation_warnings=excluded.validation_warnings
                """,
                (
                    s.part_id,
                    s.component_name,
                    s.material,
                    s.dimensions,
                    json.dumps(s.compatible_models),
                    s.service_interval_hours,
                    result.confidence,
                    int(result.needs_review),
                    json.dumps(result.validation_warnings),
                ),
            )

    def list_specs(self, needs_review: Optional[bool] = None) -> List[dict]:
        query = "SELECT * FROM product_specs"
        params: tuple = ()
        if needs_review is not None:
            query += " WHERE needs_review = ?"
            params = (int(needs_review),)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                **dict(r),
                "compatible_models": json.loads(r["compatible_models"] or "[]"),
                "validation_warnings": json.loads(r["validation_warnings"] or "[]"),
                "needs_review": bool(r["needs_review"]),
            }
            for r in rows
        ]

    def approve_spec(self, part_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE product_specs SET needs_review = 0 WHERE part_id = ?",
                (part_id,),
            )
            return cur.rowcount > 0
