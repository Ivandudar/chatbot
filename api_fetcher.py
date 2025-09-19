from datetime import datetime, timezone
from db.db_schema import create_tables, get_engine  # змінив get_conn на get_engine
from dotenv import load_dotenv
import os
from api_client.api_client import APIClient
from db.pydantic_models import PharmacyModel
from db.models import PharmacyDB, PrescriptionDB  # canonical import from models.py
from sqlalchemy.orm import sessionmaker

load_dotenv()

API_URL = os.getenv("API_URL")
if not API_URL:
    raise RuntimeError("Set API_URL environment variable before running (export API_URL=...).")

if __name__ == "__main__":
    # Створюємо таблиці, якщо їх немає
    create_tables()

    # Ініціалізуємо клієнт
    client = APIClient(API_URL)
    data = client.get_pharmacies()

    if data:
        valid_pharmacies: list[PharmacyModel] = []
        for item in data:
            try:
                # Валідуємо через Pydantic
                pharmacy = PharmacyModel(
                    **item,
                    last_seen=datetime.now(timezone.utc)
                )
                valid_pharmacies.append(pharmacy)
            except Exception as e:
                print(f"Skipping invalid pharmacy data: {item}, reason: {e}")

        if valid_pharmacies:
            # ORM session замість conn
            engine = get_engine()  # має повертати create_engine(...)
            SessionLocal = sessionmaker(bind=engine)

            with SessionLocal() as session:
                ext_to_id = PharmacyDB.bulk_upsert(session, valid_pharmacies)
                prescription_rows = PrescriptionDB.rows_from_pharmacies(valid_pharmacies, ext_to_id)
                PrescriptionDB.bulk_upsert(session, prescription_rows)
                session.commit()  # Commit changes to save to database

            print(f"Inserted/updated {len(valid_pharmacies)} pharmacies and their prescriptions.")
        else:
            print("No valid pharmacies to insert.")
    else:
        print("No data fetched from API.")
