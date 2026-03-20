# 第九步简要说明（部署与交付）

## 本步完成
- 补齐生产化容器能力：
  - Backend 使用 `uvicorn` 启动。
  - Admin Web 增加 Dockerfile + Nginx 配置。
- 扩展 compose 编排：
  - 新增 `admin-web` 服务。
  - 增加 MySQL/Backend 健康检查与启动依赖。
- 增加 Windows 一键脚本：
  - `scripts/check_env.ps1`
  - `scripts/start_all.ps1`
  - `scripts/stop_all.ps1`
- 启动脚本中加入后端健康探测与 demo 数据注入。

## 关键访问地址
- Backend: `http://localhost:8000/api/v1/health`
- Admin Web: `http://localhost:5173`
- Neo4j Browser: `http://localhost:7474`

## 演示流程（30秒）
1. `pwsh scripts/check_env.ps1`
2. `pwsh scripts/start_all.ps1`
3. 浏览器打开管理端并登录 `caregiver_demo / 12345678`
4. 小程序端执行信箱流程，管理端查看趋势与放映任务
