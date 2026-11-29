# SuSu AI Security Shield

This repository contains application-layer defense-in-depth. It does not replace Cloudflare network-edge DDoS mitigation, WAF, Bot Management, or secure origin configuration.

## Implemented in the API Worker

- Per-client-IP rate limiting for /auth/* using AUTH_IP_LIMITER (20 requests / 60 seconds).
- Existing per-IP verification-email limiter and admin limiter remain in place.
- Existing per-account/API-key limits remain in place.
- Rejects declared request bodies larger than 2 MiB before routing; chat completion payloads retain their stricter 1 MiB validation.
- Adds nosniff, DENY framing, Referrer-Policy, HSTS, and no-store defaults to API responses.
- Does not expose internal exception messages to clients through the top-level error handler.

These Worker rate limits are defense-in-depth and are not a substitute for edge WAF rate limiting. Rate limiting by IP alone can affect users behind shared NAT or carrier-grade NAT; tune thresholds from real traffic and retain account/API-key quotas.

## Edge controls to enable on a proxied custom domain

The Cloudflare account connected during this change returned no active zones. The website uses a workers.dev hostname, so zone-level WAF rules cannot be installed against a custom domain that is not present as an active Cloudflare zone. Once a custom domain is added and proxied, configure:

1. Cloudflare managed WAF rules: enable the managed ruleset and start in Log/Simulate where available; review false positives before Block.
2. DDoS protection: retain Cloudflare automatic network-layer protection; enable available HTTP DDoS protections for the zone.
3. Rate limiting rules:
   - /auth/*: challenge or block excessive bursts per IP; use stricter limits for email-code send and OAuth initiation.
   - account creation, API-key creation, password/verification endpoints: low burst limits plus per-account quotas.
   - /v1/chat/completions: per-key/account limits and concurrency/usage quotas; avoid a single low IP threshold that punishes shared networks.
   - /admin/*: require authenticated admin access and apply a strict rate limit.
4. Bot controls: enable available Bot Fight Mode / bot protections; challenge suspicious automation rather than blanket-blocking all bots.
5. Cache only static public assets. Never cache authenticated API responses, OAuth callbacks, user data, or streaming completions.
6. Keep the origin private where possible (Worker service bindings or Cloudflare Tunnel); do not publish direct origin IPs. Restrict origin ingress to Cloudflare where practical.

## Application and worm/malware prevention

- Validate and normalize all input on the server; use parameterized D1 queries (no SQL string concatenation with user input).
- Keep authentication, authorization, and per-user quotas on every privileged route.
- Treat uploaded files and external URLs as untrusted. If uploads are added, enforce allowlisted types, size limits, random storage names, malware scanning, and store outside executable paths.
- Never evaluate user-supplied JavaScript, shell commands, templates, or uploaded files.
- Apply CSP to HTML pages, SRI or pinned versions for third-party scripts, and restrict script/connect/frame sources to required origins.
- Keep dependencies pinned and enable Dependabot/security advisories and CI dependency audits.
- Use secret storage for credentials; rotate exposed credentials. Do not put API tokens in frontend code or logs.
- Add audit logs for admin actions, auth anomalies, blocked requests, and quota events; redact tokens, passwords, cookies, and personal data.
- Keep backups and test restoration. Isolate services and use least-privilege credentials to reduce worm-like lateral movement.

## Important limits

No single setting can guarantee protection against every DDoS, botnet, exploit, or worm. Edge DDoS mitigation, WAF, application rate limits, secure code, dependency hygiene, origin isolation, monitoring, and incident response must work together. A browser page cannot protect the origin from volumetric traffic before the request reaches the edge.