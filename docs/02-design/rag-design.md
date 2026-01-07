# RAG 方案设计（KB-QA Single Manual + 本地模型）

## 1. 设计目标
- 提升“理解与联想”：用户口语/模糊描述也能定位到手册段落
- 强制“可控与可信”：只基于手册片段回答；无依据必须拒答
- 单机可运行：FAISS + SQLite + Ollama，避免重组件

## 2. 文档处理（Ingestion）
### 2.1 解析（Parse）
- 输入：PDF/DOCX/MD
- 输出：结构化文本（尽可能保留章节/页码/标题层级）
- 清洗：去页眉页脚、页码噪声、重复空行

### 2.2 分段（Chunking）
优先策略（推荐）：
- 按标题层级 + 段落切分
- 每段 200~600 汉字（视手册风格调整）
- 允许少量 overlap（例如 20~50 字）提升召回

每个 chunk 必须带元数据：
- title_path：章节路径（用于引用）
- page_start/page_end（若可解析）
- anchor：定位符（例如 p12-para3）

### 2.3 向量化（Embedding）
- 使用本地 embedding 模型（通过 Ollama /api/embed）
- 建议对 content_text 做 normalize（去多余空格、统一标点）后再 embed
- 记录 embed_model_name 与 embed_dim（便于复现）

### 2.4 建索引（FAISS）
- 小规模（单手册）推荐：IndexFlatIP 或 IndexFlatL2
- 若使用 cosine 相似度：先对向量做 L2 normalize，然后用 Inner Product
- 保存：
  - faiss.index
  - idmap（向量序号→chunk_id）

## 3. 检索策略
### 3.1 Query Rewrite（可选，推荐）
- 让模型先生成 1~3 条“更像手册术语”的查询
- 对每条查询检索 TopK，再合并去重

### 3.2 TopK 与阈值
- TopK 默认 6~10
- 设相似度阈值：
  - 若最高分 < threshold → 直接拒答（REFUSED）
- 去重：
  - 同一 title_path 只保留最高分 chunk（避免上下文重复）

### 3.3 混合检索（可选）
- 若手册含大量“术语/编号/菜单名”，仅向量召回可能漏：可加 SQLite FTS5 做关键词召回
- 最终上下文取：向量 TopK + 关键词 TopM 合并去重

## 4. 生成策略（LLM）
- System Prompt 强制规则：
  1) 只能根据片段回答
  2) 无依据必须拒答
  3) 输出必须带引用
  4) 输出必须结构化 JSON

- 输出解析：
  - 若 JSON 解析失败：可重试一次；仍失败则返回 ERROR/REFUSED

## 5. 防幻觉与安全
- 不向模型提供系统内部信息（路径、token、配置）
- 用户输入做长度限制、防止 prompt 过长
- 对敏感字段（如账号、密钥）做脱敏显示（如手册中存在）

## 6. 可观测与评估
- 记录每次问答的：
  - 命中的 chunk_id、分数、版本号
  - answer_status（OK/REFUSED/ERROR）
  - latency
- 使用标准问题集进行回归评估（持续优化 chunk/阈值/prompt）
