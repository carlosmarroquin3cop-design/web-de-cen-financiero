import logging
import os

LOG_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "logs", "automatizacion.log")
)
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding='utf-8')
    ]
)
