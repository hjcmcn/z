/**
 * 荐片采集插件 —— 修复版 v3（含线路播放 + 图床加载 + 短剧播放修复）
 *
 * 逆向分析结论（"线路播放提示视频加载失败"根因）：
 *  1. 接口 detailv2 返回的 source_list_source 中，前两条线路（VIP线路/蓝光线路）
 *     以及"极速蓝光/高速蓝光"均指向 mv.gzlcl.com，该域名 DNS 已失效。
 *     播放器默认选中第一条线路，直接提示"视频加载失败"。
 *     实测 15 条线路中 4 条不可达，11 条正常。
 *  2. player() 把所有播放地址的 Referer 设置成视频 URL 自身（Referer: id），
 *     不符合防盗链规则，且 m3u8 内相对分片请求也会带上错误来源。
 *  3. detail() 只解析 source_list_source，完全忽略 vip_source_list_source，
 *     导致部分线路缺失。
 *  4. 分集标题未转义 $ 与 #，这两个字符分别是 vod_play_url 的"标题/地址"
 *     与"分集"分隔符，标题中出现会直接破坏播放列表结构。
 *  5. 图片地址一律拼接 IMGHOST，当接口返回 http(s) 绝对地址时会拼成无效 URL。
 *
 * 修复策略：
 *  - detail 阶段并发探测每条线路首集的可达性，自动剔除失效线路；
 *    全部探测失败时回退保留全部线路，避免矫枉过正导致无线路可用。
 *  - 播放 Referer 取自 appAuthConfig.er（www.jianpian.com），随接口动态调整。
 *  - 兼容 vip_source_list_source，并按首集 URL 去重。
 *  - 对标题做分隔符转义，对图片地址做绝对/相对兼容。
 *  - 移除错误的 Accept-Ranges 请求头与无意义的 Origin。
 *
 * 逆向分析结论（"图床加载失败 / 海报全灰"根因）：
 *  1. 原脚本默认图床 img1.vbwus.com 以及接口 appAuthConfig.imgDomain
 *     返回的 static.ztcuc.com 均已 DNS 失效，图片请求直接失败。
 *  2. 逆向官方 H5（h5.jianpian.tv）JS 得到真实图床规则：
 *     主域名 static.szqng.com，旧域名 img.shanhuixiu.com / img.cdbrh.com /
 *     img.cqbgr.com / img.cqbqr.com 会迁移到主域名。
 *  3. 实测：static.szqng.com 返回 403 AccessDenied（COS 桶权限）；
 *     img.shanhuixiu.com 返回 200 image/webp 真实图片，当前唯一可用。
 * 修复策略：
 *  - 内置官方图床候选列表，preprocess 阶段并发探测，自动选用可用域名；
 *    探测路径用 appAuthConfig.image 或内置稳定图，避免误判。
 *
 * 逆向分析结论（"短剧线路播放失败"根因）：
 *  1. 接口里短剧没有 category_id 字段，真实标识为 top_category.id=67 /
 *     res_categories 含 67 / type=2 且 types 含"短剧"。原脚本用
 *     item.category_id == 67 判断，永远为 false。
 *  2. 因此搜索到的短剧 vod_id 不带 @67，详情走 /api/video/detailv2，
 *     而普通库与短剧库存在同 id 不同影片（如 55790 短剧《异能空间》vs
 *     普通片《银河天使II》），导致播放错片/无短剧线路 → 播放失败。
 * 修复策略：
 *  - 新增 isShortItem() 多字段识别短剧，搜索/入口正确追加 @67。
 *  - 短剧单集缺 url 时用顶层 url 兜底；探测 mp4 改用 Range 只取首段，
 *    避免整片 20MB+ 下载拖慢/超时。
 *  - detail 仅在普通详情完全无数据时用短剧接口兜底，不按片名猜测，
 *    避免把正常影片误判为短剧。
 */

const axios = require("axios");
const http = require("http");
const https = require("https");
const CryptoJS = require("crypto-js");

