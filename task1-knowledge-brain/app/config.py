"""Settings for Task 1, kept in one place."""

from pathlib import Path

# The task1-knowledge-brain folder (two levels up from this file).
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "brain.db"

SITEMAP_URL = "https://support.brilliantdirectories.com/support/sitemap.xml"
USER_AGENT = "JD4-KnowledgeBrain/0.1 (student capstone project)"
REQUEST_TIMEOUT_SECONDS = 30
MAX_RETRIES = 3

# Crawler settings
HTML_DIR = BASE_DIR / "data" / "html"
CRAWL_DELAY_SECONDS = 1.0  # pause after every article
BATCH_SIZE = 50  # articles per batch
BATCH_PAUSE_SECONDS = 10  # longer rest between batches
MAX_FAILURES_IN_A_ROW = 5  # stop if the site seems to be in trouble

# Clean extracted articles
ARTICLES_DIR = BASE_DIR / "data" / "articles"

# Search settings
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_SIZE = 1200  # characters per chunk

# Answering settings
TOP_K = 5
MIN_SCORE = 0.55  # below this, do not even ask the LLM (tune in evaluation)
DEFAULT_LLM_MODEL = "gemini-3.5-flash-lite"
