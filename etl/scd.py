import logging
from datetime import date
from sqlalchemy import text

logger = logging.getLogger(__name__)


def handle_scd1(conn, table: str, conflict_cols: list, rows: list) -> dict:
    """
    SCD Type 1 — bulk upsert, overwrite on change, no history.
    Accepts a list of row dicts.
    Returns {conflict_key_tuple: surrogate_key}
    """
    pk_col      = table.replace("dim_", "") + "_key"
    cols        = ", ".join(rows[0].keys())
    params      = ", ".join(f":{k}" for k in rows[0].keys())
    conflict    = ", ".join(conflict_cols)
    update_cols = [k for k in rows[0].keys() if k not in conflict_cols]
    set_clause  = ", ".join(f"{k} = EXCLUDED.{k}" for k in update_cols)

    conn.execute(text(f"""
        INSERT INTO {table} ({cols})
        VALUES ({params})
        ON CONFLICT ({conflict})
        DO UPDATE SET {set_clause}
    """), rows)

    result = conn.execute(text(f"""
        SELECT * FROM {table}
    """)).mappings().all()

    lookup = {}
    for r in result:
        key_tuple = tuple(r[col] for col in conflict_cols)
        lookup[key_tuple] = r[pk_col]

    logger.info(f"[SCD1] {table} upserted {len(rows)} rows")
    return lookup


def handle_scd2(conn, table, business_key_col, business_key_val, new_row: dict, existing_map: dict = None) -> int:
    """
    SCD Type 2 — insert, skip, or close old and insert new.
    existing_map — optional pre-fetched dict {business_key: row_dict}
                   if provided, skips the SELECT query per row.
    Returns surrogate key.
    """
    pk_col = table.replace("dim_", "") + "_key"

    # 1. LOOK UP CURRENT RECORD
    if existing_map is not None:
        existing = existing_map.get(business_key_val)
    else:
        result = conn.execute(text(f"""
            SELECT * FROM {table}
            WHERE {business_key_col} = :bk
            AND is_current = TRUE
        """), {"bk": business_key_val})
        existing = result.mappings().first()

    # 2. BRAND NEW RECORD
    if existing is None:
        key = _insert_new(conn, table, new_row)
        logger.debug(f"[SCD2] New: {business_key_col}={business_key_val} → key={key}")
        return key

    # 3. CHECK IF ANYTHING CHANGED
    skip_cols = {business_key_col, "valid_from", "valid_to", "is_current"}
    changed_cols = [
        col for col in new_row
        if col not in skip_cols
        and str(existing[col]) != str(new_row[col])
    ]

    if not changed_cols:
        logger.debug(f"[SCD2] No change: {business_key_col}={business_key_val}")
        return existing[pk_col]

    # 4. CLOSE OLD, INSERT NEW
    logger.info(f"[SCD2] Changed {changed_cols} on {business_key_val}")

    conn.execute(text(f"""
        UPDATE {table}
        SET valid_to   = :today,
            is_current = FALSE
        WHERE {business_key_col} = :bk
        AND is_current = TRUE
    """), {"today": date.today(), "bk": business_key_val})

    key = _insert_new(conn, table, new_row)
    logger.info(f"[SCD2] Closed old, inserted new → key={key}")
    return key


def _insert_new(conn, table: str, row: dict) -> int:
    """Insert a new row and return the generated surrogate key."""
    pk_col = table.replace("dim_", "") + "_key"
    cols   = ", ".join(row.keys())
    params = ", ".join(f":{k}" for k in row.keys())

    result = conn.execute(text(f"""
        INSERT INTO {table} ({cols})
        VALUES ({params})
        RETURNING {pk_col}
    """), row)

    return result.scalar()