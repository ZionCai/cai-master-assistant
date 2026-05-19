# 菜大师学术助手 (Academic Paper Intelligent Assistant)

## 项目概述

面向科研人员的菜大师学术助手网站。用户**上传**PDF/DOCX/TXT论文文件，系统自动提取全文内容，支持全文检索、自动文献综述生成及答辩PPT创建。

- **前端**: React 18 + Vite + TypeScript + Tailwind CSS
- **后端**: Python 3.12 + FastAPI + SQLAlchemy + SQLite
- **LLM**: DeepSeek API (chat/completions, OpenAI 兼容)
- **PPT**: HTML 幻灯片 (主, 基于 axi-front-design skill 设计规范) + python-pptx (辅, .pptx 导出)
- **部署**: Docker + Docker Compose

## 项目结构

```
ai-ppt/
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── components/
│   │   │   ├── Layout.tsx       # 全局布局 (Header/Footer/Nav)
│   │   │   ├── FileUpload.tsx   # 拖拽上传组件
│   │   │   ├── PaperCard.tsx    # 论文卡片
│   │   │   ├── ReviewPanel.tsx  # 综述渲染面板 (Markdown)
│   │   │   ├── PPTPreview.tsx   # PPT预览 (iframe HTML / 下载)
│   │   │   └── Spinner.tsx      # 加载指示器
│   │   ├── pages/
│   │   │   ├── SearchPage.tsx   # 论文管理主页 (上传/搜索/列表)
│   │   │   ├── ReviewPage.tsx   # 综述生成页 (SSE流式)
│   │   │   └── PPTPage.tsx      # PPT生成页 (风格先选 → 预览 → 生成)
│   │   ├── hooks/
│   │   │   └── useSSE.ts        # SSE流式连接Hook
│   │   ├── services/
│   │   │   └── api.ts           # API调用封装
│   │   └── types/
│   │       └── index.ts         # TypeScript类型定义
│   ├── package.json
│   ├── vite.config.ts           # Vite配置 (含API代理)
│   ├── tailwind.config.js
│   └── tsconfig.json
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI入口 (CORS/Lifespan/路由)
│   │   ├── config.py            # 配置管理 (pydantic-settings, DeepSeek默认)
│   │   ├── database.py          # SQLAlchemy异步引擎 + SQLite
│   │   ├── api/
│   │   │   ├── upload.py        # POST /api/papers/upload (临时目录存储)
│   │   │   ├── search.py        # POST /api/search (全文检索)
│   │   │   ├── download.py      # GET /api/papers/{id}/download
│   │   │   ├── review.py        # POST /api/review/generate (SSE, DeepSeek)
│   │   │   └── ppt.py           # POST /api/ppt/generate (HTML+PPTX双格式)
│   │   ├── services/
│   │   │   ├── text_extractor.py   # PDF/DOCX/TXT文本提取 (pdfplumber优先)
│   │   │   ├── review_service.py   # 综述生成 (DeepSeek + 模板降级)
│   │   │   ├── html_slide_service.py  # HTML幻灯片 (axi-front-design规范)
│   │   │   ├── ppt_service.py      # PPTX导出 (python-pptx)
│   │   │   ├── modify_service.py   # AI迭代修改 (综述+PPT)
│   │   │   └── template_manager.py # PPT模板解析与填充
│   │   ├── models/
│   │   │   └── paper.py         # Paper ORM模型
│   │   └── schemas/
│   │       └── paper.py         # Pydantic请求/响应Schema
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── docker-compose.yml
├── CLAUDE.md
└── .gitignore
```

## 开发指南

### 环境要求

- Python 3.12+
- Node.js 20+
- (可选) Docker & Docker Compose

### 安装与启动

**方式一: 本地开发**

```bash
# 终端1: 启动后端
cd backend
pip install -r requirements.txt
cp .env.example .env  # 编辑 .env 填入 DEEPSEEK_API_KEY
uvicorn app.main:app --reload --port 8000

# 终端2: 启动前端
cd frontend
npm install
npm run dev  # => http://localhost:3000
```

**方式二: Docker部署**

```bash
cp backend/.env.example backend/.env  # 编辑配置
docker-compose up -d --build
# 访问 http://localhost:3000
```

