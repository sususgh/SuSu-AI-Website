# SuSu AI OAuth setup

The OAuth callback handlers and login page are deployed. To activate provider sign-in, create one OAuth application for each provider and add the four credentials as Worker secrets on the `susu-ai-api` Worker.

## GitHub OAuth App

Create an OAuth App under GitHub Settings → Developer settings → OAuth Apps.

- Application name: SuSu AI
- Homepage URL: https://susu-ai-website.2745653191.workers.dev
- Authorization callback URL: https://susu-ai-api.2745653191.workers.dev/auth/callback/github

Copy the Client ID and generate a Client Secret.

## Google OAuth client

In Google Cloud Console → APIs & Services → Credentials, create an OAuth Client ID of type Web application.

- Authorized JavaScript origin: https://susu-ai-website.2745653191.workers.dev
- Authorized redirect URI: https://susu-ai-api.2745653191.workers.dev/auth/callback/google

Configure the OAuth consent screen and add test users if the app remains in Testing mode.

## Cloudflare Worker secrets

Open Workers & Pages → susu-ai-api → Settings → Variables and Secrets. Add these as **Secret** values:

- GITHUB_CLIENT_ID
- GITHUB_CLIENT_SECRET
- GOOGLE_CLIENT_ID
- GOOGLE_CLIENT_SECRET

Do not commit these values to GitHub or place them in website HTML. The application origin defaults to the deployed SuSu AI website URL.

After adding the four secrets, open https://susu-ai-website.2745653191.workers.dev/login.html and verify both providers show as enabled. OAuth callback endpoints are served by the independent API Worker.
