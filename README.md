# 小红书新品种草策划 Agent

这个仓库现在采用 **本地工作流优先** 的形态，并提供一个基于 FastAPI 的 Demo 工作台，用于产品化演示与验证。  
它是一个紧凑但尽量贴近真实业务的 AI 应用样例：输入品牌资料，输出带检索增强能力的种草策划报告。

## 当前能力

- 在本地运行 `LangChain + LangGraph` 策划工作流
- 使用 `DeepSeek` 进行生成与追问优化
- 使用 `Zhipu Embedding-3` 构建 RAG 向量能力；未配置 API Key 时自动回退到本地哈希嵌入
- 创建并管理品牌知识库
- 保存初版报告、追问优化版本和人工编辑版本
- 收集报告反馈并汇总可用性信号
- 导出 `json / md / pdf / brief（单页 HTML）`
- 运行离线评测数据集做回归验证
- 通过 `/demo` 打开完整演示工作台

## 当前产品形态

这个项目已经不只是一个简单的 Demo 生成器，而是一个更接近产品原型的本地 AI 工作台，包含：

- 面向知识库的检索增强
- 带证据引用的报告输出
- 报告版本管理
- 面向笔记卡和报告分区的反馈回路
- 任务日志与耗时追踪
- 离线评测结果汇总

## 关键目录

- `backend/app/services/agent.py`：主工作流与评分逻辑
- `backend/app/services/rag.py`：切片、索引、检索与上下文组装
- `backend/app/services/knowledge.py`：品牌工作区与知识库管理
- `backend/app/services/llm.py`：DeepSeek 生成、复核与优化
- `backend/app/services/exporter.py`：Markdown / JSON / PDF / Brief 导出
- `backend/app/services/evaluation.py`：离线评测执行器
- `backend/local_workflow.py`：本地 CLI 入口
- `backend/app/web/`：FastAPI 提供的 Demo 前端
- `backend/examples/`：示例任务与评测数据集

## 环境准备

```powershell
cd "D:/xiangmu/agent demo2/backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

编辑 `backend/.env`，至少确认以下配置：

```env
LLM_MODEL=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=your_deepseek_api_key
EMBED_PROVIDER=zhipu
EMBED_BASE_URL=https://open.bigmodel.cn/api/paas/v4
EMBED_MODEL=embedding-3
EMBED_API_KEY=your_zhipu_embedding_api_key
```

说明：

- 如果 `LLM_API_KEY` 留空，工作流会回退到内置模板生成器
- 如果 `EMBED_API_KEY` 留空，工作流会回退到本地哈希嵌入

## 重要环境变量

```env
RAG_ENABLED=true
RAG_INDEX_DIR=./rag-index
RAG_CASE_LIBRARY_DIR=./case-library
RAG_TOP_K_ASSET=4
RAG_TOP_K_CASE=4
RAG_CHUNK_SIZE=500
RAG_CHUNK_OVERLAP=80
LOCAL_WORKSPACE_AUTH_ENABLED=true
```

## 数据库迁移

后端现在统一使用 `Alembic` 作为数据库迁移方案。  
应用启动和 worker 启动时都会执行 `upgrade head`，不再依赖运行时临时 `ALTER TABLE` 的方式修复 schema 漂移。

常用命令：

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe_change"
```

迁移文件位于 `backend/alembic/versions/`。

## 运行本地工作流

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py generate --input .\examples\sample_campaign.json
```

输出结果会写入 `backend/local-runs/`。

每次运行目录通常包含：

- `input.json`
- `parsed_assets.json`
- `report.json`
- `report.md`
- `manifest.json`

## 优化已有报告

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py refine --report .\local-runs\your-run-folder\report.json --prompt "改得更适合油皮通勤场景，并补充 3 个更有种草感的标题"
```

会额外产出：

- `refine-timestamp.md`
- `followups.jsonl`

## 重建案例库索引

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py reindex-cases --case-dir .\case-library
```

## 运行离线评测

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py evaluate --dataset .\examples\evaluation_dataset.json --output-dir .\evaluation-runs\baseline
```

评测产物包括：

- `evaluation-summary.json`
- `evaluation-summary.md`

## 打开 Demo 页面

先在本地启动后端：

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

然后访问：

- `http://127.0.0.1:8000/demo`

## Demo 页面说明

`/demo` 页面是一个围绕“策划生成 - 检索增强 - 报告复盘 - 追问优化”设计的本地工作台，主要包含 6 个页面：

- `总览`：展示工作区连接状态、知识库数量、文件数、报告数、反馈数、当前任务进度和当前报告摘要
- `新建任务`：填写品牌、产品、卖点、人群、价格带、营销目标等信息，并可选择启用知识库增强
- `知识库管理`：创建知识库、上传资料、管理文件夹与标签、做检索预览、触发重建索引
- `方案库`：查看历史任务与历史报告，支持从既有结果继续进入查看或追问
- `报告中心`：查看策略摘要、评分、标题候选、笔记卡、证据引用、反馈记录，并支持导出
- `追问优化`：围绕现有报告继续追加要求，生成新的优化版本

整个页面链路适合做完整演示：输入 Campaign Brief，选择知识库资料，生成策划报告，查看证据与评分，记录反馈，再继续追问迭代。

## 主要 API

- `POST /campaigns`
- `POST /campaigns/{id}/assets`
- `POST /campaigns/{id}/generate`
- `GET /tasks/{id}`
- `GET /reports/{id}`
- `GET /reports/{id}/versions`
- `POST /reports/{id}/versions`
- `POST /reports/{id}/chat`
- `POST /reports/{id}/feedback`
- `GET /reports/{id}/export`（`format=json|md|pdf|brief`）
- `GET /knowledge-bases`
- `POST /knowledge-bases`
- `POST /knowledge-bases/{id}/documents`
- `POST /knowledge-bases/{id}/toggle`
- `POST /knowledge-bases/{id}/reindex`
- `POST /knowledge-bases/{id}/preview`

## 输入格式

`generate` 命令接收的 JSON 结构示例如下：

```json
{
  "brand_name": "肤研实验室",
  "product_name": "屏障修护精华",
  "core_selling_points": "修护屏障、舒缓泛红、轻薄不黏腻",
  "target_audience": "25-35 岁油敏肌通勤女性",
  "price_band": "199-299 元",
  "competitors": "理肤泉、薇诺娜",
  "marketing_goal": "提升新品曝光、收藏率和私信咨询量",
  "notes": "重点突出夜间修护、换季维稳和妆前不搓泥场景",
  "asset_paths": ["./assets/sample_brief.txt"]
}
```

补充说明：

- `asset_paths` 可以为空
- 相对路径会基于输入 JSON 所在目录解析
- 当前支持文件类型：`txt / md / pdf / docx / png / jpg / jpeg / webp`

## 测试

```powershell
cd "D:/xiangmu/agent demo2"
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
```

## 当前状态

这个仓库已经覆盖一个可用于作品集展示的 AI 产品原型所需要的核心能力：

- 可控的工作流生成
- 检索增强输出
- 证据链说明
- 人工反馈闭环
- 版本管理与多格式导出
- 离线评测支持
