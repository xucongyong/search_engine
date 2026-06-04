# 角色设定
你是一个精通搜索引擎底层架构、SEO 核心算法（BM25、PageRank）以及多维反作弊机制（Web Spam Detection）的高级 Python 工程师。

# 项目背景
我需要构建一个“搜索引擎与 SEO 排名逆向沙盒”。该系统的核心目的是用于算法推演，通过自己编写爬虫、建立索引、调整排序公式，来透彻理解搜索引擎如何处理流量分发。
我要在沙盒中彻底模拟和看清以下三个核心过程：
1. Sitemap 提交与收录的生命周期。
2. 页面元素（Title/H1/Content）与 PageRank 权重的精细化分配。
3. 搜索引擎如何识别并惩罚内容作弊与链接作弊。

# 技术栈选型
* **语言：** Python 3.10+ (使用 UV 作为包管理器)
* **爬虫库：** `httpx` (异步) + `BeautifulSoup4`
* **数据库：** PostgreSQL (数据库名：`search_engine`)
* **数据库交互：** `asyncpg` 或 `SQLAlchemy`
* **API 框架：** FastAPI

# 核心开发需求

请为我生成以下四个核心模块的完整 Python 代码与 SQL 语句，并按文件结构输出：

### 1. 数据库定义与安全更新 (db_init.py / schema.sql)
设计 PostgreSQL 的表结构，必须包含精细的 SEO 字段。
* `pages` 表：`id`, `url`, `title`, `h1`, `content`, `simhash_value`, `pagerank_score` (默认1.0), `spam_penalty` (作弊惩罚扣分, 默认0), `is_indexed` (布尔值，是否被收录), `search_vector` (tsvector)。
* `links` 表：`source_url`, `target_url`, `anchor_text`。
* **绝对安全红线：** 我在本地进行高频的算法迭代，**你提供的任何 SQL，绝对不能包含任何删除现有数据库字段（DROP COLUMN）或删除表（DROP TABLE）的操作。** 只能使用 `ADD COLUMN` 或 `CREATE TABLE IF NOT EXISTS`。

### 2. Sitemap 提交与收录模拟模块 (sitemap_ingester.py)
编写一个模拟 GSC (Google Search Console) 提交流程的接口或函数。
* 接收一个 `sitemap.xml` 的 URL。
* 解析出所有的网页链接，并将它们推入一个待抓取队列（或直接存入数据库标记为 `is_indexed = False`）。
* 触发爬虫去抓取这些链接，抓取成功并经过反作弊检测后，更新状态为 `is_indexed = True`。

### 3. 多维反作弊与爬虫清洗模块 (spider_and_antispam.py)
这是重中之重，必须实现以下维度的反作弊：
* **内容洗稿检测 (SimHash)：** 用纯 Python 实现 64 位 SimHash。入库前比对库中已有数据的海明距离。如果距离 $\le 3$，判定为高度重复（Duplicate Content），直接标记为拒收或赋予极高的 `spam_penalty`。
* **关键词堆砌检测 (Keyword Stuffing)：** 统计正文中高频词的密度，如果单一关键词密度超过 10%，触发惩罚机制，增加 `spam_penalty` 分数。
* **PG 权重注入：** 使用 PG 的 `setweight` 函数更新 `search_vector`。请在代码中明确写出：Title 设为 'A' 权重，H1 设为 'B' 权重，Content 设为 'C' 权重。

### 4. 高度可调的排序引擎 API (api.py)
使用 FastAPI 编写一个强大的 `GET /search` 接口，暴露所有的 SEO 调权参数，以便我进行逆向实验。
* **接收查询参数：**
    * `query`: 搜索词
    * `w_title`: Title 权重系数 (默认 1.0)
    * `w_h1`: H1 权重系数 (默认 0.8)
    * `w_content`: 正文权重系数 (默认 0.5)
    * `w_pr`: PageRank 权重系数 (默认 1.2)
* **执行打分 SQL：** 使用 `ts_rank_cd` 配合不同区域的权重进行文本相关性打分。
* **核心排名公式 (必须在 SQL 或 Python 代码中清晰体现)：** `最终得分 = (区域文本相关性得分 * 权重) + (pagerank_score * w_pr) - spam_penalty`
* 只返回 `is_indexed = True` 的结果。
* 返回 JSON 需包含：URL、标题、最终得分，以及用于对比的**各项明细得分**（文本分、PR分、惩罚分）。

# 约束条件
* 考虑到 macOS Apple Silicon (arm64) 的兼容性，避免使用需要复杂 C 编译的古老包。
* 代码必须解耦，注释必须清晰解释 SQL 中 `ts_rank_cd` 和 `setweight` 的联动方式。
* 请直接给出完整的、可执行的 Python 和 SQL 代码。
