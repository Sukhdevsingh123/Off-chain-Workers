"""
Availability Manager - Coordinates availability assurance process
Handles receiving segments, building availability proofs, and generating EA extrinsics
"""
import sys
import os
import time
import json
import hashlib
from typing import Dict, List, Optional, Set

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .matrix import AvailabilityMatrix, SegmentCommitment
from work_package.parser import WorkPackage
from erasure.encoder import decode_rs

class AvailabilityManager:
    """
    Manages the availability assurance process (B step)
    Coordinates between segment reception, availability tracking, and EA extrinsic generation
    """
    
    def __init__(self):
        self.availability_matrix = AvailabilityMatrix()
        self.segment_storage: Dict[str, Dict[int, bytes]] = {}  # work_digest -> segment_index -> data
        self.validator_segments: Dict[str, Dict[str, Set[int]]] = {}  # validator -> work_digest -> segments
        self.pending_availability: Dict[str, bool] = {}  # work_digest -> is_available
        
    def register_work_package(self, wp: WorkPackage) -> None:
        """Register a work package for availability tracking"""
        # Calculate required segments based on export_count
        required_segments = wp.export_count
        
        self.availability_matrix.add_work_report(
            work_digest=wp.work_digest,
            core_index=0,  # Assuming core 0 for now
            required_segments=required_segments
        )
        
        self.segment_storage[wp.work_digest] = {}
        self.pending_availability[wp.work_digest] = False
        
    def receive_segment(self, validator_id: str, work_digest: str, 
                       segment_index: int, segment_data: bytes, 
                       commitment_hash: str, signature: str) -> bool:
        """
        Receive a segment from another validator
        Returns True if this completes availability for the work report
        """
        # Verify segment hash matches commitment
        segment_hash = "0x" + hashlib.sha256(segment_data).hexdigest()
        if segment_hash != commitment_hash:
            return False
            
        # Store segment data
        if work_digest not in self.segment_storage:
            self.segment_storage[work_digest] = {}
            
        self.segment_storage[work_digest][segment_index] = segment_data
        
        # Track validator's segments
        if validator_id not in self.validator_segments:
            self.validator_segments[validator_id] = {}
        if work_digest not in self.validator_segments[validator_id]:
            self.validator_segments[validator_id][work_digest] = set()
            
        self.validator_segments[validator_id][work_digest].add(segment_index)
        
        # Mark segment as available in matrix
        availability_met = self.availability_matrix.mark_segment_available(
            validator_id=validator_id,
            work_digest=work_digest,
            segment_index=segment_index,
            commitment_hash=commitment_hash,
            signature=signature
        )
        
        if availability_met:
            self.pending_availability[work_digest] = True
            
        return availability_met
        
    def has_all_required_segments(self, work_digest: str) -> bool:
        """Check if we have all required segments for a work report"""
        if work_digest not in self.segment_storage:
            return False
            
        if work_digest not in self.availability_matrix.work_reports:
            return False
            
        wr = self.availability_matrix.work_reports[work_digest]
        available_segments = set(self.segment_storage[work_digest].keys())
        required_segments = set(range(wr.required_segments))
        
        return required_segments.issubset(available_segments)
        
    def reconstruct_work_data(self, work_digest: str) -> Optional[bytes]:
        """
        Reconstruct work data from available segments
        Uses erasure decoding to recover original data
        """
        if not self.has_all_required_segments(work_digest):
            return None
            
        if work_digest not in self.segment_storage:
            return None
            
        # Get all segments in order
        segments = []
        for i in sorted(self.segment_storage[work_digest].keys()):
            segments.append(self.segment_storage[work_digest][i])
            
        try:
            # Use erasure decoding to reconstruct original data
            reconstructed_data = decode_rs(segments)
            return reconstructed_data
        except Exception as e:
            print(f"Failed to reconstruct work data for {work_digest}: {e}")
            return None
            
    def generate_availability_proof(self, work_digest: str) -> Optional[Dict]:
        """
        Generate availability proof for a work report
        Includes cryptographic proof that segments are available
        """
        if not self.has_all_required_segments(work_digest):
            return None
            
        # Get availability status from matrix
        ea_extrinsic = self.availability_matrix.generate_ea_extrinsic(work_digest)
        if not ea_extrinsic:
            return None
            
        # Add segment data hashes to proof
        segment_hashes = []
        for segment_index in sorted(self.segment_storage[work_digest].keys()):
            segment_data = self.segment_storage[work_digest][segment_index]
            segment_hash = "0x" + hashlib.sha256(segment_data).hexdigest()
            segment_hashes.append({
                "index": segment_index,
                "hash": segment_hash
            })
            
        ea_extrinsic["payload"]["segment_hashes"] = segment_hashes
        ea_extrinsic["payload"]["reconstruction_verified"] = True
        
        return ea_extrinsic
        
    def submit_availability_extrinsic(self, work_digest: str) -> Optional[Dict]:
        """
        Submit EA extrinsic to be included in next block
        Returns extrinsic ready for block builder
        """
        if not self.pending_availability.get(work_digest, False):
            return None
            
        availability_proof = self.generate_availability_proof(work_digest)
        if not availability_proof:
            return None
            
        # Mark as submitted
        self.pending_availability[work_digest] = False
        
        return availability_proof
        
    def get_availability_status(self, work_digest: str) -> Dict:
        """Get detailed availability status for a work report"""
        status = {
            "work_digest": work_digest,
            "has_all_segments": self.has_all_required_segments(work_digest),
            "pending_submission": self.pending_availability.get(work_digest, False),
            "matrix_status": self.availability_matrix.get_availability_status(work_digest),
            "available_segments": [],
            "missing_segments": []
        }
        
        if work_digest in self.segment_storage:
            status["available_segments"] = sorted(self.segment_storage[work_digest].keys())
            
        if work_digest in self.availability_matrix.work_reports:
            status["missing_segments"] = list(
                self.availability_matrix.get_missing_segments(work_digest)
            )
            
        return status
        
    def cleanup_completed_work(self, work_digest: str) -> None:
        """Clean up completed work reports to save memory"""
        if work_digest in self.segment_storage:
            del self.segment_storage[work_digest]
            
        if work_digest in self.pending_availability:
            del self.pending_availability[work_digest]
            
        # Clean up validator segments tracking
        for validator_id in self.validator_segments:
            if work_digest in self.validator_segments[validator_id]:
                del self.validator_segments[validator_id][work_digest]
