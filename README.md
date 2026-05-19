# 菜大师学术助手 (Cai Master Academic Assistant)

面向科研人员的 AI 学术助手，支持论文上传解析、DeepSeek 驱动的文献综述自动生成，以及高保真答辩 PPT 创作。

## 功能亮点

- **论文管理** — 上传 PDF/DOCX/TXT，自动提取全文、标题、摘要、关键词
- **文献综述** — 勾选论文后，DeepSeek 流式生成结构化综述，支持 AI 迭代修改
- **PPT 生成** — 三种设计风格（学术经典 / 瑞士现代 / 暗色学术），输出 HTML 幻灯片或 PPTX
- **独立 PPT 板块** — 输入话题或 Markdown 大纲，DeepSeek 深度分析后自动生成演示文稿
- **模板套用** — 上传自定义 .pptx 模板，自动填充内容

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 18 + Vite + TypeScript + Tailwind CSS |
| 后端 | Python 3.12 + FastAPI + SQLAlchemy + SQLite |
| LLM | DeepSeek API (OpenAI 兼容) |
| PPT | HTML 幻灯片 (axi-front-design 规范) + python-pptx |
| 部署 | Docker Compose |

## 项目结构

```
├── frontend/                 # React 前端 (port 3000)
│   └── src/
│       ├── pages/            # SearchPage / ReviewPage / PPTPage
│       ├── components/       # Layout / FileUpload / PaperCard / ReviewPanel / PPTPreview
│       ├── services/api.ts   # API 调用封装
│       └── types/            # TypeScript 类型定义
├── backend/                  # FastAPI 后端 (port 8000)
│   └── app/
│       ├── api/              # upload / search / review / ppt / download
│       ├── services/         # text_extractor / review_service / html_slide_service / ppt_service / modify_service / template_manager
│       ├── models/           # SQLAlchemy ORM
│       └── schemas/          # Pydantic 请求/响应模型
├── docker-compose.yml
└── CLAUDE.md
```

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 20+
- (可选) Docker

### 本地开发

```bash
# 1. 克隆仓库
git clone https://github.com/ZionCai/cai-master-assistant.git
cd cai-master-assistant

# 2. 后端
cd backend
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入 DeepSeek API Key（注册获取: https://platform.deepseek.com）
uvicorn app.main:app --reload --port 8000

# 3. 前端（新终端）
cd frontend
npm install
npm run dev
```

访问 **http://localhost:3000**

### Docker 部署

```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env 填入 API Key
docker-compose up -d --build
```

## 配置

编辑 `backend/.env`：

```env
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
LLM_API_KEY=sk-your-deepseek-api-key
LLM_MODEL=deepseek-chat
```

未配置 API Key 时，综述生成将使用内置模板降级方案；PPT 生成（从主题模式）需要 API Key。

## API 一览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/papers/upload` | 上传论文 |
| GET | `/api/papers` | 论文列表 |
| POST | `/api/search` | 全文搜索 |
| POST | `/api/review/generate` | 生成综述 (SSE) |
| POST | `/api/review/modify` | AI 修改综述 (SSE) |
| POST | `/api/ppt/generate` | 生成 PPT |
| POST | `/api/ppt/generate_from_topic` | 从主题/Markdown 生成 PPT |
| POST | `/api/ppt/modify` | AI 修改 PPT (SSE) |
| POST | `/api/ppt/upload_template` | 上传 PPT 模板 |

## License

仅供学术研究使用。
