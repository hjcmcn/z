# -*- coding: utf-8 -*-
"""
央视频直播（央视频 / CCTV）—— BK-only 直播源 v1.0.1（2026-12-02）
兼容 TVBox / 影视仓 Spider 接口（Rocket Python 引擎）

来源：Gary's Club ysp-live v11.3 的 BK 线路（iOS 央视频接口 + TEA 签名），
只移植其中无状态的那一路；其余一概不做：
  - 不做设备协议（不注册、不建会话、不心跳、不走 4K/36M 线路）
  - 不做 JCE 回看、不做伴生引擎、不做本地网关
画质：BK 线路 1080p（3 个剧场 720p）；64 台一次到位。
取播：每次现算 TEA cKey 调 BK 接口拿 playurl，直接返回 m3u8 直链（parse 0）。
v1.0.1 改动：不再取主播放列表下钻变体——沙箱实测 BK 回的 playurl 本身已是
分集播放列表（481B、0 个 #EXT-X-STREAM-INF），下钻只是白白多一次约 4 秒请求；
同实例内 BK 地址缓存 240 秒（BK 有效期 300 秒），同一台 4 分钟内重播/切回不再
重新调 BK。首播仍受 BK 首呼慢影响（沙箱约 23 秒，手机国内 IP 待实测）。

注意：
  - BK 接口有地区限制：返回含“地区/版权”字样即该台被锁，脚本
    直接报“地区受限”，不硬修；手机上须用国内 IP 播，VPN 开着
    很可能直接 451，先关 VPN 再试（与柚子同款教训）。
  - 脚本内嵌 TEA 签名所需的常量（算 cKey 必须），与其它脚本内嵌
    密钥同类做法；作者的 AK 与 RSA 公钥 BK 用不着，未引入。
"""

import base64
import json
import os
import re
import struct
import time
import urllib.parse
import uuid

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider:
        pass

try:
    import requests
except ImportError:
    raise ImportError("请安装: pip install requests")


# ---------------- BK 接口常量 ----------------
_BK_HOST = "https://bkliveinfo.ysp.cctv.cn/"
_BK_UA = "qqlive"
_BK_REFERER = "https://live.cctv.cn/"
_CK_PLATFORM = 4330403
_CK_APPVER = "V8.22.1035.3031"
_CK_TEA = bytes.fromhex('59b2f7cf725ef43c34fdd7c123411ed3')
_CK_GTEA = bytes.fromhex('110DBEC10C23E7D2E56A1CAD6914EF1B')
_CK_XOR = bytes([132, 46, 237, 8, 240, 102, 230, 234, 72, 180, 202, 169, 145, 237, 111, 243])
_CK_GXOR = bytes([179, 201, 83, 160, 105, 19, 173, 77])
_BK_H264 = base64.b64encode(b'H(30:1080,60:1080|30:1080,60:1080)').decode()

LOGO_BASE = "https://garysclub.sharewithyou.dpdns.org/logos/ysp-live-logos"

