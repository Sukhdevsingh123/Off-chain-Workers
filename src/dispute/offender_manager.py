"""
Offender Manager - Tracks and manages validator offenses
Handles penalty application, slashing, and epoch boundary processing
"""
import sys
import os
import time
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class OffenseType(Enum):
    EQUIVOCATION = "equivocation"
    INVALID_REPORT = "invalid_report"
    AVAILABILITY_VIOLATION = "availability_violation"
    DOUBLE_SIGNING = "double_signing"
    AUDIT_MISBEHAVIOR = "audit_misbehavior"

class PenaltyType(Enum):
    SLASH = "slash"
    BAN = "ban"
    WARNING = "warning"
    REDUCE_STAKE = "reduce_stake"

@dataclass
class Offense:
    """Record of a validator offense"""
    offense_id: str
    validator_id: str
    offense_type: OffenseType
    timestamp: int
    block_hash: Optional[str] = None
    slot_number: Optional[int] = None
    evidence: Dict = field(default_factory=dict)
    penalty_applied: Optional[PenaltyType] = None
    resolved: bool = False

@dataclass
class ValidatorRecord:
    """Record of a validator's offense history"""
    validator_id: str
    total_offenses: int = 0
    offense_types: Dict[OffenseType, int] = field(default_factory=lambda: defaultdict(int))
    penalties_applied: List[PenaltyType] = field(default_factory=list)
    is_banned: bool = False
    stake_reduction: float = 0.0
    last_offense_timestamp: Optional[int] = None

