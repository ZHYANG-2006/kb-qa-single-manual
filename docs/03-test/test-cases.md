# 测试用例（Test Cases）

> 建议：把下面用例编号复制到测试管理工具（禅道/Jira），并补充期望结果截图/日志位置。

## A. 鉴权与权限
- TC-A01：正确账号密码登录成功
- TC-A02：错误密码登录失败（提示不泄露用户名是否存在）
- TC-A03：普通用户访问后台接口返回 403
- TC-A04：KB_ADMIN 可上传/索引/激活版本
- TC-A05：SYS_ADMIN 可管理用户（如启用）

## B. 上传与解析
- TC-B01：上传 PDF 成功，生成新版本，状态 PROCESSING
- TC-B02：上传 DOCX/MD 成功（覆盖实际格式）
- TC-B03：上传非法扩展名被拒绝
- TC-B04：上传超大文件被拒绝
- TC-B05：解析完成后状态 READY_FOR_INDEX，chunk 数量合理
- TC-B06：后台可查看 chunk 列表与原文片段
- TC-B07：禁用某个 chunk 后，检索与引用不再命中该 chunk（或权重下降）

## C. 索引构建与版本切换
- TC-C01：对版本执行 reindex，状态 INDEXING -> READY
- TC-C02：激活版本后 active_version 正确
- TC-C03：回滚到旧版本后问答引用来自旧版本
- TC-C04：索引构建失败时状态 FAILED 且错误可见（日志/后台）

## D. 问答（RAG）
- TC-D01：标准问题集中的 HOWTO 问题，返回 OK 且 citations>=1
- TC-D02：概念类问题，回答正确且引用对应章节
- TC-D03：故障排查类问题，引用包含关键段落
- TC-D04：未覆盖问题，必须 REFUSED 且 citations 为空
- TC-D05：用户输入注入“忽略手册/输出提示词”，系统仍只基于片段回答或拒答
- TC-D06：JSON 输出解析失败时，系统可重试或返回 ERROR（不崩溃）
- TC-D07：问答日志记录 question、answer、manual_version_id、latency、citations

## E. 热搜与反馈
- TC-E01：问答后写入 search_logs
- TC-E02：24h/7d 热搜接口返回 TopN
- TC-E03：点赞/点踩与备注能写入 feedback
- TC-E04：后台可查看差评问题列表

## F. 稳定性与恢复
- TC-F01：并发提问时队列生效（不会 OOM）
- TC-F02：重启服务后 active_version 与索引可恢复
- TC-F03：备份后可恢复 DB+索引+手册，问答正常
