import os
from pathlib import Path
#Project root directory
BASE_DIR=Path(__file__).resolve().parents[2]
#Database Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'data' / 'pharmalens.db').as_posix()}"
)
#Approved source domains
ALLOWED_DOMAINS={
    "dailymed.nlm.nih.gov",
}
#Crawler configuration
REQUEST_TIMEOUT_MS=3000
MAX_RETRIES=3
REQUEST_DELAY_SECONDS=2
MAX_PAGES_PER_RUN=50
#Application configuration
APP_NAME="Pharmalens"
APP_VERSION="1.0.0"