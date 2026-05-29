import logging
from extract import extract
from transform import transform
from load_dimensions import load_dimensions
from load_facts import load_facts

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def run_pipeline():
    logger.info("=== Pipeline started ===")

    logger.info("--- Extract ---")
    raw = extract("data/superstore_sales.csv")

    logger.info("--- Transform ---")
    frames = transform(raw)

    logger.info("--- Load Dimensions ---")
    lookups = load_dimensions(frames)

    logger.info("--- Load Facts ---")
    load_facts(frames["fact_staging"], lookups)

    logger.info("=== Pipeline complete ===")

if __name__ == "__main__":
    run_pipeline()