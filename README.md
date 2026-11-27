# 安心保 · 保险 AI 智能顾问

基于 **FastAPI + LangGraph + Milvus + PostgreSQL** 的保险智能顾问项目：商城选产品、AI 顾问推荐方案、人工确认后保存、投保生成保单、条款 RAG 检索与理赔指引。

> 学习项目：基于黑马程序员《Python + FastAPI + LangGraph 多 Agent》课程脚手架二次开发，额外实现了 JWT 登录、保费试算、保单/理赔查询与前端页面。

## 功能

- **多 Agent 对话**：主图意图路由（LLM 结构化输出 + 规则寒暄）→ 闲聊子图 / 保险推荐子图
- **人工确认（HITL）**：保存方案前 `interrupt` 挂起，前端确认后 `Command(resume)` 续跑，支持断点恢复
- **条款 RAG**：MinerU 解析 PDF → 父子块 → Milvus 稠密 + BM25 混合检索 → 引用标记流式返回
- **JWT 认证**：注册/登录/刷新/退出，access token + HttpOnly refresh cookie，401 自动续期
- **保险业务接口**：产品、保费试算（mock）、保险方案、保单、理赔记录、理赔指引
- **前端**：React + Vite + Ant Design，商城 / 顾问 / 方案 / 保单 / 理赔 / 投保流程页

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.14、FastAPI、SQLAlchemy 2（async）、Pydantic v2 |
| Agent | LangChain 1.x、LangGraph 1.x（多 Agent / HITL / 流式事件）、AsyncPostgresSaver |
| 知识库 | Milvus 3.0（dense + BM25 sparse）、MinerU、阿里云 DashScope 向量模型 |
| 存储 | PostgreSQL 16（业务数据 + Checkpoint） |
| 前端 | React 18、Vite 6、Ant Design 5、TypeScript |
| 部署 | Docker Compose（PostgreSQL / Milvus / MinIO / etcd / Attu） |

## 架构

```
┌──────────────────────┐      SSE / REST      ┌──────────────────────────────┐
│  React 前端 (5173)   │ ───────────────────► │  FastAPI (8001)              │
│  商城/顾问/方案/保单 │                      │                              │
└──────────────────────┘                      │  /api/v1/chat*   LangGraph   │
                                              │    ├─ 意图路由               │
                                              │    ├─ 闲聊子图               │
                                              │    └─ 推荐子图（工具 + HITL）│
                                              │  /api/v1/auth*   JWT         │
                                              │  /api/v1/products*           │
                                              │  /api/v1/premium/calculate   │
                                              │  /api/v1/insurance-plans*    │
                                              │  /api/v1/policies*           │
                                              │  /api/v1/claims*             │
                                              └───────┬───────────┬──────────┘
                                                      │           │
                                              ┌───────▼───┐ ┌─────▼─────────┐
                                              │PostgreSQL │ │    Milvus     │
                                              │业务+记忆  │ │ 条款向量+BM25 │
                                              └───────────┘ └───────────────┘
```

## 目录结构

```
.
├── agent-service/              # 后端
│   ├── app/
│   │   ├── agent/              # 多 Agent：orchestrator / intent_router / chitchat / tools
│   │   ├── modules/            # auth / product / pricing / insurance_plan / policy / claim / chat
│   │   ├── rag/                # 父子块 Pipeline、Milvus 向量库、Retriever
│   │   ├── infra/              # 数据库、Checkpointer
│   │   └── core/               # 配置、日志、异常
│   ├── scripts/ingest_rag.py   # 条款入库脚本
│   ├── scripts/generate_claim_form.py  # 生成中文理赔申请表
│   ├── data/                   # 条款/费率 PDF（仅学习使用）
│   └── .env.example
├── frontend/                   # React 前端
├── deploy/                     # docker-compose + 初始化 SQL + 增量迁移
└── README.md
```

## 快速开始

### 1. 启动基础设施

