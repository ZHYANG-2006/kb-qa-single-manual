# 角色与职责（RACI 简化版）

> 说明：小团队可以一人多岗，但责任边界需要明确。

## 角色列表
- 产品经理（PM）
- 技术负责人/架构师（TL）
- 后端开发（BE）
- 前端开发（FE）
- 测试工程师（QA）
- 运维/交付（DevOps）
- 业务代表/验收方（Biz）

## 关键活动与职责

- 需求调研与 PRD：
  - R：PM
  - A：Biz
  - C：TL、QA
  - I：FE、BE、DevOps

- PoC（模型/RAG 效果验证）：
  - R：TL、BE
  - A：TL
  - C：PM、Biz
  - I：QA、FE、DevOps

- 架构设计与评审：
  - R：TL
  - A：TL
  - C：BE、FE、DevOps、QA
  - I：PM、Biz

- 开发实现：
  - R：BE/FE
  - A：TL
  - C：QA、DevOps
  - I：PM、Biz

- 测试与回归：
  - R：QA
  - A：QA
  - C：BE、FE、TL
  - I：PM、Biz、DevOps

- 上线与交付：
  - R：DevOps
  - A：DevOps
  - C：TL、QA、BE、FE、Biz
  - I：PM

- 运营与持续优化：
  - R：PM、Biz、TL
  - A：Biz
  - C：BE、QA、DevOps
  - I：FE
