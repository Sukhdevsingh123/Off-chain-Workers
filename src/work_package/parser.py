from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any

class AvailabilitySpec(BaseModel):
    p: int
    l: int
    u: int
    e: int
    n: int

class WorkItem(BaseModel):
    id: str
    program_hash: str
    input_data: str
    gas_limit: int

class WorkPackage(BaseModel):
    work_digest: str
    availability: AvailabilitySpec
    extrinsics: List[str]
    import_count: int
    export_count: int
    work_items: List[WorkItem]

    @validator("work_digest")
    def digest_must_be_hex(cls, v):
        if not v.startswith("0x") or len(v) < 10:
            raise ValueError("Invalid work_digest hex string")
        return v

    @validator("extrinsics")
    def extrinsics_nonempty(cls, v):
        if not isinstance(v, list):
            raise ValueError("extrinsics must be a list")
        return v
