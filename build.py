# Path: build.py
# Purpose: Assemble standalone Android manifest, DEX wrapper and signed APK without SDK
# Last changed: 2026-12-25, package version 1.6 artifacts into a versioned output folder
import struct as s, hashlib, zlib, zipfile, pathlib, subprocess, shutil
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding, PublicFormat
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes

P = pathlib.Path(__file__).parent
VERSION = "1.6"
VERSION_CODE = 7
OUTPUT = P / "dist" / f"v{VERSION}"
OUTPUT.mkdir(parents=True, exist_ok=True)
u16 = lambda *x: s.pack("<" + "H" * len(x), *x)
u32 = lambda *x: s.pack("<" + "I" * len(x), *x)
u64 = lambda x: s.pack("<Q", x)


def uleb(x):
    b = bytearray()
    while x >= 128:
        b.append((x & 127) | 128)
        x >>= 7
    b.append(x)
    return bytes(b)


def align(b, n=4):
    b.extend(b"\0" * ((-len(b)) % n))


# DEX 035, minimal Activity with a WebView and no external network permissions.
A = "Landroid/app/Activity;"
C = "Landroid/content/Context;"
B = "Landroid/os/Bundle;"
W = "Landroid/webkit/WebView;"
S = "Landroid/webkit/WebSettings;"
VIEW = "Landroid/view/View;"
WINDOW = "Landroid/view/Window;"
STR = "Ljava/lang/String;"
APP = "Lcom/batteryrun/offline/MainActivity;"
# method tuple: declaring class, name, return type, argument types
methods = [
    (A, "<init>", "V", ()),
    (A, "onCreate", "V", (B,)),
    (A, "requestWindowFeature", "Z", ("I",)),
    (A, "getWindow", WINDOW, ()),
    (A, "setContentView", "V", (VIEW,)),
    (WINDOW, "setNavigationBarColor", "V", ("I",)),
    (WINDOW, "setStatusBarColor", "V", ("I",)),
    (WINDOW, "getDecorView", VIEW, ()),
    (W, "<init>", "V", (C,)),
    (W, "getSettings", S, ()),
    (W, "loadUrl", "V", (STR,)),
    (S, "setJavaScriptEnabled", "V", ("Z",)),
    (S, "setDomStorageEnabled", "V", ("Z",)),
    (S, "setAllowFileAccess", "V", ("Z",)),
    (S, "setAllowContentAccess", "V", ("Z",)),
    (VIEW, "setSystemUiVisibility", "V", ("I",)),
    (APP, "<init>", "V", ()),
    (APP, "onCreate", "V", (B,)),
]
protos = set((r, p) for _, _, r, p in methods)
short = lambda r, p: "".join("L" if x.startswith(("L", "[")) else x for x in (r,) + p)
types = set(x for c, n, r, p in methods for x in (c, r) + p)
url = "file:///android_asset/index.html"
strings = sorted(
    types
    | {m[1] for m in methods}
    | {short(r, p) for r, p in protos}
    | {url, "MainActivity.java"}
)
si = {x: i for i, x in enumerate(strings)}
types = sorted(types, key=si.get)
ti = {x: i for i, x in enumerate(types)}
protos = sorted(protos, key=lambda p: (ti[p[0]], tuple(ti[x] for x in p[1])))
pi = {x: i for i, x in enumerate(protos)}
methods.sort(key=lambda m: (ti[m[0]], si[m[1]], pi[(m[2], m[3])]))
mi = {x: i for i, x in enumerate(methods)}
N = len(strings)
T = len(types)
R = len(protos)
M = len(methods)
str_off = 112
type_off = str_off + 4 * N
proto_off = type_off + 4 * T
method_off = proto_off + 12 * R
class_off = method_off + 8 * M
data_off = class_off + 32
buf = bytearray(data_off)
sections = [
    (0x0000, 1, 0),
    (0x0001, N, str_off),
    (0x0002, T, type_off),
    (0x0003, R, proto_off),
    (0x0005, M, method_off),
    (0x0006, 1, class_off),
]
# Type lists, one per unique nonempty argument tuple.
plist = {}
args = sorted({p for _, p in protos if p}, key=lambda p: tuple(ti[x] for x in p))
if args:
    sections.append((0x1001, len(args), len(buf)))
for p in args:
    align(buf)
    plist[p] = len(buf)
    buf += u32(len(p)) + u16(*(ti[x] for x in p))
    align(buf)


