import json
import os
import re
from typing import List
from app.models import ExtractionResult, ProductSpec

SYSTEM_PROMPT = """
You are a technical product data extraction agent.
Extract the following fields from the unstructured product specification into valid JSON ONLY:
{
  "part_id": "string",
  "component_name": "string",
  "material": "string or null",
  "dimensions": "string or null",
  "compatible_models": ["string", ...],
  "service_interval_hours": integer or null,
  "confidence": float between 0.0 and 1.0
}
Do not invent missing fields; use null or [] if absent.
""".strip()


def _validate_and_flag(spec: ProductSpec, confidence: float) -> ExtractionResult:
    """Step 3: Apply data-quality rules and human-in-the-loop flagging."""
    warnings: List[str] = []
    if not spec.material:
        warnings.append("Missing material specification")
    if not spec.compatible_models:
        warnings.append("No compatible machine models found")
    if spec.service_interval_hours is None:
        warnings.append("Missing service interval hours")
    if confidence < 0.8:
        warnings.append(f"Low extraction confidence ({confidence:.2f})")

    needs_review = len(warnings) > 0
    return ExtractionResult(
        spec=spec,
        confidence=confidence,
        needs_review=needs_review,
        validation_warnings=warnings,
    )


def _fallback_rule_extract(raw_text: str) -> ExtractionResult:
    """Deterministic local fallback parser when GEMINI_API_KEY is not configured."""
    def grab(pattern: str) -> str | None:
        m = re.search(pattern, raw_text, re.IGNORECASE | re.MULTILINE)
        return m.group(1).strip() if m else None

    part_id = grab(r"Part\s*ID\s*:\s*(.+)") or "UNKNOWN-PART"
    component_name = grab(r"Component\s*Name\s*:\s*(.+)") or "Unknown Component"
    material = grab(r"Material\s*:\s*(.+)")
    dimensions = grab(r"Dimensions\s*:\s*(.+)")
    models_raw = grab(r"Compatible\s*Models\s*:\s*(.+)")
    compatible_models = [
        m.strip() for m in re.split(r",|;", models_raw) if m.strip()
    ] if models_raw else []

    interval_match = re.search(r"(\d[\d,]*)\s*(?:operating\s*)?hours", raw_text, re.IGNORECASE)
    service_interval = int(interval_match.group(1).replace(",", "")) if interval_match else None

    confidence = 0.92 if (part_id != "UNKNOWN-PART" and component_name != "Unknown Component") else 0.6
    spec = ProductSpec(
        part_id=part_id,
        component_name=component_name,
        material=material,
        dimensions=dimensions,
        compatible_models=compatible_models,
        service_interval_hours=service_interval,
    )
    return _validate_and_flag(spec, confidence)


def extract_product_spec(raw_text: str) -> ExtractionResult:
    """Step 2: Extract structured product data using Gemini LLM (with local fallback)."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return _fallback_rule_extract(raw_text)

    from google import genai
    client = genai.Client(api_key=api_key)
    prompt = f"{SYSTEM_PROMPT}\n\nUnstructured Text:\n{raw_text}"
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    text = (response.text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL)
    payload = json.loads(text)

    confidence = float(payload.pop("confidence", 0.9))
    spec = ProductSpec(**payload)
    return _validate_and_flag(spec, confidence)
