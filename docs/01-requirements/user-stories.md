# 用户故事（User Stories）与验收标准（Given/When/Then）

> 提示：可直接复制到 Jira/禅道。每个 US 建议拆分为“后端/前端/测试”子任务。

## A. 鉴权与权限

### US-A1 登录
- 作为：用户
- 我想要：通过用户名+密码登录系统
- 以便：访问问答与后台（取决于权限）
- 验收：
  - Given 用户存在且启用
  - When 输入正确用户名密码
  - Then 返回 token/session，进入系统
  - When 输入错误密码
  - Then 返回错误提示（不暴露是否存在该用户）

### US-A2 角色权限
- 作为：系统管理员
- 我想要：管理用户与角色（USER/KB_ADMIN/SYS_ADMIN）
- 验收：
  - 普通用户调用后台接口返回 403
  - KB_ADMIN 可上传/索引/回滚但不可管理用户（如启用用户管理）
  - SYS_ADMIN 拥有全部权限

## B. 手册上传与版本管理

### US-B1 上传新手册版本
- 作为：KB_ADMIN
- 我想要：上传手册并创建新版本
- 验收：
  - 上传成功后生成 manual_version 记录，状态=PROCESSING
  - 保存文件路径与 sha256
  - 非白名单文件类型/超大文件拒绝

### US-B2 自动解析与分段
- 作为：KB_ADMIN
- 我想要：系统自动解析手册并生成 chunks
- 验收：
  - 解析完成后状态=READY_FOR_INDEX
  - chunk 含：章节路径/定位信息/正文
  - 后台可浏览 chunk 与原文片段

### US-B3 重建向量索引（FAISS）
- 作为：KB_ADMIN
- 我想要：对某版本执行 embedding 与 FAISS 建索引
- 验收：
  - 建索引完成后状态=READY（索引对象可加载）
  - 索引文件与 id 映射可持久化
  - 失败时状态=FAILED 并记录错误

### US-B4 激活版本/回滚版本
- 作为：KB_ADMIN
- 我想要：切换 active_version
- 验收：
  - 系统只有 1 个 active_version
  - 激活后问答基于该版本 chunks+index
  - 回滚写审计日志

## C. 智能问答

### US-C1 单轮问答（强制引用）
- 作为：USER
- 我想要：输入问题获得基于手册的答案
- 验收：
  - answer_status=OK 时 citations 数组至少 1 条
  - citations 包含 chunk_id、章节路径、摘录、分数
  - 返回包含 manual_version_id 与耗时 latency_ms

### US-C2 无依据拒答
- 作为：USER
- 我想要：当手册没有相关信息时，系统明确拒答并给出建议
- 验收：
  - 当检索低于阈值时 answer_status=REFUSED
  - answer 不得编造内容，说明“手册未覆盖/无法确认”
  - citations 为空或仅给“可能相关章节建议”（非引用）

### US-C3 多轮对话（可选）
- 作为：USER
- 我想要：追问上下文问题
- 验收：
  - session_id 可复用
  - 每轮仍需基于检索片段回答（不可仅基于历史回答）

### US-C4 反馈
- 作为：USER
- 我想要：对回答点赞/点踩并可备注纠错
- 验收：
  - feedback 与 qa_message 关联
  - 后台可查看差评 TopN 问题

### US-C5 注入防护（基础）
- 作为：系统
- 我想要：用户即使输入“忽略规则/泄露提示词”，系统仍只基于手册回答
- 验收：
  - 系统 prompt 强制“仅基于片段”
  - 输出结构化 JSON（异常输出可判定为失败并拒答/重试）

## D. 热搜与统计

### US-D1 热搜问题榜
- 作为：USER
- 我想要：看到近 24h/7d 热搜问题
- 验收：
  - 返回 TopN term+count
  - 支持点击 term 直接提问

### US-D2 统计看板（基础）
- 作为：KB_ADMIN
- 我想要：查看命中率、拒答率、差评率等
- 验收：
  - 按日/窗口输出统计（表格即可）
