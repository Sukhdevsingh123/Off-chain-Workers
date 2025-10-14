"""
Judgment Accumulator - Aggregates audit signatures and creates final judgments
Handles signature collection, validation, and threshold-based decision making
"""
import sys
import os
import json
import hashlib
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict, Counter
from enum import Enum
import time

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class JudgmentStatus(Enum):
    PENDING = "pending"
    VALID = "valid"
    INVALID = "invalid"
    INCONCLUSIVE = "inconclusive"

@dataclass
class IndividualJudgment:
    """Individual judgment from a validator"""
    validator_id: str
    work_digest: str
    audit_result: str
    signature: str
    timestamp: int
    evidence: Dict = field(default_factory=dict)

@dataclass
class AccumulatedJudgment:
    """Accumulated judgment for a work report"""
    work_digest: str
    judgment_status: JudgmentStatus
    valid_signatures: List[IndividualJudgment] = field(default_factory=list)
    invalid_signatures: List[IndividualJudgment] = field(default_factory=list)
    inconclusive_signatures: List[IndividualJudgment] = field(default_factory=list)
    final_decision: Optional[str] = None
    threshold_met: bool = False
    aggregated_signature: Optional[str] = None
    timestamp: int = field(default_factory=lambda: int(time.time()))

class JudgmentAccumulator:
    """
    Accumulates individual audit judgments and creates final decisions
    Uses 2/3 threshold for consensus on work report validity
    """
    
    def __init__(self, threshold_ratio: float = 2/3):
        self.threshold_ratio = threshold_ratio
        self.judgments: Dict[str, AccumulatedJudgment] = {}
        self.validator_public_keys: Dict[str, bytes] = {}
        
    def register_validator(self, validator_id: str, public_key: bytes) -> None:
        """Register a validator's public key for signature verification"""
        self.validator_public_keys[validator_id] = public_key
        
    def add_judgment(self, judgment: IndividualJudgment) -> bool:
        """
        Add an individual judgment to the accumulator
        Returns True if this triggers a final decision
        """
        work_digest = judgment.work_digest
        
        # Initialize accumulated judgment if not exists
        if work_digest not in self.judgments:
            self.judgments[work_digest] = AccumulatedJudgment(
                work_digest=work_digest,
                judgment_status=JudgmentStatus.PENDING
            )
            
        acc_judgment = self.judgments[work_digest]
        
        # Add judgment to appropriate category
        if judgment.audit_result == "valid":
            acc_judgment.valid_signatures.append(judgment)
        elif judgment.audit_result == "invalid":
            acc_judgment.invalid_signatures.append(judgment)
        else:
            acc_judgment.inconclusive_signatures.append(judgment)
            
        # Check if threshold is met
        return self._check_threshold(acc_judgment)
        
    def _check_threshold(self, acc_judgment: AccumulatedJudgment) -> bool:
        """Check if judgment threshold is met for final decision"""
        total_validators = len(self.validator_public_keys)
        if total_validators == 0:
            return False
            
        valid_count = len(acc_judgment.valid_signatures)
        invalid_count = len(acc_judgment.invalid_signatures)
        
        # Check for 2/3 majority
        threshold = int(self.threshold_ratio * total_validators)
        
        if valid_count >= threshold:
            acc_judgment.final_decision = "valid"
            acc_judgment.judgment_status = JudgmentStatus.VALID
            acc_judgment.threshold_met = True
            return True
            
        elif invalid_count >= threshold:
            acc_judgment.final_decision = "invalid"
            acc_judgment.judgment_status = JudgmentStatus.INVALID
            acc_judgment.threshold_met = True
            return True
            
        # Check if we have enough inconclusive judgments to mark as inconclusive
        inconclusive_count = len(acc_judgment.inconclusive_signatures)
        if inconclusive_count >= threshold:
            acc_judgment.final_decision = "inconclusive"
            acc_judgment.judgment_status = JudgmentStatus.INCONCLUSIVE
            acc_judgment.threshold_met = True
            return True
            
        return False
        
    def get_judgment_status(self, work_digest: str) -> Optional[JudgmentStatus]:
        """Get current judgment status for a work report"""
        if work_digest in self.judgments:
            return self.judgments[work_digest].judgment_status
        return None
        
    def get_final_decision(self, work_digest: str) -> Optional[str]:
        """Get final decision for a work report"""
        if work_digest in self.judgments:
            return self.judgments[work_digest].final_decision
        return None
        
    def create_judgment_extrinsic(self, work_digest: str) -> Optional[Dict]:
        """
        Create judgment extrinsic for inclusion in block
        Only called when threshold is met
        """
        if work_digest not in self.judgments:
            return None
            
        acc_judgment = self.judgments[work_digest]
        if not acc_judgment.threshold_met:
            return None
            
        # Aggregate signatures (simplified - in practice would use proper aggregation)
        aggregated_signature = self._aggregate_signatures(acc_judgment)
        
        judgment_extrinsic = {
            "type": "EG",
            "extrinsic_type": "accumulated_judgment",
            "payload": {
                "work_digest": work_digest,
                "final_decision": acc_judgment.final_decision,
                "judgment_status": acc_judgment.judgment_status.value,
                "valid_signatures_count": len(acc_judgment.valid_signatures),
                "invalid_signatures_count": len(acc_judgment.invalid_signatures),
                "inconclusive_signatures_count": len(acc_judgment.inconclusive_signatures),
                "aggregated_signature": aggregated_signature,
                "threshold_met": acc_judgment.threshold_met,
                "total_validators": len(self.validator_public_keys),
                "timestamp": acc_judgment.timestamp,
                "evidence": self._compile_evidence(acc_judgment)
            }
        }
        
        return judgment_extrinsic
        
    def _aggregate_signatures(self, acc_judgment: AccumulatedJudgment) -> str:
        """
        Aggregate signatures from validators
        In practice, this would use proper signature aggregation schemes
        """
        # Collect all relevant signatures
        all_signatures = []
        all_signatures.extend(acc_judgment.valid_signatures)
        all_signatures.extend(acc_judgment.invalid_signatures)
        all_signatures.extend(acc_judgment.inconclusive_signatures)
        
        # Create aggregated signature (simplified)
        signature_data = []
        for judgment in all_signatures:
            signature_data.append(f"{judgment.validator_id}:{judgment.signature}")
            
        aggregated_data = "|".join(signature_data)
        aggregated_hash = hashlib.sha256(aggregated_data.encode()).hexdigest()
        
        return f"0x{aggregated_hash}"
        
    def _compile_evidence(self, acc_judgment: AccumulatedJudgment) -> Dict:
        """Compile evidence from all judgments"""
        evidence = {
            "valid_evidence": [],
            "invalid_evidence": [],
            "inconclusive_evidence": []
        }
        
        for judgment in acc_judgment.valid_signatures:
            evidence["valid_evidence"].append({
                "validator_id": judgment.validator_id,
                "evidence": judgment.evidence,
                "timestamp": judgment.timestamp
            })
            
        for judgment in acc_judgment.invalid_signatures:
            evidence["invalid_evidence"].append({
                "validator_id": judgment.validator_id,
                "evidence": judgment.evidence,
                "timestamp": judgment.timestamp
            })
            
        for judgment in acc_judgment.inconclusive_signatures:
            evidence["inconclusive_evidence"].append({
                "validator_id": judgment.validator_id,
                "evidence": judgment.evidence,
                "timestamp": judgment.timestamp
            })
            
        return evidence
        
    def verify_judgment_signature(self, judgment: IndividualJudgment) -> bool:
        """
        Verify an individual judgment signature
        """
        if judgment.validator_id not in self.validator_public_keys:
            return False
            
        # In practice, this would verify the actual signature
        # For now, we'll do a basic validation
        try:
            # Check signature format
            if not judgment.signature.startswith("0x"):
                return False
                
            # Check signature length (simplified)
            if len(judgment.signature) != 130:  # 64 bytes hex + 0x
                return False
                
            return True
            
        except Exception:
            return False
            
    def get_judgment_summary(self, work_digest: str) -> Optional[Dict]:
        """Get summary of judgments for a work report"""
        if work_digest not in self.judgments:
            return None
            
        acc_judgment = self.judgments[work_digest]
        
        return {
            "work_digest": work_digest,
            "judgment_status": acc_judgment.judgment_status.value,
            "final_decision": acc_judgment.final_decision,
            "threshold_met": acc_judgment.threshold_met,
            "valid_signatures": len(acc_judgment.valid_signatures),
            "invalid_signatures": len(acc_judgment.invalid_signatures),
            "inconclusive_signatures": len(acc_judgment.inconclusive_signatures),
            "total_validators": len(self.validator_public_keys),
            "threshold_required": int(self.threshold_ratio * len(self.validator_public_keys))
        }
        
    def cleanup_completed_judgments(self, work_digest: str) -> None:
        """Clean up completed judgments to save memory"""
        if work_digest in self.judgments:
            del self.judgments[work_digest]
            
    def get_pending_judgments(self) -> List[str]:
        """Get list of work digests with pending judgments"""
        pending = []
        for work_digest, acc_judgment in self.judgments.items():
            if acc_judgment.judgment_status == JudgmentStatus.PENDING:
                pending.append(work_digest)
        return pending
        
    def get_ready_judgments(self) -> List[str]:
        """Get list of work digests with ready judgments (threshold met)"""
        ready = []
        for work_digest, acc_judgment in self.judgments.items():
            if acc_judgment.threshold_met:
                ready.append(work_digest)
        return ready
