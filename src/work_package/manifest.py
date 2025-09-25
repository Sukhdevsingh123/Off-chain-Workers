# # src/work_package/manifest.py
# import hashlib, json, os
# from typing import List
# from .parser import WorkPackage

# def build_manifest(wp: WorkPackage, shards: List[bytes], outdir="manifests") -> str:
#     """Build a manifest JSON file with shard hashes."""
#     os.makedirs(outdir, exist_ok=True)

#     # Compute hashes
#     hashes = [ "0x" + hashlib.sha256(s).hexdigest() for s in shards ]

#     manifest = {
#         "work_digest": wp.work_digest,
#         "availability": wp.availability.model_dump(),
#         "num_shards": len(shards),
#         "piece_size": len(shards[0]),
#         "segment_hashes": hashes
#     }

#     # Write manifest file
#     outpath = os.path.join(outdir, f"{wp.work_digest}.json")
#     with open(outpath, "w") as f:
#         json.dump(manifest, f, indent=2)

#     return outpath




# src/work_package/manifest.py
import hashlib, json, os
from typing import List
from .parser import WorkPackage

def sha256_hex(data: bytes) -> str:
    return "0x" + hashlib.sha256(data).hexdigest()

def merkle_root(leaves: List[bytes]) -> str:
    """Compute binary Merkle root from list of leaves."""
    if not leaves:
        return "0x" + "00" * 32
    level = [hashlib.sha256(l).digest() for l in leaves]
    while len(level) > 1:
        if len(level) % 2 == 1:  # pad if odd
            level.append(level[-1])
        level = [hashlib.sha256(level[i] + level[i+1]).digest()
                 for i in range(0, len(level), 2)]
    return "0x" + level[0].hex()

def build_manifest(wp: WorkPackage, shards: List[bytes], outdir="manifests") -> str:
    os.makedirs(outdir, exist_ok=True)

    # Hash each shard
    shard_hashes = [hashlib.sha256(s).digest() for s in shards]

    # Erasure-root (u)
    u_root = merkle_root(shard_hashes)

    # Segment-root (e) from export_count shards
    export_hashes = shard_hashes[:wp.export_count]
    e_root = merkle_root(export_hashes)

    manifest = {
        "work_digest": wp.work_digest,
        "availability": {
            **wp.availability.model_dump(),
            "u": u_root,
            "e": e_root,
            "n": wp.export_count,
        },
        "num_shards": len(shards),
        "piece_size": len(shards[0]),
        "segment_hashes": ["0x" + h.hex() for h in shard_hashes]
    }

    outpath = os.path.join(outdir, f"{wp.work_digest}.json")
    with open(outpath, "w") as f:
        json.dump(manifest, f, indent=2)

    return outpath
