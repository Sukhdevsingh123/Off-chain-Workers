import sys
import os
import time
from enum import Enum
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class DisputeType(Enum):
    INVALID_REPORT = "invalid_report"
    DOUBLE_SIGNING = "double_signing"
    UNAVAILABILITY = "unavailability"
    MALICIOUS_BEHAVIOR = "malicious_behavior"

@dataclass
class Evidence:
    evidence_type: str
    evidence_data: Dict[str, Any]
    timestamp: int
    block_hash: Optional[str] = None

@dataclass
class DisputeCase:
    dispute_id: str
    work_digest: str
    offender_id: str
    dispute_type: DisputeType
    evidence: Evidence
    timestamp: int
    reporter_id: str

class DisputeDetector:
    """Detects various types of validator misbehavior and creates dispute cases"""
    
    def __init__(self):
        self.active_disputes: Dict[str, DisputeCase] = {}
        self.dispute_counter = 0
        
    def detect_invalid_report(self, work_digest: str, validator_id: str, 
                            report_result: str, evidence_data: Dict[str, Any]) -> Optional[DisputeCase]:
        """Detect when a validator submits an invalid work report"""
        if report_result == "invalid":
            dispute_id = f"dispute_{self.dispute_counter}"
            self.dispute_counter += 1
            
            evidence = Evidence(
                evidence_type="invalid_report",
                evidence_data=evidence_data,
                timestamp=int(time.time())
            )
            
            dispute_case = DisputeCase(
                dispute_id=dispute_id,
                work_digest=work_digest,
                offender_id=validator_id,
                dispute_type=DisputeType.INVALID_REPORT,
                evidence=evidence,
                timestamp=int(time.time()),
                reporter_id="detector_system"
            )
            
            self.active_disputes[dispute_id] = dispute_case
            return dispute_case
        
        return None
    
    def detect_double_signing(self, validator_id: str, block_hash_1: str, 
                            block_hash_2: str, slot: int) -> Optional[DisputeCase]:
        """Detect when a validator signs multiple blocks in the same slot"""
        if block_hash_1 != block_hash_2:
            dispute_id = f"dispute_{self.dispute_counter}"
            self.dispute_counter += 1
            
            evidence = Evidence(
                evidence_type="double_signing",
                evidence_data={
                    "block_hash_1": block_hash_1,
                    "block_hash_2": block_hash_2,
                    "slot": slot
                },
                timestamp=int(time.time())
            )
            
            dispute_case = DisputeCase(
                dispute_id=dispute_id,
                work_digest="",  # Not applicable for double signing
                offender_id=validator_id,
                dispute_type=DisputeType.DOUBLE_SIGNING,
                evidence=evidence,
                timestamp=int(time.time()),
                reporter_id="detector_system"
            )
            
            self.active_disputes[dispute_id] = dispute_case
            return dispute_case
        
        return None
    
    def detect_unavailability(self, validator_id: str, work_digest: str, 
                            required_segments: List[int]) -> Optional[DisputeCase]:
        """Detect when a validator fails to provide required segments"""
        dispute_id = f"dispute_{self.dispute_counter}"
        self.dispute_counter += 1
        
        evidence = Evidence(
            evidence_type="unavailability",
            evidence_data={
                "required_segments": required_segments,
                "missing_segments": required_segments  # All missing in this case
            },
            timestamp=int(time.time())
        )
        
        dispute_case = DisputeCase(
            dispute_id=dispute_id,
            work_digest=work_digest,
            offender_id=validator_id,
            dispute_type=DisputeType.UNAVAILABILITY,
            evidence=evidence,
            timestamp=int(time.time()),
            reporter_id="detector_system"
        )
        
        self.active_disputes[dispute_id] = dispute_case
        return dispute_case
    
    def check_disputes(self, work_digest: str) -> List[DisputeCase]:
        """Check for disputes related to a specific work package"""
        disputes = []
        for dispute in self.active_disputes.values():
            if dispute.work_digest == work_digest:
                disputes.append(dispute)
        return disputes
    
    def create_dispute_extrinsic(self, dispute_case: DisputeCase) -> Dict[str, Any]:
        """Create a dispute extrinsic for inclusion in a block"""
        extrinsic = {
            "type": "ED",  # Dispute extrinsic
            "dispute_id": dispute_case.dispute_id,
            "work_digest": dispute_case.work_digest,
            "offender_id": dispute_case.offender_id,
            "dispute_type": dispute_case.dispute_type.value,
            "evidence": dispute_case.evidence.evidence_data,
            "timestamp": dispute_case.timestamp,
            "reporter_id": dispute_case.reporter_id
        }
        return extrinsic
    
    def resolve_dispute(self, dispute_id: str, resolution: str) -> bool:
        """Resolve a dispute with the given resolution"""
        if dispute_id in self.active_disputes:
            del self.active_disputes[dispute_id]
            return True
        return False
    
    def get_active_disputes(self) -> List[DisputeCase]:
        """Get all active disputes"""
        return list(self.active_disputes.values())
    
    def get_disputes_by_validator(self, validator_id: str) -> List[DisputeCase]:
        """Get all disputes involving a specific validator"""
        disputes = []
        for dispute in self.active_disputes.values():
            if dispute.offender_id == validator_id:
                disputes.append(dispute)
        return disputes
