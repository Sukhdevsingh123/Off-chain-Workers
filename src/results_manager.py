import sys
import os
import json
import time
from typing import Dict, Any, Optional

# Add the current directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class ResultsManager:
    """Manages structured results output for JAM off-chain workflow"""
    
    def __init__(self, base_dir: str = "results"):
        self.base_dir = base_dir
        self.ensure_base_dir()
    
    def ensure_base_dir(self):
        """Ensure the base results directory exists"""
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)
    
    def create_work_package_dir(self, work_digest: str) -> str:
        """Create a directory for a specific work package"""
        wp_dir = os.path.join(self.base_dir, work_digest)
        if not os.path.exists(wp_dir):
            os.makedirs(wp_dir)
        return wp_dir
    
    def save_manifest_result(self, work_digest: str, manifest_data: Dict[str, Any]) -> str:
        """Save manifest result to structured directory"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M1",
            "step": "manifest_generation",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": manifest_data,
            "status": "completed"
        }
        
        file_path = os.path.join(wp_dir, "manifest.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_guarantee_result(self, work_digest: str, guarantee_data: Dict[str, Any]) -> str:
        """Save guarantee extrinsic result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M1",
            "step": "guarantee_extrinsic",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": guarantee_data,
            "status": "completed"
        }
        
        file_path = os.path.join(wp_dir, "guarantee_extrinsic.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_availability_result(self, work_digest: str, availability_data: Dict[str, Any]) -> str:
        """Save availability assurance result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M2",
            "step": "availability_assurance",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": availability_data,
            "status": availability_data.get("status", "completed")
        }
        
        file_path = os.path.join(wp_dir, "availability_report.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_audit_result(self, work_digest: str, audit_data: Dict[str, Any]) -> str:
        """Save audit execution result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M2",
            "step": "audit_execution",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": audit_data,
            "status": audit_data.get("status", "completed")
        }
        
        file_path = os.path.join(wp_dir, "audit_result.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_judgment_result(self, work_digest: str, judgment_data: Dict[str, Any]) -> str:
        """Save judgment accumulation result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M2",
            "step": "judgment_accumulation",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": judgment_data,
            "status": judgment_data.get("status", "completed")
        }
        
        file_path = os.path.join(wp_dir, "judgment_result.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_dispute_result(self, work_digest: str, dispute_data: Dict[str, Any]) -> str:
        """Save dispute handling result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M2",
            "step": "dispute_handling",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": dispute_data,
            "status": dispute_data.get("status", "completed")
        }
        
        file_path = os.path.join(wp_dir, "dispute_result.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_beefy_result(self, work_digest: str, beefy_data: Dict[str, Any]) -> str:
        """Save Beefy signature result"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "phase": "M2",
            "step": "beefy_signature",
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "data": beefy_data,
            "status": beefy_data.get("status", "completed")
        }
        
        file_path = os.path.join(wp_dir, "beefy_signature.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def save_workflow_summary(self, work_digest: str, workflow_data: Dict[str, Any]) -> str:
        """Save complete workflow summary"""
        wp_dir = self.create_work_package_dir(work_digest)
        
        result = {
            "work_digest": work_digest,
            "timestamp": int(time.time()),
            "workflow_summary": workflow_data,
            "files_generated": [
                "manifest.json",
                "guarantee_extrinsic.json", 
                "availability_report.json",
                "audit_result.json",
                "judgment_result.json",
                "dispute_result.json",
                "beefy_signature.json"
            ]
        }
        
        file_path = os.path.join(wp_dir, "workflow_summary.json")
        with open(file_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        return file_path
    
    def get_work_package_results(self, work_digest: str) -> Dict[str, str]:
        """Get all result files for a work package"""
        wp_dir = os.path.join(self.base_dir, work_digest)
        if not os.path.exists(wp_dir):
            return {}
        
        files = {}
        for filename in [
            "manifest.json",
            "guarantee_extrinsic.json",
            "availability_report.json", 
            "audit_result.json",
            "judgment_result.json",
            "dispute_result.json",
            "beefy_signature.json",
            "workflow_summary.json"
        ]:
            file_path = os.path.join(wp_dir, filename)
            if os.path.exists(file_path):
                files[filename] = file_path
        
        return files