# Code items.
def invoke(op, method, regs):
    a = len(regs)
    rr = regs + [0] * (5 - a)
    c, d, e, f, g = rr
    return [op | (a << 12) | (g << 8), mi[method], c | (d << 4) | (e << 8) | (f << 12)]


def const4(reg, literal):
    return [0x12 | (reg << 8) | ((literal & 15) << 12)]


def code(registers, ins, outs, instructions):
    align(buf)
    off = len(buf)
    buf.extend(
        u16(registers, ins, outs, 0) + u32(0, len(instructions)) + u16(*instructions)
    )
    return off


sections.append((0x2001, 2, len(buf)))
ctor = code(1, 1, 1, invoke(0x70, (A, "<init>", "V", ()), [0]) + [0x0E])
ops = []
ops += invoke(0x6F, (A, "onCreate", "V", (B,)), [3, 4])
ops += const4(2, 1) + invoke(0x6E, (A, "requestWindowFeature", "Z", ("I",)), [3, 2])
ops += invoke(0x6E, (A, "getWindow", WINDOW, ()), [3]) + [0x010C]
ops += const4(2, 0)
ops += invoke(0x6E, (WINDOW, "setStatusBarColor", "V", ("I",)), [1, 2])
ops += invoke(0x6E, (WINDOW, "setNavigationBarColor", "V", ("I",)), [1, 2])
ops += invoke(0x6E, (WINDOW, "getDecorView", VIEW, ()), [1]) + [0x000C]
ops += [0x0213, 0x0700]
ops += invoke(0x6E, (VIEW, "setSystemUiVisibility", "V", ("I",)), [0, 2])
ops += [0x22, ti[W]] + invoke(0x70, (W, "<init>", "V", (C,)), [0, 3])
ops += invoke(0x6E, (W, "getSettings", S, ()), [0]) + [0x010C]
ops += const4(2, 1)
for meth in ["setJavaScriptEnabled", "setDomStorageEnabled"]:
    ops += invoke(0x6E, (S, meth, "V", ("Z",)), [1, 2])
ops += const4(2, 0)
for meth in ["setAllowFileAccess", "setAllowContentAccess"]:
    ops += invoke(0x6E, (S, meth, "V", ("Z",)), [1, 2])
ops += [0x021A, si[url]] + invoke(0x6E, (W, "loadUrl", "V", (STR,)), [0, 2])
ops += invoke(0x6E, (A, "setContentView", "V", (VIEW,)), [3, 0]) + [0x0E]
oncreate = code(5, 2, 2, ops)
# String data then class_data (each map section contiguous).
sections.append((0x2002, N, len(buf)))
string_data = []
for st in strings:
    string_data.append(len(buf))
    buf += uleb(len(st)) + st.encode("ascii") + b"\0"
class_data = len(buf)
sections.append((0x2000, 1, class_data))
buf += uleb(0) + uleb(0) + uleb(1) + uleb(1)
buf += uleb(mi[(APP, "<init>", "V", ())]) + uleb(0x10001) + uleb(ctor)
buf += uleb(mi[(APP, "onCreate", "V", (B,))]) + uleb(0x4) + uleb(oncreate)
align(buf)
map_off = len(buf)
sections.append((0x1000, 1, map_off))
sections.sort(key=lambda x: x[2])
buf += u32(len(sections))
for typ, num, off in sections:
    buf += u16(typ, 0) + u32(num, off)
for i, off in enumerate(string_data):
    buf[str_off + 4 * i : str_off + 4 * i + 4] = u32(off)
for i, t in enumerate(types):
    buf[type_off + 4 * i : type_off + 4 * i + 4] = u32(si[t])
for i, (r, p) in enumerate(protos):
    buf[proto_off + 12 * i : proto_off + 12 * i + 12] = u32(
        si[short(r, p)], ti[r], plist.get(p, 0)
    )
for i, (c, n, r, p) in enumerate(methods):
    buf[method_off + 8 * i : method_off + 8 * i + 8] = u16(ti[c], pi[(r, p)]) + u32(
        si[n]
    )
