# API 错误码字典（评审版）

## 统一错误响应结构
```json
{
  "code": 1401,
  "message": "Invalid token",
  "request_id": "c95a...",
  "details": "Invalid token"
}
```

## 错误码映射
| HTTP Status | 业务错误码 | 含义 |
|---|---:|---|
| 400 | 1400 | Bad Request |
| 401 | 1401 | Unauthorized |
| 403 | 1403 | Forbidden |
| 404 | 1404 | Not Found |
| 422 | 1422 | Validation Failed |
| 429 | 1429 | Too Many Requests |
| 500 | 1500 | Internal Server Error |

## 排障建议
1. 前端记录 `request_id`。
2. 后端按 `request_id` 检索日志。
3. 核对接口文档中的 `responses` 与实际状态码。
