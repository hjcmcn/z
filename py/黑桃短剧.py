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
SITE = "https://heitaodj.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{"type_id": "1", "type_name": "现代都市", "subcategories": {"key": "sub", "name": "子分类", "value": [["校园爱情", "64"], ["情感爱恋", "11"], ["职场权色", "12"], ["家庭纠葛", "13"], ["逆袭打脸", "14"], ["群芳后宫", "15"], ["年代风月", "16"], ["都市其他", "17"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}, {"type_id": "2", "type_name": "古装传奇", "subcategories": {"key": "sub", "name": "子分类", "value": [["宫廷权谋", "21"], ["武侠江湖", "22"], ["古装言情", "23"], ["后宫争宠", "24"], ["古装其他", "25"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}, {"type_id": "3", "type_name": "仙侠玄幻", "subcategories": {"key": "sub", "name": "子分类", "value": [["宗门情仇", "31"], ["双修升级", "32"], ["系统逆袭", "33"], ["仙侠其他", "34"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}, {"type_id": "4", "type_name": "科幻脑洞", "subcategories": {"key": "sub", "name": "子分类", "value": [["未来科幻", "41"], ["游戏副本", "42"], ["异能超能", "43"], ["身体奇谭", "44"], ["末世求生", "45"], ["科幻其他", "46"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}, {"type_id": "5", "type_name": "灵异悬疑", "subcategories": {"key": "sub", "name": "子分类", "value": [["都市怪谈", "51"], ["鬼艳志怪", "52"], ["悬疑反转", "53"], ["灵异其他", "54"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}, {"type_id": "6", "type_name": "其他短剧", "subcategories": {"key": "sub", "name": "子分类", "value": [["综合脑洞", "61"], ["未分类型", "62"]]}, "groups": [{"key": "tag", "name": "标签", "value": [["都市", "都市"], ["古装", "古装"], ["仙侠", "仙侠"], ["武侠", "武侠"], ["末世", "末世"], ["科幻", "科幻"], ["灵异", "灵异"], ["年代", "年代"], ["乡村", "乡村"], ["穿越", "穿越"], ["重生", "重生"], ["系统", "系统"], ["同人", "同人"], ["魔改", "魔改"], ["宫斗", "宫斗"], ["游戏", "游戏"], ["异能", "异能"], ["悬疑", "悬疑"], ["出轨", "出轨"], ["绿帽", "绿帽"], ["换妻", "换妻"], ["后宫", "后宫"], ["百合", "百合"], ["人妻", "人妻"], ["嫂子", "嫂子"], ["小妈", "小妈"], ["岳母", "岳母"], ["闺蜜", "闺蜜"], ["合租", "合租"], ["包养", "包养"], ["主奴", "主奴"], ["办公室", "办公室"], ["医院", "医院"], ["酒店", "酒店"], ["车上", "车上"], ["浴室", "浴室"], ["户外", "户外"], ["宗门", "宗门"], ["直播", "直播"], ["火车", "火车"], ["少妇", "少妇"], ["御姐", "御姐"], ["空姐", "空姐"], ["女秘", "女秘"], ["女老板", "女老板"], ["护士", "护士"], ["寡妇", "寡妇"], ["网红", "网红"], ["霸总", "霸总"], ["战神", "战神"], ["孕妇", "孕妇"], ["女仆", "女仆"], ["警花", "警花"], ["巨乳", "巨乳"], ["黑丝", "黑丝"], ["口交", "口交"], ["后入", "后入"], ["骑乘", "骑乘"], ["内射", "内射"], ["群P", "群P"], ["调教", "调教"], ["潜规则", "潜规则"], ["反差", "反差"], ["露出", "露出"], ["性转", "性转"], ["隐身", "隐身"], ["捆绑", "捆绑"], ["肉便器", "肉便器"], ["双修", "双修"], ["打脸", "打脸"], ["自慰", "自慰"], ["高能", "高能"], ["写实", "写实"], ["人外", "人外"], ["公媳", "公媳"], ["小姨子", "小姨子"], ["夜店", "夜店"], ["按摩", "按摩"], ["旗袍", "旗袍"]]}]}]
LEGACY_TID = {"64": "1", "11": "1", "12": "1", "13": "1", "14": "1", "15": "1", "16": "1", "17": "1", "21": "2", "22": "2", "23": "2", "24": "2", "25": "2", "31": "3", "32": "3", "33": "3", "34": "3", "41": "4", "42": "4", "43": "4", "44": "4", "45": "4", "46": "4", "51": "5", "52": "5", "53": "5", "54": "5", "61": "6", "62": "6"}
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
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9", "Cookie": "heitao_age_confirmed=1"}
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
        return "heitaodj"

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
        try:
            rows = self._list(_get(SITE + "/"))
        except Exception:
            rows = []
        return _stamp({"class": class_list, "filters": filters, "list": rows})

    def homeVideoContent(self):
        try:
            rows = self._list(_get(SITE + "/"))
        except Exception:
            rows = []
        return _stamp({"list": rows})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip()
        sub = ""
        if "/" in raw:
            raw, sub = raw.split("/", 1)
        base = LEGACY_TID.get(raw, raw)
        if raw in LEGACY_TID:
            sub = raw
            base = LEGACY_TID[raw]
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        tag = ""
        if isinstance(extend, dict):
            value = extend.get("sub")
            if value:
                sub = str(value).strip().strip("/").split("/")[-1]
            value = extend.get("tag")
            if value:
                tag = str(value).strip()
            if not sub:
                for key in ("category", "cate"):
                    value = extend.get(key)
                    if value:
                        sub = str(value).strip().strip("/").split("/")[-1]
                        break
        if tag:
            q = quote(tag)
            if page > 1:
                url = SITE + "/index.php/vod/search/page/" + str(page) + "/tag/" + q + ".html"
            else:
                url = SITE + "/index.php/vod/search/tag/" + q + ".html"
        else:
            eff = sub or base
            if page > 1:
                url = SITE + "/index.php/vod/type/id/" + str(eff) + "/page/" + str(page) + ".html"
            else:
                url = SITE + "/index.php/vod/type/id/" + str(eff) + ".html"
        try:
            html = _get(url)
        except Exception:
            return _stamp({"page": page, "pagecount": 1, "limit": 0, "total": 0, "list": []})
        rows = self._list(html)
        total_pages = self._pagecount(html)
        limit = len(rows) if rows else 30
        total = (total_pages - 1) * limit + len(rows) if total_pages > 1 else len(rows)
        return _stamp({"page": page, "pagecount": total_pages, "limit": limit, "total": total, "list": rows})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        q = quote(str(key or "").strip())
        if page > 1:
            url = SITE + "/index.php/vod/search/page/" + str(page) + "/wd/" + q + ".html"
        else:
            url = SITE + "/index.php/vod/search.html?wd=" + q
        html = ""
        for attempt in range(3):
            try:
                html = _get(url)
            except Exception:
                html = ""
            if html and ("m-item" in html or "系统提示" not in html):
                break
            time.sleep(3 * (attempt + 1))
        rows = self._list(html)
        total_pages = self._pagecount(html)
        limit = len(rows) if rows else 30
        total = (total_pages - 1) * limit + len(rows) if total_pages > 1 else len(rows)
        return _stamp({"page": page, "pagecount": total_pages, "limit": limit, "total": total, "list": rows})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        vid = sid
        m = re.search(r"(\d+)-\d+-\d+", sid)
        if m:
            vid = m.group(1)
        else:
            d = re.sub(r"\D", "", sid)
            if d:
                vid = d
        try:
            html = _get(SITE + "/index.php/vod/detail/id/" + vid + ".html")
        except Exception:
            return _stamp({"list": [{"vod_id": vid, "vod_name": "", "vod_pic": "", "vod_year": "", "vod_area": "", "vod_director": "", "vod_actor": "", "vod_content": "", "vod_remarks": _brand_mark(""), "vod_play_from": "zym3u8", "vod_play_url": "第1集$" + vid + "-1-1"}]})
        name = ""
        nm = re.search(r'<h1 class="title">([^<]+)</h1>', html)
        if nm:
            name = nm.group(1).strip()
        pic = ""
        pm = re.search(r'<div class="thumb">\s*<img[^>]*src="([^"]+)"', html)
        if pm:
            pic = pm.group(1)
        remark = ""
        sm = re.search(r'<label>状态：</label>([^<]+)', html)
        if sm:
            remark = sm.group(1).strip()
        content = ""
        cm = re.search(r'<p class="intro-desc[^>]*>(.*?)</p>', html, re.S)
        if cm:
            content = re.sub(r"<[^>]+>", "", cm.group(1))
            content = re.sub(r"^\s*简介：", "", content).strip()
        jm = re.search(r'<ul class="juji-list[^>]*>(.*?)</ul>', html, re.S)
        eps = re.findall(r'href="/index\.php/vod/play/id/(\d+)/sid/(\d+)/nid/(\d+)\.html">([^<]+)</a>', jm.group(1) if jm else html)
        seen = set()
        parts = []
        for evid, esid, enid, ename in eps:
            token = evid + "-" + esid + "-" + enid
            if token in seen:
                continue
            seen.add(token)
            parts.append(ename.strip() + "$" + token)
        if not parts:
            parts = ["第1集$" + vid + "-1-1"]
        if not remark:
            em = re.search(r'共\s*(\d+)\s*集', html)
            if em:
                remark = em.group(1) + "集"
        return _stamp({"list": [{"vod_id": vid, "vod_name": name, "vod_pic": pic, "vod_year": "", "vod_area": "", "vod_director": "", "vod_actor": "", "vod_content": content, "vod_remarks": _brand_mark(remark), "vod_play_from": "zym3u8", "vod_play_url": "#".join(parts)}]})

    def _extract_direct(self, flag, vid):
        try:
            token = str(vid or "")
            m = re.match(r"(\d+)-(\d+)-(\d+)", token)
            if m:
                evid, esid, enid = m.group(1), m.group(2), m.group(3)
            else:
                evid = re.sub(r"\D", "", token)
                esid, enid = "1", "1"
            if not evid:
                return "", {}
            play_url = SITE + "/index.php/vod/play/id/" + evid + "/sid/" + esid + "/nid/" + enid + ".html"
            play_html = _get(play_url, headers={"Referer": SITE + "/"})
            im = re.search(r'<iframe[^>]*(?:data-heitao-player-src|src)="([^"]*vod/player[^"]*)"', play_html)
            if not im:
                return "", {}
            player_url = im.group(1)
            if player_url.startswith("/"):
                player_url = SITE + player_url
            player_html = _get(player_url, headers={"Referer": play_url})
            jm = re.search(r"var player_aaaa=(\{.*?\})</script>", player_html, re.S)
            if jm:
                data = json.loads(jm.group(1))
                direct = str(data.get("url") or "").replace("\\/", "/")
                if direct.startswith(("http://", "https://")):
                    return direct, {"Referer": play_url}
            for cand in re.findall(r"https?:\\?/\\?[^\s\"'<>]+\.(?:m3u8|mp4)", player_html):
                direct = cand.replace("\\/", "/")
                if direct.startswith(("http://", "https://")):
                    return direct, {"Referer": play_url}
            return "", {}
        except Exception:
            return "", {}

    def _list(self, html):
        rows = []
        seen = set()
        for block in re.findall(r'<li class="m-item">(.*?)</li>', html or "", re.S):
            vm = re.search(r'href="/index\.php/vod/detail/id/(\d+)\.html" title="([^"]*)"', block)
            if not vm:
                continue
            vid, name = vm.group(1), vm.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            pm = re.search(r'<img[^>]*src="([^"]+)"', block)
            lm = re.search(r'<span class="label">([^<]+)</span>', block)
            dm = re.search(r'<p class="des">([^<]*)</p>', block)
            remark = (lm.group(1).strip() if lm else "") or (dm.group(1).strip() if dm else "")
            rows.append(_item({"vod_id": vid, "vod_name": name, "vod_pic": pm.group(1) if pm else "", "vod_remarks": remark}))
        return rows

    def _pagecount(self, html):
        nums = [int(n) for n in re.findall(r"/page/(\d+)(?:/|\.html)", html or "")]
        return max(nums) if nums else 1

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
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": SITE + "/",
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