# (slug, 中文名, sid, pid, defn) —— defn: fhd=1080p, shd=720p
CHANNELS = [
    ('cctv1', 'CCTV-1 综合', '2024078201', '600001859', 'fhd'),
    ('cctv2', 'CCTV-2 财经', '2024075401', '600001800', 'fhd'),
    ('cctv3', 'CCTV-3 综艺', '2024068501', '600001801', 'fhd'),
    ('cctv4', 'CCTV-4 中文国际', '2029797101', '600001814', 'fhd'),
    ('cctv5', 'CCTV-5 体育', '2024078401', '600001818', 'fhd'),
    ('cctv5p', 'CCTV-5+ 体育赛事', '2024078001', '600001817', 'fhd'),
    ('cctv6', 'CCTV-6 电影', '2013693901', '600108442', 'fhd'),
    ('cctv7', 'CCTV-7 国防军事', '2024072001', '600004092', 'fhd'),
    ('cctv8', 'CCTV-8 电视剧', '2029793001', '600001803', 'fhd'),
    ('cctv9', 'CCTV-9 纪录', '2024078601', '600004078', 'fhd'),
    ('cctv10', 'CCTV-10 科教', '2024078701', '600001805', 'fhd'),
    ('cctv11', 'CCTV-11 戏曲', '2027248701', '600001806', 'fhd'),
    ('cctv12', 'CCTV-12 社会与法', '2027248801', '600001807', 'fhd'),
    ('cctv13', 'CCTV-13 新闻', '2029797201', '600001811', 'fhd'),
    ('cctv14', 'CCTV-14 少儿', '2027248901', '600001809', 'fhd'),
    ('cctv15', 'CCTV-15 音乐', '2027249001', '600001815', 'fhd'),
    ('cctv16', 'CCTV-16 奥林匹克', '2027249101', '600098637', 'fhd'),
    ('cctv164k', 'CCTV-16 4K', '2027249301', '600099502', 'fhd'),
    ('cctv17', 'CCTV-17 农业农村', '2027249401', '600001810', 'fhd'),
    ('cctv4k', 'CCTV-4K 超高清', '2029810301', '600002264', 'fhd'),
    ('cctv8k', 'CCTV-8K 超高清', '2026774101', '600156816', 'fhd'),
    ('cgtn', 'CGTN', '2024181701', '600014550', 'fhd'),
    ('cgtnfr', 'CGTN 法语', '2024181801', '600084704', 'fhd'),
    ('cgtnru', 'CGTN 俄语', '2024181901', '600084758', 'fhd'),
    ('cgtnar', 'CGTN 阿拉伯语', '2024182001', '600084782', 'fhd'),
    ('cgtnes', 'CGTN 西班牙语', '2024182101', '600084744', 'fhd'),
    ('cgtndoc', 'CGTN 纪录', '2024182301', '600084781', 'fhd'),
    ('cctvfyjc', 'CCTV 风云剧场', '2025637102', '600099658', 'shd'),
    ('cctvdyjc', 'CCTV 第一剧场', '2026874202', '600099655', 'shd'),
    ('cctvhjjc', 'CCTV 怀旧剧场', '2026874302', '600099620', 'shd'),
    ('bjws', '北京卫视', '2024052703', '600002309', 'fhd'),
    ('jsws', '江苏卫视', '2024171103', '600002521', 'fhd'),
    ('dfws', '东方卫视', '2024054503', '600002483', 'fhd'),
    ('zjws', '浙江卫视', '2024054703', '600002520', 'fhd'),
    ('hnws', '湖南卫视', '2024054803', '600002475', 'fhd'),
    ('hbws', '湖北卫视', '2024171203', '600002508', 'fhd'),
    ('gdws', '广东卫视', '2024060903', '600002485', 'fhd'),
    ('gxws', '广西卫视', '2024060703', '600002509', 'fhd'),
    ('hljws', '黑龙江卫视', '2029797003', '600002498', 'fhd'),
    ('hainanws', '海南卫视', '2024055603', '600002506', 'fhd'),
    ('cqws', '重庆卫视', '2024061103', '600002531', 'fhd'),
    ('szws', '深圳卫视', '2024061303', '600002481', 'fhd'),
    ('scws', '四川卫视', '2024061403', '600002516', 'fhd'),
    ('henanws', '河南卫视', '2029797303', '600002525', 'fhd'),
    ('dnws', '东南卫视', '2024061503', '600002484', 'fhd'),
    ('gzws', '贵州卫视', '2024061603', '600002490', 'fhd'),
    ('jxws', '江西卫视', '2024061703', '600002503', 'fhd'),
    ('lnws', '辽宁卫视', '2024171303', '600002505', 'fhd'),
    ('ahws', '安徽卫视', '2024171403', '600002532', 'fhd'),
    ('hebws', '河北卫视', '2024171503', '600002493', 'fhd'),
    ('sdws', '山东卫视', '2029787903', '600002513', 'fhd'),
    ('tjws', '天津卫视', '2019927003', '600152137', 'fhd'),
    ('jlws', '吉林卫视', '2025561503', '600190405', 'fhd'),
    ('saxws', '陕西卫视', '2029795103', '600190400', 'fhd'),
    ('nxws', '宁夏卫视', '2025608503', '600190737', 'fhd'),
    ('nmgws', '内蒙古卫视', '2025561203', '600190401', 'fhd'),
    ('ynws', '云南卫视', '2025561303', '600190402', 'fhd'),
    ('shanxiws', '山西卫视', '2025560803', '600190407', 'fhd'),
    ('gsws', '甘肃卫视', '2025561703', '600190408', 'fhd'),
    ('qhws', '青海卫视', '2025559103', '600190406', 'fhd'),
    ('xizangws', '西藏卫视', '2025558003', '600190403', 'fhd'),
    ('xjws', '新疆卫视', '2050898603', '600152138', 'fhd'),
    ('cetv1', 'CETV-1', '2022823801', '600171827', 'fhd'),
    ('guoxue', '国学频道', '2029360403', '600213139', 'fhd'),
]

