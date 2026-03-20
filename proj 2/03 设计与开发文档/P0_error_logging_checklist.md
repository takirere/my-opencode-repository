# P0 任务清单：错误码与结构化日志

## 本步完成
- 增加统一错误码映射：`app/core/error_codes.py`
- 增加统一错误响应结构：`{code, message, request_id, details}`
- 增加全局异常处理：HTTP/Validation/Unhandled
- 增加请求上下文中间件：
  - 自动生成/透传 `request_id`
  - 响应头返回 `X-Request-Id`
  - 输出 JSON 结构化访问日志（路径、状态、耗时）

## 验证
```bash
pytest -q
```

结果：`17 passed`

## 现场排障建议
- 前端出现失败时，先看响应体中的 `request_id`。
- 用 `docker compose logs backend` 按 `request_id` 检索同一请求链路。
