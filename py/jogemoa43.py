from __future__ import annotations
import base64
import json
import os
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, quote, urlencode, urlparse
import requests

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    Cipher = algorithms = modes = None
try:
    from Crypto.Cipher import AES as CryptoAES
except ImportError:
    CryptoAES = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

if Cipher is not None:
    AES_BACKEND = "cryptography"
elif CryptoAES is not None:
    AES_BACKEND = "pycryptodome"
else:
    AES_BACKEND = "none"

_BRAND_B64 = "VEct54G16aOO"
SITE = "https://jogemoa43.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{"type_id": "korea", "type_name": "한국야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "china", "type_name": "중국야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "japan", "type_name": "일본야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "asia", "type_name": "동양야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "usporno", "type_name": "서양야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "bj", "type_name": "BJ야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "hentai", "type_name": "애니야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "etc", "type_name": "기타야동", "subcategories": None, "groups": [{"key": "sort", "name": "정렬", "value": [["전체", ""], ["일베", "day"], ["주베", "week"], ["월베", "hot"], ["추베", "good"]]}]}, {"type_id": "notice", "type_name": "공지사항", "subcategories": None, "groups": []}]
LEGACY_TID = {}
QUALITY_ORDER = ("1080", "720", "540", "480", "360")
_CACHE_DIR = None
_CACHE_MAX_FILES = 8
_CACHE_MAX_BYTES = 400 * 1024 * 1024
_CACHE_MAX_AGE = 6 * 3600
_STREAM_PORT = 0


