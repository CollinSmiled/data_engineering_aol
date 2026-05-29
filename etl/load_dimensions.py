import logging
from datetime import date
from sqlalchemy import text
from db import get_engine
from scd import handle_scd1, handle_scd2

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_date(conn, df) -> dict:
    """SCD Type 0 — bulk insert, skip on conflict."""
    rows = df.to_dict(orient="records")
    for row in rows:
        row["full_date"] = str(row["full_date"])[:10]

    conn.execute(text("""
        INSERT INTO dim_date
            (full_date, year, quarter, month, month_name, day, day_of_week, is_weekend)
        VALUES
            (:full_date, :year, :quarter, :month, :month_name, :day, :day_of_week, :is_weekend)
        ON CONFLICT (full_date) DO NOTHING
    """), rows)

    result = conn.execute(text("""
        SELECT date_key, full_date FROM dim_date
    """)).mappings().all()

    lookup = {str(r["full_date"]): r["date_key"] for r in result}
    logger.info(f"dim_date loaded: {len(lookup)} rows")
    return lookup


def load_ship_mode(conn, df) -> dict:
    """SCD Type 0 — bulk insert, skip on conflict."""
    rows = df.to_dict(orient="records")

    conn.execute(text("""
        INSERT INTO dim_ship_mode (ship_mode)
        VALUES (:ship_mode)
        ON CONFLICT (ship_mode) DO NOTHING
    """), rows)

    result = conn.execute(text("""
        SELECT ship_mode_key, ship_mode FROM dim_ship_mode
    """)).mappings().all()

    lookup = {r["ship_mode"]: r["ship_mode_key"] for r in result}
    logger.info(f"dim_ship_mode loaded: {len(lookup)} rows")
    return lookup


def load_location(conn, df) -> dict:
    """SCD Type 1 — bulk upsert via handle_scd1."""
    rows = df.to_dict(orient="records")

    lookup = handle_scd1(
        conn,
        table="dim_location",
        conflict_cols=["city", "state", "postal_code"],
        rows=rows
    )

    logger.info(f"dim_location loaded: {len(lookup)} rows")
    return lookup


def load_customer(conn, df) -> dict:
    """SCD Type 2 — pre-fetch + row by row."""
    lookup = {}

    existing = conn.execute(text("""
        SELECT customer_key, customer_id, customer_name, segment
        FROM dim_customer
        WHERE is_current = TRUE
    """)).mappings().all()
    existing_map = {r["customer_id"]: dict(r) for r in existing}

    for _, row in df.iterrows():
        record = {
            "customer_id":   row["customer_id"],
            "customer_name": row["customer_name"],
            "segment":       row["segment"],
            "valid_from":    str(date.today()),
            "valid_to":      None,
            "is_current":    True,
        }

        key = handle_scd2(
            conn,
            table="dim_customer",
            business_key_col="customer_id",
            business_key_val=row["customer_id"],
            new_row=record,
            existing_map=existing_map
        )

        lookup[row["customer_id"]] = key

    logger.info(f"dim_customer loaded: {len(lookup)} rows")
    return lookup


def load_product(conn, df) -> dict:
    """SCD Type 2 — pre-fetch + row by row."""
    lookup = {}

    existing = conn.execute(text("""
        SELECT product_key, product_id, product_name, category, sub_category
        FROM dim_product
        WHERE is_current = TRUE
    """)).mappings().all()
    existing_map = {r["product_id"]: dict(r) for r in existing}

    for _, row in df.iterrows():
        record = {
            "product_id":   row["product_id"],
            "product_name": row["product_name"],
            "category":     row["category"],
            "sub_category": row["sub_category"],
            "valid_from":   str(date.today()),
            "valid_to":     None,
            "is_current":   True,
        }

        key = handle_scd2(
            conn,
            table="dim_product",
            business_key_col="product_id",
            business_key_val=row["product_id"],
            new_row=record,
            existing_map=existing_map
        )

        lookup[row["product_id"]] = key

    logger.info(f"dim_product loaded: {len(lookup)} rows")
    return lookup


def load_dimensions(frames: dict) -> dict:
    engine = get_engine()

    with engine.connect() as conn:
        logger.info("Loading dim_date...")
        date_lookup = load_date(conn, frames["dim_date"])

        logger.info("Loading dim_ship_mode...")
        ship_mode_lookup = load_ship_mode(conn, frames["dim_ship_mode"])

        logger.info("Loading dim_location...")
        location_lookup = load_location(conn, frames["dim_location"])

        logger.info("Loading dim_customer...")
        customer_lookup = load_customer(conn, frames["dim_customer"])

        logger.info("Loading dim_product...")
        product_lookup = load_product(conn, frames["dim_product"])

        conn.commit()
        logger.info("All dimensions committed successfully")

    return {
        "date_lookup":      date_lookup,
        "ship_mode_lookup": ship_mode_lookup,
        "location_lookup":  location_lookup,
        "customer_lookup":  customer_lookup,
        "product_lookup":   product_lookup,
    }


if __name__ == "__main__":
    from extract import extract
    from transform import transform

    raw    = extract("data/superstore_sales.csv")
    frames = transform(raw)
    lookup = load_dimensions(frames)

    print("\n--- Lookup sizes ---")
    for name, d in lookup.items():
        print(f"{name}: {len(d)} keys")