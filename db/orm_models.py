from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class PharmacyORM(Base):
    __tablename__ = "pharmacies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    external_id = Column(Integer, nullable=False, unique=True, index=True)
    name = Column(String(255), nullable=False)
    phone = Column(String(64))
    email = Column(String(255))
    city = Column(String(128))
    state = Column(String(8))
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Pharmacy(id={self.id}, external_id={self.external_id}, name={self.name}>"

class PrescriptionORM(Base):
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pharmacy_id = Column(Integer, ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False)
    drug = Column(String(255), nullable=False)
    count = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        UniqueConstraint("pharmacy_id", "drug", name="uix_pharmacy_drug"),
    )

    def __repr__(self):
        return f"<Prescription(id={self.id}, pharmacy_id={self.pharmacy_id}, drug={self.drug}>"
