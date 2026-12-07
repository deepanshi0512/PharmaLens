
import logging
import time
from datetime import datetime, timezone

from app.config import REQUEST_DELAY_SECONDS, MAX_RETRIES
from app.database.connection import SessionLocal
from app.database.models import Source, CrawlRun, CrawlError
from app.crawler.dailymed_client import fetch_spl_page, fetch_spl_xml
from app.extraction.spl_extractor import extract_spl
from app.services.storage_service import save_drug_record


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def fetch_page_with_retry(page, page_size, drug_name=None):
    """Fetch one DailyMed API page with bounded retries."""

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fetch_spl_page(
                page=page,
                page_size=page_size,
                drug_name=drug_name,
                name_type="generic"
            )

        except Exception:
            logger.exception(
                "Page %s for %s failed (attempt %s/%s)",
                page, drug_name, attempt, MAX_RETRIES
            )

            if attempt == MAX_RETRIES:
                raise

            time.sleep(2 ** attempt)


def run_pipeline(max_pages=1, page_size=5, drug_names=None):
    """Fetch, classify, extract and store selected DailyMed labels."""

    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    if not 1 <= page_size <= 100:
        raise ValueError("page_size must be between 1 and 100")

    if drug_names is None:
        drug_names = ["metformin"]

    if not drug_names:
        raise ValueError("At least one generic medicine name is required")

    db = SessionLocal()
    crawl_run = None

    stats = {
        "discovered": 0,
        "succeeded": 0,
        "failed": 0,
        "human": 0,
        "animal": 0,
        "review": 0,
        "saved": 0,
        "duplicates": 0,
    }

    try:
        source = (
            db.query(Source)
            .filter(Source.name == "DailyMed")
            .first()
        )

        if not source:
            raise ValueError("DailyMed source is not registered.")

        crawl_run = CrawlRun(
            source_id=source.id,
            status="running"
        )

        db.add(crawl_run)
        db.commit()
        db.refresh(crawl_run)

        logger.info("Started crawl run: %s", crawl_run.id)

        # Collect unique labels across all selected medicines.
        discovered_records = {}

        for drug_name in drug_names:

            logger.info("Searching generic medicine: %s", drug_name)

            for page in range(1, max_pages + 1):

                logger.info(
                    "Fetching page %s for %s",
                    page, drug_name
                )

                result = fetch_page_with_retry(
                    page, page_size, drug_name
                )

                records = result.get("data", [])

                if not records:
                    break

                for item in records:
                    setid = item.get("setid")

                    if setid:
                        discovered_records[setid] = item

                time.sleep(REQUEST_DELAY_SECONDS)

        stats["discovered"] = len(discovered_records)

        logger.info(
            "Total unique labels discovered: %s",
            stats["discovered"]
        )

        # Process each unique SPL label.
        for setid, item in discovered_records.items():

            label_url = (
                "https://dailymed.nlm.nih.gov/dailymed/"
                f"drugInfo.cfm?setid={setid}"
            )

            try:
                xml_content = fetch_spl_xml(setid)
                extracted_data = extract_spl(xml_content)

                classification = extracted_data["classification"]

                if classification["is_human"] is True:
                    stats["human"] += 1

                elif classification["is_human"] is False:
                    stats["animal"] += 1
                    continue

                else:
                    stats["review"] += 1
                    continue

                record, result_status = save_drug_record(
                    db=db,
                    source_id=source.id,
                    crawl_run_id=crawl_run.id,
                    setid=setid,
                    extracted_data=extracted_data,
                )

                if result_status == "saved":
                    stats["saved"] += 1
                else:
                    stats["duplicates"] += 1

                stats["succeeded"] += 1

            except Exception as error:

                db.rollback()
                stats["failed"] += 1

                logger.exception(
                    "Failed to process SET ID %s",
                    setid
                )

                db.add(
                    CrawlError(
                        crawl_run_id=crawl_run.id,
                        page_url=label_url,
                        error_type=type(error).__name__,
                        error_message=str(error),
                    )
                )
                db.commit()

            time.sleep(REQUEST_DELAY_SECONDS)

        crawl_run.pages_discovered = stats["discovered"]
        crawl_run.pages_succeeded = stats["succeeded"]
        crawl_run.pages_failed = stats["failed"]
        crawl_run.completed_at = datetime.now(timezone.utc)

        crawl_run.status = (
            "completed"
            if stats["failed"] == 0
            else "completed_with_errors"
        )

        db.commit()

        return {
            "crawl_run_id": crawl_run.id,
            **stats,
        }

    except Exception:

        db.rollback()

        if crawl_run is not None:
            crawl_run = (
                db.query(CrawlRun)
                .filter(CrawlRun.id == crawl_run.id)
                .first()
            )

            if crawl_run:
                crawl_run.status = "failed"
                crawl_run.completed_at = datetime.now(timezone.utc)
                db.commit()

        raise

    finally:
        db.close()

if __name__ == "__main__":

    summary = run_pipeline(
        max_pages=3,
        page_size=10,
        drug_names=[
            "metformin",
            "amoxicillin",
            "atorvastatin",
            "omeprazole",
            "losartan",
            "amlodipine"
        ]
    )
