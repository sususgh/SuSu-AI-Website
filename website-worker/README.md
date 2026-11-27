# SuSu AI Website Worker

This Worker serves the static website, gates all pages except `/login.html` after a real OAuth provider is configured, and proxies `/api/*` to the independent API Worker.

## Deploy on Windows 10

1. Install Node.js LTS (includes npm).
2. Clone or download the `sususgh/SuSu-AI-Website` repository.
3. Open PowerShell in the repository root.
4. Run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\website-worker\deploy.ps1
```

The script copies only the public HTML pages into `website-worker/public`, signs in to Cloudflare with Wrangler if needed, and deploys the existing `susu-ai-website` Worker.

## Authentication flow

- Browser calls `/api/*` on the website origin.
- The website Worker proxies the request to `susu-ai-api`, keeping the session cookie on the website hostname.
- OAuth callback is handled by the API Worker and returns a short-lived one-time ticket to `/login.html`.
- The login page exchanges the ticket through the same-origin proxy.
- Once GitHub or Google OAuth credentials are configured, all pages except `/login.html` require a valid session.

## Required Cloudflare secrets

Set real `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` as **Worker Secrets** on `susu-ai-api`. Never commit them or paste them into chat. Google is optional and requires `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.

If no provider is configured, the Worker deliberately leaves the website accessible so the owner cannot lock themselves out before finishing OAuth setup.