buf[class_off : class_off + 32] = u32(
    ti[APP], 1, ti[A], 0, si["MainActivity.java"], 0, class_data, 0
)
buf[:8] = b"dex\n035\0"
buf[32:112] = u32(
    len(buf),
    112,
    0x12345678,
    0,
    0,
    map_off,
    N,
    str_off,
    T,
    type_off,
    R,
    proto_off,
    0,
    0,
    M,
    method_off,
    1,
    class_off,
    len(buf) - data_off,
    data_off,
)
buf[12:32] = hashlib.sha1(buf[32:]).digest()
buf[8:12] = u32(zlib.adler32(buf[12:]) & 0xFFFFFFFF)
(OUTPUT / "classes.dex").write_bytes(buf)
# Android binary XML manifest. Attribute-name strings are mapped to Android framework resource IDs.
attrs = {
    "label": 0x01010001,
    "icon": 0x01010002,
    "name": 0x01010003,
    "exported": 0x01010010,
    "minSdkVersion": 0x0101020C,
    "versionCode": 0x0101021B,
    "versionName": 0x0101021C,
    "targetSdkVersion": 0x01010270,
    "allowBackup": 0x01010280,
}
keys = sorted(attrs, key=attrs.get)
ns = "http://schemas.android.com/apk/res/android"
pkg = "com.batteryrun.offline"
NO = 0xFFFFFFFF
other = [
    "android",
    ns,
    "manifest",
    "package",
    pkg,
    VERSION,
    "uses-sdk",
    "application",
    "Battery Run",
    "activity",
    ".MainActivity",
    "intent-filter",
    "action",
    "android.intent.action.MAIN",
    "category",
    "android.intent.category.LAUNCHER",
]
xmlstr = keys + other
xi = {x: i for i, x in enumerate(xmlstr)}


def chunk(typ, hs, head, body):
    return u16(typ, hs) + u32(8 + len(head) + len(body)) + head + body


pooldata = bytearray()
offs = []
for st in xmlstr:
    enc = st.encode("utf8")
    offs.append(len(pooldata))
    pooldata += bytes([len(st), len(enc)]) + enc + b"\0"
align(pooldata)
pool = chunk(
    1, 28, u32(len(xmlstr), 0, 0x100, 28 + 4 * len(xmlstr), 0), u32(*offs) + pooldata
)
resmap = chunk(0x180, 8, b"", u32(*(attrs[k] for k in keys)))
line = 1


class ResourceRef:
    def __init__(self, value):
        self.value = value


def node(typ, body):
    return chunk(typ, 16, u32(line, NO), body)


def nsnode(typ):
    return node(typ, u32(xi["android"], xi[ns]))


def attr(name, value, android=True):
    ni = xi[ns] if android else NO
    nai = xi[name]
    if isinstance(value, ResourceRef):
        raw = NO
        dt = 0x01
        d = value.value
    elif isinstance(value, bool):
        raw = NO
        dt = 0x12
        d = 0xFFFFFFFF if value else 0
    elif isinstance(value, int):
        raw = NO
        dt = 0x10
        d = value
    else:
        raw = xi[value]
        dt = 3
        d = raw
    return u32(ni, nai, raw) + u16(8) + bytes([0, dt]) + u32(d)


def start(name, ats=[]):
    ordered = sorted(ats, key=lambda a: attrs.get(a[0], 0))
    return node(
        0x102,
        u32(NO, xi[name])
        + u16(20, 20, len(ordered), 0, 0, 0)
        + b"".join(attr(*a) for a in ordered),
    )


def end(name):
    return node(0x103, u32(NO, xi[name]))


body = (
    pool
    + resmap
    + nsnode(0x100)
    + start(
        "manifest",
        [
            ("package", pkg, False),
            ("versionCode", VERSION_CODE),
            ("versionName", VERSION),
        ],
    )
    + start("uses-sdk", [("minSdkVersion", 24), ("targetSdkVersion", 29)])
    + end("uses-sdk")
    + start(
        "application",
        [
            ("label", "Battery Run"),
            ("icon", ResourceRef(0x0108001E)),
            ("allowBackup", False),
        ],
    )
    + start("activity", [("name", ".MainActivity"), ("exported", True)])
    + start("intent-filter")
    + start("action", [("name", "android.intent.action.MAIN")])
    + end("action")
    + start("category", [("name", "android.intent.category.LAUNCHER")])
    + end("category")
    + end("intent-filter")
    + end("activity")
    + end("application")
    + end("manifest")
    + nsnode(0x101)
)
(OUTPUT / "AndroidManifest.xml").write_bytes(chunk(3, 8, b"", body))
# Package and sign v1 plus APK Signature Scheme v2 using the same local key.
unsigned = OUTPUT / f"Battery-Run-v{VERSION}-unsigned.apk"
signed = OUTPUT / f"Battery-Run-v{VERSION}-v1.apk"
final = OUTPUT / f"Battery-Run-v{VERSION}.apk"
key = OUTPUT / "local-signing.p12"
pw = "battery-run-local-build"

