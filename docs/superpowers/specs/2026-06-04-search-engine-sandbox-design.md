# 搜索引擎与 SEO 排名逆向沙盒 - 设计规格说明书

## 1. 项目概览
本项目旨在构建一个可控的搜索引擎沙盒，用于模拟和研究 SEO 排名算法、收录生命周期以及反作弊机制。系统采用同步抓取模式，结合 SimHash 内容指纹和 PostgreSQL 全文检索技术。

## 2. 核心架构
系统由以下四个模块组成：
- **Sitemap 摄取器 (Sitemap Ingester):** 解析 XML，触发同步抓取流。
- **爬虫与反作弊引擎 (Spider & Anti-Spam):** 执行 HTTP 抓取，进行 `jieba` 分词、SimHash 指纹计算及关键词密度检测。
- **数据持久层 (PostgreSQL):** 存储网页元数据、链接关系、搜索向量及 SEO 分数。
- **排名 API (Search API):** FastAPI 提供搜索接口，支持动态权重调整。

## 3. 技术栈
- **语言:** Python 3.10+ (uv)
- **库:** `httpx`, `BeautifulSoup4`, `jieba`, `asyncpg`
- **数据库:** PostgreSQL 15+

## 4. 详细设计

### 4.1 数据库模式 (Schema)
- `pages` 表:
    - `id`, `url` (Unique), `title`, `h1`, `content`
    - `simhash_value` (bigint): 64位内容指纹。
    - `pagerank_score` (numeric, default 1.0): 权重系数。
    - `spam_penalty` (numeric, default 0): 惩罚分数。
    - `is_indexed` (boolean, default false): 收录状态。
    - `search_vector` (tsvector): 存储权重注入后的检索向量。
- `links` 表:
    - `source_url`, `target_url`, `anchor_text`

### 4.2 反作弊逻辑
- **SimHash:** 计算 64 位指纹。入库前查询库中是否存在海明距离 (Hamming Distance) ≤ 3 的页面。若存在，`spam_penalty` 设置为 100，`is_indexed` 设为 false。
- **关键词堆砌:** 若单一词频 > 10%，`spam_penalty` 增加 50。

### 4.3 排名公式
```sql
最终得分 = (ts_rank_cd(search_vector, query) * w_text) 
           + (pagerank_score * w_pr) 
           - spam_penalty
```
其中 `ts_rank_cd` 考虑了 `setweight` 注入的权重 (Title: 'A', H1: 'B', Content: 'C')。

## 5. 交互流程 (同步模式)
1. 客户端提交 `sitemap.xml` URL。
2. Ingester 解析 URL 列表。
3. 循环遍历每个 URL:
    - `httpx` 抓取内容。
    - 提取 Title, H1, Content。
    - 计算 SimHash，查询数据库查重。
    - 计算词频，检测作弊。
    - 存储至 PostgreSQL，更新 `search_vector`。
4. 返回收录结果汇总。

## 6. 约束与安全
- **严禁 DROP:** 所有 SQL 必须使用 `CREATE TABLE IF NOT EXISTS` 或 `ADD COLUMN IF NOT EXISTS`。
- **并发控制:** 同步模式下需注意 HTTP 请求的超时处理。
