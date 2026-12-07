# I1 模型适配离线验收（#11）

- 任务：[上游 Issue #11](https://github.com/jituo2006/inferrelay/issues/11)，复核模型适配的请求与响应契约。
- 开始基线：`afb77687ea8a159ede9836e7fa881c321e2b0112`。
- 验收代码提交：`01d57d824bea3f582745a5ee45624cef5f4d63d3`。
- 验收日期：2026-12-07。环境：Windows、Python 3.11.9、Git 2.54.0.windows.1。

## 复现命令

在仓库根目录运行。非 Windows 环境可将 `py -3.11` 换成 `python3`。需要 Python 和 Git，不需要 API Key；模拟服务只监听 `127.0.0.1`，返回仓库内的分页补丁或预设 HTTP 错误。

```powershell
py -3.11 -m examples.pagination.demo
py -3.11 -m unittest discover -s tests -p test_model_adapter.py -v
py -3.11 -m examples.pagination.model_adapter_demo
py -3.11 -m unittest discover -s tests -v
```

只复跑故障场景：

```powershell
py -3.11 -m unittest discover -s tests -p test_model_adapter.py -k local_http_error -v
```

## 预期与实际

| 验收项 | 预期 | 实际 |
| --- | --- | --- |
| 首轮请求 | 含任务提示、任务 ID、原始源码和基线，不含 `Feedback`。 | 本地服务捕获到一条首轮消息；任务、源码和 `pagination-v1` 基线均与 `Task` 一致。 |
| 后续请求 | 重发同一基线的任务与源码，附上上一轮补丁和结构化 `Feedback`。 | 首条消息保持不变；第二条消息含 `partial.patch` 原文及实际分页检查的 `passed`、`code`、`kind`、`summary`。首轮检查报告 `test_invalid_page`、`test_invalid_page_size` 失败。 |
| 响应交接 | 调度器向验证器传递补丁原文，并在每轮记录 `finish_reason`。 | 验证器收到未改写的 `partial.patch`、`complete.patch`，两轮停止原因均为 `stop`；轨迹为 `retry → accept`，最终 `Run.status=passed`，输出与 `complete.patch` 一致。 |
| 调用故障 | HTTP 503 是模型调用故障，不算补丁验证失败。 | 模拟服务读完请求后返回 HTTP 503；仅一次模型请求，`Run.status=model_error`，该轮记录 `stop / http_503`，无 `Check`、无补丁输出、未调用验证器或强模型。 |

- 原基线：模型适配专项 17 项、全量 51 项均通过；分页示例按预期走 `retry → escalate → accept`。
- 验收提交：模型适配专项 19 项、全量 53 项均通过。适配演示返回 `backend=local_stub`、`requests_sent=2`、`status=passed`、`live_provider_called=false`。

**结论：#11 离线验收通过。** 本轮仅补充两条集成测试和模拟服务的故障注入能力，不改模型适配生产代码、共享接口或调度策略；不涉及真实供应商调用或执行模型生成的补丁。