# 别名 → 规范 slug（原网关同款映射）
ALIAS_MAP = {
    'anhuiws': 'ahws', 'beijingws': 'bjws', 'cctv16hd': 'cctv16', 'cctv5plus': 'cctv5p',
    'cctvdiyijuchang': 'cctvdyjc', 'cctvfengyunjuchang': 'cctvfyjc', 'cctvhuaijiujuchang': 'cctvhjjc',
    'cgtnalaboyu': 'cgtnar', 'cgtneyu': 'cgtnru', 'cgtnfayu': 'cgtnfr', 'cgtnwaiyujilu': 'cgtndoc',
    'cgtnxibanyayu': 'cgtnes', 'chongqingws': 'cqws', 'dongfangws': 'dfws', 'fujiandongnanws': 'dnws',
    'guangdongws': 'gdws', 'guangxiws': 'gxws', 'guizhouws': 'gzws', 'hebeiws': 'hebws',
    'heilongjiangws': 'hljws', 'hubeiws': 'hbws', 'hunanws': 'hnws', 'jiangsuws': 'jsws',
    'jiangxiws': 'jxws', 'jilinws': 'jlws', 'liaoningws': 'lnws', 'neimengguws': 'nmgws',
    'ningxiaws': 'nxws', 'qinghaiws': 'qhws', 'shandongws': 'sdws', 'shannxiws': 'saxws',
    'shenzhenws': 'szws', 'sichuanws': 'scws', 'tianjinws': 'tjws', 'xinjiangws': 'xjws',
    'yunnanws': 'ynws', 'zhejiangws': 'zjws',
}


def _group_of(slug):
    s = slug.lower()
    if s.startswith("cctv") or s.startswith("cgtn"):
        return "央视"
    return "卫视"


class BroadcastRestricted(Exception):
    """BK 接口返回地区/版权限制（该台被锁，通常是出口 IP 不在国内）。"""
    pass


# ---------------- TEA 签名（cKey） ----------------
def _u32(v):
    return v & 4294967295


def _tea_blk(blk, key):
    y, z = struct.unpack('>2I', blk)
    k = struct.unpack('>4I', key)
    s = 0
    for _ in range(16):
        s = _u32(s + 2654435769)
        y = _u32(y + _u32(_u32(_u32(z << 4) + k[0]) ^ _u32(z + s) ^ _u32((z >> 5) + k[1])))
        z = _u32(z + _u32(_u32(_u32(y << 4) + k[2]) ^ _u32(y + s) ^ _u32((y >> 5) + k[3])))
    return struct.pack('>2I', y, z)


