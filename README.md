# SuSu AI 官网与 API 平台

## 当前前端
- 深色科技风官网首页：`index.html`
- API 密钥管理界面：`api-platform.html`
- API 网关 Worker：`api-gateway/src/index.js`
- D1 数据库结构：`api-gateway/schema.sql`

## API 平台架构
第三方客户端 -> SuSu AI API Gateway Worker -> 私有模型入口 / Cloudflare Tunnel -> llama.cpp。

网关提供 OpenAI 兼容接口：
- `GET /v1/models`
- `POST /v1/chat/completions`
- `GET /v1/usage`

管理接口：
- `POST /admin/keys` 创建密钥（完整密钥仅返回一次）
- `GET /admin/keys` 列出密钥（只显示前缀）
- `POST /admin/keys/:id/revoke` 撤销密钥

## 部署前必须完成
1. 在 Cloudflare 创建 D1 数据库，并将数据库 ID 写入 `api-gateway/wrangler.toml`。
2. 执行 `wrangler d1 execute susu-ai-api --remote --file=api-gateway/schema.sql`。
3. 在 Cloudflare Worker Secrets 中设置 `ADMIN_TOKEN` 和 `UPSTREAM_API_KEY`。不要将密钥提交到 GitHub。
4. 设置 `UPSTREAM_BASE_URL` 为 Cloudflare Worker 能安全访问的模型服务入口。建议使用受保护的 Cloudflare Tunnel / 私有网络连接，不要将 llama.cpp 端口裸露到公网。
5. 部署 `api-gateway` Worker，并在 `api-platform.html` 的连接设置中填写部署后的 Worker 地址和管理员令牌。
6. 使用创建出的独立 `sk-susu-` 密钥，在第三方 OpenAI 兼容客户端填写 Base URL、API Key 和模型名称。

## 安全与状态说明
- API Key 仅保存 SHA-256 摘要；完整密钥创建时只返回一次。
- 管理员令牌仅用于管理接口，不应填入第三方客户端。
- 当前仓库提交的是网关和管理界面的初始实现。Cloudflare D1、Secrets、上游私有连接及 Worker 部署完成并通过实际请求测试前，不能视为线上 API 已可用。
- OAuth 用户登录、用户级配额、计费与多租户权限仍需后续实现；当前管理端使用单独的管理员令牌。
