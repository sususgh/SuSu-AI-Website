# SuSu AI 远程模型共享

本功能把用户自己的 Windows/Linux 推理服务注册到 SuSu AI API Gateway。模型所有者可以选择公开共享或仅自己使用；普通用户使用自己账号创建的、绑定具体模型的 SuSu AI API Key 调用。

## 已加入仓库的后端能力

- `0007_remote_model_devices.sql`：为模型增加所有者、公开/私有可见性和设备关联字段；新增设备登记表。
- `POST /public/devices`：登录用户提交 HTTPS OpenAI-compatible Base URL、上游模型 ID、模型名称和可选上游 API Key。服务端先检查 `/v1/models`，再发起真实 `/v1/chat/completions` 测试；两项都通过才登记。
- `GET /public/devices`：列出当前账号登记的设备。
- `DELETE /public/devices/:id`：所有者撤销设备登记，并删除对应模型/提供方。
- `GET /public/models`：只返回公开模型和当前用户自己的私有模型。
- `POST /public/keys`：创建密钥时验证模型是公开模型或当前用户自己的模型。
- 已有 API Key 认证、按 Key 限流、Token 用量记录和用户月度额度机制继续生效。

## 接入流程（当前后端接口）

1. 在 Windows/Linux 上运行 OpenAI-compatible 推理服务。
2. 为该服务配置 Cloudflare Tunnel 或其他安全 HTTPS 隧道，得到公网 HTTPS Base URL。隧道必须从 Cloudflare Worker 网络可达。
3. 登录 SuSu AI，在 API 管理中心的账号设备接入界面（前端界面仍需开发）提交设备名称、Base URL、上游模型 ID、对外模型名称、上游密钥（如需要）及共享范围。
4. 服务端先检查模型列表，再执行真实对话；成功后才创建模型记录。
5. 其他用户可在可见模型列表中选择公开模型，为自己创建独立 SuSu AI API Key。

## 重要边界 / 尚未交付

- 本次提交的是 API 数据结构和注册接口，不是完整的一键安装器。
- Windows PowerShell / Linux shell 安装脚本、自动安装推理引擎、自动创建 Tunnel、设备配对 CLI、设备心跳/断线状态检测，以及官网设备管理 UI 尚未完成。
- 设备 Base URL 必须是 HTTPS 公网隧道地址；不能填写 localhost 或局域网 IP。
- 当前注册接口会主动向所填 HTTPS 地址发请求。仅允许登记自己控制的推理服务；生产上线前还应增加域名验证/隧道身份校验、出站目标防 SSRF 控制、设备级签名认证及连接轮换。
- 公开共享意味着其他用户可以消耗设备所有者的 CPU/GPU/带宽。部署前应明确授权，并设置每用户月度 Token 额度与每 Key 请求限流。设备所有者应能随时撤销设备。
- 本地电脑关机、休眠、断网或推理服务停止时，远程模型不可用。需要长期在线的场景应使用常开 Linux 主机。

## API 请求示例

需要先登录取得 SuSu AI Session Cookie，然后向 `POST /public/devices` 发送 JSON：

```json
{
  "name": "Home Windows GPU",
  "base_url": "https://your-tunnel.example.com",
  "api_key": "",
  "upstream_model": "local-model",
  "model_name": "susu-home-local",
  "display_name": "SuSu Home Local",
  "visibility": "public"
}
```

这只是接口格式示例，不是已经部署的安装命令或真实隧道地址。
