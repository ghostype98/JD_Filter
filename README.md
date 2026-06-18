# JD Filter · 求职智能助理

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

私人招聘分析与求职智能助理：智联招聘 JD 采集 → SQLite 存储 → Chroma RAG → DeepSeek 简历优化 / 学习路线 / 面试 QA → Streamlit 界面。

## 功能

| 模块 | 说明 |
|------|------|
| 数据采集 | Playwright 并发爬取智联招聘，增量去重存入 SQLite |
| JD 检索 | BGE 中文向量语义检索，带匹配度评分 |
| 简历优化 | 基于个人经历库 + DeepSeek 针对性润色（不编造） |
| 学习路线 | 技能缺口分析 + 3 个月学习计划 |
| 面试准备 | 根据 JD 生成模拟题与参考答案 |

## 快速开始

```bash
git clone https://github.com/ghostype98/JD_Filter.git
cd JD_Filter

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
playwright install chromium

copy .env.example .env         # 填入 DEEPSEEK_API_KEY
streamlit run app.py
```

## 配置

`.env` 主要字段：

```env
DEEPSEEK_API_KEY=your_key
DEFAULT_CITY=济南
SEARCH_KEYWORDS=Python开发,算法工程师
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5   # 轻量默认，可换 bge-large-zh-v1.5
SCRAPE_CONCURRENCY=3                       # 详情页并发数
```

首次运行 RAG 会自动下载嵌入模型（small 约 100MB，large 约 1.3GB）。

## CLI 用法

```bash
# 采集
python scripts/crawl.py -k "Python开发" -c 济南 -p 5

# 向量化索引
python scripts/index.py

# 语义检索
python scripts/index.py -q "深度学习岗位要求"
```

## 项目结构

```
JD_Filter/
├── app.py                  # Streamlit 入口
├── config/settings.py      # 统一配置
├── src/
│   ├── scraper/            # 智联爬虫（并发详情抓取）
│   ├── storage/            # SQLite
│   ├── rag/                # Chroma RAG + 共享嵌入模型
│   ├── llm/                # DeepSeek 客户端
│   ├── resume/             # 简历优化
│   ├── advisor/            # 学习路线 & 面试 QA
│   └── ui/                 # Streamlit 组件
├── scripts/                # CLI 工具
└── data/                   # 本地数据（gitignore）
```

## 数据说明

- `data/jobs.db` — 职位库（自动生成）
- `data/chroma_jd_db/` — 向量库（自动生成）
- `data/experience.json` — 个人经历库（从 `experience.example.json` 复制）

## 注意事项

- 招聘网站有反爬机制，建议每日采集 1-2 次
- 简历优化仅从经历库选取真实内容，不会编造
- JD 默认展示 30 天内数据，可通过 `JD_EXPIRE_DAYS` 调整

## License

[MIT](LICENSE)
