/**
 * 厂长资源 / 厂长影视（cz4k.com / 4kcz.com）采集插件 —— Node.js 版
 *
 * 由 ᵀ⁴cz4k-v1.py 移植，并结合「厂长多域名-tvboxt4.js」的绕雷池方案修复：
 *  ① TLS 指纹：强制降到 TLS1.2/HTTP1.1（Node 默认 TLS1.3/HTTP2 指纹会被雷池拦截）
 *  ② 雷池新版「网页加密」：真页面被 AES-256-GCM 加密后内嵌 HTML，
 *     key/iv/tag/密文全在脚本里，本地用 node:crypto 解密还原（不再依赖旧版交互验证）
 *  ③ 多域名探测：发布页 cz01.vip 自动取域 + ext 指定域名优先，失效自动换域重试
 *  ④ 保留旧版 issue/verify + pomf 解盾作为兜底（旧盾域仍可用）
 *  ⑤ 属性解析兼容「带引号 / 不带引号」两种 HTML 混淆形态
 *
 * 接口映射（对齐 nodejs 模板路由）：
 *   home            -> 首页（真实分类 + 高分影视首屏 25 条）
 *   category (t)    -> 分类（真实 pagecount）
 *   detail   (ids)  -> 详情（元数据 + 1900B 分段播放串）
 *   search   (wd)   -> 搜索
 *   play     (play) -> 播放（base64 剧集 / 直链解析）
 *   proxy  (ac=proxy&url=) -> 图片本地代理
 */

const axios = require("axios");
const http = require("http");
const https = require("https");
const nodeCrypto = require("crypto"); // 雷池新版网页加密 AES-256-GCM 本地解密
const CryptoJS = require("crypto-js"); // cachedFunction 摘要 + base64 剧集编解码

// ── 站点常量 ─────────────────────────────────────────────────────
// 签名与浏览器指纹对齐：参考脚本实测 Android Chrome UA + TLS1.2 可过雷池
const UA = "Mozilla/5.0 (Linux; Android 14; SM-G998B) AppleWebKit/537.36 " +
           "(KHTML, like Gecko) Chrome/147.0.0.0 Mobile Safari/537.36";
const HOST = "https://www.4kcz.com"; // 初始主域，运行时由发布页/探测覆盖
// 统一带 www：实测裸域 4kcz.com 首页可能 200 但详情页 403，czzy.top/cz4k.com 详情 468
// 只有 www.4kcz.com 全站真内容可解，故候选一律规范化为 www.
const DOMS = [
  "https://www.4kcz.com",
  "https://www.cz4k.com",
  "https://www.czzy.top",
  "https://www.cz01.tv",
];
// 发布页：cz01.vip 是最新可用发布页，czzy.site 为备用；正则取域后过活体校验
const DOMAIN_PORTAL = "https://cz01.vip";
const PUBS = [DOMAIN_PORTAL, "https://www.czzy.site/"];
const JUNK = [
  "bytedance", "elemecdn", "baidu", "t.me", "cj.im", "qq.com", "weibo",
  "twitter", "google", "jsdelivr", "wx", "github",
];
// 真实目录（/wangzhanliuyan、/gonggao 是公告页，不进分类）
const CLASSES = [
  ["zuixindianying", "最新电影"], ["gcj", "国产剧"], ["meijutt", "美剧"],
  ["hanjutv", "韩剧"], ["fanju", "番剧"], ["riju", "日剧"],
  ["haiwaijuqita", "海外剧"], ["dongmanjuchangban", "剧场版"],
  ["dbtop250", "豆瓣Top250"], ["gaofenyingshi", "高分影视"],
  ["huayudianying", "华语电影"], ["oumeidianying", "欧美电影"],
  ["hanguodianying", "韩国电影"], ["ribendianying", "日本电影"],
  ["yindudianying", "印度电影"], ["eluosidianying", "俄罗斯电影"],
  ["jianadadianying", "加拿大电影"],
];
const PRIMARY = "https://www.4kcz.com"; // 唯一实测全站可解的真域：失败时优先重试它，不轻易冷却
const LIMIT = 25;   // 每页 25 张卡（封面+标题各带 href，故 /movie/ 出现 50 次）
const SEG = 1900;   // 单条播放串上限，留 148B 给线路名与分段后缀
const TTL = 300;    // 首页/分类/详情缓存
const PTTL = 120;   // 播放页缓存
const COOL = 30;    // 域冷却秒数：雷池对同域连击敏感
const MAXB = 4;     // 发布页探活最多取前 4 个候选
const DOMAIN_TTL = 3600; // 域名探测缓存秒数