class OffenderManager:
    """
    Manages validator offenses and applies appropriate penalties
    Tracks offense history and determines penalty severity
    """
    
    def __init__(self):
        self.offenses: Dict[str, Offense] = {}
        self.validator_records: Dict[str, ValidatorRecord] = {}
        self.banned_validators: Set[str] = set()
        self.slashing_queue: List[str] = []  # Offense IDs to be slashed
        self.epoch_offenses: Dict[int, List[str]] = defaultdict(list)  # epoch -> offense IDs
        
    def record_offense(self, offense_type: OffenseType, validator_id: str, 
                      evidence: Dict, block_hash: Optional[str] = None, 
                      slot_number: Optional[int] = None) -> str:
        """
        Record a new offense by a validator
        Returns offense ID
        """
        offense_id = self._generate_offense_id(validator_id, offense_type)
        current_epoch = self._get_current_epoch()
        
        offense = Offense(
            offense_id=offense_id,
            validator_id=validator_id,
            offense_type=offense_type,
            timestamp=int(time.time()),
            block_hash=block_hash,
            slot_number=slot_number,
            evidence=evidence
        )
        
        self.offenses[offense_id] = offense
        self.epoch_offenses[current_epoch].append(offense_id)
        
        # Update validator record
        if validator_id not in self.validator_records:
            self.validator_records[validator_id] = ValidatorRecord(validator_id=validator_id)
            
        validator_record = self.validator_records[validator_id]
        validator_record.total_offenses += 1
        validator_record.offense_types[offense_type] += 1
        validator_record.last_offense_timestamp = int(time.time())
        
        # Determine penalty
        penalty = self._determine_penalty(validator_record, offense_type)
        if penalty:
            self._apply_penalty(validator_id, penalty, offense_id)
            
        return offense_id
        
    def _generate_offense_id(self, validator_id: str, offense_type: OffenseType) -> str:
        """Generate unique offense ID"""
        timestamp = int(time.time())
        return f"offense_{offense_type.value}_{validator_id}_{timestamp}"
        
    def _get_current_epoch(self) -> int:
        """Get current epoch number"""
        # In practice, this would get the actual epoch from block data
        return int(time.time()) // 3600  # Simplified: 1 hour epochs
        
    def _determine_penalty(self, validator_record: ValidatorRecord, 
                          offense_type: OffenseType) -> Optional[PenaltyType]:
        """
        Determine appropriate penalty based on offense type and history
        """
        # First offense - warning
        if validator_record.total_offenses == 1:
            return PenaltyType.WARNING
            
        # Multiple offenses of same type
        if validator_record.offense_types[offense_type] >= 2:
            if offense_type == OffenseType.EQUIVOCATION:
                return PenaltyType.SLASH
            elif offense_type == OffenseType.INVALID_REPORT:
                return PenaltyType.REDUCE_STAKE
            else:
                return PenaltyType.WARNING
                
        # Total offenses threshold
        if validator_record.total_offenses >= 5:
            return PenaltyType.BAN
            
        # Severe offenses
        if offense_type in [OffenseType.EQUIVOCATION, OffenseType.DOUBLE_SIGNING]:
            if validator_record.total_offenses >= 2:
                return PenaltyType.SLASH
                
        return None
        
    def _apply_penalty(self, validator_id: str, penalty_type: PenaltyType, offense_id: str) -> None:
        """Apply penalty to validator"""
        validator_record = self.validator_records[validator_id]
        
        if penalty_type == PenaltyType.SLASH:
            # Add to slashing queue
            self.slashing_queue.append(offense_id)
            validator_record.penalties_applied.append(penalty_type)
            
        elif penalty_type == PenaltyType.BAN:
            # Ban validator
            self.banned_validators.add(validator_id)
            validator_record.is_banned = True
            validator_record.penalties_applied.append(penalty_type)
            
        elif penalty_type == PenaltyType.REDUCE_STAKE:
            # Reduce stake (percentage)
            stake_reduction = min(0.1 * (validator_record.total_offenses - 1), 0.5)  # Max 50%
            validator_record.stake_reduction += stake_reduction
            validator_record.penalties_applied.append(penalty_type)
            
        elif penalty_type == PenaltyType.WARNING:
            validator_record.penalties_applied.append(penalty_type)
            
        # Mark offense as having penalty applied
        if offense_id in self.offenses:
            self.offenses[offense_id].penalty_applied = penalty_type
            
    def process_epoch_boundary(self, epoch_number: int) -> Dict:
        """
        Process epoch boundary - apply slashing and clean up old offenses
        Returns summary of epoch boundary processing
        """
        summary = {
            "epoch": epoch_number,
            "slashed_offenses": [],
            "banned_validators": [],
            "processed_offenses": 0
        }
        
        # Process slashing queue
        for offense_id in self.slashing_queue:
            if offense_id in self.offenses:
                offense = self.offenses[offense_id]
                summary["slashed_offenses"].append({
                    "offense_id": offense_id,
                    "validator_id": offense.validator_id,
                    "offense_type": offense.offense_type.value
                })
                offense.resolved = True
                
        self.slashing_queue.clear()
        
        # Process banned validators
        summary["banned_validators"] = list(self.banned_validators)
        
        # Clean up old offenses (keep last 10 epochs)
        current_epoch = self._get_current_epoch()
        epochs_to_remove = []
        
        for epoch in self.epoch_offenses:
            if epoch < current_epoch - 10:
                epochs_to_remove.append(epoch)
                
        for epoch in epochs_to_remove:
            for offense_id in self.epoch_offenses[epoch]:
                if offense_id in self.offenses:
                    del self.offenses[offense_id]
            del self.epoch_offenses[epoch]
            
        summary["processed_offenses"] = len(summary["slashed_offenses"])
        
        return summary
        
    def create_ho_marker(self, epoch_number: int) -> Dict:
        """
        Create HO (Historic Offenders) marker for epoch boundary
        Contains list of offenders for the epoch
        """
        epoch_offense_ids = self.epoch_offenses.get(epoch_number, [])
        epoch_offenders = []
        
        for offense_id in epoch_offense_ids:
            if offense_id in self.offenses:
                offense = self.offenses[offense_id]
                epoch_offenders.append({
                    "offense_id": offense_id,
                    "validator_id": offense.validator_id,
                    "offense_type": offense.offense_type.value,
                    "penalty_applied": offense.penalty_applied.value if offense.penalty_applied else None,
                    "timestamp": offense.timestamp
                })
                
        return {
            "type": "HO",
            "extrinsic_type": "historic_offenders",
            "epoch": epoch_number,
            "offenders": epoch_offenders,
            "total_offenses": len(epoch_offenders)
        }
        
    def get_validator_status(self, validator_id: str) -> Optional[Dict]:
        """Get status of a validator including offense history"""
        if validator_id not in self.validator_records:
            return None
            
        record = self.validator_records[validator_id]
        
        return {
            "validator_id": validator_id,
            "total_offenses": record.total_offenses,
            "offense_types": {k.value: v for k, v in record.offense_types.items()},
            "penalties_applied": [p.value for p in record.penalties_applied],
            "is_banned": record.is_banned,
            "stake_reduction": record.stake_reduction,
            "last_offense_timestamp": record.last_offense_timestamp
        }
        
    def is_validator_banned(self, validator_id: str) -> bool:
        """Check if validator is currently banned"""
        return validator_id in self.banned_validators
        
    def get_pending_slashes(self) -> List[str]:
        """Get list of pending slashing offenses"""
        return self.slashing_queue.copy()
        
    def resolve_offense(self, offense_id: str) -> bool:
        """Mark an offense as resolved"""
        if offense_id in self.offenses:
            self.offenses[offense_id].resolved = True
            return True
        return False
        
    def get_epoch_offenses(self, epoch_number: int) -> List[Offense]:
        """Get all offenses for a specific epoch"""
        offense_ids = self.epoch_offenses.get(epoch_number, [])
        return [self.offenses[oid] for oid in offense_ids if oid in self.offenses]
