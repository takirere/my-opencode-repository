# 本地运行指南（验收推荐：Docker 一键启动）

## 1) 后端
进入 `backend` 目录，执行：

```bash
pip install -r requirements.txt
python main.py
```

后端地址：`http://localhost:8000/api/v1/health`

## 2) 管理端
进入 `admin-web` 目录，先复制 `.env.example` 为 `.env`，再执行：

```bash
npm install
npm run dev
```

管理端地址：`http://localhost:5173`

## 3) 小程序
- 打开微信开发者工具，导入 `miniapp` 目录。
- 将 `miniapp/app.js` 中 `apiBase` 改为你的后端地址。
  - 模拟器：`http://127.0.0.1:8000/api/v1`
  - 真机调试：`http://你的电脑局域网IP:8000/api/v1`

## 一键启动（家属端验收推荐）

双击运行：`scripts/start_local_review.bat`

脚本会自动完成：
- 使用 Docker 构建并启动 `mysql / neo4j / backend / admin-web`
- 等待后端健康检查通过
- 执行演示数据初始化（若本机有 python）
- 自动打开浏览器到 `http://localhost:5173`

放映任务回调验收默认配置（已内置在 docker compose）：
- `PROJECTOR_MODE=callback`
- `PROJECTOR_CALLBACK_TOKEN=eot-review-callback-2026`

首次启动会构建镜像，耗时可能较长。

若出现“所有功能都网络错误”，通常是后端依赖未就绪（尤其 MySQL）。
请先确认：
- `http://localhost:8000/api/v1/health` 可访问
- health 返回中 `mysql: true`（至少 MySQL 需可用）

## 停止服务

双击运行：`scripts/stop_all.ps1`（或执行 docker compose down）。

## 4) 演示账号
- username: `caregiver_demo`
- password: `12345678`

## 5) 家属端 Android App 实时预览（边看边改）

目标：在电脑上通过 Android 模拟器实时看到 App 效果，并且前端改动自动刷新。

前置条件：
- 已安装 Android Studio（含 Android SDK、模拟器）
- 已安装 Node.js 和 npm
- 已启动后端（推荐先执行本指南的一键启动）

### 一键启动实时预览

双击运行：`scripts/start_android_live_review.bat`

脚本会自动执行：
- 启动移动端开发服务器（`npm run dev:mobile`）
- 同步 Capacitor Android 工程
- 启动 Android Live Reload（`npm run android:live`）

### Android 全流程一键启动（后端 + App）

如果你现在需要先启动后端，再启动 Android 预览，可以直接双击：`scripts/start_android_one_click.bat`

该脚本会按顺序自动执行：
- 启动后端依赖栈（mysql / neo4j / backend）并等待健康检查通过
- 启动移动端开发服务器（`npm run dev:mobile`）
- 同步 Capacitor Android 工程并拉起 Android Live Reload

### 常用调试方式

- 查看 App 页面实时效果：Android 模拟器
- 查看请求与报错：Chrome 打开 `chrome://inspect` 调试 WebView
