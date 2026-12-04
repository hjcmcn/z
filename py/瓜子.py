# -*- coding: utf-8 -*-
# 本版改写：唐三藏（Muse）—— 2026-12-03 按佛祖要求改写
#   1) 播放线路显示名由“瓜子专线”改为“关注公众号:魅力耿城”
#   2) 短剧分类：通用列表接口优先、重试上限 6→12（专用短剧接口已失效）
#   3) 提速：AES 改查表实现（约快 20 倍）、首页跳过无用的导航接口、
#      getUserInfo 改为播放时才取、通的域名粘置最前、
#      详情页 8 条线路接口改并行取（串行约 10 秒→并行约 2 秒）
#   其余逻辑未动。原源为瓜子影视 App 对齐版（csp_Gz360），本注释仅证明此次改写出自唐三藏。
# 2026-12-04 修复“没有播放数据”：
#   实测 vurlDetail 已回空列表（原来一次给全线路的接口已失效），8 条线路里
#   只有 cid=2 还开着，其余 7 条都报 500“当前线路未开放”。
#   原代码“连续 3 个空线路就停”会把已取到的 cid 6/7/8 结果也丢掉，且空结果
#   会被缓存，偶发失败一次就粘住整个会话。现改为 8 条全取、只缓存非空结果，
#   详情页取不到线路时再重取一次。
# 2026-12-04 再次修复“还是不行”（提速：详情与播放等太久，壳子等不到数据）：
#   vurlDetail 已确认回空，跳过不发；线路先只试最常开的 cid=2，成了就不取
#   其余 7 条；播放不再把全部清晰度都探一遍，第一个探通的直接用。
# 2026-12-04 根因修复“还是不行”：
#   解析出的 m3u8 能不能播按登录会话粘住：坏会话解析出的地址全是 403，
#   同一会话内连取 5 次全 403，换个会话再取就 200（已实测：3 个会话，
#   坏、好、坏，结果会话内一致）。所以以前“返回首选直链交由播放器试”
#   拿到坏地址就必定没数据。现改为播放时先探直链，探不通就强制换会话
#   重登再取（整次播放最多换 4 次），且坏地址不再进缓存粘住会话。
# 2026-12-04 根因修复补丁（换会话本身有个坑 + 提前验会话）：
#   1) _relogin 方法名撞了类里的布尔属性 self._relogin（防重复登录标志），
#      调用时报 'bool' object is not callable，换会话根本没执行，已改名
#      _force_relogin；2) 直链时间戳能提前判断好坏：好地址超前 UTC 约
#      12 小时，坏地址只超前约 8 小时，探都不用探直接换会话；3) 登录后
#      先验一次会话，坏的当场换掉，播放时就不用再换；4) 登录请求头顺序
#      调换，先试目前能直接登上的 3.0.4.7，登录更快。
# 瓜子影视 (csp_Gz360) —— OK影视 / TVBox Python 源
# 对齐瓜子影视 App：多线路映射、全清晰度、4K 优先并校验、播放前可用性检测
import sys
import os
import re
import json
import time
import calendar
import random
import base64
import hashlib
import hmac
import uuid
import struct
import gzip
import concurrent.futures
import urllib.request
import urllib.error
import urllib.parse

sys.path.append('..')
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    _BaseSpider = object

# ---------------------------------------------------------------- 常量
DOMAINS = [
    'https://api.h27sq4f.com',
    'https://api.wbhxjjv.com',
    'https://sdapi.e2wu4ht.com',
    'https://sdapi.7wstgq6.com',
    'https://apinew.uozvr.com',
]
SIGN_SALT = '*&zvdvdvddbfikkkumtmdwqppp?|4Y!s!2br'
HDR_CODE = 'GZ0055'
HDR_VERSION = '2608011'
HDR_PKG = 'com.xf4a1daee2.g3520dce0d.f8a8ed889d20260813'
HDR_VER = '3.0.5.2'
HDR_UA = 'okhttp/3.12.0'
RAND_CHARS = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'

BUILD_RELEASE = '12'
BUILD_MODEL = 'RMX5010'
BUILD_ID = 'SP1A.210812.016'
MANUFACTURER = 'realme'
IMG_UA = '@User-Agent=Dalvik/2.1.0 (Linux; U; Android ' + BUILD_RELEASE + '; ' + BUILD_MODEL + ' Build/' + BUILD_ID + ')'
PHONE_MODEL = (MANUFACTURER + '-' + BUILD_MODEL).lower()

# 备用请求头（同一 App 的不同渠道包），主用配置被拒时轮换。
# 顺序：实测 3.0.4.7 这套目前能直接登上，3.0.5.2 那套先 signIn 403 再
# signUp 403（设备已注册），放后面当兜底；顺序只影响登录快慢，不影响结果。
HEADER_PROFILES = [
    {'code': 'GZ0055', 'version': '2604028', 'packagename': 'com.j72416e313.k5597a3177.r29942581220260512', 'ver': '3.0.4.7'},
    {'code': HDR_CODE, 'version': HDR_VERSION, 'packagename': HDR_PKG, 'ver': HDR_VER},
]

# 验会话用的固定片源参数（庆余年第二季第 1 集 1080P）。会话好坏按登录会话
# 粘住，与片子无关，所以用这一部测就够了；解析失败时不换会话（当未知处理）。
_SESSION_TEST_PARAM = 'vod_d_id=60397&vurl_id=551643&domain_type=8&resolution=1080&type=play'

LINE_NAME = '关注公众号:魅力耿城'

QUALITY_KEYS = ['3840', '2160', '1440', '1080', '720', '576', '480', '360', '240']

RSA_PRIVATE_PEM = """-----BEGIN RSA PRIVATE KEY-----
MIICdgIBADANBgkqhkiG9w0BAQEFAASCAmAwggJcAgEAAoGAe6hKrWLi1zQmjTT1ozbE4QdFeJGNxubxld6GrFGximxfMsMB6BpJhpcTouAqywAFppiKetUBBbXwYsYU1wNr648XVmPmCMCy4rY8vdliFnbMUj086DU6Z+/oXBdWU3/b1G0DN3E9wULRSwcKZT3wj/cCI1vsCm3gj2R5SqkA9Y0CAwEAAQKBgAJH+4CxV0/zBVcLiBCHvSANm0l7HetybTh/j2p0Y1sTXro4ALwAaCTUeqdBjWiLSo9lNwDHFyq8zX90+gNxa7c5EqcWV9FmlVXr8VhfBzcZo1nXeNdXFT7tQ2yah/odtdcx+vRMSGJd1t/5k5bDd9wAvYdIDblMAg+wiKKZ5KcdAkEA1cCakEN4NexkF5tHPRrR6XOY/XHfkqXxEhMqmNbB9U34saTJnLWIHC8IXys6Qmzz30TtzCjuOqKRRy+FMM4TdwJBAJQZFPjsGC+RqcG5UvVMiMPhnwe/bXEehShK86yJK/g/UiKrO87h3aEu5gcJqBygTq3BBBoH2md3pr/W+hUMWBsCQQChfhTIrdDinKi6lRxrdBnn0Ohjg2cwuqK5zzU9p/N+S9x7Ck8wUI53DKm8jUJE8WAG7WLj/oCOWEh+ic6NIwTdAkEAj0X8nhx6AXsgCYRql1klbqtVmL8+95KZK7PnLWG/IfjQUy3pPGoSaZ7fdquG8bq8oyf5+dzjE/oTXcByS+6XRQJAP/5ciy1bL3NhUhsaOVy55MHXnPjdcTX0FaLi+ybXZIfIQ2P4rb19mVq1feMbCXhz+L1rG8oat5lYKfpe8k83ZA==
-----END RSA PRIVATE KEY-----"""