def _cksum(buf):
    v = 0
    for b in buf:
        v = 131 * v + b & 2147483647
    return v


def _tea_pkt(data, key):
    pad = (8 - (len(data) + 10) % 8) % 8
    plain = bytes([os.urandom(1)[0] & 248 | pad]) + os.urandom(pad) + os.urandom(2) + data + bytes(7)
    out, pp, pc = (b'', bytes(8), bytes(8))
    for off in range(0, len(plain), 8):
        mixed = bytes((a ^ b for a, b in zip(plain[off:off + 8], pc)))
        enc = _tea_blk(mixed, key)
        cipher = bytes((a ^ b for a, b in zip(enc, pp)))
        out += cipher
        pp, pc = (mixed, cipher)
    return out


def _lp(s):
    d = s.encode() if isinstance(s, str) else s
    return struct.pack('>H', len(d)) + d


def _ck_guard(ts, guid):
    def tail(v):
        t = str(v)
        return t[-5:] if len(t) >= 5 else ''
    body = struct.pack('>I', ts) + _lp(tail(guid)) + _lp(tail('null')) + _lp(tail('null')) + _lp('-1')
    plain = _lp(body)
    enc = _tea_pkt(plain, _CK_GTEA) + struct.pack('>I', _cksum(plain))
    enc = bytes((a ^ _CK_GXOR[i & 7] for i, a in enumerate(enc)))
    return enc.hex().upper()


def _ckey(channel_id):
    ts = int(time.time())
    guid = os.urandom(16).hex()
    guard = _ck_guard(ts, guid)
    uid = os.urandom(4).hex().upper()
    body = bytes.fromhex('0000004200000004000004d2') + struct.pack('>I', _CK_PLATFORM) + struct.pack('>I', 0) + struct.pack('>I', ts) + _lp('dcgh') + _lp('_zj1A5Gh6QYcxWjIUGos2w==') + _lp(_CK_APPVER) + _lp(str(channel_id)) + _lp(guid) + struct.pack('>I', 1) + struct.pack('>I', 1) + _lp(uid) + _lp('nil') + _lp('57eab0c4-2c58-44c6-8ae9-dd2757525dc5') + _lp('nil') + _lp('v0.1.000') + _lp('com.cctv.yangshipin.app.iphone') + _lp(str(_CK_PLATFORM)) + _lp('ex_json_bus') + _lp('ex_json_vs') + _lp(guard)
    pkt = bytearray(struct.pack('>H', len(body)) + body)
    pkt[18:22] = struct.pack('>I', _cksum(bytes(pkt)))
    pkt = bytes(pkt)
    enc = _tea_pkt(pkt, _CK_TEA) + struct.pack('>I', _cksum(pkt))
    enc = bytes((a ^ _CK_XOR[i & 15] for i, a in enumerate(enc)))
    b64 = base64.b64encode(enc).decode().replace('+', '_').replace('/', '-').rstrip('=')
    return {'cKey': '--01' + b64, 'guid': guid, 'ts': ts, 'flowId': '%s_%d' % (uuid.uuid4().hex.upper(), _CK_PLATFORM)}


