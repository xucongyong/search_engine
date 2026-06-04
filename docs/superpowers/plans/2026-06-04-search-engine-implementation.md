# 搜索引擎与 SEO 排名逆向沙盒 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 构建一个同步抓取、支持 SimHash 反作弊和动态权重调优的搜索引擎沙盒。

**架构：** 模块化设计，包括数据库初始化、同步抓取流（集成 SimHash 和 jieba 分词）、以及基于 FastAPI 的动态排名 API。

**技术栈：** Python 3.10+, uv, PostgreSQL, FastAPI, httpx, BeautifulSoup4, jieba, asyncpg。

---

## 文件结构与职责
- `db/init.sql`: 数据库表结构定义。
- `db/manager.py`: 数据库连接与异步操作封装。
- `core/antispam.py`: SimHash 指纹计算及关键词密度检测。
- `core/crawler.py`: 同步抓取逻辑，集成内容提取与反作弊检查。
- `api/main.py`: FastAPI 应用及搜索、Sitemap 提交接口。
- `tests/`: 模块化测试。

---

### 任务 1：环境初始化与数据库定义

**文件：**
- 创建：`db/init.sql`
- 创建：`db/manager.py`

- [ ] **步骤 1：编写 SQL 模式定义**
```sql
-- db/init.sql
CREATE TABLE IF NOT EXISTS pages (
    id SERIAL PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    title TEXT,
    h1 TEXT,
    content TEXT,
    simhash_value BIGINT,
    pagerank_score NUMERIC DEFAULT 1.0,
    spam_penalty NUMERIC DEFAULT 0,
    is_indexed BOOLEAN DEFAULT FALSE,
    search_vector TSVECTOR
);

CREATE TABLE IF NOT EXISTS links (
    source_url TEXT,
    target_url TEXT,
    anchor_text TEXT
);

CREATE INDEX IF NOT EXISTS idx_pages_search_vector ON pages USING GIN(search_vector);
```

- [ ] **步骤 2：初始化 uv 环境并安装依赖**
运行：`uv init && uv add fastapi uvicorn httpx beautifulsoup4 jieba asyncpg`

- [ ] **步骤 3：编写数据库连接管理代码**
```python
# db/manager.py
import asyncpg
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://localhost/search_engine")

async def get_conn():
    return await asyncpg.connect(DATABASE_URL)

async def init_db():
    conn = await get_conn()
    with open("db/init.sql", "r") as f:
        await conn.execute(f.read())
    await conn.close()
```

- [ ] **步骤 4：运行初始化并验证**
运行：`python -c "import asyncio; from db.manager import init_db; asyncio.run(init_db())"`
预期：数据库表成功创建。

---

### 任务 2：反作弊核心逻辑 (SimHash) 实现

**文件：**
- 创建：`core/antispam.py`
- 测试：`tests/test_antispam.py`

- [ ] **步骤 1：编写 SimHash 算法与关键词检测**
```python
# core/antispam.py
import jieba
import collections

def get_simhash(content: str) -> int:
    if not content: return 0
    features = jieba.lcut(content)
    v = [0] * 64
    for word in features:
        h = hash(word) & ((1 << 64) - 1)
        for i in range(64):
            bit = (h >> i) & 1
            v[i] += 1 if bit else -1
    fingerprint = 0
    for i in range(64):
        if v[i] > 0:
            fingerprint |= (1 << i)
    return fingerprint

def hamming_distance(h1: int, h2: int) -> int:
    x = (h1 ^ h2) & ((1 << 64) - 1)
    return bin(x).count('1')

def check_keyword_stuffing(content: str, threshold=0.1) -> bool:
    words = jieba.lcut(content)
    if not words: return False
    counts = collections.Counter(words)
    most_common_cnt = counts.most_common(1)[0][1]
    return (most_common_cnt / len(words)) > threshold
```

- [ ] **步骤 2：验证算法**
运行测试，确保海明距离计算正确。

---

### 任务 3：同步抓取流实现

**文件：**
- 创建：`core/crawler.py`

- [ ] **步骤 1：实现抓取与入库流**
```python
# core/crawler.py
import httpx
from bs4 import BeautifulSoup
from core.antispam import get_simhash, check_keyword_stuffing
from db.manager import get_conn

async def crawl_and_index(url: str):
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        if resp.status_code != 200: return False
        
    soup = BeautifulSoup(resp.text, 'html.parser')
    title = soup.title.string if soup.title else ""
    h1 = soup.h1.string if soup.h1 else ""
    content = soup.get_text()
    
    simhash = get_simhash(content)
    spam_penalty = 0
    if check_keyword_stuffing(content): spam_penalty += 50
    
    conn = await get_conn()
    # 查重逻辑：Hamming Distance <= 3
    existing = await conn.fetch("SELECT simhash_value FROM pages")
    for row in existing:
        if row['simhash_value'] and hamming_distance(simhash, row['simhash_value']) <= 3:
            spam_penalty += 100
            break
            
    # 入库并更新 search_vector
    await conn.execute("""
        INSERT INTO pages (url, title, h1, content, simhash_value, spam_penalty, is_indexed, search_vector)
        VALUES ($1, $2, $3, $4, $5, $6, TRUE, 
            setweight(to_tsvector('simple', $2), 'A') || 
            setweight(to_tsvector('simple', $3), 'B') || 
            setweight(to_tsvector('simple', $4), 'C'))
        ON CONFLICT (url) DO UPDATE SET 
            title=EXCLUDED.title, h1=EXCLUDED.h1, content=EXCLUDED.content,
            simhash_value=EXCLUDED.simhash_value, spam_penalty=EXCLUDED.spam_penalty,
            is_indexed=TRUE, search_vector=EXCLUDED.search_vector
    """, url, title, h1, content, simhash, float(spam_penalty))
    await conn.close()
    return True
```

---

### 任务 4：API 接口与搜索功能

**文件：**
- 创建：`api/main.py`

- [ ] **步骤 1：实现 FastAPI 路由**
```python
# api/main.py
from fastapi import FastAPI, Query
from core.crawler import crawl_and_index
from db.manager import get_conn

app = FastAPI()

@app.get("/search")
async def search(
    query: str, 
    w_title: float = 1.0, w_h1: float = 0.8, w_content: float = 0.5, w_pr: float = 1.2
):
    conn = await get_conn()
    # 核心排名公式实现
    rows = await conn.fetch("""
        SELECT url, title, 
               ts_rank_cd(search_vector, to_tsquery('simple', $1)) as text_score,
               pagerank_score, spam_penalty,
               ((ts_rank_cd(search_vector, to_tsquery('simple', $1)) * $2) + 
                (pagerank_score * $3) - spam_penalty) as final_score
        FROM pages
        WHERE is_indexed = TRUE AND search_vector @@ to_tsquery('simple', $1)
        ORDER BY final_score DESC
    """, query, w_title, w_pr)
    await conn.close()
    return [dict(r) for r in rows]

@app.post("/ingest")
async def ingest_sitemap(url: str):
    # 模拟解析 sitemap 并同步执行抓取
    # 实际项目中应解析 XML，这里简化为单个 URL 抓取示例
    success = await crawl_and_index(url)
    return {"status": "success" if success else "failed"}
```

- [ ] **步骤 2：启动并测试**
运行：`uvicorn api.main:app --reload`
预期：API 可访问，并能通过 /ingest 抓取页面后通过 /search 搜索。
