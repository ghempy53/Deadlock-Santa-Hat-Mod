"""Patch one model's embedded KV3 game data, preserving its numeric lanes.

A model's DATA block holds binary KV3 v5. Its m_modelInfo.m_keyValueText
is a second, textual KV3 document. Only one string in the first buffer
changes. Every other DATA value, the second buffer and all other resource
blocks are retained verbatim. The caller supplies the particle wrapper
and must include any original effect it receives as a child.
"""
import re
from struct import pack_into, unpack_from

HERO = 'CCitadelHeroModelGameData_t'
AMBIENT = 'm_hAmbientParticle'
SETTINGS = 'm_vecAmbientParticleSettings'
HEADER = 120
LIMIT = 64 * 1024 * 1024

# Skip comments and quoted strings when balancing the surrounding objects.
_TOKEN = re.compile(
    r'\s+|//[^\n]*|/\*.*?\*/|""".*?"""|"(?:[^"\\]|\\.)*"|'
    r'[{}\[\]=,:]|[^\s{}\[\]=,:"]+', re.S)


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _valid_path(path):
    return (isinstance(path, str) and len(path) < 260
            and re.fullmatch(r'particles/(?:[\w.-]+/)*[\w.-]+\.vpcf', path, re.ASCII)
            and not {'.', '..'}.intersection(path.split('/')))


def _tokens(text):
    header = re.match(r'<!--\s+kv3\s+encoding:text:version\{[^}]+\}\s+'
                      r'format:[\w.-]+:version\{[^}]+\}\s*-->', text)
    _require(header, 'Expected a text KV3 model document')
    pos, tokens, stack, closing = header.end(), [], [], {}
    for token in _TOKEN.finditer(text, pos):
        value = token.group()
        _require(pos == token.start(), 'Unterminated KV3 string')
        pos = token.end()
        if value.isspace() or value.startswith('//'):
            continue
        if value.startswith('/*'):
            _require(value.endswith('*/'), 'Unterminated KV3 comment')
            continue
        if value in ('[', '{'):
            stack.append(len(tokens))
        if value in (']', '}'):
            _require(stack, 'Unexpected closing delimiter in model data')
            start = stack.pop()
            _require(tokens[start].group() + value in ('[]', '{}'),
                     'Mismatched delimiters in model data')
            closing[start] = len(tokens)
        tokens.append(token)
    _require(pos == len(text) and not stack and tokens and tokens[0].group() == '{'
             and closing.get(0) == len(tokens)-1, 'Invalid KV3 model root')
    return tokens, closing


