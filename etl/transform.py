import pandas as pd
import logging

logger = logging.getLogger(__name__)

def transform(df: pd.DataFrame):
    df = df.copy()

    # 0. Standardize column names to snake_case
    df.columns = (
    df.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
    .str.replace("-", "_")
    )

    # 1. Handle duplicates of rows
    dupes = df.duplicated(subset=["row_id"])
    if dupes.any():
        logger.warning(f"Dropping {dupes.sum()} duplicate Row IDs")
        df = df.drop_duplicates(subset=["row_id"])

    # 2. Handle critical null values
    critical_cols = ["row_id", "order_id", "customer_id", "product_id", "sales"]
    for col in critical_cols:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            logger.warning(f"Dropping {null_count} rows where '{col}' is null")
            df = df[df[col].notnull()]

    # 3. Clean the data
    df["order_date"]  = pd.to_datetime(df["order_date"], dayfirst=True)
    df["ship_date"]   = pd.to_datetime(df["ship_date"],  dayfirst=True)
    df["postal_code"] = df["postal_code"].fillna("00000").str.strip()

    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda col: col.str.strip())

    df["customer_name"] = df["customer_name"].str.title()
    df["customer_id"]   = df["customer_id"].str.upper()
    df["product_id"]    = df["product_id"].str.upper()

    neg_sales = df["sales"] <= 0
    if neg_sales.any():
        logger.warning(f"Dropping {neg_sales.sum()} rows with non-positive Sales")
        df = df[~neg_sales]

    # 4. Create derived columns
    df["days_to_ship"] = (df["ship_date"] - df["order_date"]).dt.days
    logger.info(f"days_to_ship range: {df['days_to_ship'].min()} – {df['days_to_ship'].max()} days")

    # 5. Remove negative days_to_ship values
    neg_ship = df["days_to_ship"] < 0
    if neg_ship.any():  
        logger.warning(f"Dropping {neg_ship.sum()} rows where ship_date < order_date")
        df = df[~neg_ship]

    # 5. Shape into dimensions
    dim_customer = (
        df[["customer_id", "customer_name", "segment"]]
        .drop_duplicates(subset=["customer_id"])
        .reset_index(drop=True)
    )

    dim_product = (
        df[["product_id", "product_name", "category", "sub_category"]]
        .drop_duplicates(subset=["product_id"])
        .reset_index(drop=True)
    )

    dim_location = (
        df[["city", "state", "postal_code", "country", "region"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    dim_ship_mode = (
        df[["ship_mode"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    dim_date = _build_dim_date()

    fact_staging = df[[
        "row_id", "order_id",
        "customer_id", "product_id",
        "city", "state", "postal_code",
        "ship_mode",
        "order_date", "ship_date",
        "sales", "days_to_ship"
    ]].copy()

    logger.info(f"dim_customer:  {len(dim_customer)} rows")
    logger.info(f"dim_product:   {len(dim_product)} rows")
    logger.info(f"dim_location:  {len(dim_location)} rows")
    logger.info(f"dim_ship_mode: {len(dim_ship_mode)} rows")
    logger.info(f"dim_date:      {len(dim_date)} rows")
    logger.info(f"fact_staging:  {len(fact_staging)} rows")

    return {
        "dim_customer":  dim_customer,
        "dim_product":   dim_product,
        "dim_location":  dim_location,
        "dim_ship_mode": dim_ship_mode,
        "dim_date":      dim_date,
        "fact_staging":  fact_staging,
    }

def _build_dim_date(start: str = "2015-01-01") -> pd.DataFrame:
    end = pd.Timestamp.today().strftime("%Y-%m-%d")
    all_dates = pd.date_range(start=start, end=end, freq="D")

    return pd.DataFrame({
        "full_date":   all_dates,
        "year":        all_dates.year,
        "quarter":     all_dates.quarter,
        "month":       all_dates.month,
        "month_name":  all_dates.strftime("%B"),
        "day":         all_dates.day,
        "day_of_week": all_dates.strftime("%A"),
        "is_weekend":  all_dates.dayofweek >= 5,
    })

if __name__ == "__main__":
    from extract import extract
    raw = extract("data/superstore_sales.csv")
    frames = transform(raw)
    for name, frame in frames.items():
        print(f"\n--- {name} ({len(frame)} rows) ---")
        print(frame.head(2))