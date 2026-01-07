# 数据模型设计（SQLite 起步）

> 目标：支持“手册版本管理、chunk、FAISS 索引、问答日志、引用、反馈、热搜、审计”。

## 1. 实体关系（概念）
- manual_versions 1—N chunks
- manual_versions 1—N faiss_indexes
- users 1—N qa_sessions（可选）
- qa_sessions 1—N qa_messages
- qa_messages 1—N qa_citations
- qa_messages 1—N feedback（通常 0/1）
- users 1—N audit_logs

## 2. 表说明
详见 `db/schema.sql`。核心字段说明：

### manual_versions.status
- PROCESSING：上传后等待解析
- READY_FOR_INDEX：解析完成，待建索引
- INDEXING：向量化与建索引中
- ACTIVE：当前在线版本
- ARCHIVED：历史版本
- FAILED：失败（解析或建索引失败）

### chunks
- title_path：章节路径，用于 UI 展示与可追溯性
- anchor：定位信息（页码+段落号、标题hash等）
- enabled：可禁用某段落（过时或噪声）

### faiss_indexes
- index_path：FAISS index 文件
- idmap_path：向量序号→chunk_id 映射（建议 JSONL 或 SQLite 表）
- build_params_json：记录 index 类型、normalize、TopK、阈值等

### qa_messages & qa_citations
- qa_messages 记录：问题、答案、耗时、模型、版本
- qa_citations 记录：命中的 chunk 与分数、引用摘录

## 3. 索引与性能
- chunks(manual_version_id)、chunks(enabled) 建索引
- qa_messages(user_id, created_at) 建索引
- hot_terms_daily 主键覆盖查询

## 4. 迁移建议
首期用 SQLite；当并发、日志量增长时可平滑迁移到 PostgreSQL：
- 表结构基本不变
- 迁移数据目录与备份策略调整即可
