"""
Tiện ích dùng schema trong code và test.

    from contracts.schema_utils import validate_canonical, validate_finance
    validate_canonical(msg.to_json_dict(), "Validated")   # raise jsonschema.ValidationError nếu sai
    validate_finance(finance_msg.to_json_dict())

Các giai đoạn canonical: "Canonical" -> "Validated" -> "Enriched".
Cần `pip install jsonschema`.
"""
import json
from pathlib import Path

SCHEMA_DIR = Path(__file__).resolve().parent / "schemas"
CANONICAL_STAGES = ("Canonical", "Validated", "Enriched")


def load_schema(filename: str) -> dict:
    with open(SCHEMA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def canonical_stage_schema(stage: str = "Canonical") -> dict:
    """Schema đầy đủ (kèm $defs) của một giai đoạn canonical."""
    if stage not in CANONICAL_STAGES:
        raise ValueError(f"stage phải thuộc {CANONICAL_STAGES}, nhận được {stage!r}")
    schema = load_schema("canonical_enrollment.schema.json")
    return {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{stage}"}


def validate_canonical(instance: dict, stage: str = "Canonical") -> None:
    import jsonschema
    jsonschema.validate(instance, canonical_stage_schema(stage))


def validate_finance(instance: dict) -> None:
    import jsonschema
    jsonschema.validate(instance, load_schema("finance_message.schema.json"))