// ---------- HTTP 客户端 ----------
const _http = axios.create({
  timeout: 20 * 1000,
  httpsAgent: new https.Agent({ keepAlive: true, rejectUnauthorized: false }),
  httpAgent: new http.Agent({ keepAlive: true }),
  headers: {
    "User-Agent":
      "Mozilla/5.0 (Linux; Android 9; V2196A Build/PQ3A.190705.08211809; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/91.0.4472.114 Mobile Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.8"
  },
  responseType: "json"
});

let HOST = "https://api.ztcgi.com";
// 【图床修复】默认用实测可用的域名，preprocess 会再探测覆盖
let IMGHOST = "https://img.shanhuixiu.com";
// 【图床修复】官方 H5 逆向所得图床候选（含旧域名），按优先级排列
const IMG_CANDIDATES = [
  "img.shanhuixiu.com", // 当前实测可用（200 image/webp）
  "static.szqng.com", // 官方 H5 主图床（当前 403 AccessDenied，恢复后可自动切换）
  "img.cdbrh.com",
  "img.cqbgr.com",
  "img.cqbqr.com"
];
// 【图床修复】探测用的稳定图路径（appAuthConfig.image 缺省时的兜底）
const IMG_PROBE_PATH =
  "/upload/video/2023/12/09/0cff0e65030b486db58408abeeefd85b.jpg";
// 【修复2】播放来源域名：来自 appAuthConfig.er，默认 www.jianpian.com
let PLAY_REFERER = "https://www.jianpian.com/";

const UA =
  "Mozilla/5.0 (Linux; Android 9; V2196A Build/PQ3A.190705.08211809; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/91.0.4472.114 Mobile Safari/537.36";
const PLAY_UA =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1";

// ---------- 基础 GET 请求 ----------
const fetchUrl = async (url) => {
  try {
    const response = await _http.get(url, {
      headers: { "User-Agent": UA }
    });
    return response.data;
  } catch (error) {
    console.error(`请求失败：${url}`, error.message);
    return null;
  }
};

// ---------- 工具：探测某个图床域名是否真正返回图片 ----------
// 【图床修复】仅当响应为 2xx/3xx 且 Content-Type 为 image/* 才算可用，
// 避免把 DNS 失效域名或返回 403 XML 的主域名误判为可用。
const probeImageHost = (host, probePath) =>
  new Promise((resolve) => {
    let done = false;
    const finish = (v) => {
      if (!done) {
        done = true;
        resolve(v);
      }
    };
    try {
      const req = https.request(
        {
          hostname: host,
          path: probePath,
          method: "GET",
          headers: { "User-Agent": UA },
          timeout: 4000,
          rejectUnauthorized: false
        },
        (res) => {
          res.resume();
          const code = res.statusCode || 0;
          const ct = String(res.headers["content-type"] || "").toLowerCase();
          finish(code >= 200 && code < 400 && ct.indexOf("image/") === 0);
        }
      );
      req.on("error", () => finish(false));
      req.on("timeout", () => {
        req.destroy();
        finish(false);
      });
      req.end();
    } catch (e) {
      finish(false);
    }
  });