def _edit(text, new_path, attachment):
    tokens, close = _tokens(text)
    word = [t.group() for t in tokens]

    def field(parent, key):
        # Look only at direct members so unrelated metadata stays opaque.
        found, i = None, parent+1
        while i < close[parent]:
            if word[i] in (key, '"' + key + '"') and word[i+1] == '=':
                _require(found is None and i+2 < close[parent], 'Ambiguous ' + key)
                found = i+2
            i = close.get(i, i) + 1
        return found

    def members(start):
        _require(word[start] == '[', 'Expected a KV3 list of objects')
        i = start+1
        while i < close[start]:
            _require(word[i] == '{', 'Expected a KV3 object in the list')
            yield i
            i = close[i]+1
            if i < close[start]:
                _require(word[i] == ',', 'Missing comma in KV3 list')
                i += 1

    hero = field(0, HERO)
    if hero is None:
        # An omitted block means all hero-model fields use their defaults.
        i = tokens[close[0]].start()
        return _edit(text[:i] + '\n' + HERO + ' = {}\n' + text[i:], new_path, attachment)
    if word[hero] == '[':
        classes = list(members(hero))
        _require(len(classes) == 1, 'Ambiguous hero model game data')
        hero = classes[0]
    _require(word[hero] == '{', 'Invalid hero model game data')

    original, changes, add = None, [], []
    particle = field(hero, AMBIENT)
    if particle is None:
        add.append(f'{AMBIENT} = resource_name:"{new_path}"')
    else:
        tagged = word[particle] in ('resource_name', 'resource')
        if tagged:
            _require(word[particle+1] == ':' and particle+2 < close[hero],
                     'Malformed ambient particle reference')
            particle += 2
        value = word[particle]
        _require(value == 'null' or value.startswith('"'), 'Expected a particle string')
        if value not in ('null', '""'):
            original = value[1:-1]
            _require(_valid_path(original), 'Unsupported original particle path')
            _require(original.lower() != new_path.lower(), 'Recursive particle reference')
        t = tokens[particle]
        prefix = 'resource_name:' if value == 'null' and not tagged else ''
        changes.append((t.start(), t.end(), prefix + '"' + new_path + '"'))

    settings = field(hero, SETTINGS)
    used = {0, 1}
    if settings is not None:
        for entry in members(settings):
            number = field(entry, 'm_nCP')
            if number is not None:  # Omitted control point means 0.
                _require(re.fullmatch(r'[0-9]{1,2}', word[number]), 'Invalid control point')
                cp = int(word[number])
                _require(cp < 64, 'Control point out of range')
                used.add(cp)
    cp = next((i for i in range(2, 64) if i not in used), None)
    _require(cp is not None, 'No available ambient control point')
    item = (f'{{ m_nCP = {cp} m_eAttachmentType = "PATTACH_POINT_FOLLOW" '
            f'm_strAttachmentName = "{attachment}" }}')
    if settings is None or close[settings] == settings + 1:
        root = '{ m_nCP = 0 m_eAttachmentType = "PATTACH_ABSORIGIN_FOLLOW" }'
        item = root + ',\n\t\t' + item
    if settings is None:
        add.append(f'{SETTINGS} = [ {item} ]')
    else:
        end = close[settings]
        comma = '' if word[end-1] in ('[', ',') else ','
        at = tokens[end].start()
        changes.append((at, at, comma + '\n\t\t' + item + '\n\t'))
    if add:
        at = tokens[close[hero]].start()
        changes.append((at, at, '\n\t' + '\n\t'.join(add) + '\n'))
    for start, end, change in sorted(changes, reverse=True):
        text = text[:start] + change + text[end:]
    return text, original, cp


def _word(data, at):
    return unpack_from('<I', data, at)[0]


def _decompress(method, data, size):
    _require(0 < size <= LIMIT, 'Invalid model metadata size')
    if method == 1:
        import lz4.block
        try:
            data = lz4.block.decompress(data, uncompressed_size=size)
        except lz4.block.LZ4BlockError as exc:
            raise ValueError('Invalid LZ4 KV3 buffer') from exc
    elif method == 2:
        import zstandard as zstd
        try:
            _require(zstd.frame_content_size(data) in (-1, size), 'Invalid Zstd frame size')
            data = zstd.ZstdDecompressor().decompress(data, max_output_size=size,
                                                      allow_extra_data=False)
        except zstd.ZstdError as exc:
            raise ValueError('Invalid Zstd KV3 buffer') from exc
    _require(len(data) == size, 'Incorrect KV3 buffer size')
    return data


def _compress(method, data):
    if method == 1:
        import lz4.block
        return lz4.block.compress(data, store_size=False)
    if method == 2:
        import zstandard
        return zstandard.ZstdCompressor(level=5).compress(data)
    return data


def _lanes(counts, offset=0):
    # Numeric lanes start on their natural alignment unless empty.
    for width, n in zip((1, 2, 4, 8), counts):
        if n:
            offset += -offset % width
        yield offset, offset + width*n
        offset += width*n


