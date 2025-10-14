"""
B - Assure Availability (EA extrinsic)
Availability Matrix for tracking validator availability commitments
"""
import hashlib
import json
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import time

@dataclass
class SegmentCommitment:
    """Individual segment commitment from a validator"""
    validator_id: str
    work_digest: str
    segment_index: int
    commitment_hash: str
    timestamp: int
    signature: str

@dataclass
class WorkReportAvailability:
    """Availability status for a work report"""
    work_digest: str
    core_index: int
    required_segments: int
    available_validators: Set[str] = field(default_factory=set)
    missing_segments: Set[int] = field(default_factory=set)
    availability_status: str = "pending"  # pending, available, unavailable
    availability_threshold: float = 2/3  # 2/3 of validators must mark available

class AvailabilityMatrix:
    """
    Tracks availability commitments from validators for work reports
    Maintains matrix: [work_report][validator] -> availability status
    """
    
    def __init__(self):
        self.work_reports: Dict[str, WorkReportAvailability] = {}
        self.segment_commitments: Dict[str, List[SegmentCommitment]] = defaultdict(list)
        self.validator_commitments: Dict[str, Dict[str, Set[int]]] = defaultdict(lambda: defaultdict(set))
        
    def add_work_report(self, work_digest: str, core_index: int, required_segments: int) -> None:
        """Register a new work report for availability tracking"""
        self.work_reports[work_digest] = WorkReportAvailability(
            work_digest=work_digest,
            core_index=core_index,
            required_segments=required_segments
        )
        
    def mark_segment_available(self, validator_id: str, work_digest: str, 
                              segment_index: int, commitment_hash: str, signature: str) -> bool:
        """
        Mark a segment as available by a validator
        Returns True if this triggers availability threshold for the work report
        """
        # Store segment commitment
        commitment = SegmentCommitment(
            validator_id=validator_id,
            work_digest=work_digest,
            segment_index=segment_index,
            commitment_hash=commitment_hash,
            timestamp=int(time.time()),
            signature=signature
        )
        
        self.segment_commitments[work_digest].append(commitment)
        self.validator_commitments[validator_id][work_digest].add(segment_index)
        
        # Update work report availability
        if work_digest in self.work_reports:
            wr = self.work_reports[work_digest]
            wr.available_validators.add(validator_id)
            
            # Check if we have enough validators (simplified threshold for demo)
            # In practice, this would use the actual validator set size
            min_validators_needed = 2  # Simplified: need at least 2 validators
            if len(wr.available_validators) >= min_validators_needed:
                wr.availability_status = "available"
                return True
                
        return False
        
    def get_availability_status(self, work_digest: str) -> Optional[str]:
        """Get availability status for a work report"""
        if work_digest in self.work_reports:
            return self.work_reports[work_digest].availability_status
        return None
        
    def get_available_segments(self, work_digest: str) -> List[int]:
        """Get list of available segment indices for a work report"""
        if work_digest not in self.work_reports:
            return []
            
        # Collect all segments marked as available by any validator
        available_segments = set()
        for validator_id, work_digests in self.validator_commitments.items():
            if work_digest in work_digests:
                available_segments.update(work_digests[work_digest])
                
        return sorted(list(available_segments))
        
    def generate_ea_extrinsic(self, work_digest: str) -> Optional[Dict]:
        """
        Generate EA (Availability) extrinsic when work report becomes available
        Returns extrinsic dict ready for block inclusion
        """
        if work_digest not in self.work_reports:
            return None
            
        wr = self.work_reports[work_digest]
        if wr.availability_status != "available":
            return None
            
        available_segments = self.get_available_segments(work_digest)
        
        # Build availability proof
        availability_proof = {
            "work_digest": work_digest,
            "core_index": wr.core_index,
            "available_segments": available_segments,
            "segment_commitments": [
                {
                    "validator_id": comm.validator_id,
                    "segment_index": comm.segment_index,
                    "commitment_hash": comm.commitment_hash,
                    "timestamp": comm.timestamp,
                    "signature": comm.signature
                }
                for comm in self.segment_commitments[work_digest]
            ],
            "availability_threshold_met": True,
            "timestamp": int(time.time())
        }
        
        return {
            "type": "EA",
            "extrinsic_type": "availability",
            "payload": availability_proof
        }
        
    def verify_segment_commitment(self, commitment: SegmentCommitment, 
                                expected_segment_hash: str) -> bool:
        """Verify a segment commitment matches expected hash"""
        return commitment.commitment_hash == expected_segment_hash
        
    def get_missing_segments(self, work_digest: str) -> Set[int]:
        """Get segments that are still missing for a work report"""
        if work_digest not in self.work_reports:
            return set()
            
        wr = self.work_reports[work_digest]
        available_segments = self.get_available_segments(work_digest)
        
        required_segments = set(range(wr.required_segments))
        missing = required_segments - set(available_segments)
        
        return missing
        
    def cleanup_old_commitments(self, max_age_seconds: int = 3600) -> None:
        """Remove old commitments to prevent memory bloat"""
        current_time = int(time.time())
        
        for work_digest in list(self.segment_commitments.keys()):
            self.segment_commitments[work_digest] = [
                comm for comm in self.segment_commitments[work_digest]
                if current_time - comm.timestamp < max_age_seconds
            ]
            
            # Remove empty entries
            if not self.segment_commitments[work_digest]:
                del self.segment_commitments[work_digest]
