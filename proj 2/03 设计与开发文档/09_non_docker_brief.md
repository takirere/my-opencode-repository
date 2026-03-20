# 第九步补充（无 Docker 先行方案）

## 本次补充
- 管理端 API 地址改为环境变量 `VITE_API_BASE`。
- 小程序演示账号改为 `app.js` 全局配置。
- 后端新增 CORS 可配置项，支持本地联调。
- 增加无 Docker 本地运行指南与 PowerShell 启动脚本。

## 已验证
- 后端语法检查通过。
- 后端测试通过：`15 passed`。
- 管理端构建通过：`vite build`。