def _patch_data(data, new_path, attachment):
    _require(len(data) >= HEADER and _word(data, 0) == 0x4b563305, 'Expected KV3 v5 DATA')
    method, dictionary, frame = unpack_from('<IHH', data, 20)
    _require(method in (0, 1, 2) and not dictionary and frame == (16384 if method == 1 else 0),
             'Unsupported KV3 compression parameters')
    size1, packed1, size2, packed2 = unpack_from('<4I', data, 72)
    size, packed = unpack_from('<2I', data, 48)
    _require(size == size1 + size2 and 0 < size2 < LIMIT, 'Inconsistent DATA buffer sizes')
    if method:
        _require(packed1 and packed2 and packed >= packed1 + packed2, 'Invalid KV3 packed sizes')
    else:
        _require(packed1 in (0, size1) and packed2 in (0, size2) and packed in (0, size),
                 'Invalid uncompressed KV3 sizes')
    end1 = HEADER + (packed1 or size1)
    end2 = end1 + (packed2 or size2)
    _require(end2 <= len(data) and (end2 == len(data) or _word(data, 56)),
             'Unexpected KV3 payload length')
    raw = _decompress(method, data[HEADER:end1], size1)
    nbytes, nwords, nwide = unpack_from('<3I', data, 28)
    lanes = list(_lanes((nbytes, _word(data, 64), nwords, nwide)))
    _require(lanes[-1][1] == size1 and nwords, 'Invalid KV3 auxiliary lanes')
    count = _word(raw, lanes[2][0])
    _require(0 < count <= min(500000, nbytes), 'Invalid KV3 string count')
    strings = raw[:nbytes].split(b'\0', count)
    _require(len(strings) == count + 1, 'Truncated KV3 string table')
    tail = strings.pop()  # Auxiliary 8-bit values may follow the strings.
    _require(strings.count(b'm_modelInfo') == strings.count(b'm_keyValueText') == 1,
             'Missing or ambiguous model info')
    matches = [i for i, entry in enumerate(strings) if entry.startswith(b'<!-- kv3 ')]
    _require(len(matches) == 1, 'Missing or ambiguous text KV3 document')
    idx = matches[0]
    updated, old_path, cp = _edit(strings[idx].decode('utf-8'), new_path, attachment)
    strings[idx] = updated.encode('utf-8')
    pool = b'\0'.join(strings) + b'\0' + tail
    rebuilt = bytearray(pool)
    for width, (start, stop) in zip((2, 4, 8), lanes[1:]):
        if stop > start:
            rebuilt.extend(bytes(-len(rebuilt) % width))
            rebuilt.extend(raw[start:stop])
    payload = _compress(method, bytes(rebuilt))
    header = bytearray(data[:HEADER])
    pack_into('<I', header, 28, len(pool))
    pack_into('<I', header, 48, len(rebuilt)+size2)
    if packed:
        pack_into('<I', header, 52, packed+len(payload)-(end1-HEADER))
    pack_into('<II', header, 72, len(rebuilt), len(payload) if packed1 else 0)
    return bytes(header) + payload + data[end1:], old_path, cp


def patch(vmdl_bytes, new_particle_path, attachment_name):
    """Return (patched model, old particle path or None, reserved control point).

    Paths are uncompiled game-relative names ending in .vpcf. The caller
    validates attachment_name against the model's own MDAT attachments.
    """
    _require(_valid_path(new_particle_path), 'Invalid particle path')
    _require(re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', attachment_name), 'Invalid attachment')
    _require(len(vmdl_bytes) >= 16, 'Truncated model header')
    size, version, _, offset, count = unpack_from('<IHHII', vmdl_bytes)
    table, entries = offset+8, []
    _require(version == 12 and len(vmdl_bytes) == size and table >= 16
             and 1 <= count <= 65535 and table+12*count <= size, 'Invalid model resource')
    for i in range(count):
        pos = table + 12*i
        tag, rel, length = unpack_from('<4sII', vmdl_bytes, pos)
        start = pos + 4 + rel
        _require(start+length <= size, 'Truncated resource block')
        entries.append((start, start+length, pos, tag))
    previous = table + count*12
    for start, end, _, _ in sorted(entries):
        if start != end:
            _require(start >= previous, 'Overlapping resource blocks')
            previous = end
    targets = [entry for entry in entries if entry[3] == b'DATA']
    _require(len(targets) == 1, 'Expected one model DATA block')
    start, end, pos, _ = targets[0]
    changed, old_path, cp = _patch_data(vmdl_bytes[start:end], new_particle_path, attachment_name)
    shift = len(changed) - (end-start)
    # Preserve downstream block alignment and block-table indices.
    gap = -shift % 16 if end < size else 0
    shift += gap
    output = bytearray(vmdl_bytes[:start])
    pack_into('<I', output, 0, size+shift)
    pack_into('<I', output, pos+8, len(changed))
    for other, _, index, _ in entries:
        if other >= end:
            pack_into('<I', output, index+4, other+shift-index-4)
    output.extend(changed)
    output.extend(bytes(gap))
    output.extend(vmdl_bytes[end:])
    return bytes(output), old_path, cp
