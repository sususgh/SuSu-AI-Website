import { STATIC_FILES } from "./assets.js";
const API_ORIGIN = "https://susu-ai-api.2745653191.workers.dev";

const DIAGNOSTICS_SCRIPT = String.raw`
(function () {
  if (window.__SUSU_DIAGNOSTICS_INSTALLED__) return;
  window.__SUSU_DIAGNOSTICS_INSTALLED__ = true;
  var STORAGE_KEY = "susu_ai_diagnostics_v1";
  var MAX_RECORDS = 300;
  var lastSignature = "";
  var lastAt = 0;

  function redact(value) {
    var text = String(value == null ? "" : value);
    return text
      .replace(/(Bearer\s+)[A-Za-z0-9._~+\/-]+/gi, "$1[REDACTED]")
      .replace(/sk-susu-[A-Za-z0-9_-]{8,}/gi, "sk-susu-[REDACTED]")
      .replace(/((?:api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password|authorization)(?:\s*[=:]\s*|\s+))[^\s&,"']+/gi, "$1[REDACTED]")
      .replace(/([?&](?:key|token|api_key|access_token|code)=)[^&#\s]+/gi, "$1[REDACTED]")
      .slice(0, 4000);
  }

  function readRecords() {
    try {
      var value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(value) ? value : [];
    } catch (_) { return []; }
  }

  function record(type, message, details) {
    try {
      var now = Date.now();
      var safeMessage = redact(message || type || "Unknown error");
      var signature = type + "|" + safeMessage;
      if (signature === lastSignature && now - lastAt < 3000) return;
      lastSignature = signature;
      lastAt = now;
      var entry = {
        time: new Date(now).toISOString(),
        type: redact(type),
        message: safeMessage,
        page: location.pathname,
        details: redact(typeof details === "string" ? details : JSON.stringify(details || ""))
      };
      var records = readRecords();
      records.push(entry);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(records.slice(-MAX_RECORDS)));
      updateCount();
      renderRecent();
    } catch (_) {
      // Diagnostics must never interrupt the website.
    }
  }

  window.addEventListener("error", function (event) {
    if (event && event.target && (event.target.src || event.target.href)) {
      record("RESOURCE_LOAD_FAILED", "Failed to load page resource", {
        resource: event.target.src || event.target.href,
        tag: event.target.tagName
      });
      return;
    }
    record("JAVASCRIPT_ERROR", event && event.message, {
      file: event && event.filename,
      line: event && event.lineno,
      column: event && event.colno,
      stack: event && event.error && event.error.stack
    });
  }, true);

  window.addEventListener("unhandledrejection", function (event) {
    var reason = event && event.reason;
    record("UNHANDLED_REJECTION", reason && (reason.stack || reason.message) || reason);
  });

  if (typeof window.fetch === "function") {
    var originalFetch = window.fetch;
    window.fetch = function () {
      var args = arguments;
      var requestUrl = "";
      try {
        requestUrl = typeof args[0] === "string" ? args[0] : args[0] && args[0].url || "";
      } catch (_) {}
      return originalFetch.apply(this, args).then(function (response) {
        if (!response.ok) {
          record("HTTP_ERROR", "HTTP " + response.status + " " + response.statusText, {
            url: requestUrl || response.url,
            status: response.status,
            method: args[1] && args[1].method || "GET"
          });
        }
        return response;
      }).catch(function (error) {
        record("FETCH_FAILED", error && (error.stack || error.message) || error, {
          url: requestUrl,
          method: args[1] && args[1].method || "GET"
        });
        throw error;
      });
    };
  }

  var host = document.createElement("div");
  host.id = "susu-diagnostics-host";
  host.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483000";
  (document.body || document.documentElement).appendChild(host);
  var shadow = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
  shadow.innerHTML = '<style>*{box-sizing:border-box;font-family:system-ui,-apple-system,"Microsoft YaHei",sans-serif}.toggle{border:1px solid #42dff5;background:#071525;color:#aaf5ff;border-radius:999px;padding:10px 14px;font-size:12px;font-weight:700;box-shadow:0 0 22px #26dfff44;cursor:pointer}.panel{display:none;position:fixed;right:16px;bottom:66px;width:min(390px,calc(100vw - 24px));max-height:min(560px,calc(100vh - 100px));overflow:hidden;background:#07111f;border:1px solid #2d7895;border-radius:14px;color:#e9f8ff;box-shadow:0 18px 60px #000b}.head{display:flex;align-items:center;justify-content:space-between;padding:14px 16px;background:linear-gradient(110deg,#102d43,#171b3c);border-bottom:1px solid #24536d}.head strong{font-size:13px;letter-spacing:.08em}.close{background:none;border:0;color:#bceeff;font-size:22px;cursor:pointer}.meta{padding:9px 14px;color:#8eabc0;font-size:11px;border-bottom:1px solid #19364b}.records{padding:8px 12px;overflow:auto;max-height:300px}.entry{padding:9px 8px;border-bottom:1px solid #1c3448;font-size:11px;overflow-wrap:anywhere}.entry b{display:block;color:#70e9ff;margin-bottom:3px}.entry time{color:#7895aa}.entry p{margin:4px 0 0;white-space:pre-wrap;color:#d0e0ec}.empty{padding:20px 8px;color:#8ba4b7;font-size:12px;text-align:center}.actions{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;padding:12px;border-top:1px solid #1d3a50}.actions button{min-height:40px;border:1px solid #32617b;border-radius:8px;background:#10253a;color:#dff8ff;font-size:11px;cursor:pointer}.privacy{padding:0 13px 12px;color:#7896aa;font-size:10px;line-height:1.5}</style><button class="toggle" type="button">⚠ 错误记录 <span class="count">0</span></button><section class="panel" aria-label="SuSu AI 错误记录器"><div class="head"><strong>SUSU AI / DIAGNOSTICS</strong><button class="close" type="button" aria-label="关闭">×</button></div><div class="meta">本机浏览器保存 · 最近最多 300 条 · 不会自动上传</div><div class="records"></div><div class="actions"><button data-action="export">导出 JSON</button><button data-action="copy">复制日志</button><button data-action="clear">清空日志</button></div><div class="privacy">导出前会尝试隐藏 API Key、Bearer Token、密码和常见密钥字段。请在分享前再检查一次日志内容。</div></section>';
  var toggle = shadow.querySelector(".toggle");
  var panel = shadow.querySelector(".panel");
  var recordsBox = shadow.querySelector(".records");
  function updateCount() {
    var count = readRecords().length;
    var node = shadow.querySelector(".count");
    if (node) node.textContent = String(count);
  }
  function renderRecent() {
    if (!recordsBox) return;
    var records = readRecords().slice(-20).reverse();
    recordsBox.replaceChildren();
    if (!records.length) {
      var empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "暂时没有记录。页面错误、接口 HTTP 错误和请求失败会显示在这里。";
      recordsBox.appendChild(empty);
      return;
    }
    records.forEach(function (item) {
      var row = document.createElement("div");
      row.className = "entry";
      var title = document.createElement("b");
      title.textContent = item.type || "ERROR";
      var time = document.createElement("time");
      time.textContent = item.time || "";
      var message = document.createElement("p");
      message.textContent = item.message || "";
      row.append(title, time, message);
      if (item.details) {
        var details = document.createElement("p");
        details.textContent = item.details;
        row.appendChild(details);
      }
      recordsBox.appendChild(row);
    });
  }
  function serialized() {
    return JSON.stringify({
      product: "SuSu AI Website",
      exported_at: new Date().toISOString(),
      page: location.href.split("?")[0].split("#")[0],
      record_count: readRecords().length,
      records: readRecords()
    }, null, 2);
  }
  toggle.addEventListener("click", function () {
    panel.style.display = panel.style.display === "block" ? "none" : "block";
    renderRecent();
  });
  shadow.querySelector(".close").addEventListener("click", function () {
    panel.style.display = "none";
  });
  shadow.querySelector('[data-action="export"]').addEventListener("click", function () {
    try {
      var blob = new Blob([serialized()], { type: "application/json;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = "susu-ai-diagnostics-" + new Date().toISOString().replace(/[:.]/g, "-") + ".json";
      link.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    } catch (error) { record("DIAGNOSTICS_EXPORT_FAILED", error && error.message || error); }
  });
  shadow.querySelector('[data-action="copy"]').addEventListener("click", function () {
    var value = serialized();
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(value).then(function () {
        record("INFO", "诊断日志已复制到剪贴板");
      }).catch(function (error) {
        record("CLIPBOARD_FAILED", error && error.message || error);
      });
    } else {
      record("CLIPBOARD_UNAVAILABLE", "当前浏览器不支持剪贴板 API，请使用导出 JSON");
    }
  });
  shadow.querySelector('[data-action="clear"]').addEventListener("click", function () {
    if (!window.confirm("确定清空本机保存的 SuSu AI 错误记录吗？")) return;
    try { localStorage.removeItem(STORAGE_KEY); } catch (_) {}
    renderRecent();
    updateCount();
  });
  updateCount();
  renderRecent();
})();
`;

