"""
Beefy Signer - Generates and manages BLS signatures for finalized blocks
Handles MMR root computation and signature distribution for cross-chain finality
"""
import sys
import os
import hashlib
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json

# Add the parent directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class SignatureStatus(Enum):
    PENDING = "pending"
    SIGNED = "signed"
    DISTRIBUTED = "distributed"
    AGGREGATED = "aggregated"

@dataclass
class MMRNode:
    """MMR (Merkle Mountain Range) node"""
    index: int
    hash: str
    size: int
    parent: Optional[int] = None
    left_child: Optional[int] = None
    right_child: Optional[int] = None

@dataclass
class BeefySignature:
    """Beefy signature for a finalized block"""
    block_hash: str
    block_number: int
    mmr_root: str
    validator_id: str
    signature: str
    status: SignatureStatus
    timestamp: int
    epoch: int

class MMRBuilder:
    """
    Builds MMR (Merkle Mountain Range) for block headers
    Used to compute root that gets signed by Beefy
    """
    
    def __init__(self):
        self.nodes: List[MMRNode] = []
        self.peaks: List[int] = []  # Indices of peak nodes
        
    def add_block(self, block_hash: str, block_number: int) -> str:
        """
        Add a block to the MMR and return the new root
        """
        # Create new leaf node
        leaf_node = MMRNode(
            index=len(self.nodes),
            hash=block_hash,
            size=1
        )
        self.nodes.append(leaf_node)
        
        # Update peaks and compute new root
        self._update_peaks()
        return self._compute_root()
        
    def _update_peaks(self) -> None:
        """Update the peaks after adding a new leaf"""
        new_peaks = []
        current_index = len(self.nodes) - 1
        
        # Start from the new leaf and work up
        while current_index is not None:
            node = self.nodes[current_index]
            
            # Check if this node is a peak
            if self._is_peak(node.index):
                new_peaks.append(node.index)
                
            # Move to parent
            current_index = self._get_parent_index(node.index)
            
        self.peaks = new_peaks
        
    def _is_peak(self, node_index: int) -> bool:
        """Check if a node is a peak in the MMR"""
        if node_index >= len(self.nodes):
            return False
            
        node = self.nodes[node_index]
        
        # Leaf nodes are peaks if they don't have a right sibling
        if node.size == 1:
            return True
            
        # Internal nodes are peaks if they don't have a right child
        return node.right_child is None
        
    def _get_parent_index(self, node_index: int) -> Optional[int]:
        """Get the parent index of a node"""
        if node_index >= len(self.nodes):
            return None
            
        # For leaves, find the parent by looking at the tree structure
        # This is a simplified implementation
        if node_index == 0:
            return None
            
        # In a proper MMR, this would compute the actual parent
        # For now, we'll use a simple approach
        return None
        
    def _compute_root(self) -> str:
        """Compute the MMR root from the peaks"""
        if not self.peaks:
            return "0x" + "00" * 32
            
        if len(self.peaks) == 1:
            return self.nodes[self.peaks[0]].hash
            
        # Combine all peaks to get the root
        peak_hashes = [self.nodes[i].hash for i in self.peaks]
        root_data = "".join(peak_hashes)
        root_hash = hashlib.sha256(root_data.encode()).hexdigest()
        
        return f"0x{root_hash}"
        
    def get_proof(self, block_number: int) -> List[str]:
        """
        Get Merkle proof for a specific block
        Returns list of hashes needed to verify the block
        """
        # Simplified proof generation
        # In practice, this would generate the actual MMR proof
        proof = []
        
        for i, node in enumerate(self.nodes):
            if i < block_number:
                proof.append(node.hash)
                
        return proof