# Reuse the existing local signing identity when migrating from the old layout
# or when building a later versioned output folder.
if not key.exists():
    candidates = [P / "local-signing.p12"]
    candidates += sorted((P / "dist").glob("v*/local-signing.p12"), reverse=True)
    for source_key in candidates:
        if source_key.exists() and source_key != key:
            shutil.copy2(source_key, key)
            break

with zipfile.ZipFile(unsigned, "w", zipfile.ZIP_DEFLATED) as z:
    for name, path in [
        ("AndroidManifest.xml", OUTPUT / "AndroidManifest.xml"),
        ("classes.dex", OUTPUT / "classes.dex"),
        ("assets/index.html", P / "index.html"),
        ("assets/style.css", P / "style.css"),
        ("assets/app.js", P / "app.js"),
    ]:
        z.write(path, name)
if not key.exists():
    subprocess.run(
        [
            "keytool",
            "-genkeypair",
            "-keystore",
            str(key),
            "-storetype",
            "PKCS12",
            "-storepass",
            pw,
            "-alias",
            "battery-run",
            "-keyalg",
            "RSA",
            "-keysize",
            "2048",
            "-validity",
            "10000",
            "-dname",
            "CN=Battery Run Local Release",
        ],
        check=True,
    )
subprocess.run(
    [
        "jarsigner",
        "-keystore",
        str(key),
        "-storepass",
        pw,
        "-sigalg",
        "SHA256withRSA",
        "-digestalg",
        "SHA-256",
        "-signedjar",
        str(signed),
        str(unsigned),
        "battery-run",
    ],
    check=True,
)
private, cert, _ = pkcs12.load_key_and_certificates(key.read_bytes(), pw.encode())
orig = signed.read_bytes()
eocd = orig.rfind(b"PK\x05\x06")
cd = s.unpack_from("<I", orig, eocd + 16)[0]
assert orig[cd : cd + 4] == b"PK\x01\x02"
assert eocd + 22 + s.unpack_from("<H", orig, eocd + 20)[0] == len(orig)


def digest(parts):
    ds = []
    for part in parts:
        for i in range(0, len(part), 1048576):
            q = part[i : i + 1048576]
            ds.append(hashlib.sha256(b"\xa5" + u32(len(q)) + q).digest())
    return hashlib.sha256(b"\x5a" + u32(len(ds)) + b"".join(ds)).digest()


lp = lambda x: u32(len(x)) + x
alg = 0x0103
d = digest([orig[:cd], orig[cd:eocd], orig[eocd:]])
signeddata = (
    lp(lp(u32(alg) + lp(d))) + lp(lp(cert.public_bytes(Encoding.DER))) + lp(b"")
)
sig = private.sign(signeddata, padding.PKCS1v15(), hashes.SHA256())
pub = private.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
signer = lp(signeddata) + lp(lp(u32(alg) + lp(sig))) + lp(pub)
value = lp(lp(signer))
pair = u64(4 + len(value)) + u32(0x7109871A) + value
size = len(pair) + 24
block = u64(size) + pair + u64(size) + b"APK Sig Block 42"
e = bytearray(orig[eocd:])
s.pack_into("<I", e, 16, cd + len(block))
final.write_bytes(orig[:cd] + block + orig[cd:eocd] + e)
# Verify integrity against the assembled APK and v2 signer record.
a = final.read_bytes()
eo = a.rfind(b"PK\x05\x06")
co = s.unpack_from("<I", a, eo + 16)[0]
sz = s.unpack_from("<Q", a, co - 24)[0]
bs = co - sz - 8
assert a[co - 16 : co] == b"APK Sig Block 42" and bs == cd
re = bytearray(a[eo:])
s.pack_into("<I", re, 16, bs)
assert digest([a[:bs], a[co:eo], re]) == d
private.public_key().verify(sig, signeddata, padding.PKCS1v15(), hashes.SHA256())
with zipfile.ZipFile(final) as z:
    assert z.testzip() is None
    assert z.read("classes.dex") == bytes(buf)
    print(z.namelist())
print(
    "APK bytes:", final.stat().st_size, "DEX bytes:", len(buf), "v2 signature verified"
)
