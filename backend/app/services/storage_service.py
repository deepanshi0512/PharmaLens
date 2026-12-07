
import hashlib
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database.models import DrugRecord, DrugSection


def normalize_text(text):
    """Normalize text for searching without changing stored original text."""
    if not text:
        return None

    return re.sub(r"\s+", " ", text).strip().lower()


def calculate_content_hash(extracted_data):
    import json

    content = {
        "title": extracted_data.get("title"),
        "classification": extracted_data.get("classification"),
        "sections": extracted_data.get("sections"),
        "extracted": extracted_data.get("extracted"),
    }

    content_string = json.dumps(
        content,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(content_string.encode("utf-8")).hexdigest()


def save_drug_record(
    db: Session,
    source_id: int,
    crawl_run_id: int,
    setid: str,
    extracted_data: dict,
):
    """Save a new label or create a historical version if it changed."""

    content_hash = calculate_content_hash(extracted_data)

    existing = (
        db.query(DrugRecord)
        .filter(
            DrugRecord.source_id == source_id,
            DrugRecord.source_identifier == setid,
            DrugRecord.content_hash == content_hash,
        )
        .first()
    )

    if existing:
        return existing, "duplicate"

    previous = (
        db.query(DrugRecord)
        .filter(
            DrugRecord.source_id == source_id,
            DrugRecord.source_identifier == setid,
            DrugRecord.is_current.is_(True),
        )
        .first()
    )

    if previous:
        previous.is_current = False
        version_number = previous.version_number + 1
        previous_version_id = previous.id
    else:
        version_number = 1
        previous_version_id = None

    classification = extracted_data.get("classification", {})

    record = DrugRecord(
        source_id=source_id,
        crawl_run_id=crawl_run_id,
        source_identifier=setid,
        label_title=extracted_data.get("title"),
        product_classification=classification.get("display_name"),
        is_human=classification.get("is_human"),
        source_url=(
            f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm"
            f"?setid={setid}"
        ),
        publisher="National Library of Medicine (NLM)",
        jurisdiction="United States",
        retrieved_at=datetime.now(timezone.utc),
        content_hash=content_hash,
        extraction_status="success",
        version_number=version_number,
        previous_version_id=previous_version_id,
        is_current=True,
    )

    # Store extracted active ingredients separately as a searchable field.
    extracted = extracted_data.get("extracted", {})

    record.generic_name = extracted.get("generic_name")
    record.active_ingredients = extracted.get("active_ingredients")
    record.inactive_ingredients = extracted.get("inactive_ingredients")
    record.dosage_forms = extracted.get("dosage_form")
    record.strengths = extracted.get("strengths")

    db.add(record)
    db.flush()

    # Preserve every original SPL section separately.
    for section in extracted_data.get("sections", []):
        if not section.get("content"):
            continue

        db.add(
            DrugSection(
                drug_id=record.id,
                section_code=section.get("code"),
                section_name=section.get("heading") or "Unlabelled section",
                original_text=section["content"],
                normalized_text=normalize_text(section["content"]),
            )
        )

    db.commit()
    db.refresh(record)

    return record, "saved"