## 核心功能流程

### 1. 论文上传
```
拖拽/选择PDF/DOCX/TXT文件 → 保存到系统临时目录
→ pdfplumber/PyPDF2/python-docx提取全文
→ 解析标题(元数据)/摘要(正则)/关键词
→ 存入SQLite数据库 → 返回解析结果
→ 30分钟后自动清理临时文件
```

### 2. 论文管理
```
查看已上传论文列表 → 全文搜索过滤 → 勾选/删除论文
→ 下载原始文件
```

### 3. 文献综述
```
勾选论文 → 收集全文内容（优先正文，单篇截断6000字符）
→ 调用DeepSeek API (流式, 3次重试) → SSE推送Markdown片段
→ 前端实时渲染 → 若API不可用，使用内置模板生成
```

### 4. 生成PPT (HTML幻灯片)
```
传入综述Markdown → 用户选择风格变体(学术经典/瑞士现代/暗色学术)
→ 解析章节结构 → html_slide_service生成自包含HTML
→ 前端iframe预览 → 下载HTML文件
→ (可选)导出为.pptx格式
```

## API参考

| 方法   | 路径                      | 描述              | 流式 |
| ------ | ------------------------- | ----------------- | ---- |
| POST   | /api/papers/upload        | 上传论文文件      | -    |
| GET    | /api/papers               | 论文列表          | -    |
| GET    | /api/papers/{id}          | 论文详情(含全文)  | -    |
| DELETE | /api/papers/{id}          | 删除论文          | -    |
| POST   | /api/search               | 全文搜索          | -    |
| GET    | /api/papers/{id}/download | 下载原始文件      | -    |
| POST   | /api/review/generate      | 生成文献综述      | SSE  |
| POST   | /api/ppt/generate         | 生成答辩PPT       | -    |
| GET    | /api/ppt/{id}/download    | 下载PPT文件       | -    |
| POST   | /api/review/modify        | AI修改综述        | SSE  |
| POST   | /api/ppt/modify           | AI修改PPT         | SSE  |
| POST   | /api/ppt/upload_template  | 上传PPT模板       | -    |
| GET    | /api/ppt/template         | 获取模板信息      | -    |
| DELETE | /api/ppt/template         | 清除模板          | -    |
| GET    | /api/health               | 健康检查          | -    |

### PPT生成请求参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| review_content | str | (必填) | 综述Markdown内容 |
| title | str | "文献综述报告" | PPT标题 |
| format | str | "html" | 输出格式: html / pptx |
| variant | str | "academic" | 风格: academic / swiss / dark |
| slide_count | int | 10 | 幻灯片数量 (5-30) |
| include_toc | bool | true | 是否包含目录页 |
| include_charts | bool | true | 是否包含图表页 |
| include_end | bool | true | 是否包含结尾页 |

## 配置说明

编辑 `backend/.env`:

| 变量          | 说明                     | 默认值                              |
| ------------- | ------------------------ | ----------------------------------- |
| LLM_API_URL   | LLM API地址              | https://api.deepseek.com/v1/chat/completions |
| LLM_API_KEY   | DeepSeek API Key         | (空，使用模板降级方案)              |
| LLM_MODEL     | 使用的模型               | deepseek-chat                       |
| DATABASE_URL  | 数据库连接               | sqlite+aiosqlite:///./data/papers.db |
| LOG_LEVEL     | 日志级别                 | INFO                                |

## 支持的文件格式

| 格式 | 扩展名  | 解析引擎              | 说明           |
| ---- | ------- | --------------------- | -------------- |
| PDF  | .pdf    | pdfplumber → PyPDF2   | 不支持扫描版   |
| Word | .docx   | python-docx           | 含表格提取     |
| 文本 | .txt    | 多编码检测            | UTF-8/GBK/GB2312 |

## PPT 风格变体

| 变体 | 配色 | 字体 | 特点 |
|------|------|------|------|
| academic | #1B2D4F + #C8963E | Noto Serif SC | 传统学术答辩 |
| swiss | #111827 + #E0533D | DM Sans | 现代极简 |
| dark | #14141B + #F0C060 | DM Serif Display | 暗色科技感 |