function redirectToLogin(url) {
  const next = url.pathname + url.search;
  return Response.redirect(
    new URL("/login.html?next=" + encodeURIComponent(next), url.origin),
    302
  );
}

async function serveAsset(request) {
  const url = new URL(request.url);
  const requestedPath = url.pathname === "/" ? "index.html" : decodeURIComponent(url.pathname);
  const path = requestedPath.startsWith("/") ? requestedPath.slice(1) : requestedPath;
  const content = STATIC_FILES[path];
  if (typeof content !== "string") {
    return new Response("Not Found", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
  }
  const contentType = path.endsWith(".html") ? "text/html; charset=utf-8" : path.endsWith(".md") ? "text/markdown; charset=utf-8" : "text/plain; charset=utf-8";
  const headers = new Headers({
    "Content-Type": contentType,
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Strict-Transport-Security": "max-age=31536000",
    "Content-Security-Policy": "upgrade-insecure-requests; block-all-mixed-content",
    "X-Permitted-Cross-Domain-Policies": "none"
  });
  let body = content;
  if (path.endsWith(".html")) {
    const scriptTag = "<script>" + DIAGNOSTICS_SCRIPT + "</script>";
    body = content.includes("</body>") ? content.replace("</body>", scriptTag + "</body>") : content + scriptTag;
  }
  return new Response(request.method === "HEAD" ? null : body, { status: 200, headers });
}

async function proxyApi(request, url, env) {
  const target = new URL(API_ORIGIN);
  target.pathname = url.pathname.replace(/^\/api(?=\/|$)/, "") || "/";
  target.search = url.search;

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.set("X-Forwarded-Host", url.host);

  const init = {
    method: request.method,
    headers,
    redirect: "manual"
  };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
  }

  const upstream = env.API;
  if (upstream && typeof upstream.fetch === "function") {
    return upstream.fetch(new Request(target.toString(), init));
  }
  return fetch(new Request(target.toString(), init));
}