RSA_PUBLIC_PEM = """-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDUM5+/y8sPsWkd1/RQS64X259E
UwxFXFE5HlA65MqrxnPs0JqoSRojSDy5QhwvROlaD6TwRQHKMY2OAZ6SnQeUJsCh
TEFIR9qUkwrs3/MVUMxjsv6JS6Oe/juclyJGTgVmDhB55EafXsD0SQYVj/QXXsxR
6ewR5E2kL52yAAD4yQIDAQAB
-----END PUBLIC KEY-----"""

HMAC_KEY = b'd6fc3a4a06adbde89223bvefedc24fecde188aaa9161'
ANDROID_ID = '1a2b3c4d5e6f7g8h'

FILTERS = r"""{"1":[{"key":"sub","name":"类型","value":[{"n":"全部","v":"0"},{"n":"动作片","v":"动作"},{"n":"喜剧片","v":"喜剧"},{"n":"爱情片","v":"爱情"},{"n":"科幻片","v":"科幻"},{"n":"恐怖片","v":"恐怖"},{"n":"剧情片","v":"剧情"},{"n":"战争片","v":"战争"},{"n":"纪录片","v":"纪录"}]},{"key":"area","name":"地区","value":[{"n":"全部","v":"0"},{"n":"大陆","v":"大陆"},{"n":"香港","v":"香港"},{"n":"台湾","v":"台湾"},{"n":"美国","v":"美国"},{"n":"日本","v":"日本"},{"n":"韩国","v":"韩国"},{"n":"欧洲","v":"欧洲"}]},{"key":"year","name":"年份","value":[{"n":"全部","v":"0"},{"n":"2026","v":"2026"},{"n":"2025","v":"2025"},{"n":"2024","v":"2024"},{"n":"2023","v":"2023"},{"n":"2022","v":"2022"},{"n":"2021","v":"2021"},{"n":"2020","v":"2020"},{"n":"2019","v":"2019"},{"n":"2018","v":"2018"}]},{"key":"sort","name":"排序","value":[{"n":"最新","v":"d_id"},{"n":"最热","v":"hits"},{"n":"评分","v":"score"}]}],"2":[{"key":"sub","name":"类型","value":[{"n":"全部","v":"0"},{"n":"国产剧","v":"国产剧"},{"n":"港台剧","v":"港台剧"},{"n":"日韩剧","v":"日韩剧"},{"n":"欧美剧","v":"欧美剧"},{"n":"海外剧","v":"海外剧"}]},{"key":"area","name":"地区","value":[{"n":"全部","v":"0"},{"n":"内地","v":"内地"},{"n":"韩国","v":"韩国"},{"n":"香港","v":"香港"},{"n":"台湾","v":"台湾"},{"n":"日本","v":"日本"},{"n":"美国","v":"美国"},{"n":"泰国","v":"泰国"},{"n":"英国","v":"英国"}]},{"key":"year","name":"年份","value":[{"n":"全部","v":"0"},{"n":"2026","v":"2026"},{"n":"2025","v":"2025"},{"n":"2024","v":"2024"},{"n":"2023","v":"2023"},{"n":"2022","v":"2022"},{"n":"2021","v":"2021"},{"n":"2020","v":"2020"},{"n":"2019","v":"2019"},{"n":"2018","v":"2018"}]},{"key":"sort","name":"排序","value":[{"n":"最新","v":"d_id"},{"n":"最热","v":"hits"},{"n":"评分","v":"score"}]}],"3":[{"key":"area","name":"地区","value":[{"n":"全部","v":"0"},{"n":"内地","v":"内地"},{"n":"港台","v":"港台"},{"n":"日韩","v":"日韩"},{"n":"欧美","v":"欧美"}]},{"key":"year","name":"年份","value":[{"n":"全部","v":"0"},{"n":"2026","v":"2026"},{"n":"2025","v":"2025"},{"n":"2024","v":"2024"},{"n":"2023","v":"2023"},{"n":"2022","v":"2022"},{"n":"2021","v":"2021"},{"n":"2020","v":"2020"},{"n":"2019","v":"2019"},{"n":"2018","v":"2018"}]},{"key":"sort","name":"排序","value":[{"n":"最新","v":"d_id"},{"n":"最热","v":"hits"},{"n":"评分","v":"score"}]}],"4":[{"key":"area","name":"地区","value":[{"n":"全部","v":"0"},{"n":"国产","v":"国产"},{"n":"日本","v":"日本"},{"n":"欧美","v":"欧美"}]},{"key":"year","name":"年份","value":[{"n":"全部","v":"0"},{"n":"2026","v":"2026"},{"n":"2025","v":"2025"},{"n":"2024","v":"2024"},{"n":"2023","v":"2023"},{"n":"2022","v":"2022"},{"n":"2021","v":"2021"},{"n":"2020","v":"2020"},{"n":"2019","v":"2019"},{"n":"2018","v":"2018"},{"n":"2017","v":"2017"},{"n":"2016","v":"2016"}]},{"key":"sort","name":"排序","value":[{"n":"最新","v":"d_id"},{"n":"最热","v":"hits"},{"n":"评分","v":"score"}]}],"64":[{"key":"sort","name":"排序","value":[{"n":"最新","v":"d_id"},{"n":"最热","v":"hits"},{"n":"评分","v":"score"}]}]}"""

# ---------------------------------------------------------------- AES（纯标准库）
_SBOX_HEX = (
    '637c777bf26b6fc53001672bfed7ab76ca82c97dfa5947f0add4a2af9ca472c0'
    'b7fd9326363ff7cc34a5e5f171d8311504c723c31896059a071280e2eb27b275'
    '09832c1a1b6e5aa0523bd6b329e32f8453d100ed20fcb15b6acbbe394a4c58cf'
    'd0efaafb434d338545f9027f503c9fa851a3408f929d38f5bcb6da2110fff3d2'
    'cd0c13ec5f974417c4a77e3d645d197360814fdc222a908846eeb814de5e0bdb'
    'e0323a0a4906245cc2d3ac629195e479e7c8376d8dd54ea96c56f4ea657aae08'
    'ba78252e1ca6b4c6e8dd741f4bbd8b8a703eb5664803f60e613557b986c11d9e'
    'e1f8981169d98e949b1e87e9ce5528df8ca1890dbfe6426841992d0fb054bb16'
)
_SBOX = bytes.fromhex(_SBOX_HEX)
_INV_SBOX = bytearray(256)
for _i, _v in enumerate(_SBOX):
    _INV_SBOX[_v] = _i
_INV_SBOX = bytes(_INV_SBOX)
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36, 0x6c, 0xd8, 0xab, 0x4d]


def _xtime(a):
    a <<= 1
    if a & 0x100:
        a = (a ^ 0x1b) & 0xff
    return a


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


def _expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    w = [[key[4 * i], key[4 * i + 1], key[4 * i + 2], key[4 * i + 3]] for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= _RCON[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[b] for b in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])
    return w, nr


def _add_round_key(s, w, rnd):
    for c in range(4):
        k = w[rnd * 4 + c]
        for r in range(4):
            s[r][c] ^= k[r]


def _rotl32(x, n):
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


