# SuSu AI 多模型 API 平台

SuSu AI 采用**官网 Worker + 独立 API Gateway Worker** 的 B 架构：

- 官网 Worker：提供网站页面、登录入口和 API 管理界面。
- API Gateway Worker（名称：`susu-ai-api`）：处理 `/v1/*` API 请求、密钥鉴权、模型路由、流量统计。
- Cloudflare D1：保存提供方、模型映射、密钥摘要和调用统计。
- 自建模型服务器：通过 Cloudflare Tunnel 或其他受保护的 HTTPS 网络入口供 API Gateway 访问。

## 用户使用方式

用户在 SuSu AI 管理中心创建某个提供方/模型专属的 SuSu AI API Key。第三方 AI 客户端填写三项：

1. **Base URL**：`https://<你的-susu-ai-api-worker>.workers.dev/v1`
2. **API Key**：创建密钥时页面一次性显示的 `sk-susu-...`
3. **Model**：创建密钥时绑定的 SuSu AI 模型名称

官网域名和 API Gateway 域名是两个独立地址。不能把官网 URL 当成 API Base URL。管理员令牌 `ADMIN_TOKEN` 只用于管理页面，不得给普通用户或第三方客户端。

## 支持范围

- 本地/自建推理服务：llama.cpp、vLLM，以及提供 OpenAI-compatible 接口的 Ollama 部署。
- 云端供应商：DeepSeek、Qwen、OpenAI 及其他 OpenAI-compatible API，前提是账户有权调用且网关网络可达。
- 当前上游协议适配器为 OpenAI Chat Completions。Anthropic Messages、Gemini 原生 API 等协议需要单独开发适配器，不能仅凭 API Key 自动兼容。
- 自建模型本身必须已下载权重并启动推理服务；API Gateway 不会自动训练或托管模型权重。

## 仓库结构

- `index.html`：官网首页。
- `login.html`：GitHub / Google OAuth 登录页。
- `website-worker/src/index.js`：官网 Worker，负责登录保护、同源 API 代理与全站本地错误记录器。
- `website-worker/deploy.ps1`：Windows 10 一键整理静态页面并部署官网 Worker。
- `api-platform.html`：API 管理中心。
- `api-gateway/src/index.js`：独立 API Gateway Worker。
- `api-gateway/schema.sql`：最新 D1 完整结构。
- `api-gateway/migrations/`：D1 版本迁移。
- `api-gateway/deploy.sh`：Linux/macOS 部署脚本。
- `api-gateway/deploy.ps1`：Windows PowerShell 部署脚本。
- `api-gateway/DEPLOYMENT.md`：完整部署说明。\n- `docs/diagnostics.md`：网站错误记录器的使用、导出与隐私说明。

## 网站错误记录器\n\n官网所有 HTML 页面右下角均提供「错误记录」面板，可记录 JavaScript 错误、未处理 Promise、资源加载失败、HTTP 错误和 fetch 网络失败。日志最多保留 300 条，可导出 JSON 或复制后交给维护人员排查。日志仅保存在当前浏览器，不会自动上传；它不能读取 Cloudflare 控制台或模型服务器内部日志。详细说明见 [docs/diagnostics.md](docs/diagnostics.md)。\n\n## API 端点

客户端：
- `GET /v1/models`
- `POST /v1/chat/completions`
- `GET /v1/usage`（当前按 API Key 查询）

管理员（请求头 `Authorization: Bearer <ADMIN_TOKEN>`）：
- `GET/POST /admin/providers`
- `GET/POST /admin/models`
- `GET /admin/keys`
- `POST /admin/keys/:id/revoke`
- `GET /admin/usage`

创建密钥：
- `POST /public/keys`，必须由管理页面携带管理员令牌，并传入 `provider_id` 与 `model_name`。
- 新密钥绑定一个指定提供方和模型；不能跨提供方/模型调用。
- 完整密钥仅在创建时返回一次，数据库只保存 SHA-256 摘要。

## 快速部署

**推荐：** 在 Linux 终端运行 `bash api-gateway/deploy.sh`；Windows PowerShell 运行 `powershell -ExecutionPolicy Bypass -File .\api-gateway\deploy.ps1`。脚本会提示输入已有 D1 Database ID、管理员令牌和加密主密钥，然后执行 D1 migrations、配置 Worker Secrets 并部署独立的 `susu-ai-api` Worker。

详细步骤见 [api-gateway/DEPLOYMENT.md](api-gateway/DEPLOYMENT.md)。

## 安全注意事项

- `ADMIN_TOKEN` 和 `MASTER_ENCRYPTION_KEY` 必须通过 Wrangler Worker Secrets 设置，不得提交到 Git、网页代码或第三方客户端。
- **MASTER_ENCRYPTION_KEY 必须长期固定并妥善备份。** 更换它会使 D1 中已加密的上游 API Key 无法解密。
- 上游 API Key 由 Worker 使用 AES-GCM 加密后存入 D1。
- 自建推理服务不要直接暴露公网端口；优先使用 Cloudflare Tunnel/私有网络，仅允许 API Gateway 访问。
- Worker 代码包含基础限流与请求体限制；仍需在 Cloudflare 配置 WAF/Rate Limiting。不能把“代码已提交”视为 DDoS 防护规则已在 Cloudflare 控制台启用。
- GitHub/Google OAuth 回调、一次性票据交换和用户 Session 代码已实现；必须先在 Cloudflare Worker Secrets 中配置真实 OAuth Client ID/Secret，登录才会启用。邮箱验证码登录尚未实现。
