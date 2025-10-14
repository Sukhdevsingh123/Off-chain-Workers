"""
VRF (Verifiable Random Function) for deterministic audit selection
Ensures validators are deterministically assigned to audit specific work reports
"""
import hashlib
import hmac
from typing import Tuple, List
from dataclasses import dataclass
import time

@dataclass
class VRFProof:
    """VRF proof for audit selection"""
    validator_id: str
    work_digest: str
    block_hash: str
    vrf_output: bytes
    proof: bytes
    timestamp: int

class VRF:
    """
    Simplified VRF implementation for audit selection
    In production, use a proper VRF like ECVRF or RANDAO
    """
    
    def __init__(self, validator_id: str, private_key: bytes):
        self.validator_id = validator_id
        self.private_key = private_key
        
    def generate_vrf(self, work_digest: str, block_hash: str) -> VRFProof:
        """
        Generate VRF proof for audit selection
        Returns proof that can be verified by other validators
        """
        # Create input for VRF
        input_data = f"{work_digest}:{block_hash}:{self.validator_id}".encode()
        
        # Generate VRF output using HMAC-SHA256 (simplified)
        vrf_output = hmac.new(self.private_key, input_data, hashlib.sha256).digest()
        
        # Generate proof (simplified - in real implementation, this would be a proper VRF proof)
        proof_data = f"{input_data.hex()}:{vrf_output.hex()}:{int(time.time())}".encode()
        proof = hmac.new(self.private_key, proof_data, hashlib.sha256).digest()
        
        return VRFProof(
            validator_id=self.validator_id,
            work_digest=work_digest,
            block_hash=block_hash,
            vrf_output=vrf_output,
            proof=proof,
            timestamp=int(time.time())
        )
        
    def verify_vrf(self, vrf_proof: VRFProof, public_key: bytes) -> bool:
        """
        Verify VRF proof from another validator
        In production, this would verify the actual VRF proof
        """
        # Recreate expected input
        input_data = f"{vrf_proof.work_digest}:{vrf_proof.block_hash}:{vrf_proof.validator_id}".encode()
        
        # Verify VRF output
        expected_output = hmac.new(self.private_key, input_data, hashlib.sha256).digest()
        if expected_output != vrf_proof.vrf_output:
            return False
            
        # Verify proof
        proof_data = f"{input_data.hex()}:{vrf_proof.vrf_output.hex()}:{vrf_proof.timestamp}".encode()
        expected_proof = hmac.new(self.private_key, proof_data, hashlib.sha256).digest()
        
        return expected_proof == vrf_proof.proof
        
    def select_audit_assignments(self, available_work_reports: List[str], 
                               validator_set_size: int, audit_threshold: float = 0.1) -> List[str]:
        """
        Determine which work reports this validator should audit
        Uses VRF to deterministically select assignments
        """
        assignments = []
        
        for work_digest in available_work_reports:
            # Use VRF to determine if this validator should audit this work report
            block_hash = "latest"  # In practice, use actual block hash
            vrf_proof = self.generate_vrf(work_digest, block_hash)
            
            # Convert VRF output to selection probability
            vrf_int = int.from_bytes(vrf_proof.vrf_output[:4], 'big')
            selection_probability = vrf_int / (2**32)
            
            # Select if probability is below threshold
            if selection_probability < audit_threshold:
                assignments.append(work_digest)
                
        return assignments
        
    def get_audit_priority(self, work_digest: str, block_hash: str) -> float:
        """
        Get audit priority for a work report
        Lower values = higher priority
        """
        vrf_proof = self.generate_vrf(work_digest, block_hash)
        vrf_int = int.from_bytes(vrf_proof.vrf_output[:4], 'big')
        return vrf_int / (2**32)

class AuditScheduler:
    """
    Schedules audit assignments for validators
    Ensures fair distribution of audit workload
    """
    
    def __init__(self, validator_id: str, private_key: bytes):
        self.vrf = VRF(validator_id, private_key)
        self.audit_queue: List[Tuple[str, float]] = []  # (work_digest, priority)
        self.audit_history: List[str] = []  # Previously audited work reports
        
    def schedule_audits(self, available_work_reports: List[str], 
                       max_audits_per_slot: int = 5) -> List[str]:
        """
        Schedule audits for the current slot
        Returns list of work reports to audit
        """
        # Get VRF-based assignments
        assignments = self.vrf.select_audit_assignments(available_work_reports)
        
        # Calculate priorities
        priorities = []
        for work_digest in assignments:
            if work_digest not in self.audit_history:  # Avoid re-auditing
                priority = self.vrf.get_audit_priority(work_digest, "latest")
                priorities.append((work_digest, priority))
                
        # Sort by priority and take top N
        priorities.sort(key=lambda x: x[1])
        selected = [work_digest for work_digest, _ in priorities[:max_audits_per_slot]]
        
        # Add to audit history
        self.audit_history.extend(selected)
        
        return selected
        
    def should_audit(self, work_digest: str, block_hash: str) -> bool:
        """
        Check if this validator should audit a specific work report
        """
        assignments = self.vrf.select_audit_assignments([work_digest])
        return work_digest in assignments
        
    def get_audit_deadline(self, work_digest: str) -> int:
        """
        Get deadline for completing audit
        Returns timestamp when audit must be completed
        """
        # In practice, this would be based on block timing
        return int(time.time()) + 3600  # 1 hour from now
        
    def cleanup_old_history(self, max_history: int = 1000) -> None:
        """Remove old audit history to prevent memory bloat"""
        if len(self.audit_history) > max_history:
            self.audit_history = self.audit_history[-max_history:]