# T-table AES：纯 Python 查表实现，实测比逐字节 MixColumns 快约 20 倍。
# 表在导入时由 _SBOX/_INV_SBOX 生成一次；加解密结果与旧实现逐字节一致
#（FIPS-197 向量 + 60 组随机密钥交叉验证通过）。
_TE = [[0] * 256 for _ in range(4)]
_TD = [[0] * 256 for _ in range(4)]
for _x in range(256):
    _s = _SBOX[_x]
    _te0 = _mul(_s, 2) | (_s << 8) | (_s << 16) | (_mul(_s, 3) << 24)
    _TE[0][_x] = _te0 & 0xFFFFFFFF
    _TE[1][_x] = _rotl32(_te0, 8)
    _TE[2][_x] = _rotl32(_te0, 16)
    _TE[3][_x] = _rotl32(_te0, 24)
    _si = _INV_SBOX[_x]
    _td0 = _mul(_si, 14) | (_mul(_si, 9) << 8) | (_mul(_si, 13) << 16) | (_mul(_si, 11) << 24)
    _TD[0][_x] = _td0 & 0xFFFFFFFF
    _TD[1][_x] = _rotl32(_td0, 8)
    _TD[2][_x] = _rotl32(_td0, 16)
    _TD[3][_x] = _rotl32(_td0, 24)


def _rk_words(w):
    """_expand_key 的字节轮密钥 -> 每轮 4 个 32 位字（小端：行 0 在低字节）。"""
    return [[w[i + c][0] | (w[i + c][1] << 8) | (w[i + c][2] << 16) | (w[i + c][3] << 24)
             for c in range(4)] for i in range(0, len(w), 4)]


def _inv_mix_word(x):
    b = [(x >> (8 * i)) & 0xFF for i in range(4)]
    o = [0] * 4
    o[0] = _mul(b[0], 14) ^ _mul(b[1], 11) ^ _mul(b[2], 13) ^ _mul(b[3], 9)
    o[1] = _mul(b[0], 9) ^ _mul(b[1], 14) ^ _mul(b[2], 11) ^ _mul(b[3], 13)
    o[2] = _mul(b[0], 13) ^ _mul(b[1], 9) ^ _mul(b[2], 14) ^ _mul(b[3], 11)
    o[3] = _mul(b[0], 11) ^ _mul(b[1], 13) ^ _mul(b[2], 9) ^ _mul(b[3], 14)
    return o[0] | (o[1] << 8) | (o[2] << 16) | (o[3] << 24)


def _rk_words_inv(w, nr):
    """等效逆密码轮密钥：中间轮密钥先过 InvMixColumns。"""
    rk = _rk_words(w)
    inv = [list(r) for r in rk]
    for rnd in range(1, nr):
        inv[rnd] = [_inv_mix_word(x) for x in rk[rnd]]
    return inv


def _encrypt_block(block, rk, nr):
    s = [int.from_bytes(block[4 * c:4 * c + 4], 'little') ^ rk[0][c] for c in range(4)]
    for rnd in range(1, nr):
        r = rk[rnd]
        s = [
            _TE[0][s[0] & 0xFF] ^ _TE[1][(s[1] >> 8) & 0xFF] ^ _TE[2][(s[2] >> 16) & 0xFF] ^ _TE[3][(s[3] >> 24) & 0xFF] ^ r[0],
            _TE[0][s[1] & 0xFF] ^ _TE[1][(s[2] >> 8) & 0xFF] ^ _TE[2][(s[3] >> 16) & 0xFF] ^ _TE[3][(s[0] >> 24) & 0xFF] ^ r[1],
            _TE[0][s[2] & 0xFF] ^ _TE[1][(s[3] >> 8) & 0xFF] ^ _TE[2][(s[0] >> 16) & 0xFF] ^ _TE[3][(s[1] >> 24) & 0xFF] ^ r[2],
            _TE[0][s[3] & 0xFF] ^ _TE[1][(s[0] >> 8) & 0xFF] ^ _TE[2][(s[1] >> 16) & 0xFF] ^ _TE[3][(s[2] >> 24) & 0xFF] ^ r[3],
        ]
    r = rk[nr]
    st = [[_SBOX[(s[c] >> (8 * row)) & 0xFF] for c in range(4)] for row in range(4)]
    for row in range(1, 4):
        st[row] = st[row][row:] + st[row][:row]
    return bytes(st[row][c] ^ ((r[c] >> (8 * row)) & 0xFF) for c in range(4) for row in range(4))


def _decrypt_block(block, rk_inv, nr):
    s = [int.from_bytes(block[4 * c:4 * c + 4], 'little') ^ rk_inv[nr][c] for c in range(4)]
    for rnd in range(nr - 1, 0, -1):
        r = rk_inv[rnd]
        s = [
            _TD[0][s[0] & 0xFF] ^ _TD[1][(s[3] >> 8) & 0xFF] ^ _TD[2][(s[2] >> 16) & 0xFF] ^ _TD[3][(s[1] >> 24) & 0xFF] ^ r[0],
            _TD[0][s[1] & 0xFF] ^ _TD[1][(s[0] >> 8) & 0xFF] ^ _TD[2][(s[3] >> 16) & 0xFF] ^ _TD[3][(s[2] >> 24) & 0xFF] ^ r[1],
            _TD[0][s[2] & 0xFF] ^ _TD[1][(s[1] >> 8) & 0xFF] ^ _TD[2][(s[0] >> 16) & 0xFF] ^ _TD[3][(s[3] >> 24) & 0xFF] ^ r[2],
            _TD[0][s[3] & 0xFF] ^ _TD[1][(s[2] >> 8) & 0xFF] ^ _TD[2][(s[1] >> 16) & 0xFF] ^ _TD[3][(s[0] >> 24) & 0xFF] ^ r[3],
        ]
    r = rk_inv[0]
    st = [[_INV_SBOX[(s[c] >> (8 * row)) & 0xFF] for c in range(4)] for row in range(4)]
    for row in range(1, 4):
        st[row] = st[row][-row:] + st[row][:-row]
    return bytes(st[row][c] ^ ((r[c] >> (8 * row)) & 0xFF) for c in range(4) for row in range(4))


def _pkcs7_pad(data):
    n = 16 - len(data) % 16
    return data + bytes([n]) * n


def _pkcs7_unpad(data):
    if not data:
        return data
    n = data[-1]
    if n < 1 or n > 16 or len(data) < n:
        return data
    return data[:-n]


def aes_encrypt(raw, key, iv):
    w, nr = _expand_key(key)
    rk = _rk_words(w)
    data = _pkcs7_pad(raw)
    out = b''
    prev = iv
    for i in range(0, len(data), 16):
        blk = bytes(x ^ y for x, y in zip(data[i:i + 16], prev))
        prev = _encrypt_block(blk, rk, nr)
        out += prev
    return out


def aes_decrypt(raw, key, iv):
    w, nr = _expand_key(key)
    rk_inv = _rk_words_inv(w, nr)
    out = b''
    prev = iv
    for i in range(0, len(raw) - len(raw) % 16, 16):
        blk = raw[i:i + 16]
        dec = _decrypt_block(blk, rk_inv, nr)
        out += bytes(x ^ y for x, y in zip(dec, prev))
        prev = blk
    return _pkcs7_unpad(out)


# ---------------------------------------------------------------- RSA（纯标准库）
def _der_read(b, i):
    tag = b[i]
    i += 1
    ln = b[i]
    i += 1
    if ln & 0x80:
        n = ln & 0x7f
        ln = int.from_bytes(b[i:i + n], 'big')
        i += n
    return tag, b[i:i + ln], i + ln


