# SuSu AI Ollama Bridge

A small, dependency-free Node.js bridge for connecting a local Ollama instance to SuSu AI's remote API Gateway.

## Why this bridge exists

Cloudflare Workers cannot reach your PC's `127.0.0.1`. Ollama also does not provide an API-key gate by default. This bridge solves both problems:

- It only proxies the two required OpenAI-compatible routes to a fixed local Ollama host.
- It requires a random Bearer token before forwarding model-list or chat requests.
- It listens on loopback only (`127.0.0.1`), not on your LAN interface.
- It limits request bodies and does not accept arbitrary target URLs.

## Requirements

- Node.js 20 or newer
- Ollama running locally at `http://127.0.0.1:11434`
- `cloudflared` only if you want remote access

## Windows PowerShell quick start

Open PowerShell in this folder:

```powershell
# Create a strong bridge token and keep it private.
$env:OLLAMA_BRIDGE_TOKEN = (node -e "console.log(require('crypto').randomBytes(32).toString('hex'))")
$env:ALLOWED_ORIGINS = "https://susu-ai-website.2745653191.workers.dev,https://susu-ai-website.workers.jfaka.cn"
node .\server.mjs
```

Keep this window open. The bridge listens at `http://127.0.0.1:11435`.

Check it in another PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:11435/health
```

## Remote access with Cloudflare Tunnel

In a second terminal, start a temporary tunnel:

```powershell
cloudflared tunnel --url http://127.0.0.1:11435
```

Copy the HTTPS `trycloudflare.com` URL printed by cloudflared. Use that URL as the remote Base URL in SuSu AI's Ollama setup page. Use the same `OLLAMA_BRIDGE_TOKEN` as the upstream API Key.

The bridge validates that key before forwarding to Ollama. Do not tunnel port 11434 directly. Do not share the tunnel URL and token publicly. A Quick Tunnel URL changes when restarted; update the SuSu AI device entry when it changes.

For long-term use, prefer a named Cloudflare Tunnel with a stable hostname and strict Cloudflare Access/network controls. Keep the bridge token enabled even behind Access.

## SuSu AI setup

1. Start Ollama and make sure your model is downloaded (for example `ollama pull deepseek-r1:1.5b`).
2. Start this bridge.
3. On the SuSu AI Ollama setup page, enter the local bridge URL and token, then run local model discovery and a real chat test.
4. For remote use, start cloudflared and paste its HTTPS URL into the remote registration section.
5. Keep visibility set to **private** unless you deliberately want to share your PC's compute with other users.
6. Registering a remote device runs both `/v1/models` and a real `/v1/chat/completions` test from the API Gateway before it is saved.

## Security notes

- The bridge is not a general-purpose proxy: upstream host is fixed to loopback and only two routes are accepted.
- The bridge token is equivalent to permission to use your local Ollama models. Treat it as a password.
- A tunnel makes your PC reachable from the internet. Use a strong token, keep the bridge updated, and stop the tunnel when you do not need remote access.
- Your PC must remain awake, online, and running Ollama, this bridge, and cloudflared for remote inference to work.
