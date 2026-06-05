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

---

# 🚀 附录：现代搜索引擎排名与反作弊全景架构（逆向实战指南）
*(注：以下内容为真实搜索引擎的顶级架构剖析，用于指导沙盒环境中的数据采集与 SEO 实战攻防)*

现代搜索引擎（如 Google, Baidu）的排名并非单纯的 `Title + H1 + 链接`，而是一个由数百个维度构成的**动态机器学习模型 (如 RankBrain / BERT)**。要真正逆向和掌握搜索引擎，必须从以下五大维度进行实战数据采集和对抗：

## 1. On-Page 相关性与语义权重 (Semantic Relevance)
除了传统的 TF-IDF 和 BM25（词频统计），搜索引擎现在更看重**语义理解和文档结构**。

*   **HTML 标签权重层级：**
    *   `Title` (T0级)：绝对核心，且要求长度适中（过长会稀释权重）。
    *   `URL` (T1级)：包含关键词的拼音/英文极其重要。
    *   `H1 - H3` (T1级)：H1是页面的灵魂总结；H2/H3用于构建文档的逻辑树（目录结构）。
    *   `Strong / B / I` (T2级)：加粗文本的权重略高于普通正文。
    *   `Alt / Title 属性` (T2级)：图片的 Alt 描述和 a 标签的 title 属性。
    *   `Meta Description`：虽不直接计入排名分，但直接决定了**点击率 (CTR)**。
*   **LSI (潜在语义索引) / 共现词：**
    *   搜索引擎不再只看你的核心词，而是看“上下文”。搜“苹果”，如果周围有“降价、评测、iOS”，则是手机；如果有“营养、削皮”，则是水果。缺乏共现词的文章会被判定为低质量。
*   **内部链接网络 (Internal Linking)：**
    *   你网站内部页面互相指向的 Anchor Text（锚文本），是向搜索引擎传递“这个页面到底在讲什么”的强烈信号。

## 2. User Signals 用户行为反馈 (The Ultimate Judge)
这是现代搜索引擎**最致命的动态排名因素**。即便你的静态文本分再高，如果过不了这一关，排名也会迅速陨落。

*   **CTR (搜索结果点击率)：**
    *   如果你的网页排在第 5 名，但有 30% 的人越过前 4 名点击了你，搜索引擎会判定你被低估，迅速将你提档至前 3。
*   **Dwell Time (停留时间)：**
    *   用户点击你的网页后，停留了多久？5秒钟还是3分钟？停留时间直接等同于“内容质量得分”。
*   **Pogo-Sticking (秒退/跳出跳回率)：**
    *   **最严厉的惩罚信号**。用户点进你的页面，3秒内立刻点浏览器的“后退”按钮返回搜索结果，去点另一个网页。这告诉搜索引擎：“你的内容是垃圾或标题党”。
*   **Search Intent Fulfillment (搜索意图终结)：**
    *   用户看完你的页面后，是否关掉了搜索页面甚至浏览器？如果是，说明你的网页完美解决了他的问题，权重暴增。

## 3. Off-Page 外部权威度 (Authority & Trust)
不仅仅是单纯的 PageRank (数量)，现在更看重**E-E-A-T** (经验、专业、权威、信任)。

*   **域名权重 (Domain Authority / DA)：**
    *   老域名、历史无作弊记录的域名天生带有权重加成。
*   **外链画像 (Backlink Profile)：**
    *   **相关性**：卖鞋的网站被卖衣服的网站引用，权重高；被卖挖掘机的网站引用，权重低（甚至判定作弊）。
    *   **锚文本分布**：如果 100% 的外链都用同一个核心关键词做锚文本，必然是买的假外链，触发企鹅算法（Penguin Algorithm）惩罚。正常的锚文本应包含“点击这里”、“网站网址”等自然词汇。
*   **品牌声量 (Brand Mentions)：**
    *   即使没有超链接，如果在全网的文本中大量出现你的品牌名或网站名，搜索引擎也会将其作为权威度信号提取。

## 4. Technical SEO 性能与技术指标
网页的物理底子，这往往是被技术人员忽视的 SEO 陷阱。

*   **Core Web Vitals (核心网页指标)：**
    *   **LCP (最大内容渲染时间)**：网页打开速度，大于 2.5 秒降权。
    *   **CLS (累积布局偏移)**：网页加载时会不会突然跳动导致用户点错，有则降权。
*   **移动端优先 (Mobile-First Indexing)：**
    *   如果页面没有做响应式适配，在移动端搜索几乎没有排名。
*   **安全性 (HTTPS) 与 无死链 (No 404s)：**
    *   SSL 证书是排名的及格线；站内大量的 404 死链会严重消耗蜘蛛的爬取额度（Crawl Budget）。

## 5. 多维反作弊矩阵 (Anti-Spam / 黑帽围剿)
为了对抗黑帽 SEO，搜索引擎部署了极为严密的防线：

*   **隐藏文本与链接 (Cloaking & Hidden Text)：**
    *   将文字颜色设为背景色，或使用 CSS `display:none` 把写满关键词的 div 藏起来。现代爬虫自带无头浏览器 (Headless Chrome) 进行渲染截图比对，一抓一个准。
*   **链接农场与 PBN 网络 (Private Blog Networks)：**
    *   几百个网站互相交叉链接，试图刷高 PageRank。搜索引擎通过图算法（Graph Analysis）寻找异常聚集的连通子图，直接一锅端。
*   **内容采集与洗稿 (Scraped Content / Article Spinning)：**
    *   不仅用 SimHash/MinHash 查重，还会用深度学习模型检测“伪原创”（用同义词替换器生成的毫无逻辑的文章）。
*   **恶意重定向 (Sneaky Redirects)：**
    *   给爬虫看正常的页面，用户点击进来后用 JS 瞬间重定向到博彩/广告页面。

---
**实战建议：** 
在你现有的沙盒中，如果你想拿到最真实的模拟数据，建议你下一步的开发重点放在**“模拟用户点击行为日志（User Signal Logs）”**，在排名公式中引入 `dwell_time_score` (停留时间) 和 `ctr_score` (点击率)。静态的文本权重只是门票，动态的用户行为才是排名的王座！
