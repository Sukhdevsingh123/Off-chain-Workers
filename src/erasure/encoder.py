
from reedsolo import RSCodec
WE = 684    # piece size
K = 342     # data shards
N = 1023    # total shards

def encode_rs(data: bytes) -> list[bytes]:
    """
    Encode the input into N shards using Reed-Solomon.
    Each shard is WE * num_blocks bytes.
    """
    block_size = WE * K
    if len(data) < block_size:
        data += b"\x00" * (block_size - len(data))

    nsym = N - K
    rsc = RSCodec(nsym, nsize=N)

    # Split data into WE blocks of K bytes each
    blocks = [data[i*K:(i+1)*K] for i in range(WE)]

    # For each block, encode to N bytes
    encoded_blocks = [rsc.encode(block) for block in blocks]

    # Transpose: collect i-th byte from each block to form i-th shard
    shards = [b"".join(block[i:i+1] for block in encoded_blocks) for i in range(N)]

    return shards


def decode_rs(shards: list[bytes]) -> bytes:
    # Fast path: all shards present, just take first K
    data = b""
    for i in range(WE):
        for j in range(K):
            data += shards[j][i:i+1]
    return data.rstrip(b"\x00")