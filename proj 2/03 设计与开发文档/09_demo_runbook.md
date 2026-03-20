# 答辩演示操作脚本（Runbook）

## 一、赛前检查（3分钟）
1. 打开 PowerShell，进入 `02 素材与源码`。
2. 执行：`pwsh .\scripts\check_env.ps1`
3. 确认 Docker Desktop 已启动。

## 二、一键启动（2分钟）
1. 执行：`pwsh .\scripts\start_all.ps1`
2. 等待输出 `Deployment done.`

## 三、演示主线（5~8分钟）
1. 管理端登录 `http://localhost:5173`。
2. 进入“放映任务”，发起任务并查看状态。
3. 小程序首页点击“家属登录”。
4. 小程序进入“时光信箱”：开始会话 -> 发送消息 -> 完成评估。
5. 小程序/管理端查看看板趋势变化。

## 四、常见故障应对
- 后端未就绪：检查 `docker compose logs backend`。
- MySQL 连接失败：等待健康检查完成后重试。
- 管理端白屏：执行 `docker compose up -d --build admin-web`。

## 五、演示结束
执行：`pwsh .\scripts\stop_all.ps1`
