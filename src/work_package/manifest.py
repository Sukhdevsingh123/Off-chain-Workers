# src/work_package/manifest.py
import hashlib, json, os
from typing import List
from .parser import WorkPackage

def build_manifest(wp: WorkPackage, shards: List[bytes], outdir="manifests") -> str:
    """Build a manifest JSON file with shard hashes."""
    os.makedirs(outdir, exist_ok=True)

    # Compute hashes
    hashes = [ "0x" + hashlib.sha256(s).hexdigest() for s in shards ]

    manifest = {
        "work_digest": wp.work_digest,
        "availability": wp.availability.model_dump(),
        "num_shards": len(shards),
        "piece_size": len(shards[0]),
        "segment_hashes": hashes
    }

    # Write manifest file
    outpath = os.path.join(outdir, f"{wp.work_digest}.json")
    with open(outpath, "w") as f:
        json.dump(manifest, f, indent=2)

    return outpath
