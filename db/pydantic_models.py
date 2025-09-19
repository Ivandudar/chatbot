from datetime import datetime
from typing import List, Optional, Any
from pydantic import BaseModel


class PrescriptionModel(BaseModel):
    drug: str
    count: int


class PharmacyModel(BaseModel):
    id: int
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    last_seen: Optional[datetime] = None
    prescriptions: List[Any] = []
