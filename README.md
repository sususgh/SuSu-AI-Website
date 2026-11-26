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
- `GET /v1/usage`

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
- 用户 API Key 仅保存 SHA-256 摘要；完整密钥创建时只返回一次。
- 上游 API Key 使用 AES-GCM 加密后存入 D1；加密主密钥只放 Worker Secret，严禁提交到 Git。
- 目前管理接口采用单管理员令牌，后续需接入真实 OAuth/用户角色/租户隔离、速率限制和配额。
- Worker 需通过安全可达的 HTTPS Tunnel/私有网络访问上游模型；不要裸露本地推理服务端口。
- 当前仅自动代理 OpenAI Chat Completions 协议。非兼容模型协议需要对应适配器。不是所有模型权重都能直接调用，必须先部署推理服务或有供应商 API 权限。
