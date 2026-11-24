# 训练工程

此目录用于逐步实现 SuSu AI 的训练流水线。目前是工程规划与接口占位，尚未执行 70B 预训练。

## 计划流水线

1. 数据来源登记、许可证核验、隐私过滤。
2. 清洗、去重、质量评分与 tokenizer 训练/适配。
3. 小规模 smoke test，验证 loss、吞吐、断点恢复。
4. 分布式训练与 checkpoint 保存。
5. 独立评估：能力、鲁棒性、安全性与数据污染检查。
6. 人工审批后登记模型版本。

## 开始训练前必须确定

- 基础模型/从零训练路线及其许可证。
- 训练语料规模、来源、许可与数据治理。
- 目标上下文长度、架构细节和 tokenizer。
- GPU 型号、显存、节点数量、网络与存储吞吐。
- 训练预算、容错策略和评估基线。

不要在没有硬件盘点和训练预算的情况下启动 70B 全量训练。


## QLoRA 启动入口（需在训练主机执行）

先安装与本机 CUDA 驱动匹配的 PyTorch，再安装依赖并检查 GPU：

```bash
python -m pip install -r requirements-qlora.txt
python preflight.py
```

准备经过许可证与隐私审查的 JSONL 数据（格式见 `DATA_FORMAT.md`），然后指定一个你有权使用的基础模型：

```bash
export MODEL_ID="组织/已获许可的模型"
export DATA_PATH="/绝对路径/approved-train.jsonl"
python train_qlora.py --output ./runs/susu-ai-sft-pilot --max-steps 200
```

该入口执行的是 QLoRA 监督微调试验，不是从零预训练 70B。建议先用 3B–8B 模型验证数据、训练流程和评估，再按 GPU 盘点扩展到 70B。具体显存取决于模型结构、上下文长度、批量大小和优化策略；70B QLoRA 常见估算约 40–48 GiB 起步，不能视为所有配置都能稳定运行。请先运行 `preflight.py`，不要盲目启动。

训练输出是 LoRA adapter 检查点，不是独立完整模型。上线前仍须进行独立评估、安全审查、许可证核验和人工批准。仓库不保存模型权重、训练数据或任何密钥。


## 工作站硬件盘点（先做这一步）

无需先安装 PyTorch。下载仓库后，在项目根目录运行：

```bash
python training/preflight.py
```

Windows 也可先直接打开 PowerShell，执行：

```powershell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_ComputerSystem | Select-Object @{N="RAM_GB";E={[math]::Round($_.TotalPhysicalMemory/1GB,1)}}
Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion
nvidia-smi
```

将输出发回项目讨论即可；如命令提示找不到 `nvidia-smi`，也请保留该提示，并提供显卡设备管理器中的名称。不要发送 Windows 产品密钥、账号密码或访问令牌。

Linux 可执行：

```bash
lscpu
free -h
lspci | grep -Ei 'vga|3d|display'
nvidia-smi
```

先盘点，再根据实际 GPU、显存和操作系统选择 PyTorch/CUDA 安装命令。PyTorch 官方安装选择器会根据系统与计算平台生成匹配命令；不要盲目复制其他机器的 CUDA 安装命令。
