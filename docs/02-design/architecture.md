# 架构设计（单机版）

## 1. 总体架构
单机部署包含：
- Web 前端（用户问答 + 管理后台）
- 后端 API（鉴权、知识管理、问答编排、统计）
- 文档处理与索引构建（可作为后端内置 Worker 或独立进程）
- Ollama（本地大模型推理服务）
- FAISS（向量索引，文件持久化）
- SQLite（元数据、日志、反馈、热搜聚合）

## 2. 组件职责
### 2.1 前端
- 问答页：提问、流式展示、引用展示、反馈入口
- 热搜：展示 24h/7d TopN
- 管理后台：上传、解析状态、索引状态、chunk 浏览、版本切换、统计

### 2.2 后端
- Auth：登录、权限校验
- KB：手册版本、解析、分段、chunk 管理、索引构建
- RAG：查询改写（可选）、检索、上下文拼装、调用 LLM 生成、引用结构化
- Analytics：热搜聚合、基础统计
- Audit：关键操作审计日志

### 2.3 Ollama（本地推理）
- Chat：生成答案
- Embed：生成向量（embedding 模型）

## 3. 关键数据流（问答）
1) 用户提交 question
2) （可选）Query Rewrite：将口语问题改写为检索查询
3) Embed：对 query 生成向量
4) FAISS 检索 TopK chunks
5) 组装 prompt（System + 手册片段 + 用户问题）
6) Chat：调用本地模型生成 JSON 输出
7) 解析 JSON → 返回 answer + citations
8) 记录 qa_message、qa_citations、search_logs、反馈入口

## 4. 并发与稳定性（8GB 显存建议）
- 问答生成默认串行（并发=1），避免 OOM
- 对 /qa/ask 使用队列与超时
- 限制上下文长度、TopK、输出长度
- 支持用户取消生成（前端 stop）

## 5. 版本与可追溯性
- 每次回答都记录 manual_version_id
- citations 记录 chunk_id + score + 摘录
- active_version 在系统内唯一

## 6. 部署方式
- 推荐 Docker Compose：
  - nginx（反代 + https 可选）
  - backend（API + worker）
  - ollama（本地模型服务）
  - redis（可选：缓存/队列）
- 数据目录挂载到 /data/kb