class _PureAES128:
    _S = (
        99,124,119,123,242,107,111,197,48,1,103,43,254,215,171,118,202,130,201,125,250,89,71,240,
        173,212,162,175,156,164,114,192,183,253,147,38,54,63,247,204,52,165,229,241,113,216,49,21,
        4,199,35,195,24,150,5,154,7,18,128,226,235,39,178,117,9,131,44,26,27,110,90,160,82,59,214,
        179,41,227,47,132,83,209,0,237,32,252,177,91,106,203,190,57,74,76,88,207,208,239,170,251,67,
        77,51,133,69,249,2,127,80,60,159,168,81,163,64,143,146,157,56,245,188,182,218,33,16,255,243,
        210,205,12,19,236,95,151,68,23,196,167,126,61,100,93,25,115,96,129,79,220,34,42,144,136,70,
        238,184,20,222,94,11,219,224,50,58,10,73,6,36,92,194,211,172,98,145,149,228,121,231,200,55,
        109,141,213,78,169,108,86,244,234,101,122,174,8,186,120,37,46,28,166,180,198,232,221,116,31,
        75,189,139,138,112,62,181,102,72,3,246,14,97,53,87,185,134,193,29,158,225,248,152,17,105,
        217,142,148,155,30,135,233,206,85,40,223,140,161,137,13,191,230,66,104,65,153,45,15,176,84,
        187,22
    )
    _RCON = (0x00,0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1B,0x36)

    def __init__(self, key):
        if len(key) != 16:
            raise ValueError("AES-128 only")
        self._rk = self._expand(key)

    def _expand(self, key):
        s = self._S
        w = list(key)
        for i in range(4, 44):
            t0, t1, t2, t3 = w[-4], w[-3], w[-2], w[-1]
            if i % 4 == 0:
                t0, t1, t2, t3 = s[t1], s[t2], s[t3], s[t0]
                t0 ^= self._RCON[i // 4]
            base = (i - 4) * 4
            w.extend((w[base] ^ t0, w[base + 1] ^ t1, w[base + 2] ^ t2, w[base + 3] ^ t3))
        return w

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else ((a << 1) & 0xFF)

    def encrypt_block(self, block):
        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[i]
        for rnd in range(1, 10):
            s = [self._S[b] for b in s]
            s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
                 s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                t = a ^ b ^ c0 ^ d
                u = a
                a ^= t ^ self._xtime(a ^ b)
                b ^= t ^ self._xtime(b ^ c0)
                c0 ^= t ^ self._xtime(c0 ^ d)
                d ^= t ^ self._xtime(d ^ u)
                s[i], s[i + 1], s[i + 2], s[i + 3] = a, b, c0, d
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
        s = [self._S[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        for i in range(16):
            s[i] ^= rk[160 + i]
        return bytes(s)

    def decrypt_block(self, block):
        def mul(a, b):
            p = 0
            for _ in range(8):
                if b & 1:
                    p ^= a
                hi = a & 0x80
                a = (a << 1) & 0xFF
                if hi:
                    a ^= 0x1B
                b >>= 1
            return p

        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [self._SI[b] for b in s]
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                s[i] = mul(a, 0x0E) ^ mul(b, 0x0B) ^ mul(c0, 0x0D) ^ mul(d, 0x09)
                s[i + 1] = mul(a, 0x09) ^ mul(b, 0x0E) ^ mul(c0, 0x0B) ^ mul(d, 0x0D)
                s[i + 2] = mul(a, 0x0D) ^ mul(b, 0x09) ^ mul(c0, 0x0E) ^ mul(d, 0x0B)
                s[i + 3] = mul(a, 0x0B) ^ mul(b, 0x0D) ^ mul(c0, 0x09) ^ mul(d, 0x0E)
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [self._SI[b] for b in s]
        for i in range(16):
            s[i] ^= rk[i]
        return bytes(s)


_PureAES128._SI = tuple({v: i for i, v in enumerate(_PureAES128._S)}[i] for i in range(256))


def _aes_is_fast():
    return AES_BACKEND in ("cryptography", "pycryptodome")


def _pure_ctr_decrypt(key, counter, data):
    if not data:
        return b""
    counter = counter[:16].ljust(16, b"\0") if len(counter) >= 16 else counter.ljust(16, b"\0")
    aes = _PureAES128(key)
    ctr = int.from_bytes(counter, "big")
    out = bytearray()
    for offset in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        ctr = (ctr + 1) & ((1 << 128) - 1)
        chunk = data[offset:offset + 16]
        out.extend(c ^ k for c, k in zip(chunk, ks))
    return bytes(out)


def _pure_cbc_decrypt(key, iv, data):
    if not data:
        return b""
    if len(data) % 16:
        data = data[:len(data) - (len(data) % 16)]
    aes = _PureAES128(key)
    prev = (iv[:16] if len(iv) >= 16 else iv).ljust(16, b"\0")
    out = bytearray()
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        dec = aes.decrypt_block(block)
        out.extend(d ^ p for d, p in zip(dec, prev))
        prev = block
    return bytes(out)


def _aes_ctr_decrypt(key, counter, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CTR(counter)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CTR, nonce=b"", initial_value=counter).decrypt(data)
    return _pure_ctr_decrypt(key, counter, data)


def _aes_cbc_decrypt(key, iv, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CBC, iv).decrypt(data)
    return _pure_cbc_decrypt(key, iv, data)


def _cache_dir():
    global _CACHE_DIR
    if _CACHE_DIR and os.path.isdir(_CACHE_DIR):
        return _CACHE_DIR
    roots = (
        "/data/user/0/com.fongmi.android.oktv/cache",
        "/data/data/com.fongmi.android.oktv/cache",
        "/data/user/0/com.fongmi.android.tv/cache",
        "/data/data/com.fongmi.android.tv/cache",
        "/sdcard/Android/data/com.fongmi.android.oktv/cache",
        "/sdcard/Android/data/com.fongmi.android.tv/cache",
        "/sdcard/Download",
    )
    candidates = [os.path.join(root, "spider_cache") for root in roots]
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "spider_cache"))
    except Exception:
        pass
    try:
        candidates.append(os.path.join(os.getcwd(), "spider_cache"))
    except Exception:
        pass
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test = os.path.join(path, ".w")
            with open(test, "wb") as fh:
                fh.write(b"1")
            os.remove(test)
            _CACHE_DIR = path
            return path
        except Exception:
            continue
    _CACHE_DIR = tempfile.mkdtemp(prefix="spider_cache_")
    return _CACHE_DIR


def _get(url, headers=None, timeout=30, attempts=3):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}
    if headers:
        h.update(headers)
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=h, timeout=timeout)
            r.raise_for_status()
            r.encoding = r.encoding or "utf-8"
            if not r.text:
                raise RuntimeError("empty response")
            return r.text
        except Exception as err:
            last = err
            time.sleep(0.6 * (i + 1))
    raise RuntimeError("fetch failed: %s %s" % (url, last))