// ── 类级缓存（模块级，跨调用共享，等价于 Python 的类属性）────────
const POOL = DOMS.slice();      // 域池（可被发布页追加）
const BAD = {};                 // host -> 冷却截止时间(秒)
const HC = {}, CATE = {}, DET = {}, SRC = {}, SH = {}; // 页面缓存 / 盾状态
let PUBT = 0;                   // 上次刷新发布页时间（秒）
let base = POOL[0];             // 当前命中域，播放 Referer / 图片代理跟随它
let preferredHost = "";         // ext 指定的域名，探测时优先尝试
let detectInFlight = null;      // 域名探测去重（并发只探一次）

// ── 简易 Cookie Jar（axios 默认不管理 cookie，解盾需手动带 sl-challenge-*）──
const cookies = {};
const setCookie = (k, v) => { cookies[k] = v; };
const cookieHeader = () =>
  Object.keys(cookies).map((k) => `${k}=${cookies[k]}`).join("; ");

// ── HTTP 实例 ─────────────────────────────────────────────────────
// 【绕雷池关键①】强制降到 TLS1.2/HTTP1.1：Node 默认 TLS1.3+HTTP2 指纹会被雷池识别并拦截
// responseType=text：axios 在 Node 侧自动解压 gzip/deflate/br 并按 UTF-8 解码
const _http = axios.create({
  timeout: 22 * 1000,
  httpsAgent: new https.Agent({ keepAlive: true, rejectUnauthorized: false, maxVersion: "TLSv1.2" }),
  httpAgent: new http.Agent({ keepAlive: true }),
  headers: { "User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9" },
  responseType: "text",
});

const bh = (referer) => ({
  "User-Agent": UA,
  "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
  "Accept-Language": "zh-CN,zh;q=0.9",
  "Upgrade-Insecure-Requests": "1",
  "Referer": referer || base + "/",
});

// 统一 GET：自动带 cookie 与站点头，异常时也尽量带回响应体（盾页需读取）
async function httpGet(url, referer, timeout) {
  try {
    const r = await _http.get(url, {
      headers: { ...bh(referer), Cookie: cookieHeader() },
      timeout: timeout || 22000,
      transformResponse: [(d) => d], // 保留原始文本，避免 axios 自动 JSON 解析
    });
    const text = typeof r.data === "string" ? r.data : String(r.data || "");
    // 记录重定向后的最终 host，供 alive() 排除 301 跟随的伪活域
    let finalHost = "";
    try {
      const reqObj = r.request;
      const raw = reqObj && (reqObj.res && reqObj.res.responseUrl || reqObj.responseURL);
      if (raw) finalHost = new URL(raw).hostname;
    } catch (e) {}
    return { data: decryptIfEncrypted(text), code: r.status, finalHost };
  } catch (e) {
    if (e.response) {
      const d = e.response.data;
      const text = typeof d === "string" ? d : (Buffer.isBuffer(d) ? d.toString("utf8") : "");
      return { data: decryptIfEncrypted(text), code: e.response.status };
    }
    return { data: "", code: 0 };
  }
}

// 统一 POST JSON（解盾 issue/verify 用）
async function httpPostJson(url, body, referer) {
  try {
    const r = await _http.post(url, JSON.stringify(body), {
      headers: { ...bh(referer), "Content-Type": "application/json", Cookie: cookieHeader() },
      transformResponse: [(d) => d],
    });
    return { data: typeof r.data === "string" ? r.data : String(r.data || ""), code: r.status };
  } catch (e) {
    if (e.response) {
      const d = e.response.data;
      return {
        data: typeof d === "string" ? d : (Buffer.isBuffer(d) ? d.toString("utf8") : ""),
        code: e.response.status,
      };
    }
    return { data: "", code: 0 };
  }
}

const parseJson = (s) => { try { return JSON.parse(s); } catch (e) { return {}; } };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// 请求间隔 1.0~1.4s 抖动：既不触雷池盾，也不把 live_check 预算吃光
const gap = () => sleep((1.0 + Math.random() * 0.4) * 1000);

// ── base64 工具（剧集 /v_play/{base64}.html 内是 mv_{id}-nm_{集}）────
function b64enc(s) {
  try { return CryptoJS.enc.Utf8.parse(s).toString(CryptoJS.enc.Base64); } catch (e) { return ""; }
}
function b64dec(s) {
  try { return CryptoJS.enc.Base64.parse(s).toString(CryptoJS.enc.Utf8); } catch (e) { return ""; }
}

