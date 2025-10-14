"""
Audit Executor - Performs actual audit of work reports
Verifies PVM execution and produces judgment signatures
"""
import sys
import os
import hashlib
import json
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import nacl.signing
import nacl.encoding

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class AuditResult(Enum):
    VALID = "valid"
    INVALID = "invalid"
    INCONCLUSIVE = "inconclusive"

@dataclass
class AuditReport:
    """Audit report for a work report"""
    work_digest: str
    validator_id: str
    audit_result: AuditResult
    evidence: Dict
    signature: str
    timestamp: int
    execution_time_ms: int

@dataclass
class PreimageData:
    """Preimage data required for PVM execution"""
    preimage_id: str
    data: bytes
    hash: str

class PVMSimulator:
    """
    Simplified PVM (Polkadot Virtual Machine) simulator
    In production, this would interface with the actual PVM
    """
    
    def __init__(self):
        self.execution_cache: Dict[str, Dict] = {}
        
    def execute_work_item(self, work_item_data: bytes, preimages: List[PreimageData]) -> Dict:
        """
        Execute a work item and return results
        In production, this would run the actual PVM execution
        """
        # Simulate PVM execution
        execution_start = time.time()
        
        # Hash the work item data with preimages
        combined_data = work_item_data
        for preimage in preimages:
            combined_data += preimage.data
            
        # Simulate computation (in practice, this would be actual PVM execution)
        result_hash = hashlib.sha256(combined_data).hexdigest()
        
        # Simulate output data generation
        output_data = {
            "result_hash": result_hash,
            "execution_gas_used": len(work_item_data) * 1000,  # Simulated gas
            "output_size": len(combined_data),
            "execution_time_ms": int((time.time() - execution_start) * 1000)
        }
        
        return output_data
        
    def verify_execution_result(self, work_item_data: bytes, preimages: List[PreimageData], 
                              claimed_output: Dict) -> bool:
        """
        Verify that claimed output matches actual PVM execution
        """
        actual_output = self.execute_work_item(work_item_data, preimages)
        
        # Compare critical fields
        return (
            actual_output["result_hash"] == claimed_output.get("result_hash") and
            actual_output["output_size"] == claimed_output.get("output_size")
        )

class AuditExecutor:
    """
    Executes audits of work reports
    Verifies PVM execution and produces judgment signatures
    """
    
    def __init__(self, validator_id: str, signing_key: bytes):
        self.validator_id = validator_id
        self.signing_key = nacl.signing.SigningKey(signing_key)
        self.pvm = PVMSimulator()
        self.audit_reports: Dict[str, AuditReport] = {}
        
    def audit_work_report(self, work_digest: str, work_data: bytes, 
                         preimages: List[PreimageData], claimed_output: Dict) -> AuditReport:
        """
        Audit a work report by re-executing PVM and comparing results
        """
        audit_start = time.time()
        
        try:
            # Re-execute the work item
            verification_result = self.pvm.verify_execution_result(
                work_data, preimages, claimed_output
            )
            
            if verification_result:
                audit_result = AuditResult.VALID
                evidence = {
                    "verification_passed": True,
                    "recomputed_hash": self.pvm.execute_work_item(work_data, preimages)["result_hash"]
                }
            else:
                audit_result = AuditResult.INVALID
                evidence = {
                    "verification_failed": True,
                    "claimed_hash": claimed_output.get("result_hash"),
                    "actual_hash": self.pvm.execute_work_item(work_data, preimages)["result_hash"],
                    "mismatch_reason": "output_verification_failed"
                }
                
        except Exception as e:
            audit_result = AuditResult.INCONCLUSIVE
            evidence = {
                "execution_error": str(e),
                "error_type": "pvm_execution_failed"
            }
            
        execution_time_ms = int((time.time() - audit_start) * 1000)
        
        # Create audit report
        audit_report = AuditReport(
            work_digest=work_digest,
            validator_id=self.validator_id,
            audit_result=audit_result,
            evidence=evidence,
            signature="",  # Will be signed below
            timestamp=int(time.time()),
            execution_time_ms=execution_time_ms
        )
        
        # Sign the audit report
        audit_report.signature = self._sign_audit_report(audit_report)
        
        # Store report
        self.audit_reports[work_digest] = audit_report
        
        return audit_report
        
    def _sign_audit_report(self, audit_report: AuditReport) -> str:
        """Sign an audit report"""
        # Create signature payload
        payload = {
            "work_digest": audit_report.work_digest,
            "validator_id": audit_report.validator_id,
            "audit_result": audit_report.audit_result.value,
            "evidence": audit_report.evidence,
            "timestamp": audit_report.timestamp
        }
        
        # Convert to canonical JSON
        payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        payload_bytes = payload_json.encode('utf-8')
        
        # Sign with domain separation
        domain = b"jam_audit_judgment"
        to_sign = domain + payload_bytes
        
        signature = self.signing_key.sign(to_sign)
        return "0x" + signature.signature.hex()
        
    def verify_audit_signature(self, audit_report: AuditReport, public_key: bytes) -> bool:
        """Verify an audit report signature"""
        try:
            # Recreate payload
            payload = {
                "work_digest": audit_report.work_digest,
                "validator_id": audit_report.validator_id,
                "audit_result": audit_report.audit_result.value,
                "evidence": audit_report.evidence,
                "timestamp": audit_report.timestamp
            }
            
            payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
            payload_bytes = payload_json.encode('utf-8')
            
            # Verify signature
            domain = b"jam_audit_judgment"
            to_sign = domain + payload_bytes
            
            verifying_key = nacl.signing.VerifyKey(public_key)
            verifying_key.verify(to_sign, bytes.fromhex(audit_report.signature[2:]))
            
            return True
            
        except Exception as e:
            print(f"Audit signature verification failed: {e}")
            return False
            
    def get_audit_report(self, work_digest: str) -> Optional[AuditReport]:
        """Get audit report for a work digest"""
        return self.audit_reports.get(work_digest)
        
    def get_pending_audits(self) -> List[str]:
        """Get list of work digests that need auditing"""
        # In practice, this would query the availability manager
        # for work reports that are available but not yet audited
        return []
        
    def submit_judgment_extrinsic(self, audit_report: AuditReport) -> Dict:
        """
        Create judgment extrinsic for inclusion in block
        """
        return {
            "type": "EG",
            "extrinsic_type": "judgment",
            "payload": {
                "work_digest": audit_report.work_digest,
                "validator_id": audit_report.validator_id,
                "audit_result": audit_report.audit_result.value,
                "evidence": audit_report.evidence,
                "signature": audit_report.signature,
                "timestamp": audit_report.timestamp,
                "execution_time_ms": audit_report.execution_time_ms
            }
        }
        
    def cleanup_old_reports(self, max_age_seconds: int = 86400) -> None:
        """Remove old audit reports to save memory"""
        current_time = int(time.time())
        to_remove = []
        
        for work_digest, report in self.audit_reports.items():
            if current_time - report.timestamp > max_age_seconds:
                to_remove.append(work_digest)
                
        for work_digest in to_remove:
            del self.audit_reports[work_digest]
