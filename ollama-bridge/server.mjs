import http from "node:http";
import { URL } from "node:url";

const OLLAMA_ORIGIN = new URL(process.env.OLLAMA_ORIGIN || "http://127.0.0.1:11434");
const PORT = Number(process.env.PORT || 11435);
const TOKEN = String(process.env.OLLAMA_BRIDGE_TOKEN || "");
const ALLOWED_ORIGINS = new Set(String(process.env.ALLOWED_ORIGINS || "https://susu-ai-website.2745653191.workers.dev,https://susu-ai-website.workers.jfaka.cn").split(",").map(x => x.trim()).filter(Boolean));
const MAX_BODY = 1024 * 1024;

if (!["127.0.0.1", "localhost", "::1"].includes(OLLAMA_ORIGIN.hostname) || OLLAMA_ORIGIN.protocol !== "http:") {
  throw new Error("OLLAMA_ORIGIN must be an HTTP loopback address; this bridge must never proxy arbitrary hosts.");
}
if (TOKEN.length < 32) throw new Error("Set OLLAMA_BRIDGE_TOKEN to a random secret of at least 32 characters.");

function send(res, status, value, headers = {}) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", ...headers });
  res.end(JSON.stringify(value));
}
function cors(req, res) {
  const origin = req.headers.origin;
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    res.setHeader("Access-Control-Allow-Origin", origin);
    res.setHeader("Vary", "Origin");
    res.setHeader("Access-Control-Allow-Headers", "Authorization, Content-Type");
    res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  }
}
function authorized(req) {
  const value = String(req.headers.authorization || "");
  const supplied = value.startsWith("Bearer ") ? value.slice(7) : "";
  if (supplied.length !== TOKEN.length) return false;
  let diff = 0;
  for (let i = 0; i < TOKEN.length; i++) diff |= supplied.charCodeAt(i) ^ TOKEN.charCodeAt(i);
  return diff === 0;
}
async function readBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY) throw new Error("Request body exceeds 1 MiB.");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}
const server = http.createServer(async (req, res) => {
  cors(req, res);
  if (req.method === "OPTIONS") { res.writeHead(204); return res.end(); }
  const path = new URL(req.url || "/", "http://127.0.0.1").pathname;
  if (path === "/health" && req.method === "GET") {
    try {
      const check = await fetch(new URL("/api/tags", OLLAMA_ORIGIN), { signal: AbortSignal.timeout(5000) });
      return send(res, check.ok ? 200 : 502, { ok: check.ok, service: "susu-ollama-bridge", ollama_status: check.status });
    } catch {
      return send(res, 502, { ok: false, service: "susu-ollama-bridge", error: "Cannot reach local Ollama at 127.0.0.1:11434." });
    }
  }
  if (!["/v1/models", "/v1/chat/completions"].includes(path)) return send(res, 404, { error: "Not found" });
  if ((path === "/v1/models" && req.method !== "GET") || (path === "/v1/chat/completions" && req.method !== "POST")) return send(res, 405, { error: "Method not allowed" });
  if (!authorized(req)) return send(res, 401, { error: { message: "Invalid Ollama bridge token." }, type: "authentication_error" });
  try {
    const body = req.method === "POST" ? await readBody(req) : undefined;
    const upstream = await fetch(new URL(path, OLLAMA_ORIGIN), {
      method: req.method,
      headers: body ? { "Content-Type": req.headers["content-type"] || "application/json" } : {},
      body,
      signal: AbortSignal.timeout(120000)
    });
    res.writeHead(upstream.status, {
      "Content-Type": upstream.headers.get("content-type") || "application/json",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff"
    });
    if (!upstream.body) return res.end();
    for await (const chunk of upstream.body) res.write(chunk);
    res.end();
  } catch (error) {
    if (!res.headersSent) send(res, 502, { error: { message: error.name === "TimeoutError" ? "Ollama inference timed out." : error.message }, type: "upstream_connection_error" });
    else res.destroy(error);
  }
});
server.listen(PORT, "127.0.0.1", () => {
  console.log(`SuSu Ollama Bridge listening on http://127.0.0.1:${PORT}`);
  console.log("Only loopback is bound. Expose this port only through an authenticated Cloudflare Tunnel.");
});