// ══ 【绕雷池关键②】新版网页加密：AES-256-GCM 本地解密 ══════════════
// 雷池社区版把真页面用 AES-GCM 加密内嵌 HTML，浏览器端用 forge 解密后 document.write。
// 四个参数都在最后一个 <script> 里：
//   var raw_key=[32B]; var encrypted=new Uint8Array([...]);
//   var tag=new Uint8Array([16B]); var iv=new Uint8Array([12B]);
// 下面直接用 node:crypto 解密，等价于浏览器行为，无需执行任何 JS。
function extractArr(s, name) {
  const pats = [
    new RegExp('var\\s+' + name + '=new Uint8Array\\(\\[([\\d,]+)\\]\\)'),
    new RegExp('var\\s+' + name + '=\\[([\\d,]+)\\]'),
    new RegExp('\\b' + name + '=new Uint8Array\\(\\[([\\d,]+)\\]\\)'),
    new RegExp('\\b' + name + '=\\[([\\d,]+)\\]'),
  ];
  for (const p of pats) {
    const m = p.exec(s);
    if (m) return Buffer.from(m[1].split(",").map(Number));
  }
  return null;
}
function decryptIfEncrypted(html) {
  if (!html || html.indexOf("forge.cipher.createDecipher") < 0) return html;
  try {
    // 加密脚本通常是最后一个 <script> 块
    const scripts = html.match(/<script[^>]*>[\s\S]*?<\/script>/gi) || [];
    let src = "";
    for (let i = scripts.length - 1; i >= 0; i--) {
      if (scripts[i].indexOf("createDecipher") >= 0) {
        src = scripts[i].replace(/^<script[^>]*>/i, "").replace(/<\/script>$/i, "");
        break;
      }
    }
    if (!src) return html;
    const key = extractArr(src, "raw_key");
    const enc = extractArr(src, "encrypted");
    const tag = extractArr(src, "tag");
    const iv = extractArr(src, "iv");
    if (!key || !enc || !tag || !iv) return html;
    const decipher = nodeCrypto.createDecipheriv("aes-256-gcm", key, iv);
    decipher.setAuthTag(tag);
    const out = Buffer.concat([decipher.update(enc), decipher.final()]).toString("utf8");
    if (out && out.length > 200) {
      log("[cz4k] 页面解密成功 " + html.length + " → " + out.length);
      return out;
    }
  } catch (e) {
    log("[cz4k] 页面解密失败: " + e.message);
  }
  return html;
}

// 兼容「带引号 / 不带引号」两种混淆属性形态：href=x / href="x" / href='x'
function getAttr(tagStr, name) {
  const re = new RegExp(
    "(?:^|\\s)" + name + "\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)'|([^\\s>]+))", "i");
  const m = re.exec(tagStr || "");
  if (!m) return "";
  return (m[1] != null ? m[1] : (m[2] != null ? m[2] : m[3])).trim();
}

