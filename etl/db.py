import os
import logging
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def get_engine():
    host = os.getenv('DB_HOST')
    port = os.getenv('DB_PORT')
    dbname = os.getenv('DB_NAME')
    user = os.getenv('DB_USER')
    password = os.getenv('DB_PASSWORD')

    missing = [k for k, v in {
        "DB_HOST": host, "DB_PORT": port, "DB_NAME": dbname,
        "DB_USER": user, "DB_PASSWORD": password
    }.items() if not v]

    if missing:
        raise EnvironmentError(f"Missing environment variables: {missing}")
    
    url = f"postgresql://{user}:{password}@{host}:{port}/{dbname}"

    engine = create_engine(
        url,
            pool_pre_ping=True,
            pool_size=2,
            max_overflow=0,
    )

    logger.info(f"Engine created → {host}:{port}/{dbname}")
    return engine