class Spider(BaseSpider):
    def __init__(self):
        self.session = requests.Session()
        # BK 接口沙箱实测约 23s 才回包（出口路径慢，与客户端/参数无关，
        # requests/urllib/curl 三路同为 22.5-22.7s），故放宽到 30s；
        # 手机国内 IP 预期快得多，超时只在接口真死时才触发。
        self.timeout = 30
        self.playlist_timeout = 15
        self._bk_cache = {}  # sid -> (ts, urls)，BK 地址有效期 300 秒，缓存 240 秒
        self._by_slug = {}
        self._order = []
        for slug, name, sid, pid, defn in CHANNELS:
            self._by_slug[slug] = {
                'slug': slug, 'name': name, 'sid': sid, 'pid': pid, 'defn': defn,
                'logo': "%s/%s.png" % (LOGO_BASE, slug),
                'group': _group_of(slug),
            }
            self._order.append(slug)

    def getName(self):
        return "央视频直播"

    def init(self, extend=""):
        pass

    # ---------------- 内部：BK 取流 ----------------
    def _bk_playurls(self, meta):
        """调 BK 接口拿 playurl + 备用地址列表（已按原网关去重、过滤）。"""
        now = time.time()
        hit = self._bk_cache.get(meta['sid'])
        if hit and now - hit[0] < 240:
            return hit[1]
        t = _ckey(meta['sid'])
        q = {
            'atime': '120', 'livepid': meta['pid'], 'cnlid': meta['sid'],
            'appVer': _CK_APPVER, 'app_version': '300090', 'caplv': '1', 'cmd': '2',
            'defn': meta['defn'], 'device': 'iPhone', 'encryptVer': '4.2',
            'getpreviewinfo': '0', 'hevclv': '0', 'lang': 'zh-Hans_CN',
            'livequeue': '0', 'logintype': '1', 'nettype': '1', 'newnettype': '1',
            'newplatform': str(_CK_PLATFORM), 'platform': str(_CK_PLATFORM),
            'sdtfrom': 'v3021', 'spacode': '23', 'spaudio': '1', 'spdemuxer': '6',
            'spdrm': '2', 'spdynamicrange': '1', 'spflv': '1', 'spflvaudio': '1',
            'sphdrfps': '60', 'sphttps': '1', 'spvcode': _BK_H264, 'spvideo': '4',
            'stream': '1', 'system': '1', 'sysver': 'ios18.2.1', 'uhd_flag': '0',
            'cKey': t['cKey'], 'guid': t['guid'], 'fntick': str(t['ts']),
            'flowid': t['flowId'], 'playbacktime': '0',
        }
        r = self.session.get(
            _BK_HOST, params=q,
            headers={'User-Agent': _BK_UA, 'Accept': 'application/json'},
            timeout=self.timeout,
        )
        r.raise_for_status()
        p = r.json()
        if int(p.get('iretcode', -1)) != 0:
            reason = str(p.get('errinfo', ''))
            if ('地区' in reason and '版权' in reason) or ('版权方' in reason and '暂停提供直播' in reason):
                raise BroadcastRestricted(reason or '该台地区受限')
            raise RuntimeError('iretcode=%s %s' % (p.get('iretcode'), reason))
        urls = []
        if p.get('playurl'):
            urls.append(p['playurl'])
        bu = p.get('backurl_list') or p.get('backurlList') or p.get('backurl')
        if isinstance(bu, list):
            for it in bu:
                urls.append(it if isinstance(it, str) else it.get('url') or it.get('playurl') or '')
        elif isinstance(bu, str):
            urls.extend(x.strip() for x in re.split(r'[;,]\s*(?=https?://)', bu) if x.strip())
        urls = [u for u in dict.fromkeys(urls) if u and '.cctv.' in u]
        if not urls:
            raise RuntimeError('no playurl')
        self._bk_cache[meta['sid']] = (time.time(), urls)
        return urls

    def _http_text(self, url):
        r = self.session.get(
            url,
            headers={
                'User-Agent': _BK_UA,
                'Referer': _BK_REFERER,
                'Accept': 'application/vnd.apple.mpegurl,application/json,*/*',
            },
            timeout=self.playlist_timeout,
        )
        r.raise_for_status()
        return r.content.decode('utf-8', 'replace'), r.url

    def _resolve_variant(self, url, depth=0):
        """取主播放列表，下钻第一个变体，返回分集播放列表的绝对地址。"""
        text, final = self._http_text(url)
        if '#EXTM3U' not in text:
            raise ValueError('not a playlist: %s' % final)
        if depth < 2:
            lines = text.splitlines()
            for i, ln in enumerate(lines):
                if ln.strip().startswith('#EXT-X-STREAM-INF'):
                    for j in range(i + 1, len(lines)):
                        s = lines[j].strip()
                        if s and (not s.startswith('#')):
                            return self._resolve_variant(urllib.parse.urljoin(final, s), depth + 1)
                    break
        return final

    # ---------------- 列表 ----------------
    def _item(self, slug):
        m = self._by_slug[slug]
        q = '1080P' if m['defn'] == 'fhd' else '720P'
        return {
            "vod_id": slug,
            "vod_name": m['name'],
            "vod_pic": m['logo'],
            "vod_remarks": "直播·%s" % q,
        }

    def homeContent(self, filter):
        classes = [
            {"type_id": "all", "type_name": "全部"},
            {"type_id": "cctv", "type_name": "央视"},
            {"type_id": "weishi", "type_name": "卫视"},
        ]
        return {"class": classes, "filters": {}}

    def homeVideoContent(self):
        return {"list": [self._item(s) for s in self._order]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg or 1)
        except Exception:
            page = 1
        tid = str(tid or "all")
        if tid == "cctv":
            slugs = [s for s in self._order if self._by_slug[s]['group'] == "央视"]
        elif tid == "weishi":
            slugs = [s for s in self._order if self._by_slug[s]['group'] == "卫视"]
        else:
            slugs = list(self._order)
        if page > 1:
            return {"list": [], "page": page, "pagecount": 1, "limit": 64, "total": len(slugs)}
        return {
            "list": [self._item(s) for s in slugs],
            "page": 1,
            "pagecount": 1,
            "limit": 64,
            "total": len(slugs),
        }

    # ---------------- 详情 ----------------
    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        slug = str(ids[0]).strip("/").lower()
        slug = ALIAS_MAP.get(slug, slug)
        m = self._by_slug.get(slug)
        if not m:
            return {"list": []}
        q = '1080P' if m['defn'] == 'fhd' else '720P'
        vod = {
            "vod_id": slug,
            "vod_name": m['name'],
            "vod_pic": m['logo'],
            "vod_content": "央视频直播·%s·%s" % (m['group'], q),
            "vod_actor": "",
            "vod_director": "",
            "vod_area": "央视频",
            "vod_year": "",
            "vod_remarks": "直播·%s" % q,
            "vod_play_from": "直播",
            "vod_play_url": "直播$%s" % slug,
        }
        return {"list": [vod]}

    # ---------------- 搜索 ----------------
    def searchContent(self, key, quick=False, pg="1"):
        kw = str(key or "").strip().lower()
        if not kw:
            return {"list": [], "page": 1, "pagecount": 1, "limit": 64, "total": 0}
        hits = []
        for s in self._order:
            m = self._by_slug[s]
            if kw in m['name'].lower() or kw in s or kw in m['group']:
                hits.append(s)
        return {
            "list": [self._item(s) for s in hits],
            "page": 1,
            "pagecount": 1,
            "limit": 64,
            "total": len(hits),
        }

    # ---------------- 取播 ----------------
    def playerContent(self, flag, id, vipFlags=None):
        slug = str(id or "").strip()
        if "|" in slug:
            slug = slug.split("|")[0]
        slug = slug.strip("/").lower()
        slug = ALIAS_MAP.get(slug, slug)
        m = self._by_slug.get(slug)
        if not m:
            raise RuntimeError("未知频道: %s" % slug)
        urls = self._bk_playurls(m)
        # BK 回的 playurl 本身已是分集播放列表（沙箱实测 481B、0 变体），
        # ExoPlayer 可直接播；不再下钻，省一次播放列表请求。
        # _resolve_variant 保留备用，不再调用。
        return {
            "parse": 0,
            "url": urls[0],
            "header": json.dumps({
                "User-Agent": _BK_UA,
                "Referer": _BK_REFERER,
            }, ensure_ascii=False),
        }
