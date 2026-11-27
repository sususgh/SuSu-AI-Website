# SuSu AI 独立 API Gateway 部署指南（架构 B）

## 架构

- 官网：现有 `susu-ai-website` Worker，继续负责 HTML 页面。
- API：独立 `susu-ai-api` Worker，负责 `/health`、`/admin/*`、`/public/keys` 和 `/v1/*`。
- D1：API Worker 绑定名为 `DB` 的数据库。
- 推理后端：自建 llama.cpp / vLLM / OpenAI-compatible Ollama 或有授权的云端模型服务。

**不要把官网 URL 填进 API 网关地址。** 官网域名和 API Worker 域名是两个不同的域名。

## 自动部署

### Linux / Debian / Ubuntu

在仓库根目录运行：

```bash
bash api-gateway/deploy.sh
```

需要 Node.js 20 LTS 或更新版本、npm、Python 3，以及 Cloudflare 账号权限。脚本会：
1. 检查 Wrangler 登录状态，必要时执行 Cloudflare 登录。
2. 提示输入已创建的 D1 Database ID，并写入 `api-gateway/wrangler.toml`。
3. 执行 D1 migrations。
4. 交互式设置 `ADMIN_TOKEN` 与 `MASTER_ENCRYPTION_KEY` Worker Secrets。
5. 部署 `susu-ai-api` Worker。

### Windows 10 / 11

打开 PowerShell，在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\api-gateway\deploy.ps1
```

同样需要 Node.js 20 LTS 或更新版本。脚本会提示登录 Cloudflare、输入 D1 Database ID、设置 Secrets 并部署 Worker。

## 首次部署前准备

1. 在 Cloudflare Dashboard 创建 D1 数据库，数据库名称使用 `susu-ai-api`。
2. 复制数据库详情中的完整 **Database ID**。不要使用 Account ID、数据库名称或官网 URL。
3. 在本地仓库根目录运行对应系统脚本。
4. Wrangler 部署输出中会显示 API Worker 的完整 `workers.dev` 域名。复制它，例如实际输出形如 `https://susu-ai-api.<account-subdomain>.workers.dev`；尖括号部分必须以你的 Cloudflare 实际输出为准，不能照抄示例。

## API 管理中心配置

打开官网的 API 管理中心，在“管理连接”中填写：

- **API 网关地址**：上一步部署输出的完整 API Worker 地址，例如 `https://susu-ai-api.<account-subdomain>.workers.dev`，不要在末尾加 `/v1`。
- **管理员令牌**：部署时设置的 `ADMIN_TOKEN` 原值。

点击“检查网关状态”。健康检查成功后，再添加上游提供方、注册模型、执行连通性测试，最后在对应提供方区域创建专属用户 API Key。

## 第三方 AI 客户端

用户使用创建出来的 SuSu AI API Key，而不是管理员令牌或上游供应商密钥：

- Base URL：`https://susu-ai-api.<account-subdomain>.workers.dev/v1`
- API Key：SuSu AI 管理中心创建时返回的 `sk-susu-...`
- Model：该密钥绑定的 SuSu AI 模型名称。

当前网关支持 OpenAI Chat Completions 格式。客户端必须支持自定义 OpenAI-compatible Base URL。

## 自建模型接入

API Gateway 需要从 Cloudflare Worker 网络访问推理服务。推荐通过 Cloudflare Tunnel 将推理服务安全地提供给网关，避免直接开放模型服务器端口。添加提供方时填入可从 Worker 访问的 HTTPS Base URL，并填写上游 API Key（本地服务若不要求鉴权，可留空）；随后注册模型的上游模型名称并运行连通性测试。

注意：Cloudflare Worker 不能直接访问用户电脑的 localhost。若模型只运行在本机，需要配置 Tunnel/受保护的公网入口，或者将 Worker 与推理服务部署在同一可达网络方案中。

## Secrets 安全

- `ADMIN_TOKEN`：只给站点管理员，用于 API 管理中心的管理请求。不要发给普通用户，不要填入第三方客户端。
- `MASTER_ENCRYPTION_KEY`：用于加密 D1 中保存的上游供应商密钥。**必须备份并长期保持不变**；更换后旧的上游密钥将无法解密。
- 用户 API Key：仅创建时显示一次，D1 只存摘要。遗失后应撤销并重新创建。
- 不要将任何真实密钥提交到 GitHub、网页 HTML、脚本或公开截图。

## 迁移说明

`migrations/0001_initial_schema.sql` 建立基础表，`0002_provider_scoped_api_keys.sql` 为 API Key 增加提供方和模型绑定字段。部署脚本通过 Wrangler migration 系统执行。若此前手动对同一 D1 执行过包含 `provider_id`、`model_name` 的新版 `schema.sql`，不要盲目重复运行旧迁移；先检查 `PRAGMA table_info(api_keys)` 和 Wrangler migration 状态。

## 当前能力边界

当前仓库的管理 API 仍使用单管理员令牌。Google/GitHub/邮箱登录、用户 Session 和用户级密钥所有权尚未完成。不要将“任何访客都可安全自助创建并管理自己的密钥”视为已经上线。
