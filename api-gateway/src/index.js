const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
  "Access-Control-Allow-Headers": "Authorization,Content-Type",
  "Access-Control-Max-Age": "86400"
};
const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status, headers: { "Content-Type": "application/json; charset=utf-8", ...cors }
});
const hex = (bytes) => [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, "0")).join("");
async function sha256(value) {
  return hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value)));
}
function makeKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return "sk-susu-" + btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}
function bearer(request) {
  const value = request.headers.get("Authorization") || "";
  return value.startsWith("Bearer ") ? value.slice(7).trim() : "";
}
async function authorizeUser(request, env) {
  const key = bearer(request);
  if (!key || !env.DB) return null;
  const hash = await sha256(key);
  const row = await env.DB.prepare(
    "SELECT id, name FROM api_keys WHERE key_hash = ? AND revoked_at IS NULL"
  ).bind(hash).first();
  if (row) await env.DB.prepare(
    "UPDATE api_keys SET request_count = request_count + 1, last_used_at = CURRENT_TIMESTAMP WHERE id = ?"
  ).bind(row.id).run();
  return row || null;
}
async function admin(request, env) {
  const supplied = bearer(request);
  return !!env.ADMIN_TOKEN && supplied === env.ADMIN_TOKEN;
}
async function handle(request, env) {
  const url = new URL(request.url);
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (!env.DB) return json({ error: { message: "D1 database is not configured", type: "server_error" } }, 503);

  if (url.pathname === "/admin/keys") {
    if (!(await admin(request, env))) return json({ error: { message: "Admin authentication required" } }, 401);
    if (request.method === "GET") {
      const result = await env.DB.prepare(
        "SELECT id, name, prefix, created_at, last_used_at, request_count, revoked_at FROM api_keys ORDER BY created_at DESC LIMIT 100"
      ).all();
      return json({ data: result.results || [] });
    }
    if (request.method === "POST") {
      let body;
      try { body = await request.json(); } catch { return json({ error: { message: "Invalid JSON" } }, 400); }
      const name = String(body.name || "My API Key").trim().slice(0, 80);
      if (!name) return json({ error: { message: "Key name is required" } }, 400);
      const key = makeKey();
      const id = crypto.randomUUID();
      const prefix = key.slice(0, 15);
      await env.DB.prepare(
        "INSERT INTO api_keys (id, name, key_hash, prefix) VALUES (?, ?, ?, ?)"
      ).bind(id, name, await sha256(key), prefix).run();
      return json({ id, name, api_key: key, key_prefix: prefix, message: "Copy this key now. It cannot be shown again." }, 201);
    }
    return json({ error: { message: "Method not allowed" } }, 405);
  }

  const revoke = url.pathname.match(/^\/admin\/keys\/([a-f0-9-]+)\/revoke$/i);
  if (revoke && request.method === "POST") {
    if (!(await admin(request, env))) return json({ error: { message: "Admin authentication required" } }, 401);
    await env.DB.prepare("UPDATE api_keys SET revoked_at = CURRENT_TIMESTAMP WHERE id = ?").bind(revoke[1]).run();
    return json({ id: revoke[1], revoked: true });
  }

  if (!url.pathname.startsWith("/v1/")) return json({ error: { message: "Not found" } }, 404);
  const user = await authorizeUser(request, env);
  if (!user) return json({ error: { message: "Invalid or missing API key" }, type: "authentication_error" }, 401);

  if (url.pathname === "/v1/usage" && request.method === "GET") {
    const row = await env.DB.prepare(
      "SELECT name, prefix, created_at, last_used_at, request_count FROM api_keys WHERE id = ?"
    ).bind(user.id).first();
    return json({ data: row });
  }
  if (url.pathname === "/v1/models" && request.method === "GET") {
    if (!env.UPSTREAM_BASE_URL) return json({ error: { message: "UPSTREAM_BASE_URL is not configured" } }, 503);
    const upstream = new URL("/v1/models", env.UPSTREAM_BASE_URL);
    const headers = {};
    if (env.UPSTREAM_API_KEY) headers.Authorization = "Bearer " + env.UPSTREAM_API_KEY;
    const response = await fetch(upstream, { headers });
    return new Response(response.body, { status: response.status, headers: { ...cors, "Content-Type": response.headers.get("Content-Type") || "application/json" } });
  }
  if (url.pathname === "/v1/chat/completions" && request.method === "POST") {
    if (!env.UPSTREAM_BASE_URL) return json({ error: { message: "UPSTREAM_BASE_URL is not configured" } }, 503);
    const upstream = new URL("/v1/chat/completions", env.UPSTREAM_BASE_URL);
    const headers = { "Content-Type": "application/json" };
    if (env.UPSTREAM_API_KEY) headers.Authorization = "Bearer " + env.UPSTREAM_API_KEY;
    const response = await fetch(upstream, { method: "POST", headers, body: await request.text() });
    const outHeaders = new Headers(cors);
    outHeaders.set("Content-Type", response.headers.get("Content-Type") || "application/json");
    return new Response(response.body, { status: response.status, headers: outHeaders });
  }
  return json({ error: { message: "Unsupported endpoint or method" } }, 404);
}
export default { fetch: handle };