// ---------- 预处理：动态获取播放来源 + 探测可用图床 ----------
const preprocess = async () => {
  let probePath = IMG_PROBE_PATH;
  let dynamicImgDomain = "";
  try {
    const res = await fetchUrl(`${HOST}/api/appAuthConfig`);
    if (res && res.data) {
      // 【修复2】er 字段即播放域名，用于 m3u8/视频分片请求的 Referer
      if (res.data.er) {
        const er = String(res.data.er)
          .replace(/^https?:\/\//i, "")
          .replace(/\/.*$/, "")
          .trim();
        if (er) PLAY_REFERER = `https://${er}/`;
      }
      // 接口返回的探测图与图片域名（域名加入候选，但需经探测验证）
      if (res.data.image) probePath = String(res.data.image);
      if (res.data.imgDomain) {
        dynamicImgDomain = String(res.data.imgDomain)
          .replace(/^https?:\/\//i, "")
          .replace(/\/.*$/, "")
          .trim();
      }
    }
  } catch (e) {
    /* 忽略 */
  }

  // 【图床修复】候选去重后并发探测，选第一个真正返回图片的域名
  const candidates = Array.from(
    new Set([...IMG_CANDIDATES, dynamicImgDomain].filter(Boolean))
  );
  const results = await Promise.all(
    candidates.map(async (h) => ({ host: h, ok: await probeImageHost(h, probePath) }))
  );
  const alive = results.find((r) => r.ok);
  if (alive) IMGHOST = `https://${alive.host}`;
};

// ---------- 缓存工具 ----------
const cachedFunction = (fn, timeout = 3600) => {
  return async (...args) => {
    const name = fn.name.replace("_", "").trim();
    store.log?.info?.(args);
    const cacheKey = `${store.meta.key}${name}:${CryptoJS.MD5(
      JSON.stringify(args)
    )}`;
    let result = await store.redis?.get(cacheKey);
    if (result) return JSON.parse(result);
    result = await fn.apply(this, args);
    await store.redis?.set(cacheKey, JSON.stringify(result));
    if (timeout > 0) await store.redis?.expire(cacheKey, timeout);
    return result;
  };
};

// ---------- 初始化 ----------
const init = async (server) => {
  if (store.init) return;
  store.redis = server.redis;
  store.log = server.log;
  store.init = true;
  await preprocess();
};

// ---------- 工具：图片地址绝对/相对兼容 ----------
// 【修复5】原代码一律 IMGHOST + path，接口返回绝对地址时会拼坏
const imgUrl = (p) => {
  if (!p) return "";
  p = String(p);
  if (/^https?:\/\//i.test(p)) return p;
  if (/^\/\//.test(p)) return `https:${p}`;
  return `${IMGHOST}${p.startsWith("/") ? "" : "/"}${p}`;
};

// ---------- 工具：转义播放列表分隔符 ----------
// 【修复4】$ 分隔标题与地址，# 分隔分集，标题中出现必须替换
const escToken = (s) => {
  const v = String(s ?? "").replace(/[$#]/g, " ").trim();
  return v || "播放";
};

// ---------- 工具：识别短剧条目（兼容接口各字段差异） ----------
// 【短剧修复】接口里并不存在 category_id 字段，短剧真实标识为
// top_category.id=67 / res_categories 含 id=67 / type=2 且 types 含"短剧"。
// 原脚本仅判断 item.category_id == 67，永远为 false，导致搜索到的短剧
// 不带 @67，详情走错接口（id 冲突，如 55790 在普通库是《银河天使II》），播放失败。
const isShortItem = (item) => {
  if (!item) return false;
  if (Number(item.category_id) === 67 || Number(item.cate_id) === 67) return true;
  if (Number(item.type) === 2 && String(item.top_category?.name) === "短剧") return true;
  if (Number(item.top_category?.id) === 67) return true;
  if (Array.isArray(item.res_categories) &&
      item.res_categories.some((c) => Number(c?.id) === 67)) return true;
  if (Array.isArray(item.types) &&
      item.types.some((t) => String(t).indexOf("短剧") !== -1)) return true;
  if (Array.isArray(item.categories) &&
      item.categories.some((c) => Number(c) === 67)) return true;
  return false;
};

// ---------- 工具：线路首集可达性探测 ----------
// 【修复1】用与播放器一致的 UA/Referer 探测，短超时，失败即判定线路失效
const probeAlive = (url) =>
  new Promise((resolve) => {
    let done = false;
    const finish = (v) => {
      if (!done) {
        done = true;
        resolve(v);
      }
    };
    try {
      const u = new URL(url);
      const mod = u.protocol === "https:" ? https : http;
      const req = mod.request(
        u,
        {
          // 【短剧修复】mp4 直链用 Range 只取首段，避免整片 20MB+ 下载拖慢探测
          method: "GET",
          headers: {
            "User-Agent": PLAY_UA,
            Referer: PLAY_REFERER,
            Accept: "*/*",
            Range: "bytes=0-1023"
          },
          timeout: 5000,
          rejectUnauthorized: false
        },
        (res) => {
          res.resume(); // 只取响应头，不下载正文
          const code = res.statusCode || 0;
          finish(code >= 200 && code < 400);
        }
      );
      req.on("error", () => finish(false));
      req.on("timeout", () => {
        req.destroy();
        finish(false);
      });
      req.end();
    } catch (e) {
      finish(false);
    }
  });

// 从 "标题$地址" 中取出地址
const splitUrl = (entry) => {
  const i = String(entry).indexOf("$");
  return i === -1 ? String(entry) : String(entry).slice(i + 1);
};

// ---------- 过滤器配置（对应 PHP $filterConfig） ----------
const sharedArea = [
  { n: "全部", v: "0" },
  { n: "国产", v: "1" },
  { n: "中国香港", v: "3" },
  { n: "中国台湾", v: "6" },
  { n: "美国", v: "5" },
  { n: "韩国", v: "18" },
  { n: "日本", v: "2" }
];
const sharedYear = [
  { n: "全部", v: "0" },
  { n: "2025", v: "107" },
  { n: "2024", v: "119" },
  { n: "2023", v: "153" },
  { n: "2022", v: "101" },
  { n: "2021", v: "118" },
  { n: "2020", v: "16" },
  { n: "2019", v: "7" },
  { n: "2018", v: "2" },
  { n: "2017", v: "3" },
  { n: "2016", v: "22" }
];
const sharedSort = [
  { n: "热门", v: "hot" },
  { n: "评分", v: "rating" },
  { n: "更新", v: "update" }
];

const filterConfig = {
  "1": [
    {
      key: "cateId",
      name: "分类",
      value: [
        { n: "全部", v: "1" },
        { n: "首推", v: "5" },
        { n: "动作", v: "6" },
        { n: "喜剧", v: "7" },
        { n: "战争", v: "8" },
        { n: "恐怖", v: "9" },
        { n: "剧情", v: "10" },
        { n: "爱情", v: "11" },
        { n: "科幻", v: "12" },
        { n: "动画", v: "13" }
      ]
    },
    { key: "area", name: "地區", value: sharedArea },
    { key: "year", name: "年代", value: sharedYear },
    { key: "sort", name: "排序", value: sharedSort }
  ],
  "2": [
    {
      key: "cateId",
      name: "分类",
      value: [
        { n: "全部", v: "2" },
        { n: "首推", v: "14" },
        { n: "国产", v: "15" },
        { n: "港台", v: "16" },
        { n: "日韩", v: "17" },
        { n: "海外", v: "18" }
      ]
    },
    { key: "area", name: "地區", value: sharedArea },
    { key: "year", name: "年代", value: sharedYear },
    { key: "sort", name: "排序", value: sharedSort }
  ],
  "3": [
    {
      key: "cateId",
      name: "分类",
      value: [
        { n: "全部", v: "3" },
        { n: "首推", v: "19" },
        { n: "海外", v: "20" },
        { n: "日本", v: "21" },
        { n: "国产", v: "22" }
      ]
    },
    { key: "area", name: "地區", value: sharedArea },
    { key: "year", name: "年代", value: sharedYear },
    { key: "sort", name: "排序", value: sharedSort }
  ],
  "4": [
    {
      key: "cateId",
      name: "分类",
      value: [
        { n: "全部", v: "4" },
        { n: "首推", v: "23" },
        { n: "国产", v: "24" },
        { n: "海外", v: "25" },
        { n: "港台", v: "26" }
      ]
    },
    { key: "area", name: "地區", value: sharedArea },
    { key: "year", name: "年代", value: sharedYear },
    { key: "sort", name: "排序", value: sharedSort }
  ],
  "67": [
    {
      key: "cateId",
      name: "分类",
      value: [
        { n: "全部", v: "67" },
        { n: "言情", v: "70" },
        { n: "爱情", v: "71" },
        { n: "战神", v: "72" },
        { n: "古代", v: "73" },
        { n: "萌娃", v: "74" },
        { n: "神医", v: "75" },
        { n: "玄幻", v: "76" },
        { n: "重生", v: "77" },
        { n: "激情", v: "79" },
        { n: "时尚", v: "82" },
        { n: "剧情演绎", v: "83" },
        { n: "影视", v: "84" },
        { n: "人文社科", v: "85" },
        { n: "二次元", v: "86" },
        { n: "明星八卦", v: "87" },
        { n: "随拍", v: "88" },
        { n: "个人管理", v: "89" },
        { n: "音乐", v: "90" },
        { n: "汽车", v: "91" },
        { n: "休闲", v: "92" },
        { n: "校园教育", v: "93" },
        { n: "游戏", v: "94" },
        { n: "科普", v: "95" },
        { n: "科技", v: "96" },
        { n: "时政社会", v: "97" },
        { n: "萌宠", v: "98" },
        { n: "体育", v: "99" },
        { n: "穿越", v: "80" },
        { n: "其他", v: "81" },
        { n: "闪婚", v: "112" }
      ]
    },
    {
      key: "sort",
      name: "排序",
      value: [
        { n: "全部", v: "" },
        { n: "最新", v: "update" },
        { n: "最热", v: "hot" }
      ]
    }
  ]
};

// ---------- 首页 ----------
const home = async ({ filter }) => {
  const classNames = ["电影", "电视剧", "动漫", "短剧", "综艺"];
  const classUrls = ["1", "2", "3", "67", "4"];
  const classes = classNames.map((name, i) => ({
    type_id: classUrls[i],
    type_name: name
  }));

  const filters = {};
  for (const tid of classUrls) {
    if (filterConfig[tid]) filters[tid] = filterConfig[tid];
  }

  const homeData = await fetchUrl(`${HOST}/api/dyTag/hand_data?category_id=88`);
  const list = [];

  if (homeData && homeData.data && homeData.data["20"]) {
    for (const item of homeData.data["20"]) {
      list.push({
        vod_id: item.id,
        vod_name: item.title,
        vod_pic: imgUrl(item.path), // 【修复5】
        vod_remarks: `${item.mask || ""} ⭐${item.score || "0"}`
      });
    }
  }

  return { class: classes, filters, list };
};

// ---------- 分类页 ----------
const category = async ({ id, page, filter, filters }) => {
  const pg = page || 1;
  const f = filters || {};

  let url = `${HOST}/api/crumb/list?page=${pg}&type=0&limit=24`;
  url +=
    `&area=${f.area || "0"}` +
    `&sort=${f.sort || "update"}` +
    `&year=${f.year || "0"}` +
    `&category_id=${f.cateId || id}`;

  // 短剧走专用接口
  if (String(id) === "67") {
    url = url.replace("/api/crumb/list", "/api/crumb/shortList");
  }

  const data = await fetchUrl(url);
  const list = [];
  const total = 1000;

  if (data && Array.isArray(data.data)) {
    const isShort = String(id) === "67";
    for (const item of data.data) {
      const imgPath = isShort
        ? item.cover_image || item.path
        : item.thumbnail || item.path;

      // 短剧在 vod_id 追加 @67 以便详情页识别
      const vodId = isShort ? `${item.id}@67` : item.id;

      list.push({
        vod_id: vodId,
        vod_name: item.title,
        vod_pic: imgUrl(imgPath), // 【修复5】
        vod_remarks: `${item.mask || ""} ⭐${item.score || "0"}`
      });
    }
  }

  return { list, page: pg, pagecount: 9999, limit: 24, total };
};

// ---------- 工具：从详情数据构造线路候选 ----------
const buildLines = (item, isShort) => {
  const lines = [];

  if (isShort) {
    let playlist = [];
    if (Array.isArray(item.playlist)) playlist = item.playlist;
    else if (Array.isArray(item.video_list)) playlist = item.video_list;
    else if (Array.isArray(item.episodes)) playlist = item.episodes;
    else if (item.playlist && Array.isArray(item.playlist.list)) playlist = item.playlist.list;

    if (playlist.length > 0) {
      const urls = [];
      for (const ep of playlist) {
        if (!ep || typeof ep !== "object") continue;
        const title =
          ep.title || ep.episode_title || ep.episode ||
          (ep.weight != null ? `第${ep.weight}集` : "剧集");
        // 【短剧修复】单集缺 url 时用顶层 url 兜底
        const url =
          ep.url || ep.video_url || ep.play_url || ep.playUrl ||
          (typeof item.url === "string" ? item.url : "");
        if (url && !/^ftp:\/\//i.test(url)) {
          urls.push(`${escToken(title)}$${url}`);
        }
      }
      if (urls.length) lines.push({ name: "短剧", urls });
    } else {
      const url = item.url || item.video_url || item.play_url || "";
      if (url && !/^ftp:\/\//i.test(url)) {
        lines.push({ name: "短剧", urls: [`全集$${url}`] });
      }
    }
    return lines;
  }

  // 常规线路：source_list_source
  if (Array.isArray(item.source_list_source)) {
    for (const src of item.source_list_source) {
      const name =
        src.name === "常规线路" ? "边下边播线路" : src.name || "线路";
      const urls = [];
      for (const ep of src.source_list || []) {
        const url = ep.url;
        if (url && !/^ftp:\/\//i.test(url)) {
          urls.push(`${escToken(ep.source_name || ep.weight)}$${url}`);
        }
      }
      if (urls.length) lines.push({ name, urls });
    }
  }

  // 【修复3】兼容被遗漏的 vip_source_list_source
  if (Array.isArray(item.vip_source_list_source)) {
    for (const src of item.vip_source_list_source) {
      const name = src.name || "VIP线路";
      const urls = [];
      for (const ep of src.source_list || []) {
        const url = ep.url;
        if (url && !/^ftp:\/\//i.test(url)) {
          urls.push(`${escToken(ep.source_name || ep.weight)}$${url}`);
        }
      }
      if (urls.length) lines.push({ name, urls });
    }
  }

  // 兼容：source_list 结构
  if (lines.length === 0 && Array.isArray(item.source_list)) {
    for (const src of item.source_list) {
      const name = src.name || "默认线路";
      const urls = [];
      for (const ep of src.source || []) {
        const url = ep.url;
        if (url && !/^ftp:\/\//i.test(url)) {
          urls.push(`${escToken(ep.name || ep.title)}$${url}`);
        }
      }
      if (urls.length) lines.push({ name, urls });
    }
  }

  // 按首集地址去重（如"VIP线路/蓝光线路"常指向同一地址）
  const seen = new Set();
  return lines.filter((l) => {
    const key = splitUrl(l.urls[0]);
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
};

// ---------- 详情页 ----------
const detail = async ({ id }) => {
  const idsArr = Array.isArray(id) ? id : [id];
  const result = { list: [] };

  for (const rawId of idsArr) {
    let vodId = rawId;
    let tid = "";

    if (rawId.indexOf("@") !== -1) {
      [vodId, tid] = rawId.split("@");
    }

    let isShort = String(tid) === "67";
    const detailPath = isShort
      ? `/api/detail?vid=${vodId}`
      : `/api/video/detailv2?id=${vodId}`;

    let data = await fetchUrl(`${HOST}${detailPath}`);
    let item = data && data.data ? data.data : null;

    // 【短剧修复】普通详情无数据时，用短剧接口兜底一次。
    // 注意：不做基于片名的自动猜测——普通库与短剧库存在同 id 不同影片
    // （如 55790），盲目纠错会把正常影片误判为短剧，故仅依赖入口的 @67 标记。
    if (!isShort && !item) {
      const shortData = await fetchUrl(`${HOST}/api/detail?vid=${vodId}`);
      if (shortData && shortData.data) {
        data = shortData;
        item = shortData.data;
        isShort = true;
      }
    }
    if (!item) continue;

    const lines = buildLines(item, isShort);
    const playFrom = [];
    const playUrls = [];

    if (lines.length > 0) {
      // 【修复1】并发探测首集可达性，剔除失效线路（如域名已挂的 gzlcl）
      const checked = await Promise.all(
        lines.map(async (l) => ({
          ...l,
          alive: await probeAlive(splitUrl(l.urls[0]))
        }))
      );
      let usable = checked.filter((l) => l.alive);
      // 全部探测失败时回退，避免网络抖动导致完全无线路
      if (usable.length === 0) usable = checked;
      for (const l of usable) {
        playFrom.push(l.name);
        playUrls.push(l.urls.join("#"));
      }
    }

    const imgPath = isShort
      ? item.cover_image || item.path
      : item.thumbnail || item.path;

    result.list.push({
      vod_id: vodId,
      vod_name: item.title,
      vod_pic: imgUrl(imgPath), // 【修复5】
      vod_year: item.year || "",
      vod_area: item.area || "",
      vod_remarks: item.update_cycle || item.mask || "",
      vod_actor: (item.actors || []).map((a) => a.name).join("/"),
      vod_director: (item.directors || []).map((d) => d.name).join("/"),
      vod_content: item.description || "",
      vod_play_from: playFrom.join("$$$"),
      vod_play_url: playUrls.join("$$$")
    });
  }

  return result;
};

// ---------- 搜索 ----------
const search = async ({ page, quick, wd }) => {
  const pg = page || 1;
  const data = await fetchUrl(
    `${HOST}/api/v2/search/videoV2?key=${encodeURIComponent(wd)}&page=${pg}`
  );
  const list = [];
  const total = 1000;

  if (data && Array.isArray(data.data)) {
    for (const item of data.data) {
      // 【短剧修复】用多字段识别短剧，正确追加 @67，避免详情走错接口
      const isShort = isShortItem(item);
      const vodId = isShort ? `${item.id}@67` : item.id;

      list.push({
        vod_id: vodId,
        vod_name: item.title,
        vod_pic: imgUrl(item.thumbnail || item.cover_image), // 【修复5】
        vod_remarks: `${item.mask || ""} ⭐${item.score || "0"}`
      });
    }
  }

  return { list, page: pg, pagecount: 9999, limit: 20, total };
};

// ---------- 播放解析 ----------
// 【修复2】Referer 统一使用站点域名，去掉错误的 Accept-Ranges 与无意义 Origin
const player = async ({ flag, id }) => {
  const baseHeader = {
    "User-Agent": PLAY_UA,
    Referer: PLAY_REFERER,
    Accept: "*/*",
    "Accept-Language": "zh-CN,zh;q=0.9",
    Connection: "keep-alive"
  };

  try {
    const lower = String(id || "").toLowerCase();

    // m3u8 流媒体
    if (lower.indexOf(".m3u8") !== -1) {
      return { parse: 0, url: id, header: baseHeader };
    }

    // 直链视频格式
    try {
      const u = new URL(id);
      const path = u.pathname || "";
      const ext = path.split(".").pop().toLowerCase();
      const videoExts = ["mp4", "flv", "avi", "wmv", "mov", "webm"];
      if (videoExts.indexOf(ext) !== -1) {
        return {
          parse: 0,
          url: id,
          header: { ...baseHeader, Range: "bytes=0-" }
        };
      }
    } catch (_) {}

    return { parse: 0, url: id, header: baseHeader };
  } catch (e) {
    return {
      parse: 0,
      url: id,
      header: { "User-Agent": PLAY_UA, Referer: PLAY_REFERER }
    };
  }
};

// ---------- 模块配置 ----------
const store = {
  init: false,
  meta: {
    key: "jianpian",
    name: "荐片",
    type: 4,
    api: "/video/jianpian",
    searchable: 1,
    quickSearch: 1,
    changeable: 0
  },
  home: cachedFunction(home),
  category: cachedFunction(category),
  detail: cachedFunction(detail),
  search: cachedFunction(search)
};

// ---------- 路由导出 ----------
module.exports = async (app, opt) => {
  app.get(store.meta.api, async (req, reply) => {
    if (!store.init) await init(req.server);

    const { extend, filter, t, ac, pg, ext, ids, flag, play, wd, quick } =
      req.query;

    // 支持通过 ext 覆盖 HOST
    if (ext && ext.indexOf("http") === 0) {
      HOST = ext;
      _http.defaults.headers.Referer = HOST;
    }

    if (play) {
      return await player({ flag: flag || "", id: play });
    } else if (wd) {
      return await store.search({
        page: parseInt(pg || "1"),
        quick: quick || false,
        wd
      });
    } else if (!ac) {
      return await store.home({ filter: filter ?? false });
    } else if (ac === "detail") {
      if (t) {
        const body = {
          id: t,
          page: parseInt(pg || "1"),
          filter: filter || false,
          filters: {}
        };
        if (ext) {
          try {
            body.filters = JSON.parse(
              CryptoJS.enc.Base64.parse(ext).toString(CryptoJS.enc.Utf8)
            );
          } catch (e) {}
        }
        return await store.category(body);
      } else if (ids) {
        return await store.detail({
          id: ids
            .split(",")
            .map((_id) => _id.trim())
            .filter(Boolean)
        });
      }
    }

    return { list: [], page: 1, pagecount: 0, limit: 0, total: 0 };
  });

  opt.sites.push(store.meta);
};
