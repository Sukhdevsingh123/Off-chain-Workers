import sys
import os

# Add the current directory to Python path to resolve imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from work_package.parser import WorkPackage, WorkItem, AvailabilitySpec
from erasure.encoder import encode_rs, decode_rs, WE, K, N
from work_package.manifest import build_manifest
from guarantee.extrinsic import build_guarantee_extrinsic_json
from m2_coordinator import M2Coordinator, demo_m2_workflow
from results_manager import ResultsManager

def demo_m1():
    """Initialize work package and create guarantee extrinsic"""
    print("\n🚀 JAM OFF-CHAIN WORKERS - INITIALIZATION")
    print("="*50)
    print("📋 Initializing work package and creating guarantee extrinsic:")
    print("   1. Work-package validation")
    print("   2. Reed-Solomon erasure coding (1023 shards)")
    print("   3. Manifest generation with Merkle roots")
    print("   4. Guarantee extrinsic signing")
    print("="*50)
    
    # Dummy work-package
    wp = WorkPackage(
        work_digest="0xdeadbeefcafebabe",
        availability=AvailabilitySpec(p=1, l=2, u=3, e=4, n=5),
        extrinsics=["0xaaa", "0xbbb"],
        import_count=2,
        export_count=1,
        work_items=[WorkItem(id="1", program_hash="0x123", input_data="0x456", gas_limit=1000)]
    )
    print("\n📦 Step 1: Work-package Validation")
    print(f"   ✅ Work digest: {wp.work_digest}")
    print(f"   ✅ Import count: {wp.import_count}")
    print(f"   ✅ Export count: {wp.export_count}")
    print(f"   ✅ Work items: {len(wp.work_items)}")

    print("\n🔢 Step 2: Reed-Solomon Erasure Coding")
    data = b"A" * (WE * K)   # 342 * 684 bytes = full block
    shards = encode_rs(data)
    print(f"   ✅ Original data size: {len(data)} bytes")
    print(f"   ✅ Encoded into {len(shards)} shards")
    print(f"   ✅ Shard size: {len(shards[0])} bytes each")

    recovered = decode_rs(shards)
    print(f"   ✅ Data recovery test: {'PASSED' if recovered == data else 'FAILED'}")

    print("\n📋 Step 3: Manifest Generation")
    manifest_path = build_manifest(wp, shards)
    print(f"   ✅ Manifest written to: {manifest_path}")
    print(f"   ✅ Contains {len(shards)} segment hashes")
    print(f"   ✅ Merkle roots computed (u_root, e_root)")

    print("\n🔐 Step 4: Guarantee Extrinsic Signing")
    extrinsic_path = build_guarantee_extrinsic_json(
        manifest_path=manifest_path,
        work_digest=wp.work_digest,
        core_index=0,
        key_env="0x1f1e1d1c1b1a191817161514131211100f0e0d0c0b0a09080706050403020100",
        outdir="extrinsics"
    )
    print(f"   ✅ Guarantee extrinsic signed")
    print(f"   ✅ Written to: {extrinsic_path}")
    print(f"   ✅ Ready for on-chain submission")
    
    # Save results to structured directory
    results_manager = ResultsManager()
    
    # Save manifest result
    manifest_result_path = results_manager.save_manifest_result(wp.work_digest, {
        "manifest_path": manifest_path,
        "num_shards": len(shards),
        "shard_size": len(shards[0]),
        "data_size": len(data)
    })
    print(f"   📁 Manifest result: {manifest_result_path}")
    
    # Save guarantee result
    guarantee_result_path = results_manager.save_guarantee_result(wp.work_digest, {
        "extrinsic_path": extrinsic_path,
        "work_digest": wp.work_digest,
        "core_index": 0
    })
    print(f"   📁 Guarantee result: {guarantee_result_path}")
    
    
    return wp, shards, manifest_path, extrinsic_path, results_manager

def demo():
    """Demo the complete JAM off-chain workers workflow"""
    print("🚀 JAM OFF-CHAIN WORKERS - COMPLETE IMPLEMENTATION")
    print("=" * 70)
    print("📋 This demo shows the complete JAM off-chain worker workflow:")
    print("   Step A: Guarantee → Chunking → Distribution")
    print("   Step B: Assure Availability (EA extrinsic)")
    print("   Step C: Audit Scheduling & Execution")
    print("   Step D: Judging & Accumulation")
    print("   Step E: Dispute & Offender Handling")
    print("   Step F: Beefy Signatures Distribution")
    print("=" * 70)
  
    # Initialize work package and results manager
    wp, shards, manifest_path, extrinsic_path, results_manager = demo_m1()

    # Run complete workflow
    workflow_results = demo_m2_workflow(results_manager)
    
    # Save complete workflow summary
    print("\n💾 Saving complete workflow summary...")
    workflow_summary_path = results_manager.save_workflow_summary(wp.work_digest, {
        "workflow_completed": True,
        "workflow_results": workflow_results,
        "total_steps": 6,
        "completed_steps": 6
    })
    print(f"   📁 Workflow summary: {workflow_summary_path}")
    print(f"📁 All results saved in: results/{wp.work_digest}/")
    
    print("🎉 JAM OFF-CHAIN WORKERS WORKFLOW COMPLETED!")
    print("=" * 70)
   
    
if __name__ == "__main__":
    demo()