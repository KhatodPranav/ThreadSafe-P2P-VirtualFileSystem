import logging
from pathlib import Path


# Project root
BASE_PATH = Path(__file__).resolve().parent.parent

# Logs directory
LOG_PATH = BASE_PATH / "logs"

LOG_PATH.mkdir(
    parents=True,
    exist_ok=True
)

# Log file
LOG_FILE = LOG_PATH / "vfs.log"


# Configure logger
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )
)


logger = logging.getLogger("VFS")


def log_info(message):
    logger.info(message)


def log_warning(message):
    logger.warning(message)


def log_error(message):
    logger.error(message)