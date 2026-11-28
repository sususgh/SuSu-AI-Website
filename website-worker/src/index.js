import { STATIC_FILES } from "./assets.js";
const API_ORIGIN = "https://susu-ai-api.2745653191.workers.dev";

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
    "X-Frame-Options": "DENY"
  });
  return new Response(request.method === "HEAD" ? null : content, { status: 200, headers });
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

  // Prefer an internal Service Binding; fall back to the public API origin for local/dev environments.
  const upstream = env.API;
  if (upstream && typeof upstream.fetch === "function") {
    return upstream.fetch(new Request(target.toString(), init));
  }
  // Returning the upstream response preserves OAuth redirects and Set-Cookie.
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

    // Same-origin API proxy: session cookies stay on the website host.
    if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
      return proxyApi(request, url, env);
    }

    // The login page is the only public HTML page.
    if (url.pathname !== "/login.html") {
      try {
        // Keep the existing site reachable until at least one real OAuth provider is configured.
        // As soon as GitHub or Google credentials are active, every non-login page is gated.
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
