import logging
from sqlalchemy import text
from db import get_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_facts(fact_staging, lookups: dict) -> None:
    """
    Resolve all foreign keys from lookup dicts
    and bulk insert into fact_sales.
    Idempotent — skips rows already loaded via row_id UNIQUE constraint.
    """
    engine = get_engine()

    date_lookup      = lookups["date_lookup"]
    ship_mode_lookup = lookups["ship_mode_lookup"]
    location_lookup  = lookups["location_lookup"]
    customer_lookup  = lookups["customer_lookup"]
    product_lookup   = lookups["product_lookup"]

    rows = []
    skipped = 0

    for _, row in fact_staging.iterrows():

        # ─── RESOLVE FOREIGN KEYS ────────────────────────────
        customer_key  = customer_lookup.get(row["customer_id"])
        product_key   = product_lookup.get(row["product_id"])
        location_key  = location_lookup.get((row["city"], row["state"], row["postal_code"]))
        ship_mode_key = ship_mode_lookup.get(row["ship_mode"])
        order_date_key = date_lookup.get(str(row["order_date"])[:10])
        ship_date_key  = date_lookup.get(str(row["ship_date"])[:10])

        # ─── SKIP IF ANY KEY IS MISSING ──────────────────────
        if any(k is None for k in [
            customer_key, product_key, location_key,
            ship_mode_key, order_date_key, ship_date_key
        ]):
            logger.warning(f"Skipping row_id={row['row_id']} — missing foreign key")
            skipped += 1
            continue

        rows.append({
            "row_id":        int(row["row_id"]),
            "order_id":      row["order_id"],
            "customer_key":  customer_key,
            "product_key":   product_key,
            "location_key":  location_key,
            "ship_mode_key": ship_mode_key,
            "order_date_key": order_date_key,
            "ship_date_key":  ship_date_key,
            "sales":         float(row["sales"]),
            "days_to_ship":  int(row["days_to_ship"]),
        })

    logger.info(f"Resolved {len(rows)} rows, skipped {skipped}")

    # ─── BULK INSERT ─────────────────────────────────────────
    with engine.connect() as conn:
        conn.execute(text("""
            INSERT INTO fact_sales (
                row_id, order_id,
                customer_key, product_key, location_key,
                ship_mode_key, order_date_key, ship_date_key,
                sales, days_to_ship
            ) VALUES (
                :row_id, :order_id,
                :customer_key, :product_key, :location_key,
                :ship_mode_key, :order_date_key, :ship_date_key,
                :sales, :days_to_ship
            )
            ON CONFLICT (row_id) DO NOTHING
        """), rows)

        conn.commit()
        logger.info(f"fact_sales loaded: {len(rows)} rows committed")


if __name__ == "__main__":
    from extract import extract
    from transform import transform
    from load_dimensions import load_dimensions

    raw     = extract("data/superstore_sales.csv")
    frames  = transform(raw)
    lookups = load_dimensions(frames)
    load_facts(frames["fact_staging"], lookups)