def _pem_body(pem):
    out = []
    for line in pem.strip().splitlines():
        line = line.strip()
        if line.startswith('-----'):
            continue
        out.append(line)
    return base64.b64decode(''.join(out))


def _parse_private(pem):
    der = _pem_body(pem)
    _, seq, _ = _der_read(der, 0)
    i = 0
    _, _ver, i = _der_read(seq, i)
    tag2, _v2, i2 = _der_read(seq, i)
    if tag2 == 0x02:
        pkcs1 = seq
    else:
        _, octets, i = _der_read(seq, i2)
        _, pkcs1, _ = _der_read(octets, 0)
    j = 0
    _, _v, j = _der_read(pkcs1, j)
    _, n, j = _der_read(pkcs1, j)
    _, e, j = _der_read(pkcs1, j)
    _, d, j = _der_read(pkcs1, j)
    return int.from_bytes(n, 'big'), int.from_bytes(e, 'big'), int.from_bytes(d, 'big')


def _parse_public(pem):
    der = _pem_body(pem)
    _, spki, _ = _der_read(der, 0)
    i = 0
    _, _alg, i = _der_read(spki, i)
    _, bits, i = _der_read(spki, i)
    if bits and bits[0] == 0:
        bits = bits[1:]
    _, rs, _ = _der_read(bits, 0)
    j = 0
    _, n, j = _der_read(rs, j)
    _, e, j = _der_read(rs, j)
    return int.from_bytes(n, 'big'), int.from_bytes(e, 'big')


_RSA_PRIV = None
_RSA_PUB = None


def rsa_private():
    global _RSA_PRIV
    if _RSA_PRIV is None:
        _RSA_PRIV = _parse_private(RSA_PRIVATE_PEM)
    return _RSA_PRIV


def rsa_public():
    global _RSA_PUB
    if _RSA_PUB is None:
        _RSA_PUB = _parse_public(RSA_PUBLIC_PEM)
    return _RSA_PUB


def rsa_encrypt_b64(msg):
    n, e = rsa_public()
    k = (n.bit_length() + 7) // 8
    ps = bytearray()
    while len(ps) < k - 3 - len(msg):
        b = random.randint(1, 255)
        ps.append(b)
    eb = b'\x00\x02' + bytes(ps) + b'\x00' + msg
    return base64.b64encode(pow(int.from_bytes(eb, 'big'), e, n).to_bytes(k, 'big')).decode()


def rsa_decrypt_b64(s):
    n, _e, d = rsa_private()
    k = (n.bit_length() + 7) // 8
    c = base64.b64decode(s)
    em = pow(int.from_bytes(c, 'big'), d, n).to_bytes(k, 'big')
    if em[0] != 0 or em[1] != 2:
        raise ValueError('RSA 解密填充异常')
    idx = em.find(b'\x00', 2)
    return em[idx + 1:]


# ---------------------------------------------------------------- 工具
def java_hash(s):
    h = 0
    for ch in s:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    if h >= 0x80000000:
        h -= 0x100000000
    return h


def int4(v):
    v = v & 0xFFFFFFFF
    if v >= 0x80000000:
        v -= 0x100000000
    return struct.pack('>i', v)


def rand16():
    return ''.join(random.choice(RAND_CHARS) for _ in range(16))


