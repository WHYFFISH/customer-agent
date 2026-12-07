---
spec: w01-shipment
week: W1
covers: [US-03 的物流部分]
status: draft
---

# 周内新增 · get_shipment（查物流）

## 1 业务目标与需求来源

业务员提供一个运单号，Agent 根据 ERP 记录回答该运单的最新物流状态与事件时间线，并提供最后更新时间。本次对应 [产品规格](product.md) 中 US-03 的物流部分。

## 2 能力范围与非目标

本次支持按单个运单号做只读物流查询。按订单号查询订单和承诺送达日属于 [get_order 任务书](w01-order.md)。本次输出契约不包含 `eta`，也不根据物流状态推算送达日期。

## 3 输入与事实来源

| 项目 | 约定 |
|---|---|
| 工具参数 | `tracking_no`，必填的非空字符串 |
| 权威事实 | ERP 的 `GET /v1/shipments/{tracking_no}` |
| 成功结果 | `tracking_no`、`order_id`、`carrier`、`status_code`、`status_text`、`last_event_at`、`events[]` |
| 答复依据 | 当前状态以 `status_code` 和 `status_text` 为准，最后更新时间取 `last_event_at`，历史节点取 `events[]` |

## 4 任务分解与行为分支

模型从请求中识别运单号并选择工具。宿主通过现有工具注册与执行路径校验参数、调用 ERP，并把同一 `call_id` 对应的工具结果回注给模型。

| 条件 | 预期行为 | 可核对的证据 |
|---|---|---|
| 用户未提供运单号 | 先请用户补充运单号 | 最终答复包含澄清请求，ERP 调用次数为 0 |
| 工具收到空运单号 | 在访问 ERP 前返回 `input_error` | `ToolResult.error.category` 与 FakeERP 调用次数 0 |
| ERP 返回 200 | 回注物流字段，答复以查询结果为依据 | 工具结果含状态与 `last_event_at`，最终答复与结果一致 |
| ERP 返回 404 | 回注 `not_found`，错误码为 `shipment_not_found`，请用户核对运单号 | `ToolResult.error.category` 和 `ToolResult.error.code` |
| ERP 查询超时 | 沿用现有执行器的 `timeout` 分类，说明当前无法确认物流状态 | 工具结果的错误分类与最终答复 |

## 5 结束条件与执行限制

沿用 [W1 周规格](w01-agent-loop.md) 的 `completed`、`failed`、`stopped` 语义，以当前 `w1.8` 的预算、超时和只读重试配置为准。有效答复或澄清可以结束本轮，查询是否成功以工具结果为准。

新增工具通过自身的参数 Schema 和 CLI 注册接入。变更范围集中在工具、注册、测试和文档。AgentLoop、执行器和上下文构建继续走现有通用路径，AgentLoop 中不得加入按业务工具名判断的分支。

## 6 验收条件与证据

| 编号 | 验收条件 | 验证方式 | 证据 |
|---|---|---|---|
| T15 · 注册后可用 | 已注册的 `get_shipment` 能通过同一个 AgentLoop 执行 | 使用 ScriptedModel 查询 `SF1234567890` | 注册表含三个工具，Run 为 `completed`，FakeERP 的物流调用次数为 1，回注中有 `status_code=arrived` 和 `last_event_at` |
| T15 · 输入和 404 | 空运单号被拦截，有效运单号语法但无对应记录时保留业务错误 | 分别给工具传空字符串和 `SF0000000000` | 空字符串得到 `input_error` 且 ERP 调用次数为 0。后者得到 `not_found` / `shipment_not_found` |
| T15 · 扩展边界 | 新工具经注册接入，Loop 保持通用 | 检查 `AgentLoop` 源码 | 源码中没有新增工具或已有查规格、查库存工具的业务名称特判 |

T15 落在 `apps/agent-python/tests/unit/test_shipment.py`。发布前运行完整单测，按课件基线验证原 37 项与新增 3 项全部通过。超时与预算沿用 [W1 测试计划](../weeks/w01/test-plan.md) 的 T08 和 T11 检查。答复是否忠实于 ERP 事实，通过冒烟轨迹及人工核对验证。

## 7 验收案例与预测轨迹

| 输入或前提 | 预期轨迹 | 数据或核对点 |
|---|---|---|
| “查一下 SF1234567890 的物流” | 选择 `get_shipment` → 回注状态与最后更新时间 → 根据结果回答 | `shipments_SF1234567890.json` |
| “查一下 SF0000000000 的物流” | 选择 `get_shipment` → 回注业务无数据 → 提示核对运单号 | `shipments_SF0000000000_404.json` |
| “帮我查一下物流” | 请求补充运单号 → 结束当前轮次 | 最终答复与 ERP 零调用 |
| 提供运单号且 ERP 模拟超时 | 查询 → 回注 `timeout` → 告知暂时无法确认 | 注入超时，检查错误分类和答复 |

上表用于设计测试和人工核对。实际运行证据在验收后写入本周记录。

## 8 待澄清与修改记录

- 草稿在课程原有短规格上补充了输入边界、行为分支、T15 断言及验收证据。
- 本次按非空字符串规则校验输入。若后续需要承运商专属号码格式校验，先确认 ERP 契约再更新规格。
