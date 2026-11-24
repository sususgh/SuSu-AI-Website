# SuSu AI 自主研究中心（工程初版）

包含：网页采集、真实浏览器阅读、论文检索、文件/图片导入与知识入库接口。

## 能力边界
- Playwright 打开公开网页，等待页面渲染，读取标题、正文与链接；这是浏览器自动化，不是绕过登录、验证码、付费墙或访问控制。
- Scrapy/HTTP 抓取遵循 robots.txt、限速与域名并发限制。
- OpenAlex 用于学术论文元数据检索；论文全文仅在开放许可或用户有权访问时下载/导入。
- 图片 OCR 需要系统安装 Tesseract；PDF 文本提取需要 pypdf。
- 本工程只做资料采集、整理和索引，不会自动把未经审核的网页内容用于训练。

## 启动
```bash
cd research-center
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
# 另外安装系统 Tesseract OCR（图片识别需要）
uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

访问 `http://127.0.0.1:8080/docs` 查看 API。

## 环境变量
复制 `.env.example` 为 `.env`。生产环境必须设置随机的 `RESEARCH_API_TOKEN`，并通过 HTTPS 反向代理访问。不要把密钥提交到 Git。

## 接口
- `GET /health`
- `POST /api/research/browser`：Playwright 打开公开网页并提取可见内容。
- `POST /api/research/crawl`：robots.txt 检查后的单页抓取。
- `GET /api/research/papers?q=...`：OpenAlex 论文检索。
- `POST /api/research/ingest`：上传图片/PDF/TXT/MD，执行 OCR 或文本提取并保存为待审核资料。
- `GET /api/research/sources`：查看已入库资料。

所有采集结果都记录来源 URL、采集时间与状态。请遵守目标网站条款、版权、隐私和数据许可。
## 自动知识学习策略
- 标准模式持续学习，采用中等速度；SI 模式持续学习，采用高速度和更高任务优先级。
- 两种模式都只能使用已授权或合规可访问的数据源，并受资源配额约束。
- 知识库更新与模型权重升级分离：知识记录可按审核策略更新；模型权重变更和正式版本发布必须经过评估及人工审批。
- 当前仓库已定义策略，但连续任务调度器、视频帧/音轨摄入、知识索引和自动更新执行链尚未完整实现或部署。