class BeefySigner:
    """
    Signs finalized blocks with BLS signatures for cross-chain finality
    """
    
    def __init__(self, validator_id: str, private_key: bytes):
        self.validator_id = validator_id
        self.private_key = private_key
        self.mmr_builder = MMRBuilder()
        self.signatures: Dict[str, BeefySignature] = {}
        self.finalized_blocks: List[Tuple[str, int]] = []  # (block_hash, block_number)
        
    def finalize_block(self, block_hash: str, block_number: int) -> BeefySignature:
        """
        Finalize a block and create Beefy signature
        """
        # Add block to MMR
        mmr_root = self.mmr_builder.add_block(block_hash, block_number)
        
        # Create signature payload
        signature_payload = self._create_signature_payload(block_hash, block_number, mmr_root)
        
        # Sign with BLS (simplified - in practice would use actual BLS)
        signature = self._bls_sign(signature_payload)
        
        # Create Beefy signature
        beefy_sig = BeefySignature(
            block_hash=block_hash,
            block_number=block_number,
            mmr_root=mmr_root,
            validator_id=self.validator_id,
            signature=signature,
            status=SignatureStatus.SIGNED,
            timestamp=int(time.time()),
            epoch=self._get_current_epoch()
        )
        
        self.signatures[f"{block_hash}_{block_number}"] = beefy_sig
        self.finalized_blocks.append((block_hash, block_number))
        
        return beefy_sig
        
    def _create_signature_payload(self, block_hash: str, block_number: int, mmr_root: str) -> bytes:
        """Create payload for Beefy signature"""
        payload = {
            "block_hash": block_hash,
            "block_number": block_number,
            "mmr_root": mmr_root,
            "validator_id": self.validator_id,
            "epoch": self._get_current_epoch(),
            "timestamp": int(time.time())
        }
        
        # Convert to canonical JSON
        payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        return payload_json.encode('utf-8')
        
    def _bls_sign(self, payload: bytes) -> str:
        """
        Sign payload with BLS signature
        Simplified implementation - in practice would use actual BLS
        """
        # Use HMAC-SHA256 as a simplified BLS substitute
        signature = hashlib.sha256(self.private_key + payload).hexdigest()
        return f"0x{signature}"
        
    def _get_current_epoch(self) -> int:
        """Get current epoch number"""
        # In practice, this would get the actual epoch from block data
        return int(time.time()) // 3600  # Simplified: 1 hour epochs
        
    def distribute_signature(self, block_hash: str, block_number: int) -> Dict:
        """
        Distribute Beefy signature to other validators
        Returns signature distribution message
        """
        sig_key = f"{block_hash}_{block_number}"
        if sig_key not in self.signatures:
            raise ValueError(f"No signature found for block {block_hash}")
            
        beefy_sig = self.signatures[sig_key]
        beefy_sig.status = SignatureStatus.DISTRIBUTED
        
        distribution_message = {
            "type": "beefy_signature",
            "payload": {
                "block_hash": beefy_sig.block_hash,
                "block_number": beefy_sig.block_number,
                "mmr_root": beefy_sig.mmr_root,
                "validator_id": beefy_sig.validator_id,
                "signature": beefy_sig.signature,
                "epoch": beefy_sig.epoch,
                "timestamp": beefy_sig.timestamp,
                "mmr_proof": self.mmr_builder.get_proof(block_number)
            }
        }
        
        return distribution_message
        
    def aggregate_signatures(self, signatures: List[BeefySignature]) -> Optional[Dict]:
        """
        Aggregate multiple Beefy signatures
        Returns aggregated signature if threshold is met
        """
        if len(signatures) < 2:
            return None
            
        # Check that all signatures are for the same block
        block_hash = signatures[0].block_hash
        block_number = signatures[0].block_number
        mmr_root = signatures[0].mmr_root
        
        for sig in signatures[1:]:
            if sig.block_hash != block_hash or sig.block_number != block_number or sig.mmr_root != mmr_root:
                return None  # Signatures are for different blocks
                
        # Aggregate signatures (simplified - in practice would use proper BLS aggregation)
        aggregated_signature = self._aggregate_bls_signatures([sig.signature for sig in signatures])
        
        # Update signature statuses
        for sig in signatures:
            sig.status = SignatureStatus.AGGREGATED
            
        return {
            "type": "beefy_aggregated_signature",
            "payload": {
                "block_hash": block_hash,
                "block_number": block_number,
                "mmr_root": mmr_root,
                "aggregated_signature": aggregated_signature,
                "signature_count": len(signatures),
                "validator_ids": [sig.validator_id for sig in signatures],
                "epoch": signatures[0].epoch,
                "timestamp": int(time.time())
            }
        }
        
    def _aggregate_bls_signatures(self, signatures: List[str]) -> str:
        """
        Aggregate BLS signatures
        Simplified implementation - in practice would use actual BLS aggregation
        """
        # Combine all signatures
        combined = "".join(sig[2:] for sig in signatures)  # Remove 0x prefix
        aggregated = hashlib.sha256(combined.encode()).hexdigest()
        return f"0x{aggregated}"
        
    def verify_signature(self, signature_data: Dict, public_key: bytes) -> bool:
        """
        Verify a Beefy signature
        """
        try:
            # Extract signature components
            block_hash = signature_data["block_hash"]
            block_number = signature_data["block_number"]
            mmr_root = signature_data["mmr_root"]
            signature = signature_data["signature"]
            validator_id = signature_data["validator_id"]
            
            # Recreate payload
            payload = {
                "block_hash": block_hash,
                "block_number": block_number,
                "mmr_root": mmr_root,
                "validator_id": validator_id,
                "epoch": signature_data.get("epoch", 0),
                "timestamp": signature_data.get("timestamp", 0)
            }
            
            payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
            payload_bytes = payload_json.encode('utf-8')
            
            # Verify signature (simplified)
            expected_signature = hashlib.sha256(self.private_key + payload_bytes).hexdigest()
            return f"0x{expected_signature}" == signature
            
        except Exception as e:
            print(f"Beefy signature verification failed: {e}")
            return False
            
    def get_signature(self, block_hash: str, block_number: int) -> Optional[BeefySignature]:
        """Get Beefy signature for a specific block"""
        sig_key = f"{block_hash}_{block_number}"
        return self.signatures.get(sig_key)
        
    def get_finalized_blocks(self) -> List[Tuple[str, int]]:
        """Get list of finalized blocks"""
        return self.finalized_blocks.copy()
        
    def cleanup_old_signatures(self, max_age_seconds: int = 86400) -> None:
        """Remove old signatures to save memory"""
        current_time = int(time.time())
        to_remove = []
        
        for sig_key, beefy_sig in self.signatures.items():
            if current_time - beefy_sig.timestamp > max_age_seconds:
                to_remove.append(sig_key)
                
        for sig_key in to_remove:
            del self.signatures[sig_key]
