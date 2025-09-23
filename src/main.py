from work_package.parser import WorkPackage, WorkItem, AvailabilitySpec
from erasure.encoder import encode_rs, decode_rs, WE, K, N
from work_package.manifest import build_manifest

def demo():
    # Dummy work-package
    wp = WorkPackage(
        work_digest="0xdeadbeefcafebabe",
        availability=AvailabilitySpec(p=1, l=2, u=3, e=4, n=5),
        extrinsics=["0xaaa", "0xbbb"],
        import_count=2,
        export_count=1,
        work_items=[WorkItem(id="1", program_hash="0x123", input_data="0x456", gas_limit=1000)]
    )
    print("✅ Work-package validated:", wp.model_dump())

    # Erasure coding demo
    data = b"A" * (WE * K)   # 342 * 684 bytes = full block
    shards = encode_rs(data)
    print(f"✅ Encoded into {len(shards)} shards")

    recovered = decode_rs(shards)
    print("✅ Data recovered OK:", recovered[:20], "...")

    manifest_path = build_manifest(wp, shards)
    print(f"✅ Manifest written to {manifest_path}")

if __name__ == "__main__":
    demo()