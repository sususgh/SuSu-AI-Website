# SuSu AI 多模型 API 平台

## 目标与能力
SuSu AI 是统一 API 网关，不绑定单一模型厂商。可注册多个模型提供方，并为每个提供方映射多个对外模型名称。第三方 OpenAI 兼容客户端使用同一个 SuSu AI Base URL 和用户 API Key 调用不同模型。

## 支持范围
- 本地推理服务：llama.cpp、vLLM、Ollama（需配置其 OpenAI 兼容入口/适配器）。
- 云端供应商：DeepSeek、Qwen、OpenAI 兼容服务等，前提是账户有权调用、Worker 网络可达。
- 自定义 HTTPS Base URL、上游模型名和 API Key。
- 当前实现的上游协议适配器为 OpenAI Chat Completions。Anthropic Messages、Gemini 原生 API 等非兼容协议不能仅靠填写 URL 自动兼容，需要增加对应协议适配器。

## 文件
- `index.html` 官网首页
- `api-platform.html` 多模型提供方、模型映射和 API Key 管理页面
- `api-gateway/src/index.js` Cloudflare Worker
- `api-gateway/schema.sql` D1 数据库结构
- `api-gateway/wrangler.toml` 部署配置

## API
客户端接口：
- `GET /v1/models`
- `POST /v1/chat/completions`
- `GET /v1/usage`（返回该 API Key 的累计 Token、模型分类和最近 50 条调用记录；需使用对应 API Key）

管理员接口（Bearer ADMIN_TOKEN）：
- `POST /admin/providers` 添加上游提供方（name, base_url, api_key, protocol）
- `GET /admin/providers` 列出提供方（不返回密钥）
- `POST /admin/models` 注册对外模型名与上游模型名映射
- `GET /admin/models` 列出模型映射
- `POST /admin/keys` 创建用户 API Key（完整密钥仅返回一次）
- `GET /admin/keys` 列出密钥前缀和用量
- `POST /admin/keys/:id/revoke` 撤销密钥

## 部署步骤
1. 创建 Cloudflare D1 数据库，并填写 `api-gateway/wrangler.toml` 的 database_id。
2. 对现有 D1 执行完整 schema：`wrangler d1 execute susu-ai-api --remote --file=api-gateway/schema.sql`。
3. 配置 Worker Secrets：`ADMIN_TOKEN`（强随机管理员令牌）和 `MASTER_ENCRYPTION_KEY`（高熵加密主密钥）。
4. 部署 Worker：`cd api-gateway && npx wrangler deploy`。
5. 打开 `api-platform.html`，填写 Worker 地址和 ADMIN_TOKEN；添加提供方、注册模型、创建用户 API Key。
6. 对第三方客户端提供 Base URL（Worker 地址 + /v1）、用户 API Key 和模型名称。

## 安全与限制
- 用户 API Key 仅保存 SHA-256 摘要；完整密钥创建时只返回一次。\n- 非流式聊天响应若上游返回 `usage` 字段，会记录输入、输出和总 Token，并按 API Key 隔离查询。流式响应目前不计入 Token 统计；上游不返回 usage 时也无法准确统计。
- 上游 API Key 使用 AES-GCM 加密后存入 D1；加密主密钥只放 Worker Secret，严禁提交到 Git。
- 目前管理接口仍采用单管理员令牌；Google/GitHub OAuth、用户 Session、个人密钥归属和真正的用户级控制台尚未完成，不能视为已上线。
- Worker 需通过安全可达的 HTTPS Tunnel/私有网络访问上游模型；不要裸露本地推理服务端口。
- 当前仅自动代理 OpenAI Chat Completions 协议。非兼容模型协议需要对应适配器。不是所有模型权重都能直接调用，必须先部署推理服务或有供应商 API 权限。

## DDoS 与滥用防护
- Cloudflare 网络边缘自动 DDoS 防护覆盖 L3/L4/L7；仍需在 Cloudflare Zone 的 Security rules 配置 WAF 与 Rate limiting rules。
- Worker 绑定 `API_KEY_LIMITER`：每个 API Key 约 60 次/分钟；`ADMIN_LIMITER`：按客户端 IP 约 20 次/分钟。Cloudflare Worker Rate Limiting 是近似、按边缘位置计数，不是全球严格配额。
- Worker 对聊天请求体限制为 1 MiB，限制 max_tokens 不超过 4096，上游请求超时 90 秒。
- 建议在 Cloudflare Dashboard > 网站/Zone > Security > DDoS 配置保持托管规则启用；Security rules > Rate limiting rules 为 `/v1/*`、`/admin/*` 分别设置规则。API 不宜对所有客户端强制浏览器交互式挑战。
- Tunnel/私有网络只允许网关访问源站；防火墙禁止公网直接访问 llama.cpp 8000 端口。若曾开放过源站端口，先关闭公网入口并轮换凭据。
- 这些代码保护只有在 D1、Worker bindings、WAF 规则和 Tunnel 实际部署后才生效；提交代码本身不会自动打开 Cloudflare 控制台设置。
