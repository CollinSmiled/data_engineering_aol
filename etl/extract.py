import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

EXPECTED_COLUMNS = {
    "Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode",
    "Customer ID", "Customer Name", "Segment", "Country", "City",
    "State", "Postal Code", "Region", "Product ID", "Category",
    "Sub-Category", "Product Name", "Sales"
}

def extract(filepath: str) -> pd.DataFrame:
    path = Path(filepath)

    #1. File existence check
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {filepath}")

    #2. Read CSV
    df = pd.read_csv(
        filepath,
        dtype={
            "Row ID": "Int64",
            "Postal Code": "str",
            "Sales": "float64",
        },
    )
    logger.info(f"Loaded {len(df)} rows from {filepath}")

    #3. Schema validation
    missing_cols = EXPECTED_COLUMNS - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    #4. Basic profile
    _profile(df)

    return df


def _profile(df: pd.DataFrame) -> None:
    logger.info(f"Shape: {df.shape}")
    
    null_counts = df.isnull().sum()
    nulls_found = null_counts[null_counts > 0]
    if not nulls_found.empty:
        logger.warning(f"Nulls found:\n{nulls_found}")
    
    logger.info(f"Sales range: {df['Sales'].min():.2f} - {df['Sales'].max():.2f}")
    logger.info(f"Order date range: {df['Order Date'].min()} – {df['Order Date'].max()}")
    logger.info(f"Unique customers: {df['Customer ID'].nunique()}")
    logger.info(f"Unique products: {df['Product ID'].nunique()}")

if __name__ == "__main__":
    df = extract("data/superstore_sales.csv")
    print("\n--- dtypes ---")
    print(df.dtypes)
    print("\n--- sample ---")
    print(df.head(3))