// 从播放页/播放器页里找 m3u8/mp4/flv 直链的几种常见形态
function findDirect(html) {
  if (!html) return "";
  const m = /const\s+mysvg\s*=\s*['"]([^'"]+)['"]/.exec(html)
    || /art\.url\s*=\s*['"]([^'"]+)['"]/.exec(html)
    || /(https?:\/\/[^'"\s]+\.(?:m3u8|mp4|flv)[^'"\s]*)/i.exec(html);
  return (m && /^https?:/i.test(m[1])) ? m[1] : "";
}

// 统一日志：优先走壳端 logger
function log(msg) {
  try {
    if (store && store.log && typeof store.log.info === "function") { store.log.info(msg); return; }
  } catch (e) {}
  console.log(msg);
}

// ── 雷池 SafeLine 过盾 ────────────────────────────────────────────
// JS 的 |0 天然是 ToInt32 语义，正好对应 Python 的 _i32
const i32 = (v) => v | 0;

// calc.wasm 反解：连乘 6 → 逐项 e**3 / 异或 → 63 掩码 + 右移 6 倒序收集
function pomf(items) {
  let t = 1;
  let n = 0;
  for (const e of items) n += e;
  let r = ((6 + items.length + n) % 6) + 6;
  while (r > 0) { r -= 1; t *= 6; }
  if (t < 6666) t *= items.length;
  if (t > 0x3f940aa) t = Math.floor(t / items.length);
  for (let o = 0; o < items.length; o++) {
    const e = items[o];
    t += Math.pow(e, 3);
    t = i32(t ^ o);
    t = i32(t ^ (e + o));
  }
  const out = [];
  while (t > 0) {
    out.unshift(63 & t);
    t = t >> 6; // 算术右移且 32 位，与 Python 的 i32(t)>>6 一致
  }
  return out;
}

async function safel(host, page) {
  const cid = (page || "").match(/SafeLineChallenge\("([^"]+)"/);
  if (!cid) return false;
  let name = "";
  try { name = new URL(host).hostname; } catch (e) { return false; }
  setCookie("sl-challenge-server", "local");
  const root = host.replace(/\/+$/, "") + "/.safeline/challenge/v2";
  try {
    const iss = await httpPostJson(root + "/api/issue",
      { client_id: cid[1], level: 1 }, host + "/");
    const data = parseJson(iss.data).data || {};
    if (!data.issue_id) return false;
    const ver = await httpPostJson(root + "/api/verify", {
      issue_id: data.issue_id,
      result: pomf(Array.isArray(data.data) ? data.data : []),
      serials: [], // 实测仅 serials:[] 能拿 200+jwt，不能带 input_type
      client: {
        userAgent: UA, platform: "Win32", language: "zh-CN,zh",
        vendor: "Google Inc.", screen: [1920, 1080],
        visitorId: "a".repeat(32), score: 0, target: [],
      },
    }, host + "/");
    const jwt = (parseJson(ver.data).data || {}).jwt || "";
    if (!jwt) return false;
    setCookie("sl-challenge-jwt", jwt);
    SH[name] = Date.now() / 1000;
    return true;
  } catch (e) {
    return false;
  }
}

// 盾页双判：468 是既定码，但 200 也可能是盾壳，必须同时看到特征
function isShield(code, text) {
  if (!text) return false;
  // 雷池新版加密壳页含 waf-ce.chaitin.cn，但它是可本地解密的正常响应，不是要解盾的壳
  if (text.indexOf("forge.cipher") >= 0 || text.indexOf("createDecipher") >= 0) return false;
  if (text.indexOf("SafeLineChallenge") >= 0) return true;
  if ((code === 468 || code === 403) && text.toLowerCase().indexOf("safeline") >= 0 && text.length < 22000) return true;
  return false;
}

// 真内容判定：200 空壳/劫持页不算成功
function ok(text) {
  if (!text) return false;
  return text.indexOf("dytit") >= 0 || text.indexOf("/movie/") >= 0 || text.indexOf("厂长资源") >= 0;
}

const mark = (host) => { BAD[host] = Date.now() / 1000 + COOL; };

function pickHost() {
  const now = Date.now() / 1000;
  // ext 指定的域名始终排在最前，优先尝试
  if (preferredHost && (BAD[preferredHost] || 0) < now) return preferredHost;
  for (const h of POOL) if ((BAD[h] || 0) < now) return h;
  fromPublic();
  if (preferredHost && (BAD[preferredHost] || 0) < now) return preferredHost;
  for (const h of POOL) if ((BAD[h] || 0) < now) return h;
  // 全冷则强制清冷却，兜底返回池首
  for (const k of Object.keys(BAD)) delete BAD[k];
  return preferredHost || POOL[0];
}

// 多域名探测（去重 + 缓存）：融合发布页实时取域 + ext 指定域 + 已知域池
async function detectDomain(force) {
  const now = Date.now() / 1000;
  if (!force && PUBT > 0 && (now - PUBT) < DOMAIN_TTL) return base;
  if (detectInFlight) return detectInFlight;
  detectInFlight = (async () => {
    PUBT = now;
    const cur = base;
    // 当前域仍可用则不换（避免把已工作的 www.4kcz.com 换成半残域）
    if (!force && await alive(cur)) return base;
    const discovered = await fromPublic();
    const candidates = discovered.slice();
    if (preferredHost && candidates.indexOf(preferredHost) < 0) candidates.push(preferredHost);
    for (const d of DOMS) if (candidates.indexOf(d) < 0) candidates.push(d);
    for (const d of candidates) {
      if (d === base) continue;
      if (await alive(d)) {
        base = d;
        log("[cz4k] 切换域名 → " + base);
        return base;
      }
    }
    return base;
  })();
  try { return await detectInFlight; } finally { detectInFlight = null; }
}

// 发布页取域：cz01.vip / czzy.site 明文导航页，正则取 cz 系列域后由 detectDomain 过活体校验
async function fromPublic() {
  const out = [];
  for (const p of PUBS) {
    try {
      const r = await httpGet(p, p + "/", 15000);
      const txt = r.data;
      const re = /(?:https?:)?\/\/(?:www\.)?((?:[\w-]+\.)+(?:com|cn|top|tv|vip|net|org))\b/gi;
      let m;
      while ((m = re.exec(txt))) {
        let d = m[1].toLowerCase();
        if (/cz01\.(vip|tv)/i.test(d)) continue;          // 发布页自身不是资源域
        if (!/(4kcz|czzy|cz4k|cz)/i.test(d)) continue;   // 只留 cz 系列
        if (JUNK.some((j) => d.indexOf(j) >= 0)) continue;
        // 统一补 www：裸域详情页会 403，必须规范化
        if (d.indexOf("www.") !== 0) d = "www." + d;
        const full = "https://" + d;
        if (out.indexOf(full) < 0) out.push(full);
      }
      if (out.length) break; // 第一个能取到域的发布页即可
    } catch (e) { /* 换下一个发布页 */ }
  }
  return out;
}

// 活体校验：用「详情页」而非首页判定——实测裸域/老域首页 200 但详情页 403/468，
// 首页校验会把半残域误判为可用，切过去后全站详情皆空。详情页能拿到 og:title 才算真活。
async function alive(host) {
  try {
    await gap();
    const r = await httpGet(host + "/movie/20294.html", host + "/", 12000);
    const txt = r.data;
    // 加密壳页（forge）视为存活：真内容已被 decryptIfEncrypted 就地还原
    if (txt.indexOf("forge.cipher.createDecipher") >= 0) return true;
    if (isShield(r.code, txt)) return txt.indexOf("SafeLineChallenge") >= 0;
    // 排除 301/302 跳转域：axios 跟随重定向后拿到真内容，但该域本身不可直接用
    if (r.finalHost && r.finalHost !== new URL(host).hostname
        && r.finalHost !== ("www." + new URL(host).hostname)
        && ("www." + r.finalHost) !== new URL(host).hostname) return false;
    return txt.indexOf("og:title") >= 0 || txt.indexOf("mi_paly_box") >= 0 || ok(txt);
  } catch (e) {
    return false;
  }
}

// 统一请求：缓存命中 → 冷却跳过 → 468 解盾重试一次 → 失败换域重试
function rebuildUrl(url, newBase) {
  try {
    const nu = new URL(url);
    return newBase + (nu.pathname || "/") + (nu.search || "");
  } catch (e) { return url; }
}

async function req(href, referer, ttl, cache, key) {
  ttl = ttl === undefined || ttl === null ? TTL : ttl;
  if (cache && key) {
    const hit = cache[key];
    if (hit && Date.now() / 1000 < hit[0]) return hit[1];
  }
  let url = href.indexOf("http") === 0 ? href : base + href;
  let text = "";
  // 主域重试不写冷却：实测 4kcz 偶发 403 是雷池瞬时抖动，mark 掉它会让全站详情皆空。
  // 只有非主域才 mark + 换域；主域连续失败则原地重试（换其他域都是 468/403 坏域）。
  const MAX_TRY = 3;
  for (let i = 0; i < MAX_TRY; i++) {
    let u;
    try { u = new URL(url); } catch (e) { break; }
    const host = u.protocol + "//" + u.hostname;
    const isPrimary = host === PRIMARY;
    if (!isPrimary && (BAD[host] || 0) > Date.now() / 1000) {
      const nb = pickHost();
      if (nb !== base) { base = nb; url = rebuildUrl(url, nb); }
      continue;
    }
    await gap();
    let r = await httpGet(url, referer, 22000);
    text = r.data;
    const code = r.code;
    if (isShield(code, text)) {
      // 旧版交互盾：能解则解后重试一次
      if (await safel(host, text)) {
        await gap();
        r = await httpGet(url, referer, 22000);
        text = r.data;
      }
      if (ok(text)) break;
      if (!isPrimary) mark(host);
      // 非主域解不开则换主域重试
      if (!isPrimary && base !== PRIMARY) { base = PRIMARY; url = rebuildUrl(url, PRIMARY); }
      continue;
    }
    if (ok(text)) break;
    // 内容为空/异常：非主域写冷却并换域；主域不冷却，原地重试
    if (!isPrimary) {
      mark(host);
      const nb = pickHost();
      if (nb && nb !== base) { base = nb; url = rebuildUrl(url, nb); }
    }
  }
  if (cache && key && ok(text)) cache[key] = [Date.now() / 1000 + ttl, text];
  return text;
}

// 站内链接剥成 path 再拼当前域（列表里的绝对地址可能指向已失效域）
function path(href) {
  if (!href) return "";
  try {
    const u = new URL(href, base);
    return u.pathname + (u.search || "");
  } catch (e) { return href; }
}

// 去标签 + 还原实体
function clean(s) {
  s = (s || "").replace(/<[^>]+>/gis, "");
  s = s.replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&#8211;/g, "-");
  s = s.replace(/&#\d+;/g, "");
  return s.replace(/\s+/g, " ").trim();
}

// 卡片解析：按 <li> 切块逐块取 href/名/图/角标，图优先 data-original
function cards(text) {
  const out = [], seen = new Set();
  const lis = (text || "").match(/<li[^>]*>[\s\S]*?<\/li>/gi) || [];
  for (const blk of lis) {
    // 只取真正的 /movie/数字.html 链接，跳过 /sed/ut 等干扰；兼容引号/无引号
    const m = /(?:href\s*=\s*["']?)(?:https?:\/\/[^\/"'\s>]+)?\/movie\/(\d+)\.html/i.exec(blk);
    if (!m) continue;
    const vid = m[1];
    if (seen.has(vid)) continue;
    let name = "";
    const mt = /<h3[^>]*>[\s\S]*?<a[^>]*>([\s\S]*?)<\/a>/i.exec(blk);
    if (mt) name = clean(mt[1]);
    if (!name) {
      const im = /<img[^>]*>/i.exec(blk);
      if (im) name = clean(getAttr(im[0], "alt"));
    }
    if (!name) continue;
    let pic = "";
    const imgs = blk.match(/<img[^>]*>/gi) || [];
    for (const tag of imgs) {
      let p = getAttr(tag, "data-original") || getAttr(tag, "data-src") || getAttr(tag, "src");
      if (!p || p.indexOf("blank.gif") >= 0 || p.indexOf("loading") >= 0) continue;
      pic = p.replace(/&amp;/g, "&");
      break;
    }
    let rem = "";
    const mr = /<span class="furk">([\s\S]*?)<\/span>/i.exec(blk);
    if (mr) rem = clean(mr[1]);
    seen.add(vid);
    out.push({ vod_id: vid, vod_name: name, vod_pic: pic, vod_remarks: rem });
  }
  return out;
}

// ── 六大接口 ──────────────────────────────────────────────────────

// 首页：真实目录 + 高分影视首屏 25 条（老片为主，实测首集直出 #EXTM3U 可播）
const home = async ({ filter } = {}) => {
  const homeHtml = await req("/gaofenyingshi", null, TTL, HC, "home");
  const cls = CLASSES.map(([type_id, type_name]) => ({ type_id, type_name }));
  const list = cards(homeHtml).slice(0, LIMIT);
  return { class: cls, filters: {}, list };
};

// 推荐位：与首页共用缓存，不再打第二次站（少一次 468 概率）
const homeVideo = async () => {
  const homeHtml = await req("/gaofenyingshi", null, TTL, HC, "home");
  return { list: cards(homeHtml).slice(0, LIMIT) };
};

// 分类：第 1 页 /tid，第 N 页 /tid/page/N；pagecount 取底部「最后一页」真实数字
const category = async ({ id, page, filter, filters } = {}) => {
  const tid = String(id || "").trim() || CLASSES[0][0];
  let pg = parseInt(page, 10);
  if (!Number.isFinite(pg) || pg < 1) pg = 1;
  const p = "/" + tid + (pg <= 1 ? "" : "/page/" + pg);
  const body = await req(p, null, TTL, CATE, `c|${tid}|${pg}`);
  const list = cards(body);
  let pc = 0;
  const me = body.match(/href='[^']*\/page\/(\d+)'\s+class='extend'/);
  if (me) pc = parseInt(me[1], 10);
  if (!pc) pc = list.length >= LIMIT ? pg + 1 : pg;
  return { page: pg, pagecount: pc, limit: LIMIT, total: pc * LIMIT, list };
};

// 详情：/movie/{id}.html → 元数据 + 简介 + 播放面板（单线路 nm，按集/分辨率分段）
const detail = async ({ id } = {}) => {
  const raw = Array.isArray(id) ? (id[0] || "") : (id == null ? "" : String(id));
  const mid = String(raw).match(/(\d+)/);
  if (!mid) return { list: [] };
  const vid = mid[1];
  const body = await req("/movie/" + vid + ".html", null, TTL, DET, "d|" + vid);
  if (!body) return { list: [] };

  let name = "";
  const mo = /<meta[^>]*property=["']?og:title["']?[^>]*>/i.exec(body);
  if (mo) name = clean(getAttr(mo[0], "content"));
  const h1 = /<h1[^>]*>([\s\S]*?)<\/h1>/i.exec(body);
  if (!name && h1) name = clean(h1[1]);

  let pic = "";
  const mg = /<meta[^>]*property=["']?og:image["']?[^>]*>/i.exec(body)
    || /<meta[^>]*og:image[^>]*>/i.exec(body);
  if (mg) pic = getAttr(mg[0], "content").replace(/&amp;/g, "&");

  // 元数据行：<li>年份：<a>2025</a></li> 等，按冒号后取标签内容（兼容 <li class=...>）
  const meta = (k) => {
    const m = new RegExp("<li[^>]*>\\s*" + k + "[：:]([\\s\\S]*?)<\\/li>", "i").exec(body);
    return m ? clean(m[1]) : "";
  };
  const year = meta("年份").replace(/\D/g, "").slice(0, 4);
  const area = meta("地区");
  const vtype = meta("类型");
  const director = meta("导演").replace(/false/g, "").trim();
  const actor = meta("主演").replace(/false/g, "").trim();
  const lang = meta("语言");
  const dur = meta("时长");

  let cont = "";
  const mc = body.match(/<div class="yp_context">([\s\S]*?)<\/div>/i);
  if (mc) cont = clean(mc[1]);

  const rem = vtype || (dur ? "第" + dur + "集" : "");

  const i0 = body.indexOf("mi_paly_box");
  const i1 = body.indexOf("cai_list", i0 > 0 ? i0 : 0);
  const panel = i0 > 0 && i1 > i0 ? body.slice(i0, i1) : body;

  const eps = [];
  const re = /<a[^>]*>([\s\S]{1,60}?)<\/a>/gi;
  let m;
  while ((m = re.exec(panel))) {
    const tag = m[0];
    const href = getAttr(tag, "href");
    if (!href || href.indexOf("v_play") < 0) continue;
    // 把 /v_play/{base64}.html 解成 mv_{id}-nm_{集}；解不出则保留站内 path
    const enc = /\/v_play\/([^.?,\/]+)\.html/i.exec(href);
    let pid = path(href);
    if (enc) { const dec = b64dec(enc[1]); if (dec) pid = dec; }
    let nm = clean(m[1]);
    // 单源电影的「立即播放 (片名)」归一成「正片」，避免线路名串味
    if (!nm || nm.length > 16 || nm.indexOf("立即播放") >= 0) {
      nm = eps.length === 0 ? "正片" : "第" + (eps.length + 1) + "集";
    }
    if (pid && !eps.some((e) => e[1] === pid)) eps.push([nm, pid]);
  }

  // 播放串分段：单条超过 1900B 壳端会截断，长剧必须切段
  const froms = [], urls = [];
  let seg = [], cur = 0;
  for (const [nm, pth] of eps) {
    const item = nm + "$" + pth;
    const need = Buffer.byteLength(item, "utf8") + 1;
    if (seg.length && cur + need > SEG) {
      urls.push(seg.join("#"));
      froms.push(froms.length === 0 ? "厂长资源" : `厂长资源(${froms.length + 1})`);
      seg = []; cur = 0;
    }
    seg.push(item);
    cur += need;
  }
  if (seg.length) {
    urls.push(seg.join("#"));
    froms.push(froms.length === 0 ? "厂长资源" : `厂长资源(${froms.length + 1})`);
  }

  return {
    list: [{
      vod_id: vid, vod_name: name, vod_pic: pic, vod_remarks: rem,
      vod_year: year, vod_area: area, vod_type: vtype,
      vod_director: director, vod_actor: actor, vod_lang: lang,
      vod_content: cont,
      vod_play_from: froms.join("$$$"),
      vod_play_url: urls.join("$$$"),
    }],
  };
};

// 搜索：真端点 /nimasile?q=（被雷池挡的 ?s= / /search?wd= 不用），只有 1 页不伪造翻页
const search = async ({ page, quick, wd } = {}) => {
  const kw = String(wd || "").trim();
  if (!kw) return { list: [], page: 1, pagecount: 1, limit: LIMIT, total: 0 };
  const body = await req("/nimasile?q=" + encodeURIComponent(kw), null, TTL, SRC, "s|" + kw);
  let list = cards(body);
  if (["1", "true", "True"].indexOf(String(quick)) >= 0 && list.length > 12) list = list.slice(0, 12);
  return { list, page: 1, pagecount: 1, limit: LIMIT, total: list.length };
};

// 播放：入参是「集名$mv_xxx」或「集名$/v_play/base64.html」或 http 直链
//   mv_...     -> 重新 base64 编码拼 /v_play/ 页（不依赖列表里可能失效的绝对域）
//   /v_play/.. -> 直接取站内 path
//   http 直链  -> parse:0
const play = async (flag, id, vipFlags) => {
  let pid = String(id || "");
  pid = pid.split("#")[0].split("$").pop().trim();
  if (!pid) return { parse: 0, url: "" };
  const hdr = { "User-Agent": UA, "Referer": base + "/", "Origin": base };

  let playUrl = "";
  if (pid.indexOf("mv_") === 0) {
    playUrl = base + "/v_play/" + b64enc(pid) + ".html";
  } else if (pid.indexOf("http") === 0) {
    if (pid.indexOf("/v_play/") < 0) return { parse: 0, url: pid, header: { "User-Agent": UA } };
    playUrl = pid;
  } else if (pid.indexOf("/v_play/") === 0) {
    playUrl = base + pid;
  } else if (/^\d+$/.test(pid)) {
    return { parse: 1, url: base + "/movie/" + pid + ".html", header: hdr };
  } else {
    return { parse: 1, url: pid, header: hdr };
  }

  const page = await req(playUrl, null, PTTL, DET, "p|" + playUrl);
  if (!page) return { parse: 1, url: playUrl, header: hdr };

  // ① iframe 的 url 参数：直链直接 parse:0，否则进播放器页找直链
  const ifr = /<iframe[^>]*src=["']?([^"'\s>]+)/i.exec(page);
  if (ifr) {
    let iu = ifr[1].replace(/&amp;/g, "&");
    if (iu.indexOf("//") === 0) iu = "https:" + iu;
    const um = /[?&]url=([^&]+)/.exec(iu);
    if (um) {
      let real = um[1];
      try { real = decodeURIComponent(real); } catch (e) {}
      if (real.indexOf("//") === 0) real = "https:" + real;
      if (real.indexOf("http") === 0 && /\.(m3u8|mp4|flv)/i.test(real)) {
        return { parse: 0, url: real, header: hdr };
      }
      if (iu.indexOf("http") === 0) {
        const ih = await req(iu, hdr.Referer, PTTL, DET, "i|" + iu);
        const du = findDirect(ih);
        if (du) return { parse: 0, url: du, header: hdr };
      }
    }
  }
  // ② 页面里的 m3u8/mp4/flv 直链
  const du = findDirect(page);
  if (du) return { parse: 0, url: du, header: hdr };
  // ③ 加密串只能回播放器页交给壳端
  return { parse: 1, url: playUrl, header: hdr };
};

// 图片代理：回真实 MIME + 二进制；空 body 返 404（200 空图会显示灰块）
async function localProxy(param) {
  let u = String(param || "");
  try { u = decodeURIComponent(u); } catch (e) {}
  if (u.indexOf("http") !== 0) return { status: 404, type: "text/plain", body: Buffer.alloc(0) };
  try {
    const r = await axios.get(u, {
      responseType: "arraybuffer",
      headers: { "User-Agent": UA, "Referer": base + "/", "Accept": "image/*,*/*;q=0.8" },
      timeout: 15000,
      httpsAgent: new https.Agent({ rejectUnauthorized: false, maxVersion: "TLSv1.2" }),
    });
    const body = Buffer.isBuffer(r.data) ? r.data : Buffer.from(r.data || []);
    if (!body.length) return { status: 404, type: "text/plain", body: Buffer.alloc(0) };
    const ctype = String(r.headers["content-type"] || "image/jpeg").split(";")[0];
    return { status: [200, 206].indexOf(r.status) >= 0 ? r.status : 200, type: ctype, body };
  } catch (e) {
    return { status: 404, type: "text/plain", body: Buffer.alloc(0) };
  }
}

// ── 模块核心配置（对齐模板）─────────────────────────────────────
// 接口级缓存用模板约定；页面级 TTL 缓存已在 req 内实现，两者叠加但互不冲突
const cachedFunction = (fn, timeout = 300) => {
  return async (...args) => {
    const name = fn.name.replace("_", "").trim();
    store.log?.info(args);
    const cacheKey = `${store.meta.key}${name}:${CryptoJS.MD5(JSON.stringify(args)).toString()}`;
    let result = await store.redis?.get(cacheKey);
    if (result) { try { return JSON.parse(result); } catch (e) {} }
    result = await fn.apply(this, args);
    await store.redis?.set(cacheKey, JSON.stringify(result));
    if (timeout > 0) await store.redis?.expire(cacheKey, timeout);
    return result;
  };
};

const init = async (server) => {
  if (store.init) return;
  store.redis = server && server.redis;
  store.log = server && server.log;
  store.init = true;
  // 不做后台域名探测：它与前台接口并发时会抢先消耗请求、并把 base 换到 301 跟随的伪活域，
  // 造成"首页有数据但详情全空"。改为懒探测——只在 req 判定当前域失效时才触发。
  log("[cz4k] 初始化完成 | " + base);
  // 雷池对"TLS 握手后立刻发请求"的时序敏感（实测 init 后零延迟首请求会被判机器人返回空页，
  // 而打印一行日志带来的几毫秒延迟即可通过）。这里显式等待一小段，消除时序指纹差异。
  await sleep(350 + Math.floor(Math.random() * 250));
};

const store = {
  init: false,
  meta: {
    key: "cz4k",
    name: "厂长",
    type: 4,
    api: "/video/cz4k",
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
  },
  home: cachedFunction(home),
  homeVideo: cachedFunction(homeVideo),
  category: cachedFunction(category),
  detail: cachedFunction(detail),
  search: cachedFunction(search),
};

// ── 模块导出 ──────────────────────────────────────────────────────
module.exports = async (app, opt) => {
  app.get(store.meta.api, async (req, reply) => {
    if (!store.init) await init(req.server);

    const { extend, filter, t, ac, pg, ext, ids, flag, play: playParam, wd, quick, url } = req.query;

    // ext 指定域名：置为 preferredHost 并立即切过去，后续探测/换域都优先它
    if (ext && ext.indexOf("http") === 0) {
      const h = ext.replace(/\/+$/, "");
      preferredHost = h;
      if (POOL.indexOf(h) < 0) POOL.unshift(h);
      base = h;
    }

    if (playParam) {
      return await play(flag || "", playParam, []);
    } else if (wd) {
      return await store.search({ page: parseInt(pg || "1", 10), quick: quick || false, wd });
    } else if (ac === "proxy") {
      // 图片代理：不同壳端对二进制响应约定不一，这里返回结构化结果由调用方写出
      return await localProxy(url || "");
    } else if (!ac) {
      return await store.home({ filter: filter ?? false });
    } else if (ac === "detail") {
      if (t) {
        return await store.category({
          id: t, page: parseInt(pg || "1", 10), filter: filter || false, filters: {},
        });
      } else if (ids) {
        return await store.detail({
          id: String(ids).split(",").map((s) => s.trim()).filter(Boolean),
        });
      }
    }

    return { list: [], page: 1, pagecount: 0, limit: 0, total: 0 };
  });

  opt.sites.push(store.meta);
};
