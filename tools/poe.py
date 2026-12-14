import struct, json, urllib.request, os
import numpy as np, ooz

G = os.environ.get('POE2_GGPK', r"C:/Program Files (x86)/Grinding Gear Games/Path of Exile 2 - poe2_production/Content.ggpk")
f = open(G, 'rb')


def rd(off, n):
    f.seek(off)
    return f.read(n)


def rec(off):
    return struct.unpack('<I4s', rd(off, 8))


def pdir(off):
    ln, tag = rec(off)
    d = rd(off + 8, ln - 8)
    nl, cnt = struct.unpack_from('<II', d)
    return [struct.unpack_from('<Iq', d, 8 + 32 + nl * 2 + i * 12) for i in range(cnt)]


def entname(off):
    ln, tag = rec(off)
    d = rd(off + 8, 600)
    nl = struct.unpack_from('<I', d)[0]
    p = 8 + 32 if tag == b'PDIR' else 4 + 32
    return d[p:p + nl * 2 - 2].decode('utf-16le')


def fdata(off):
    ln, tag = rec(off)
    nl = struct.unpack('<I', rd(off + 8, 4))[0]
    hs = 8 + 4 + 32 + nl * 2
    return rd(off + hs, ln - hs)


hdr = rd(0, 28)
root_off = struct.unpack_from('<q', hdr, 12)[0]
_dirs = {}


def ggpk_path(path):
    cur = root_off
    for part in path.split('/'):
        if cur not in _dirs:
            _dirs[cur] = {entname(o): o for _, o in pdir(cur)}
        cur = _dirs[cur][part]
    return cur


def unbundle(b):
    p = 12
    _, _, usz, _, bc, gran = struct.unpack_from('<IIQQII', b, p)
    p += 48
    sizes = struct.unpack_from('<%dI' % bc, b, p)
    p += 4 * bc
    out = bytearray()
    for i, s in enumerate(sizes):
        out += ooz.decompress(b[p:p + s], min(gran, usz - i * gran))
        p += s
    return bytes(out)


I = unbundle(fdata(ggpk_path('Bundles2/_.index.bin')))
p = 4
bundles = []
for _ in range(struct.unpack_from('<i', I)[0]):
    nl = struct.unpack_from('<i', I, p)[0]
    bundles.append(I[p + 4:p + 4 + nl].decode())
    p += 8 + nl
fc = struct.unpack_from('<i', I, p)[0]
files = np.frombuffer(I, np.dtype([('h', '<u8'), ('b', '<u4'), ('o', '<u4'), ('s', '<u4')]), fc, p + 4).copy()
del I
order = np.argsort(files['h'])
sh = files['h'][order]

M = 0xFFFFFFFFFFFFFFFF


def murmur64a(data, seed=0x1337b33f):
    m = 0xc6a4a7935bd1e995
    h = (seed ^ (len(data) * m)) & M
    n = len(data) // 8
    for i in range(n):
        k = struct.unpack_from('<Q', data, i * 8)[0]
        k = (k * m) & M; k ^= k >> 47; k = (k * m) & M
        h ^= k; h = (h * m) & M
    rem = data[n * 8:]
    if rem:
        for i, c in enumerate(rem):
            h ^= c << (8 * i)
        h = (h * m) & M
    h ^= h >> 47; h = (h * m) & M; h ^= h >> 47
    return h


_bc = {}


def get(path):
    h = murmur64a(path.lower().encode())
    i = np.searchsorted(sh, h)
    assert i < len(sh) and sh[i] == h, path
    r = files[order[i]]
    bi = int(r['b'])
    if bi not in _bc:
        if len(_bc) > 8:
            _bc.clear()
        _bc[bi] = unbundle(fdata(ggpk_path('Bundles2/' + bundles[bi] + '.bundle.bin')))
    return _bc[bi][r['o']:r['o'] + r['s']]


def gtext(p):
    b = get(p)
    return b.decode('utf-16le') if b[:2] == b'\xff\xfe' or b[1:2] == b'\0' else b.decode('utf-8', 'replace')


_sp = os.path.join(os.path.dirname(__file__), 'schema.min.json')
if not os.path.exists(_sp):
    open(_sp, 'wb').write(urllib.request.urlopen(
        'https://github.com/poe-tool-dev/dat-schema/releases/download/latest/schema.min.json', timeout=60).read())
T2 = {t['name'].lower(): t for t in json.load(open(_sp, encoding='utf-8'))['tables'] if t.get('validFor', 0) & 2}

SZ = {'bool': 1, 'string': 8, 'i32': 4, 'u32': 4, 'f32': 4, 'u16': 2, 'i16': 2, 'row': 8, 'foreignrow': 16, 'enumrow': 4, 'array': 16}
NULL = 0xfefefefefefefefe


def u16s(var, o):
    if o < 8 or o >= len(var):
        return None
    e = o
    while e + 2 <= len(var) and not (var[e] == 0 and var[e + 1] == 0):
        e += 2
    return var[o:e].decode('utf-16le', 'replace')


def scal(t, b, p, var):
    if t == 'bool': return b[p] != 0
    if t == 'string': return u16s(var, struct.unpack_from('<Q', b, p)[0])
    if t in ('i32', 'enumrow'): return struct.unpack_from('<i', b, p)[0]
    if t == 'u32': return struct.unpack_from('<I', b, p)[0]
    if t == 'f32': return struct.unpack_from('<f', b, p)[0]
    if t == 'u16': return struct.unpack_from('<H', b, p)[0]
    if t == 'i16': return struct.unpack_from('<h', b, p)[0]
    if t in ('row', 'foreignrow'):
        v = struct.unpack_from('<Q', b, p)[0]
        return None if v == NULL else v


def load(name, folder='data/balance/'):
    t = T2[name.lower()]
    raw = get(folder + name.lower() + '.datc64')
    n = struct.unpack_from('<I', raw)[0]
    m = raw.find(b'\xbb' * 8, 4)
    rs = (m - 4) // n if n else 0
    var = raw[m:]
    rows = []
    for i in range(n):
        p0 = 4 + i * rs; q = p0; row = {}
        for c in t['columns']:
            nm = c['name'] or f'_{q - p0}'
            if c['array']:
                cnt, off = struct.unpack_from('<QQ', raw, q)
                es = SZ[c['type']]
                row[nm] = [scal(c['type'], var, off + k * es, var) for k in range(cnt)] \
                    if c['type'] != 'array' and cnt < 100000 and off + cnt * es <= len(var) else []
                q += 16
            else:
                row[nm] = scal(c['type'], raw, q, var)
                q += SZ[c['type']]
        row['_extra'] = rs - (q - p0)
        rows.append(row)
    return rows