```bash
cd deploy
docker compose up -d          # PostgreSQL / Milvus / MinIO / etcd / Attu
```

首次启动会自动执行 `deploy/postgres/init/*.sql` 建表并写入演示数据。

> 已有数据库升级时，按顺序执行 `deploy/postgres/migrations/*.sql`。

### 2. 启动后端

需要 [uv](https://docs.astral.sh/uv/)：

```bash
cd agent-service
cp .env.example .env          # 填写 DEEPSEEK_API_KEY / DASHSCOPE_API_KEY / MINERU_TOKEN / JWT_SECRET
uv sync

# Linux / macOS
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001

# Windows（psycopg 异步需要 SelectorEventLoop）
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001 --loop asyncio:SelectorEventLoop
```

接口文档：<http://127.0.0.1:8001/docs>

### 3. 构建条款知识库（可选，条款问答需要）

```bash
cd agent-service
uv run python scripts/ingest_rag.py
```

会调用 MinerU 解析 PDF、DashScope 向量化并写入 Milvus（耗时较长）。

### 4. 重新生成理赔申请表（可选）

理赔申请表是中文版静态 PDF，已放在 `agent-service/data/claim-application-form.pdf`。
如需修改内容后重新生成（需要本机有中文字体）：

```bash
cd agent-service
uv run --with fpdf2 python scripts/generate_claim_form.py
```

生成脚本会把中文字体子集嵌入 PDF，因此任何环境都能正常显示；运行时不需要 fpdf2。

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev                   # http://127.0.0.1:5173 ，/api 代理到 8001
```

### 5. 登录

- 演示账号：`demo` / `123456`（由 `deploy/postgres/migrations/2026-11-26__seed_demo_user_password.sql` 初始化）
- 也可以在登录弹窗里注册新账号

## 接口概览

| 模块 | 接口 |
|---|---|
| 认证 | `POST /api/v1/auth/register`、`/login`、`/refresh`、`/logout` |
| 产品 | `GET /api/v1/products`、`/candidates`、`/{id}`、`/{id}/pricing-schema` |
| 保费试算 | `POST /api/v1/premium/calculate` |
| 保险方案 | `GET/PUT /api/v1/insurance-plans/current`、`GET /api/v1/insurance-plans`、`GET /{id}`、`PATCH /{id}/items/{item_id}/insured` |
| 保单 | `GET /api/v1/policies`、`/{id}` |
| 理赔 | `GET /api/v1/claims`、`/{id}`、`GET /api/v1/claim-guides/{policy_id}`、`/application-form` |
| 对话 | `POST /api/v1/chat`、`GET/POST /api/v1/chat-threads`、`GET /api/v1/chat-threads/{id}/messages` |

除公开接口外，均需要 `Authorization: Bearer <access_token>`。

## 配置说明

所有配置见 `agent-service/.env.example`：

- `DEEPSEEK_API_KEY`：对话模型
- `DASHSCOPE_API_KEY` / `DASHSCOPE_BASE_URL`：向量模型（OpenAI 兼容接口）
- `MINERU_TOKEN`：PDF 条款解析
- `DB_*` / `MILVUS_*`：数据库地址
- `JWT_SECRET`：JWT 签名密钥，**生产环境必须替换**

## 已知限制

- 保费试算是 **mock 计价**（`premium_quotes.pricing_mode = mock_adapter`），不构成真实保险报价
- 理赔记录目前只提供查询；报案/提交理赔未实现
- 订单（orders）接口未实现
- 没有自动化测试与 CI
- Windows 下必须使用 `SelectorEventLoop`（psycopg 异步不支持 Proactor）

## 免责声明

- 本项目仅用于学习与演示，不提供真实保险销售、承保或理赔服务
- `agent-service/data` 下的条款/费率 PDF 仅用于本地学习，版权归原保险公司所有
- 请勿把真实密钥提交到仓库；`.env` 已在 `.gitignore` 中忽略