def _brand():
    return base64.b64decode(_BRAND_B64).decode("utf-8")


def _brand_mark(remark):
    brand = _brand()
    text = re.sub(r"[\s\u3000\u00a0]+", " ", str(remark or "")).strip()
    if not text:
        return brand
    if text.startswith(brand):
        return text
    return brand + " · " + text


def _stamp(result):
    rows = result.get("list") if isinstance(result, dict) else None
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                row["vod_remarks"] = _brand_mark(row.get("vod_remarks"))
    return result


def _item(x):
    x = x or {}
    return {
        "vod_id": str(x.get("vod_id") or ""),
        "vod_name": str(x.get("vod_name") or ""),
        "vod_pic": str(x.get("vod_pic") or ""),
        "vod_remarks": _brand_mark(x.get("vod_remarks")),
        "vod_content": str(x.get("vod_content") or ""),
    }


BOARD_CATEGORY = {"korea": "한국야동", "china": "중국야동", "japan": "일본야동", "asia": "동양야동", "usporno": "서양야동", "bj": "BJ야동", "hentai": "애니야동", "etc": "기타야동"}
SORT_ORDER = {"day": ("popular", 1), "week": ("popular", 7), "hot": ("popular", 30), "good": ("likes", 0)}


def _fmt_dur(sec):
    try:
        sec = int(sec or 0)
    except Exception:
        sec = 0
    if sec <= 0:
        return ""
    if sec >= 3600:
        return "%d:%02d:%02d" % (sec // 3600, (sec % 3600) // 60, sec % 60)
    return "%02d:%02d" % (sec // 60, sec % 60)


def _since(days):
    now = datetime.now(timezone(timedelta(hours=9))) - timedelta(days=int(days))
    return now.strftime("%Y-%m-%d")


def _row(item):
    dur = 0
    try:
        dur = int(item.get("dur") or item.get("duration") or 0)
    except Exception:
        dur = 0
    remark = _fmt_dur(dur) or str(item.get("datetime") or item.get("published_at") or "")[:10]
    return {
        "vod_id": str(item.get("id") or ""),
        "vod_name": str(item.get("title") or ""),
        "vod_pic": str(item.get("thumb") or item.get("thumbnail_url") or ""),
        "vod_remarks": remark,
        "vod_content": "",
    }


def _rows(items):
    return [_item(_row(it)) for it in (items or []) if isinstance(it, dict) and str(it.get("id") or "")]


def _embed_of(vid):
    try:
        data = json.loads(_get(SITE + "/ydapi/item/" + str(vid)))
        item = data.get("item") or {}
        return str(item.get("embed_url") or item.get("src") or "")
    except Exception:
        return ""


def _frame_url(embed):
    raw = str(embed or "").strip()
    raw = raw.replace("https://api.yadongapi.com/", "https://api.ydydapi1.com/")
    raw = raw.replace("https://api.ydydapi.com/", "https://api.ydydapi1.com/")
    m = re.match(r"^https?://[^/?#]+/v1/([^/?#]+)/player/(\d+)", raw)
    if not m:
        return ""
    return "https://api.ydydapi1.com/embed/frame?v=2611183#id=" + m.group(2) + "&k=" + quote(m.group(1), safe="")


def _empty_page(page):
    return _stamp({"page": page, "pagecount": 1, "limit": 0, "total": 0, "list": []})


def _media_total(vid):
    return 0


def _media_range(vid, start, end):
    return b""


def _stream_params(path):
    parsed = urlparse(path)
    q = parse_qs(parsed.query)
    vid = (q.get("vid") or q.get("id") or [""])[0]
    if not vid:
        vid = parsed.path.rsplit("/", 1)[-1].split(".")[0]
    return {"vid": vid, "q": (q.get("q") or [""])[0]}


def _parse_range(value, total):
    text = str(value or "").strip().lower()
    if not text.startswith("bytes=") or not total:
        return None
    spec = text[6:].split(",")[0].strip()
    if "-" not in spec:
        return None
    left, right = spec.split("-", 1)
    if not left:
        if not right.isdigit():
            return None
        length = min(int(right), total)
        return (total - length, total - 1) if length else "unsatisfiable"
    if not left.isdigit():
        return None
    start = int(left)
    end = int(right) if right.isdigit() else total - 1
    end = min(end, total - 1)
    if start >= total or start > end:
        return "unsatisfiable"
    return start, end


class _StreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return None

    def _fail(self, code, message):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(message)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(message)
        except OSError:
            pass

    def do_HEAD(self):
        self._serve(False)

    def do_GET(self):
        self._serve(True)

    def _serve(self, body):
        route = urlparse(self.path).path
        if not route.endswith(".mp4"):
            self._fail(404, b"not found")
            return
        params = _stream_params(self.path)
        total = _media_total(params["vid"])
        if not params["vid"] or not total:
            self._fail(502, b"media session failed")
            return
        requested = _parse_range(self.headers.get("Range"), total)
        if requested == "unsatisfiable":
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % total)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        start, end = requested if requested else (0, total - 1)
        data = _media_range(params["vid"], start, end) if body else b""
        self.send_response(206 if requested else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        if requested:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, total))
        self.end_headers()
        if body and data:
            try:
                self.wfile.write(data)
            except Exception:
                self.close_connection = True


