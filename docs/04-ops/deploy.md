# 部署说明（单机 Docker Compose）

> 本文给出一个可落地的单机部署骨架。你们需要把 backend/frontend 替换为真实镜像或 build 输出。

## 1. 前置条件
- Linux 服务器（建议 Ubuntu 22.04 LTS）
- 已安装 Docker & Docker Compose
- GPU 驱动与容器 GPU 支持（按你的显卡与驱动方案配置）
- 准备数据目录：/data/kb（可改）

## 2. 目录与文件
- `infra/docker-compose.yml`：服务编排
- `infra/nginx/default.conf`：反向代理（支持 SSE）
- `.env.example`：环境变量模板
- `db/schema.sql`：SQLite DDL

## 3. 启动步骤（示例）
1) 复制环境变量：
   - `cp .env.example .env`
2) 创建数据目录并授权：
   - `mkdir -p /data/kb/{manuals,index,db,logs,backup}`
3) 启动：
   - `docker compose -f infra/docker-compose.yml up -d`
4) 进入 ollama 容器拉模型（示例）：
   - `docker exec -it ollama ollama pull qwen2.5:7b-instruct`
   - `docker exec -it ollama ollama pull qwen3-embedding`

## 4. 首次拉模型与验证 API
- 如果上面的 pull 尚未执行，请先拉取问答与 Embedding 模型。
- 验证 Embedding（Ollama /api/embed）：
  - `curl -s http://localhost:11434/api/embed -d "{\"model\":\"qwen3-embedding\",\"input\":\"hello\"}"`
- 验证流式输出（Ollama /api/chat, stream=true）：
  - `curl -N http://localhost:11434/api/chat -d "{\"model\":\"qwen2.5:7b-instruct\",\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}],\"stream\":true}"`

## 5. 端口规划（默认）
- Nginx：80/443
- Backend：8080（仅内部）
- Ollama：11434（仅内部）
- Redis：6379（可选，仅内部）

## 6. 上线检查
- 健康检查：/healthz（后端实现）
- 能上传手册并完成解析与索引
- 标准问题集抽查通过
- 查看日志与审计记录正常
