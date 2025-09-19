# db/models.py
# Canonical model file for database operations
import os
import time
from typing import List, Dict, Iterable, Union, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select
from db.pydantic_models import PharmacyModel, PrescriptionModel  # pydantic models (вхідні)
from db.orm_models import PharmacyORM, PrescriptionORM

BATCH_SIZE = int(os.getenv("DB_BATCH_SIZE", 100))
BATCH_DELAY = float(os.getenv("DB_BATCH_DELAY", 0.1))


def _chunked(iterable: List, size: int):
    for i in range(0, len(iterable), size):
        yield iterable[i:i + size]


def upsert_pharmacies(session: Session, pydantic_pharmacies: List[PharmacyModel]) -> Dict[int, int]:
    if not pydantic_pharmacies:
        return {}

    ext_ids = [p.id for p in pydantic_pharmacies]

    # Завантажуємо існуючі ORM-об'єкти по external_id
    existing = session.execute(
        select(PharmacyORM).where(PharmacyORM.external_id.in_(ext_ids))
    ).scalars().all()
    existing_map = {ph.external_id: ph for ph in existing}

    for batch in _chunked(pydantic_pharmacies, BATCH_SIZE):
        with session.begin_nested():
            for p in batch:
                orm_obj = existing_map.get(p.id)
                if orm_obj:
                    orm_obj.name = p.name
                    orm_obj.phone = p.phone
                    orm_obj.email = p.email
                    orm_obj.city = p.city
                    orm_obj.state = p.state
                    orm_obj.last_seen = p.last_seen
                    session.add(orm_obj)
                else:
                    new = PharmacyORM(
                        external_id=p.id,
                        name=p.name,
                        phone=p.phone,
                        email=p.email,
                        city=p.city,
                        state=p.state,
                        last_seen=p.last_seen,
                    )
                    session.add(new)
                    existing_map[p.id] = new
        session.flush()
        time.sleep(BATCH_DELAY)

    # Повертаємо mapping external_id -> id
    rows = session.execute(
        select(PharmacyORM.external_id, PharmacyORM.id).where(PharmacyORM.external_id.in_(ext_ids))
    ).all()
    return {external_id: pk for external_id, pk in rows}


def upsert_prescriptions(session: Session, prescription_rows: List[dict]) -> int:
    if not prescription_rows:
        return 0

    keys = {(r["pharmacy_id"], r["drug"]) for r in prescription_rows}
    pharm_ids = list({k[0] for k in keys})

    existing_query = session.execute(
        select(PrescriptionORM).where(PrescriptionORM.pharmacy_id.in_(pharm_ids))
    ).scalars().all()
    existing_map: Dict[Tuple[int, str], PrescriptionORM] = {
        (rec.pharmacy_id, rec.drug): rec for rec in existing_query
    }

    processed = 0
    for batch in _chunked(prescription_rows, BATCH_SIZE):
        with session.begin_nested():
            for r in batch:
                key = (r["pharmacy_id"], r["drug"])
                if key in existing_map:
                    obj = existing_map[key]
                    obj.count = r["count"]
                    session.add(obj)
                else:
                    new = PrescriptionORM(
                        pharmacy_id=r["pharmacy_id"],
                        drug=r["drug"],
                        count=r["count"]
                    )
                    session.add(new)
                    existing_map[key] = new
                processed += 1
        session.flush()
        time.sleep(BATCH_DELAY)

    return processed


class PharmacyDB:
    @classmethod
    def bulk_upsert(cls, session: Session, models: List[PharmacyModel]) -> Dict[int, int]:
        return upsert_pharmacies(session, models)


class PrescriptionDB:
    @classmethod
    def rows_from_pharmacies(cls, pharmacies: List[PharmacyModel], ext_to_id: Dict[int, int]) -> List[dict]:
        rows: List[dict] = []
        for p in pharmacies:
            pid = ext_to_id.get(p.id)
            if pid is None:
                continue
            rows.extend(cls.rows_from_prescriptions(pid, p.prescriptions))
        return rows

    @classmethod
    def rows_from_prescriptions(cls, pharmacy_id: int,
                                prescriptions_iter: Iterable[Union[PrescriptionModel, dict]]) -> List[dict]:
        rows: List[dict] = []
        for pres in prescriptions_iter:
            if isinstance(pres, PrescriptionModel):
                drug, count = pres.drug, pres.count
            else:
                drug = pres.get("drug")
                count = int(pres.get("count", 0))
            if not drug:
                continue
            rows.append({"pharmacy_id": pharmacy_id, "drug": drug, "count": count})
        return rows

    @classmethod
    def bulk_upsert(cls, session: Session, rows: List[dict]) -> int:
        return upsert_prescriptions(session, rows)