def _start_stream_server():
    global _STREAM_PORT
    if _STREAM_PORT:
        return _STREAM_PORT
    for port in range(9990, 10000):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), _StreamHandler)
        except OSError:
            continue
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _STREAM_PORT = port
        return port
    return 0


class Spider(_BaseSpider):
    def getName(self):
        return "jogemoa43"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "video_mp4", "mime_type=video"))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def download(self, path, url):
        return ""

    def liveContent(self):
        return {}

    def isVPAYard(self, flag):
        return False

    def action(self, action):
        return ""

    def init(self, extend=""):
        return None

    def destroy(self):
        return None

    def homeContent(self, filter):
        class_list = [
            {"type_id": c["type_id"], "type_name": c["type_name"]}
            for c in CATEGORY_TREE
        ]
        filters = {}
        for c in CATEGORY_TREE:
            groups = []
            source_groups = []
            if c.get("subcategories"):
                source_groups.append(c["subcategories"])
            source_groups.extend(c.get("groups", []))
            for g in source_groups:
                opts = [{"n": n, "v": v} for n, v in g.get("value", [])]
                if not opts:
                    continue
                values = [{"n": "全部", "v": ""}]
                values += opts
                groups.append({"key": g["key"], "name": g["name"], "value": values})
            filters[c["type_id"]] = groups
        return _stamp({"class": class_list, "filters": filters, "list": []})

    def homeVideoContent(self):
        try:
            data = json.loads(_get(SITE + "/ydapi/?" + urlencode({"page": "1", "limit": "40"})))
            return _stamp({"list": _rows(data.get("items") or [])})
        except Exception:
            return _stamp({"list": []})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip()
        if "/" in raw:
            raw = raw.split("/", 1)[0]
        if ":" in raw:
            raw = raw.split(":", 1)[0]
        base = LEGACY_TID.get(raw, raw)
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        if not isinstance(extend, dict):
            extend = {}
        if base == "notice":
            try:
                data = json.loads(_get(SITE + "/live/notice?" + urlencode({"page": str(page)})))
            except Exception:
                return _empty_page(page)
            items = data.get("items") or []
            rows = []
            for it in items:
                if not isinstance(it, dict):
                    continue
                rows.append(_item({
                    "vod_id": "notice:" + str(it.get("id") or ""),
                    "vod_name": str(it.get("title") or ""),
                    "vod_pic": "",
                    "vod_remarks": str(it.get("datetime") or it.get("date") or "")[:10],
                    "vod_content": "",
                }))
            total = 0
            try:
                total = int(data.get("total") or len(items))
            except Exception:
                total = len(items)
            pages = 1
            try:
                pages = int(data.get("total_pages") or 1)
            except Exception:
                pages = 1
            return _stamp({"page": page, "pagecount": max(1, pages), "limit": len(rows), "total": total, "list": rows})
        cat = BOARD_CATEGORY.get(base)
        if cat is None:
            base = "korea"
            cat = BOARD_CATEGORY[base]
        params = {"page": str(page), "limit": "40", "category": cat}
        sort = str(extend.get("sort") or "").strip()
        spec = SORT_ORDER.get(sort)
        if spec:
            order, days = spec
            params["order"] = order
            if days:
                params["since"] = _since(days)
        try:
            data = json.loads(_get(SITE + "/ydapi/?" + urlencode(params)))
        except Exception:
            return _empty_page(page)
        items = data.get("items") or []
        total = 0
        try:
            total = int(data.get("total") or 0)
        except Exception:
            total = 0
        pages = 0
        try:
            pages = int(data.get("total_pages") or 0)
        except Exception:
            pages = 0
        if not pages and total:
            pages = (total + 39) // 40
        return _stamp({"page": page, "pagecount": max(1, pages), "limit": 40, "total": total, "list": _rows(items)})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        word = str(key or "").strip()
        if not word:
            return _empty_page(page)
        params = {"page": str(page), "limit": "40", "q": word}
        try:
            data = json.loads(_get(SITE + "/ydapi/?" + urlencode(params)))
        except Exception:
            return _empty_page(page)
        items = data.get("items") or []
        total = 0
        try:
            total = int(data.get("total") or 0)
        except Exception:
            total = 0
        pages = 0
        try:
            pages = int(data.get("total_pages") or 0)
        except Exception:
            pages = 0
        if not pages and total:
            pages = (total + 39) // 40
        return _stamp({"page": page, "pagecount": max(1, pages), "limit": 40, "total": total, "list": _rows(items)})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        board = ""
        vid = sid
        if ":" in sid:
            board, vid = sid.split(":", 1)
        vid = re.sub(r"\D", "", vid)
        if board == "notice":
            try:
                data = json.loads(_get(SITE + "/live/item?" + urlencode({"board": "notice", "id": vid})))
            except Exception:
                data = {}
            item = data.get("item") or {}
            body = re.sub(r"<[^>]+>", "", str(item.get("body") or ""))
            body = re.sub(r"\s+", " ", body).strip()
            date = str(item.get("datetime") or item.get("date") or "")[:10]
            return _stamp({"list": [{
                "vod_id": "notice:" + vid,
                "vod_name": str(item.get("title") or ""),
                "vod_pic": "",
                "vod_year": date[:4],
                "vod_area": "공지사항",
                "vod_director": "",
                "vod_actor": "",
                "vod_content": body,
                "vod_remarks": _brand_mark(date),
                "vod_play_from": "",
                "vod_play_url": "",
            }]})
        try:
            data = json.loads(_get(SITE + "/ydapi/item/" + vid))
        except Exception:
            data = {}
        item = data.get("item") or {}
        if not item:
            return _stamp({"list": [{
                "vod_id": vid,
                "vod_name": "",
                "vod_pic": "",
                "vod_year": "",
                "vod_area": "",
                "vod_director": "",
                "vod_actor": "",
                "vod_content": "",
                "vod_remarks": _brand_mark(""),
                "vod_play_from": "",
                "vod_play_url": "",
            }]})
        dur = 0
        try:
            dur = int(item.get("dur") or item.get("duration") or 0)
        except Exception:
            dur = 0
        views = 0
        try:
            views = int(item.get("views") or item.get("hit") or 0)
        except Exception:
            views = 0
        date = str(item.get("datetime") or item.get("published_at") or "")[:10]
        cat = str(item.get("category") or "")
        parts = [x for x in [cat, date, _fmt_dur(dur), ("조회수 " + str(views)) if views else ""] if x]
        return _stamp({"list": [{
            "vod_id": vid,
            "vod_name": str(item.get("title") or ""),
            "vod_pic": str(item.get("thumb") or item.get("thumbnail_url") or ""),
            "vod_year": date[:4],
            "vod_area": cat,
            "vod_director": "",
            "vod_actor": "",
            "vod_content": " · ".join(parts),
            "vod_remarks": _brand_mark(_fmt_dur(dur) or date),
            "vod_play_from": "조개모아",
            "vod_play_url": "본편$" + vid,
        }]})

    def _extract_direct(self, flag, vid):
        try:
            m = re.search(r"(\d+)", str(vid or ""))
            if not m:
                return "", {}
            num = m.group(1)
            embed = _embed_of(num)
            if embed:
                page = _get(embed)
                found = re.search(r"https://[^\s\"\'<>]+\.m3u8", page)
                if found:
                    return found.group(0), {"User-Agent": MEDIA_UA, "Referer": SITE + "/"}
                km = re.match(r"https?://[^/]+/v1/([^/]+)/player/(\d+)", embed)
                if km:
                    cand = "https://api.ydydapi1.com/v1/" + km.group(1) + "/playlist/" + num + "/index.m3u8"
                    try:
                        probe = _get(cand)
                        if "#EXTM3U" in probe:
                            return cand, {"User-Agent": MEDIA_UA, "Referer": SITE + "/"}
                    except Exception:
                        pass
            return "", {}
        except Exception:
            return "", {}

    def playerContent(self, flag, id, vipFlags=None):
        direct = ""
        direct_header = {}
        try:
            direct, direct_header = self._extract_direct(flag, id)
        except Exception:
            direct, direct_header = "", {}
        direct = str(direct or "").strip()
        if direct.startswith(("http://", "https://")):
            header = {"User-Agent": MEDIA_UA}
            if isinstance(direct_header, dict):
                header.update(direct_header)
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": direct,
                "header": header,
            }
        proxy = ""
        try:
            if hasattr(self, "getProxyUrl"):
                proxy = (self.getProxyUrl() or "").strip()
        except Exception:
            proxy = ""
        if proxy:
            sep = "&" if "?" in proxy else "?"
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": proxy + sep + urlencode({"id": str(id), "q": "1080"}),
                "header": {"User-Agent": MEDIA_UA},
            }
        port = 0
        try:
            if _media_total(str(id)):
                port = _start_stream_server()
        except Exception:
            port = 0
        if port:
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": "http://127.0.0.1:%d/stream.mp4?%s" % (port, urlencode({"vid": str(id), "q": "1080"})),
                "header": {"User-Agent": UA},
            }
        frame = ""
        try:
            num = re.search(r"(\d+)", str(id or ""))
            if num:
                frame = _frame_url(_embed_of(num.group(1)))
        except Exception:
            frame = ""
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": frame or (SITE + "/"),
            "header": {"User-Agent": UA},
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        param = param or {}
        vid = str(param.get("vid") or param.get("id") or param.get("mediaId") or "").strip()
        if not vid:
            for key, value in param.items():
                text = str(value or "").strip()
                if text.isdigit() and len(text) >= 10:
                    vid = text
                    break
        if not vid:
            return [400, "text/plain; charset=utf-8", b"missing vid"]
        return [500, "text/plain; charset=utf-8", b"media source not implemented"]


def _bind_brand():
    for name in ("homeContent", "homeVideoContent", "categoryContent", "searchContent", "detailContent"):
        method = getattr(Spider, name, None)
        if method is None:
            continue
        def make(fn):
            def inner(*args, **kwargs):
                return _stamp(fn(*args, **kwargs))
            return inner
        setattr(Spider, name, make(method))


_bind_brand()
