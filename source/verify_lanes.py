"""Verify unmodified model metadata reproduces every lane and non-compression header field."""
import sys
import json
import zipfile
from collections import Counter
from pathlib import Path
import lz4.block
import kvread
import s2


def verify(block):
    original = kvread._HEADER.unpack_from(block)
    if original[2] != 1 or original[13]:
        raise ValueError('Expected LZ4 v5 metadata without inline blobs')
    first = kvread._HEADER.size
    split = first + original[18]
    payload = (lz4.block.decompress(block[first:split], uncompressed_size=original[17])
               + lz4.block.decompress(block[split:], uncompressed_size=original[19]))
    encoded = kvread.dumps(kvread.loads(block))
    after = kvread._HEADER.unpack_from(encoded)
    allowed = {2, 4, 12, 18, 20}  # Codec, frame size and compressed lengths
    differences = [i for i,(a,b) in enumerate(zip(original,after)) if a != b and i not in allowed]
    if differences or encoded[first:] != payload:
        raise ValueError('Roundtrip changed binary KV3 lanes or header fields '+str(differences))


def main(path, table=None):
    totals = Counter()
    selected = None if table is None else {row['path'] for row in json.loads(table.read_text()).values()}
    with zipfile.ZipFile(path) as z:
        if selected is not None and not selected.issubset(z.namelist()):
            raise ValueError('Source archive is missing an expected model')
        for entry in z.infolist():
            if selected is not None and entry.filename not in selected:
                continue
            if not entry.filename.endswith('.vmdl_c'):
                continue
            for tag, block in s2.blocks(z.read(entry)):
                if tag in ('CTRL','DATA','MDAT'):
                    verify(block)
                    totals[tag] += 1
    if len(totals) != 3:
        raise ValueError('Missing model metadata in archive')
    print('Original binary lanes reproduced exactly',dict(totals))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
