
import logging
import time

from app.config import (
    REQUEST_DELAY_SECONDS,
    MAX_RETRIES,
    MAX_PAGES_PER_RUN
)

from app.crawler.dailymed_client import (
    fetch_spl_page,
    get_product_classification
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def fetch_page_with_retry(page, page_size=5):
    """
    Fetch one DailyMed API page with bounded retries.
    """

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            logger.info(
                "Fetching page %s (attempt %s/%s)",
                page,
                attempt,
                MAX_RETRIES
            )

            return fetch_spl_page(
                page=page,
                page_size=page_size
            )

        except Exception as error:

            logger.warning(
                "Page %s failed: %s",
                page,
                error
            )

            if attempt == MAX_RETRIES:
                logger.error(
                    "Page %s failed after all retries.",
                    page
                )
                raise

            time.sleep(2 ** attempt)
        

def crawl_dailymed(max_pages=None, page_size=5):
    """
    Crawl a controlled number of DailyMed pages
    and classify the retrieved labels.
    """

    page_limit = min(
        max_pages or MAX_PAGES_PER_RUN,
        MAX_PAGES_PER_RUN
    )

    human_labels = []
    animal_labels = []
    review_labels = []

    for page in range(1, page_limit + 1):

        logger.info("Processing page %s/%s", page, page_limit)

        result = fetch_page_with_retry(
            page=page,
            page_size=page_size
        )

        records = result.get("data", [])

        if not records:
            logger.info("No more records found.")
            break

        for record in records:

            setid = record.get("setid")

            if not setid:
                continue

            try:
                classification = get_product_classification(setid)

                label = {
                    "setid": setid,
                    "title": record.get("title"),
                    "version": record.get("spl_version"),
                    "published_date": record.get("published_date"),
                    "classification": classification
                }

                if classification["is_human"] is True:
                    human_labels.append(label)

                elif classification["is_human"] is False:
                    animal_labels.append(label)

                else:
                    review_labels.append(label)

            except Exception as error:
                logger.warning(
                    "Could not inspect SET ID %s: %s",
                    setid,
                    error
                )

            time.sleep(REQUEST_DELAY_SECONDS)

        logger.info(
            "Page %s completed. Human: %s | Animal: %s | Review: %s",
            page,
            len(human_labels),
            len(animal_labels),
            len(review_labels)
        )

    return {
        "human_labels": human_labels,
        "animal_labels": animal_labels,
        "review_labels": review_labels
    }


if __name__ == "__main__":

    results = crawl_dailymed(max_pages=1, page_size=5)

    print("\n========== CRAWLER SUMMARY ==========")
    print("Human labels:", len(results["human_labels"]))
    print("Animal labels:", len(results["animal_labels"]))
    print("Labels requiring review:", len(results["review_labels"]))

    print("\nHuman label examples:")

    for label in results["human_labels"][:3]:
        print(label["title"], "|", label["setid"])