async function authenticationIsConfigured() {
  const response = await fetch(API_ORIGIN + "/auth/config", {
    method: "GET",
    cf: { cacheTtl: 0, cacheEverything: false }
  });
  if (!response.ok) return false;
  const data = await response.json().catch(() => null);
  return data?.providers?.github === true || data?.providers?.google === true || data?.providers?.email === true;
}

async function hasValidSession(request) {
  const headers = new Headers();
  const cookie = request.headers.get("Cookie");
  if (cookie) headers.set("Cookie", cookie);

  const response = await fetch(API_ORIGIN + "/auth/me", {
    method: "GET",
    headers,
    redirect: "manual",
    cf: { cacheTtl: 0, cacheEverything: false }
  });
  if (!response.ok) return false;
  const data = await response.json().catch(() => null);
  return data?.authenticated === true;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // Enforce HTTPS at the edge. Keep local development URLs usable.
    if (url.protocol === "http:" && !["localhost", "127.0.0.1", "::1"].includes(url.hostname)) {
      const secureUrl = new URL(request.url);
      secureUrl.protocol = "https:";
      return Response.redirect(secureUrl.toString(), 308);
    }

    if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
      return proxyApi(request, url, env);
    }

    if (url.pathname !== "/login.html") {
      try {
        if (await authenticationIsConfigured() && !(await hasValidSession(request))) {
          return redirectToLogin(url);
        }
      } catch {
        return new Response("登录服务暂时不可用，请稍后重试。", {
          status: 503,
          headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" }
        });
      }
    }

    return serveAsset(request);
  }
};
