# request_id 追踪 Runbook

## 前端侧
- 任何接口错误会在页面顶部显示：
  - 错误信息
  - request_id

## 后端侧日志检索
- Docker 环境：

```bash
docker compose logs backend | findstr <request_id>
```

- 本地运行：
在后端控制台中直接检索该 `request_id`。

## OpenAPI 错误响应规范
- 关键接口已补充 `responses` 文档。
- 错误结构统一为：

```json
{
  "code": 1401,
  "message": "Invalid token",
  "request_id": "...",
  "details": "Invalid token"
}
```
