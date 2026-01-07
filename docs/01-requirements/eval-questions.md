# 标准问题集（Evaluation Questions）模板

> 目的：把“智能性”变成可测、可验收的指标。  
> 建议首期准备 ≥ 50 题，覆盖概念、流程、故障排查、权限、边界条件。

## 字段定义
- id：编号
- question：用户原话
- expected_section：期望命中章节（可选）
- must_include：答案必须包含的关键点/关键词（可选）
- type：CONCEPT / HOWTO / TROUBLESHOOT / PERMISSION / EDGE
- notes：备注（例如“必须拒答”）

## 示例（请替换为你的真实手册问题）
1) id: Q001
   question: “新增用户入口在哪里？”
   expected_section: “系统管理 > 用户管理 > 新增用户”
   type: HOWTO

2) id: Q002
   question: “为什么我看不到【用户管理】菜单？”
   expected_section: “权限与角色”
   type: PERMISSION
   must_include: “角色/权限/授权”

3) id: Q003
   question: “导出报表支持哪些格式？”
   expected_section: “报表管理 > 导出”
   type: CONCEPT

4) id: Q004
   question: “系统是否支持与第三方单点登录集成？”
   type: EDGE
   notes: “如果手册未提及，必须拒答（REFUSED）”

## 覆盖建议
- 基础概念：10题
- 操作流程：20题
- 故障排查：10题
- 权限与账号：5题
- 边界/未覆盖：5题（用于验证拒答）