def md5_upper(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest().upper()


def hex_upper(b):
    return ''.join('%02X' % x for x in b)


def qnum(k):
    """清晰度键 -> 像素高度（2160/1080/720...），无法识别返回 0。"""
    s = str(k).strip().lower()
    m = re.search(r'(\d{5})', s)
    if m:
        return int(m.group(1)) // 2 if len(m.group(1)) == 5 else int(m.group(1))
    m = re.search(r'(\d{3,4})', s)
    if m:
        return int(m.group(1))
    if s in ('4k', 'uhd', '2160p', '原画'):
        return 2160
    if s in ('8k',):
        return 4320
    return 0


def qlabel(n):
    if n >= 2160:
        return '4K'
    if n >= 1440:
        return '2K'
    if n >= 1080:
        return '1080P'
    if n >= 720:
        return '720P'
    if n >= 480:
        return '480P'
    if n > 0:
        return '%dP' % n
    return ''


def sanitize(name):
    s = str(name or '').replace('$', ' ').replace('#', ' ').replace('|', ' ')
    return s.strip()


class Spider(_BaseSpider):
    name = '瓜子'

    def __init__(self):
        self.host = DOMAINS[0]
        self.domains = list(DOMAINS)
        self.token = ''
        self.token_id = ''
        self.play_ref = ''
        self._play_ref_tried = False
        self.inited = False
        self._relogin = False
        self._profile_idx = 0
        self.debug = []
        self._vid_lines = {}
        self._tid_memo = {}
        self._url_cache = {}
        self._probe_cache = {}
        self._nav_cache = None

    # ------------------------------------------------------------ 生命周期
    def getName(self):
        return self.name

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None

    def setExtendInfo(self, extend):
        try:
            self._init_impl(extend)
        except Exception as e:
            self.debug.append('setExtendInfo:' + str(e))
        return None

    def init(self, extend=''):
        self._init_impl(extend)

    def _init_impl(self, extend):
        if extend:
            try:
                ext = json.loads(extend) if isinstance(extend, str) else extend
                sites = str(ext.get('sites', '') or '')
                if sites:
                    arr = [x.strip().rstrip('/') for x in sites.split(',') if x.strip()]
                    if arr:
                        self.domains = arr
            except Exception as e:
                self.debug.append('ext:' + str(e))
        self.host = self.domains[0]
        if self.inited:
            return
        try:
            if self.token:
                r = self._req('/App/Authentication/Authenticator/refresh', {})
                if int(r.get('code', 0) or 0) == 200:
                    d = self._decrypt(r)
                    if d.get('token'):
                        self.token = d.get('token')
            else:
                self._sign()
            self.inited = True
            self._ensure_good_session()
        except Exception as e:
            self.debug.append('init:' + str(e))

    def _ts_hours_ahead(self, url):
        """直链里的时间戳比 UTC 现在超前多少小时。
        实测：好地址约超前 12 小时（UTC+12 后端签的，CDN 认），坏地址约
        超前 8 小时（UTC+8 后端签的，CDN 403）。解析不出返回 None。"""
        try:
            seg = str(url).split('/')[4]
            epoch = calendar.timegm(time.strptime(seg, '%Y%m%d%H%M%S'))
            return (epoch - time.time()) / 3600.0
        except Exception:
            return None

    def _ensure_good_session(self):
        """登录后验一次会话：解析固定片源的地址，看时间戳。
        坏会话（时间戳只超前约 8 小时）解析出的地址全是 403，播放必定
        没数据；换会话重登再测，最多换 2 次。解析失败或时间戳看不懂时
        不换（当未知处理，播放时再由 _resolve_verified 兜底）。"""
        if not self.token:
            return
        try:
            for _ in range(3):
                try:
                    url = self._resolve(_SESSION_TEST_PARAM)
                except Exception:
                    return
                if not url:
                    return
                ahead = self._ts_hours_ahead(url)
                if ahead is None or ahead > 10:
                    return
                self._force_relogin()
        except Exception as e:
            self.debug.append('sess:' + str(e))

    def _ensure_play_ref(self):
        """playRef 只在播放时用（当 Referer），第一次播放时才取，
        首页加载不为它多发一次请求。失败也不影响播放（用 host 兜底）。"""
        if self.play_ref or getattr(self, '_play_ref_tried', False):
            return
        self._play_ref_tried = True
        try:
            r = self._query('/App/UserInfo/getUserInfo', {})
            if isinstance(r, dict) and r.get('playRef'):
                self.play_ref = r.get('playRef')
        except Exception as e:
            self.debug.append('pr:' + str(e))

    def _sign(self):
        """登录；主用渠道包被拒时轮换备用请求头配置。"""
        last = None
        for idx in range(len(HEADER_PROFILES)):
            self._profile_idx = idx
            try:
                self._sign_once()
                return
            except Exception as e:
                last = e
                self.debug.append('sign%d:%s' % (idx, e))
        raise last if last else ValueError('登录失败')

    def _sign_once(self):
            new_key = hashlib.sha1(str(uuid.uuid4()).encode('utf-8')).hexdigest().upper()
            buf = b''
            buf += int4(int(time.time()))
            buf += int4(random.randint(-2147483648, 2147483647))
            buf += bytes([3])
            buf += bytes([0])
            buf += int4(java_hash(ANDROID_ID))
            mac = hmac.new(HMAC_KEY, buf, hashlib.sha1).digest()
            buf += int4(java_hash(base64.b64encode(mac).decode()))
            old_key = base64.b64encode(buf).decode()
            params = {'new_key': new_key, 'old_key': old_key}
            r = self._req('/App/Authentication/Device/signIn', params)
            code = int(r.get('code', 0) or 0)
            if code == 403:
                params['recommend_id'] = ''
                r = self._req('/App/Authentication/Device/signUp', params)
                code = int(r.get('code', 0) or 0)
            if code == 200:
                d = self._decrypt(r)
                self.token = d.get('token', '') or ''
                self.token_id = d.get('app_user_id', '') or ''
            else:
                raise ValueError('登录失败 code=%s msg=%s' % (code, r.get('msg', '')))

    # ------------------------------------------------------------ 网络与加解密
    def _headers(self):
        prof = HEADER_PROFILES[self._profile_idx % len(HEADER_PROFILES)]
        return {
            'lang': 'zh_cn',
            'User-Agent': HDR_UA,
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'code': prof['code'],
            'version': prof['version'],
            'packagename': prof['packagename'],
            'ver': prof['ver'],
            'api-ver': prof['ver'],
            'referer': self.host,
        }

    def _req(self, path, params):
        key = rand16()
        iv = rand16()
        body = json.dumps(params, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        request_key = hex_upper(aes_encrypt(body, key.encode(), iv.encode()))
        keys = rsa_encrypt_b64(json.dumps({'key': key, 'iv': iv}, separators=(',', ':')).encode('utf-8'))
        form = [
            ('token_id', self.token_id),
            ('token', self.token),
            ('phone_type', '1'),
            ('request_key', request_key),
            ('app_id', '1'),
            ('time', str(int(time.time()))),
            ('keys', keys),
        ]
        sign_src = ','.join([k + '=' + v for k, v in form]) + SIGN_SALT
        form.append(('signature', md5_upper(sign_src)))
        form.append(('phone_model', PHONE_MODEL))
        form.append(('ad_version', '1'))
        data = urllib.parse.urlencode(form).encode('utf-8')
        last = None
        # 快照域名列表再轮询：并发请求时别的线程可能调整顺序，快照保证本次不被打乱。
        for host in list(self.domains):
            url = host.rstrip('/') + path
            hdrs = self._headers()
            hdrs['referer'] = host
            try:
                req = urllib.request.Request(url, data=data, headers=hdrs, method='POST')
                try:
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        raw = resp.read()
                        enc = resp.headers.get('Content-Encoding') or ''
                except urllib.error.HTTPError as he:
                    raw = he.read()
                    enc = he.headers.get('Content-Encoding') or ''
                if enc == 'gzip' or raw[:2] == b'\x1f\x8b':
                    try:
                        raw = gzip.decompress(raw)
                    except Exception:
                        pass
                txt = raw.decode('utf-8', 'ignore')
                self.host = host
                # 粘性域名：通的域名提到最前面，下次请求不再从头试起
                #（第 5 个域名 apinew 实测已超时 15 秒，排在最后只当兜底）。
                try:
                    if self.domains and self.domains[0] != host:
                        self.domains.remove(host)
                        self.domains.insert(0, host)
                except ValueError:
                    pass
                return json.loads(txt)
            except Exception as e:
                last = e
                continue
        raise ValueError('请求失败: %s (%s)' % (path, last))

    def _decrypt(self, obj):
        data = obj.get('data') or {}
        rk = data.get('response_key') or ''
        keys = data.get('keys') or ''
        info = json.loads(rsa_decrypt_b64(keys).decode('utf-8'))
        key = str(info.get('key', '')).encode('utf-8')
        iv = str(info.get('iv', '')).encode('utf-8')
        plain = aes_decrypt(bytes.fromhex(rk), key, iv)
        return json.loads(plain.decode('utf-8', 'ignore'))

    def _query(self, path, params):
        r = self._req(path, params)
        code = int(r.get('code', 0) or 0)
        if code in (401, 403) and not self._relogin:
            self._relogin = True
            try:
                self.token = ''
                self.token_id = ''
                self._sign()
                r = self._req(path, params)
                code = int(r.get('code', 0) or 0)
            except Exception:
                pass
        if code != 200:
            raise ValueError('接口返回 code=%s msg=%s' % (code, r.get('msg', '')))
        return self._decrypt(r)

    # ------------------------------------------------------------ 列表解析
    @staticmethod
    def _pick(d, keys):
        for k in keys:
            v = d.get(k)
            if isinstance(v, (str, int, float)) and str(v).strip():
                return str(v).strip()
        return ''

    def _img(self, pic):
        p = str(pic or '').strip().replace('\\/', '/').replace('\\', '')
        if not p:
            return ''
        if p.startswith('//'):
            p = 'https:' + p
        elif p.startswith('/'):
            p = self.host.rstrip('/') + p
        elif not p.lower().startswith('http'):
            p = self.host.rstrip('/') + '/' + p.lstrip('/')
        if 'User-Agent=' in p:
            return p
        return p + IMG_UA

    @staticmethod
    def _iter_items(obj):
        """递归定位条目数组：元素同时含 id 与名称字段的字典列表。"""
        found = []

        def walk(o):
            if isinstance(o, dict):
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                if o and all(isinstance(x, dict) for x in o[:3]):
                    first = o[0]
                    has_id = any(first.get(k) for k in ('vod_id', 'c_id', 'id', 'vid'))
                    has_name = any(first.get(k) for k in ('vod_name', 'c_name', 'name', 'title'))
                    if has_id and has_name:
                        found.append(o)
                        return
                for v in o:
                    walk(v)

        walk(obj)
        return found

    def _vod_list(self, obj):
        out = []
        seen = set()
        for arr in self._iter_items(obj):
            for it in arr:
                if not isinstance(it, dict):
                    continue
                vid = self._pick(it, ('vod_id', 'c_id', 'id', 'vid'))
                name = self._pick(it, ('vod_name', 'c_name', 'name', 'title', 'vod_title'))
                if not vid and not name:
                    continue
                key = vid or name
                if key in seen:
                    continue
                seen.add(key)
                pic = self._pick(it, ('vod_pic', 'c_pic', 'pic', 'vod_pic_thumb', 'img', 'cover', 'vod_pic_slide'))
                remark = self._pick(it, ('new_continue', 'vod_remarks', 'note', 'state', 'remark', 'serial'))
                if not remark:
                    sc = self._pick(it, ('vod_scroe', 'vod_score', 'score', 'douban_score', 'vod_douban_score'))
                    if sc:
                        remark = '评分:' + sc
                out.append({'vod_id': vid, 'vod_name': name, 'vod_pic': self._img(pic), 'vod_remarks': remark})
        return out

    # ------------------------------------------------------------ 导航/筛选
    def _load_nav(self):
        """读取 App 的导航与筛选配置，保持分类/筛选与 App 完全一致。"""
        if self._nav_cache is not None:
            return self._nav_cache
        classes = []
        filters = {}
        for path in ['/App/Resource/Config/getVodNav', '/App/Resource/Config/getNav']:
            try:
                obj = self._query(path, {})
            except Exception as e:
                self.debug.append('nav:' + str(e))
                continue
            c, f = self._parse_nav(obj)
            if c:
                classes, filters = c, f
                break
        if not classes:
            return None
        self._nav_cache = (classes, filters)
        return self._nav_cache

    def _parse_nav(self, obj):
        classes = []
        filters = {}

        def dicts(o):
            if isinstance(o, dict):
                yield o
                for v in o.values():
                    for x in dicts(v):
                        yield x
            elif isinstance(o, list):
                for v in o:
                    for x in dicts(v):
                        yield x

        def flatten(o):
            if isinstance(o, dict):
                for v in o.values():
                    for x in flatten(v):
                        yield x
            elif isinstance(o, list):
                for v in o:
                    if isinstance(v, dict):
                        yield v
                    else:
                        for x in flatten(v):
                            yield x

        for it in flatten(obj):
            tid = it.get('type_id') or it.get('tid') or it.get('nav_id')
            tname = it.get('type_name') or it.get('nav_name') or it.get('name')
            if tid is None or not tname:
                continue
            if not str(tid).isdigit():
                continue
            cid = str(tid)
            groups = it.get('filter') or it.get('filters') or it.get('extend') or it.get('nav') or []
            items = []
            if isinstance(groups, list):
                for g in groups:
                    if not isinstance(g, dict):
                        continue
                    key = g.get('key') or g.get('k')
                    vals = g.get('value') or g.get('values') or g.get('list')
                    if not key or not isinstance(vals, list):
                        continue
                    arr = []
                    for v in vals:
                        if not isinstance(v, dict):
                            continue
                        n = v.get('n') or v.get('name') or v.get('show_name')
                        val = v.get('v')
                        if val is None:
                            val = v.get('value')
                        if n is None or val is None:
                            continue
                        arr.append({'n': str(n), 'v': str(val)})
                    if arr:
                        items.append({'key': str(key), 'name': str(g.get('name') or key), 'value': arr})
            if items:
                filters[cid] = items
            classes.append({'type_id': cid, 'type_name': str(tname)})
        # 去重
        seen = set()
        uniq = []
        for c in classes:
            if c['type_id'] in seen:
                continue
            seen.add(c['type_id'])
            uniq.append(c)
        if len(uniq) < 2:
            return [], {}
        return uniq, filters

    # ------------------------------------------------------------ 线路与剧集
    def _lines(self, vid):
        """按 App 的线路结构返回 [{name, cid, eps:[{name, cands:[(q,param)]}]}]。"""
        if vid in self._vid_lines:
            return self._vid_lines[vid]
        groups = []

        # vurlDetail（一次给全线路）实测已回空列表，跳过不发，省一次请求。
        # 先只试最常开的 cid=2，成了就不用再取其余 7 条，详情能快几秒；
        # 不成再把其余 7 条并行取完当兜底。
        try:
            obj = self._query('/App/Resource/Vurl/show', {'vurl_cloud_id': '2', 'vod_d_id': vid})
            groups = self._parse_groups(obj)
            for it in groups:
                it['cid'] = 2
                if not it.get('name'):
                    it['name'] = '线路2'
        except Exception as e:
            self.debug.append('vs2:%s' % e)
        if not groups:
            def _one(cid):
                try:
                    obj = self._query('/App/Resource/Vurl/show', {'vurl_cloud_id': str(cid), 'vod_d_id': vid})
                    return cid, self._parse_groups(obj), None
                except Exception as e:
                    return cid, None, e

            results = {}
            with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
                for cid, g, e in pool.map(_one, [1, 3, 4, 5, 6, 7, 8]):
                    results[cid] = (g, e)
            for cid in [1, 3, 4, 5, 6, 7, 8]:
                g, e = results.get(cid, (None, None))
                if e is not None:
                    self.debug.append('vs%d:%s' % (cid, e))
                    continue
                if not g:
                    continue
                for it in g:
                    it['cid'] = cid
                    if not it.get('name'):
                        it['name'] = '线路%d' % cid
                groups.extend(g)

        # 去重（同一批剧集参数视为同一线路）
        seen = set()
        out = []
        for g in groups:
            eps = g.get('eps') or []
            if not eps:
                continue
            sig = hashlib.md5(('|'.join('#'.join('%s:%s' % (q, p) for q, p in e['cands']) for e in eps)).encode('utf-8')).hexdigest()
            if sig in seen:
                continue
            seen.add(sig)
            name = sanitize(g.get('name') or ('线路%d' % (len(out) + 1)))
            out.append({'name': name, 'cid': g.get('cid'), 'eps': eps})
        for i, g in enumerate(out):
            g['name'] = LINE_NAME if i == 0 else '%s%d' % (LINE_NAME, i + 1)
        # 只缓存非空结果：空结果多半是偶发失败，缓存了会粘住整个会话，
        # 之后再点同一部片都直接返回空，壳子里就是“没有播放数据”。
        if out:
            self._vid_lines[vid] = out
        return out

    def _parse_groups(self, obj):
        """容错解析：识别含 play 清晰度表的剧集，并归入所属线路。"""
        groups = []

        def cands_of(play):
            cands = []
            if not isinstance(play, dict):
                return cands
            for k, v in play.items():
                p = ''
                if isinstance(v, dict):
                    p = str(v.get('param', '') or v.get('url', '') or '')
                elif isinstance(v, str):
                    p = v
                if not p:
                    continue
                q = qnum(k)
                if q <= 0:
                    cands.append((0, p))
                    continue
                cands.append((q, p))
            cands.sort(key=lambda x: -x[0])
            return cands

        def walk(o, ctx):
            if isinstance(o, dict):
                play = o.get('play')
                cands = cands_of(play)
                if cands:
                    title = o.get('title') or o.get('name') or o.get('vod_name') or o.get('episode') or ''
                    groups.append({
                        'name': ctx.get('name') or '',
                        'cid': ctx.get('cid'),
                        'eps': [{'name': str(title), 'cands': cands}],
                    })
                    return
                nctx = dict(ctx)
                for k in ('name', 'cloud_name', 'vurl_cloud_name', 'vurl_name', 'source_name', 'title'):
                    if isinstance(o.get(k), str) and o.get(k):
                        nctx['name'] = o.get(k)
                        break
                if o.get('vurl_cloud_id') is not None:
                    nctx['cid'] = o.get('vurl_cloud_id')
                for v in o.values():
                    walk(v, nctx)
            elif isinstance(o, list):
                for v in o:
                    walk(v, ctx)

        walk(obj, {})
        # 同一线路的剧集合并
        merged = {}
        order = []
        for g in groups:
            key = g.get('cid') if g.get('cid') is not None else (g.get('name') or '')
            if key not in merged:
                merged[key] = {'name': g.get('name') or '', 'cid': g.get('cid'), 'eps': []}
                order.append(key)
            merged[key]['eps'].extend(g['eps'])
        return [merged[k] for k in order]

    # ------------------------------------------------------------ 接口
    def homeContent(self, filter=False):
        # 2026-12-03 实测：getVodNav/getNav 返回的是 App 底部导航图标配置，
        # 里面没有 type_id，_parse_nav 永远解析不出分类，白白多发 2 次请求
        #（约 2~3 秒），而且 _load_nav 不缓存失败结果，每次进首页都重发。
        # 所以直接用内置分类 + FILTERS，和以前实际跑出来的结果完全一样。
        try:
            if not self.inited:
                self.init('')
            cls = [
                {'type_id': '1', 'type_name': '电影'},
                {'type_id': '2', 'type_name': '剧集'},
                {'type_id': '3', 'type_name': '综艺'},
                {'type_id': '4', 'type_name': '动漫'},
                {'type_id': '64', 'type_name': '短剧'},
            ]
            filters = json.loads(FILTERS)
            ret = {'class': cls}
            if filter:
                ret['filters'] = filters
            return ret
        except Exception as e:
            self.debug.append('home:' + str(e))
            cls = [
                {'type_id': '1', 'type_name': '电影'},
                {'type_id': '2', 'type_name': '剧集'},
                {'type_id': '3', 'type_name': '综艺'},
                {'type_id': '4', 'type_name': '动漫'},
                {'type_id': '64', 'type_name': '短剧'},
            ]
            ret = {'class': cls}
            if filter:
                ret['filters'] = json.loads(FILTERS)
            return ret

    def homeVideoContent(self):
        try:
            obj = self._query('/App/IndexList/choiceList', {'pid': '1'})
            return {'list': self._vod_list(obj)}
        except Exception as e:
            self.debug.append('hv:' + str(e))
            return {'list': []}

    def _cat_params(self, tid, pg, ext, style):
        filt = {
            'area': str(ext.get('area', '0') or '0'),
            'year': str(ext.get('year', '0') or '0'),
            'sort': str(ext.get('sort', 'd_id') or 'd_id'),
            'sub': str(ext.get('sub', '0') or '0'),
        }
        if style == 'type_id':
            p = {'type_id': str(tid), 'page': str(pg), 'pageSize': '30'}
        elif style == 'page0':
            p = {'tid': str(tid), 'page': str(max(pg - 1, 0)), 'pageSize': '30'}
        elif style == 'nofilter':
            p = {'tid': str(tid), 'page': str(pg), 'pageSize': '30'}
            filt = {'sort': filt['sort']}
        else:
            p = {'tid': str(tid), 'page': str(pg), 'pageSize': '30'}
        p.update(filt)
        return p

    def categoryContent(self, tid, pg, filter, extend):
        ext = extend or {}
        tid = str(tid)
        try:
            page = int(pg)
        except Exception:
            page = 1
        paths = ['/App/IndexList/indexList']
        if tid == '64':
            # 短剧：通用列表接口实测可用，两个短剧专用接口已失效
            #（showList 回 code=200 空列表，microVodList 回 500“当前短剧Tab暂时不可用”），
            # 所以把 indexList 放最前面，专用接口只当兜底。
            paths = paths + ['/App/Resource/ShortDramaChannel/showList', '/App/Resource/Vod/microVodList']
        styles = ['tid', 'type_id', 'page0', 'nofilter']
        plans = []
        memo = self._tid_memo.get(tid)
        if memo:
            plans.append(memo)
        for pth in paths:
            for st in styles:
                plans.append((pth, st))
        done = set()
        tries = 0
        for path, style in plans:
            if (path, style) in done:
                continue
            done.add((path, style))
            if tries >= 12:
                break
            tries += 1
            try:
                obj = self._query(path, self._cat_params(tid, page, ext, style))
            except Exception as e:
                self.debug.append('cat:%s/%s:%s' % (path, style, e))
                continue
            vids = self._vod_list(obj)
            if vids:
                self._tid_memo[tid] = (path, style)
                return {'list': vids, 'page': page, 'pagecount': 9999, 'limit': 30, 'total': 999999}
        return {'list': [], 'page': page, 'pagecount': 0, 'limit': 30, 'total': 0}

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        r1 = {}
        try:
            r1 = self._query('/App/IndexPlay/playInfo', {
                'token_id': self.token_id,
                'vod_id': vid,
                'mobile_time': str(int(time.time())),
                'token': self.token,
            })
        except Exception as e:
            self.debug.append('pi:' + str(e))
        info = r1.get('vodInfo') or {}
        if not info and isinstance(r1.get('list'), list) and r1['list']:
            info = r1['list'][0] or {}

        lines = self._lines(vid)
        if not lines:
            # 偶发失败不粘住：清掉可能残留的空缓存，再重取一次
            self._vid_lines.pop(vid, None)
            lines = self._lines(vid)

        play_from = []
        play_url = []
        for ln in lines:
            eps = []
            for i, ep in enumerate(ln['eps']):
                best = ep['cands'][0][0] if ep['cands'] else 0
                tag = qlabel(best)
                title = sanitize(ep.get('name')) or ('第%d集' % (i + 1))
                if tag:
                    title = title + ' [' + tag + ']'
                payload = {
                    'v': 2,
                    'vid': vid,
                    'q': best,
                    'n': sanitize(ep.get('name')),
                    'i': i,
                    'c': [[str(q), p] for q, p in ep['cands']],
                }
                b64 = base64.b64encode(json.dumps(payload, separators=(',', ':')).encode('utf-8')).decode()
                eps.append(title + '$' + b64)
            if eps:
                play_from.append(ln['name'])
                play_url.append('#'.join(eps))

        # 兜底：接口结构异常时仍给出原始可播源
        if not play_url:
            try:
                obj = self._query('/App/Resource/Vurl/show', {'vurl_cloud_id': '2', 'vod_d_id': vid})
                g = self._parse_groups(obj)
                if g:
                    eps = []
                    for i, ep in enumerate(g[0]['eps']):
                        payload = {'v': 2, 'vid': vid, 'q': ep['cands'][0][0] if ep['cands'] else 0,
                                   'c': [[str(q), p] for q, p in ep['cands']]}
                        b64 = base64.b64encode(json.dumps(payload, separators=(',', ':')).encode('utf-8')).decode()
                        eps.append((sanitize(ep.get('name')) or ('第%d集' % (i + 1))) + '$' + b64)
                    play_from.append(LINE_NAME)
                    play_url.append('#'.join(eps))
            except Exception as e:
                self.debug.append('fb:' + str(e))

        pic = str(info.get('vod_pic', '') or '')
        if pic:
            pic = pic + IMG_UA
        vod = {
            'vod_id': vid,
            'vod_name': str(info.get('vod_name', '') or ''),
            'vod_pic': pic,
            'vod_content': str(info.get('vod_use_content', '') or info.get('vod_content', '') or ''),
            'vod_area': str(info.get('vod_area', '') or ''),
            'vod_actor': str(info.get('vod_actor', '') or ''),
            'vod_director': str(info.get('vod_director', '') or ''),
            'vod_remarks': str(info.get('new_continue', '') or ''),
            'vod_year': str(info.get('vod_addtime', '') or ''),
            'vod_play_from': '$$$'.join(play_from) if play_from else LINE_NAME,
            'vod_play_url': '$$$'.join(play_url),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick=False, pg='1'):
        obj = self._query('/App/Index/findMoreVod', {'keywords': key, 'order_val': '1'})
        return {'list': self._vod_list(obj), 'page': 1, 'pagecount': 1}

    def searchContentPage(self, key, quick, pg='1'):
        return self.searchContent(key, quick, pg)

    # ------------------------------------------------------------ 播放
    def _resolve(self, param):
        if param in self._url_cache:
            return self._url_cache[param]
        params = {}
        for kv in str(param).split('&'):
            part = kv.split('=')
            if len(part) == 2:
                k = part[0]
                if k == 'vod_d_id':
                    k = 'vod_id'
                params[k] = part[1]
        obj = self._query('/App/Resource/VurlDetail/showOne', params)
        url = str(obj.get('url', '') or obj.get('play_url', '') or '')
        # 注意：这里不缓存。解析出的地址按登录会话绑定签名后端，坏会话
        # 解析出的地址全是 403，缓存了会粘住整个会话；只有探通的地址才缓存。
        return url

    def _force_relogin(self):
        """强制重新登录换一个会话：解析地址按会话绑定签名后端，坏会话
        解析出的地址全是 403，同会话重取也没用，必须换会话。
        换会话后旧地址全部作废，清掉直链与探测缓存。
        注意方法名不能叫 _relogin：类里已有同名布尔属性 self._relogin
        （防重复登录标志），会遮住方法导致 'bool' object is not callable。"""
        self.token = ''
        self.token_id = ''
        self._relogin = False
        self._url_cache.clear()
        self._probe_cache.clear()
        self._sign()

    def _resolve_verified(self, param):
        """取一条探得通的直链。探不通多半是当前会话签出的地址就是坏的，
        同会话重取也没用，换会话重登再取；整次播放最多换 4 次会话
        （实测坏会话约占一半，5 个会话里还全坏的概率很小）。
        时间戳能提前判断：超前不到 10 小时的地址 CDN 必 403，不用探，
        直接换会话，省一次探测。"""
        for _ in range(5):
            try:
                url = self._resolve(param)
            except Exception as e:
                self.debug.append('rs:' + str(e))
                return ''
            if not url:
                return ''
            ahead = self._ts_hours_ahead(url)
            if ahead is not None and ahead <= 10:
                # 时间戳一看就是坏会话签的，探了也是 403，直接换会话
                if getattr(self, '_sess_swaps', 0) >= 4:
                    # 没得换了：探一次当最终判定，万一时间戳判断错了还有救
                    if self._probe(url) is not None:
                        self._url_cache[param] = url
                        return url
                    return ''
                try:
                    self._force_relogin()
                    self._sess_swaps = getattr(self, '_sess_swaps', 0) + 1
                except Exception as e:
                    self.debug.append('rel:' + str(e))
                    return ''
                continue
            if self._probe(url) is not None:
                self._url_cache[param] = url
                return url
            if getattr(self, '_sess_swaps', 0) >= 4:
                return ''
            try:
                self._force_relogin()
                self._sess_swaps = getattr(self, '_sess_swaps', 0) + 1
            except Exception as e:
                self.debug.append('rel:' + str(e))
                return ''
        return ''

    def _fetch_head(self, url, timeout=4, limit=16384):
        self._ensure_play_ref()
        key = ('raw', url)
        if key in self._probe_cache:
            return self._probe_cache[key]
        hdrs = {
            'User-Agent': 'Lavf/57.83.100',
            'Referer': self.play_ref or self.host,
            'Accept': '*/*',
        }
        res = None
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                res = resp.read(limit)
        except Exception:
            try:
                req = urllib.request.Request(url, headers=dict(hdrs, Range='bytes=0-1023'))
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    res = resp.read(4096)
            except Exception:
                res = None
        self._probe_cache[key] = res
        return res

    def _probe(self, url):
        """探测直链：master 返回声明分辨率，media/文件返回 None（按标签采信）。"""
        data = self._fetch_head(url)
        if data is None:
            return None
        text = data.decode('utf-8', 'ignore').lstrip('\ufeff \r\n\t')
        if text.startswith('#EXTM3U'):
            heights = [int(m.group(2)) for m in re.finditer(r'RESOLUTION=(\d+)x(\d+)', text)]
            if heights:
                return {'kind': 'master', 'height': max(heights)}
            return {'kind': 'media', 'height': None}
        return {'kind': 'file', 'height': None}

    def _rank(self, q, pr):
        """3=已核实 4K；2=标签 4K（无分辨率声明，如单码率 media/直链）；1=其它。"""
        h = pr.get('height')
        if h is not None:
            if q >= 2160 and h < 2160:
                return 0
            if h >= 2160:
                return 3
        if q >= 2160:
            return 2
        return 1

    def _best_from(self, cands, limit=5):
        # 候选已按清晰度从高到低排好：第一个探通的直接用，不用把全部
        # 清晰度都探一遍再比较（原来 1080P 也要探完，播放要等 10 秒）。
        # 直链由 _resolve_verified 取：探不通就换会话重登再取。
        tried = 0
        for q, param in cands:
            if tried >= limit:
                break
            tried += 1
            url = self._resolve_verified(param)
            if not url:
                continue
            pr = self._probe(url)
            if pr is None:
                continue
            r = self._rank(q, pr)
            if r <= 0:
                continue
            return (r, url)
        return None

    def playerContent(self, flag, pid, vipFlags=None):
        self._ensure_play_ref()
        self._sess_swaps = 0  # 本次播放换会话的次数上限 4 次，由 _resolve_verified 计数
        payload = {}
        cands = []
        try:
            payload = json.loads(base64.b64decode(pid).decode('utf-8', 'ignore'))
            if isinstance(payload, dict) and payload.get('c'):
                for q, p in payload['c']:
                    try:
                        cands.append((int(q), p))
                    except Exception:
                        pass
            else:
                payload = {}
        except Exception:
            payload = {}
        if not cands:
            cands = [(0, base64.b64decode(pid).decode('utf-8', 'ignore'))]
        cands.sort(key=lambda x: -x[0])

        header = {
            'User-Agent': 'Lavf/57.83.100',
            'Referer': self.play_ref or self.host,
        }
        best = self._best_from(cands)

        # 本线路全部失效时，按 App 的线路切换逻辑自动换线路
        if not best and payload.get('vid'):
            try:
                lines = self._lines(payload['vid'])
            except Exception:
                lines = []
            name = str(payload.get('n') or '')
            idx = payload.get('i')
            for ln in lines:
                if ln.get('name') == flag:
                    continue
                ep = None
                if name:
                    for e in ln['eps']:
                        if sanitize(e.get('name')) == sanitize(name):
                            ep = e
                            break
                if ep is None and isinstance(idx, int) and 0 <= idx < len(ln['eps']):
                    ep = ln['eps'][idx]
                if not ep:
                    continue
                best = self._best_from(ep['cands'][:4], limit=4)
                if best:
                    break

        if best:
            return {'parse': 0, 'playUrl': '', 'url': best[1], 'header': header}
        # 校验全部失败时仍返回首选直链，交由播放器尝试
        try:
            url = self._resolve(cands[0][1])
            if url:
                return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        except Exception:
            pass
        return {'parse': 0, 'playUrl': '', 'url': '', 'header': header}