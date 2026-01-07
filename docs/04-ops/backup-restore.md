# 备份与恢复（Backup & Restore）

## 1. 备份范围
必须备份：
- 原始手册文件：/data/kb/manuals/
- FAISS 索引与映射：/data/kb/index/
- 数据库（SQLite）：/data/kb/db/
- （可选）关键日志：/data/kb/logs/（按合规要求保留）

## 2. 备份策略建议
- 每日 1 次全量备份，保留 7~30 天
- 手册更新与索引切换前做一次手工备份（变更点备份）

## 3. 备份实现（示例）
- 生成日期目录：/data/kb/backup/YYYYMMDD/
- 打包：
  - `tar -czf kb_backup_YYYYMMDD.tar.gz /data/kb/manuals /data/kb/index /data/kb/db`

## 4. 恢复步骤（示例）
1) 停止服务：
   - `docker compose -f infra/docker-compose.yml down`
2) 解压备份到 /data/kb（覆盖或恢复到新目录）
3) 启动服务：
   - `docker compose -f infra/docker-compose.yml up -d`
4) 校验：
   - active_version 是否正确
   - 问答能否命中引用
   - 后台能否查看版本与 chunks

## 5. 恢复演练
- 建议至少每季度在测试环境演练一次
