# KB-QA Single Manual 项目材料包

本材料包用于快速启动一个**单机部署**的“系统操作手册智能问答”项目：
- **一台服务器（8GB 显存）**
- **Ollama 本地推理**
- **qwen2.5:7b-instruct**（问答）
- **本地 Embedding + FAISS**（RAG 检索增强生成）
- Web 前端 + 后端 + 管理后台

> 说明：本仓库提供的是“标准研发流程 + 需求/设计/测试/运维文档模板 + API/OpenAPI 草案 + 数据库 DDL + 部署骨架”。  
> 你们可以直接复制这些文件进自己的仓库，并根据实际业务做小幅调整。

## 快速使用

1. 把本材料包解压到你的项目仓库根目录（或把 `docs/`、`infra/`、`db/` 复制进去）。
2. 先开需求评审：
   - `docs/01-requirements/prd.md`
   - `docs/01-requirements/user-stories.md`
   - `docs/01-requirements/acceptance.md`
3. 先做 PoC 门禁（非常建议）：
   - `docs/02-design/rag-design.md`
   - `docs/01-requirements/eval-questions.md`
4. 通过 PoC 后进入架构/详细设计评审：
   - `docs/02-design/architecture.md`
   - `docs/02-design/data-model.md`
   - `docs/02-design/api-spec.openapi.yaml`
   - `docs/02-design/prompt-spec.md`
5. 开发、测试、上线：
   - `docs/03-test/*`
   - `docs/04-ops/*`
   - `infra/docker-compose.yml`

## 目录结构

- `docs/00-kickoff/`：立项启动（范围、角色、风险）
- `docs/01-requirements/`：需求与验收
- `docs/02-design/`：架构、数据、接口、RAG、Prompt
- `docs/03-test/`：测试计划、用例、UAT
- `docs/04-ops/`：部署、运行手册、备份恢复
- `db/`：数据库 DDL（SQLite 起步）
- `infra/`：单机 Docker Compose 部署骨架

## 版本信息

- 生成日期：2026-01-07
