# 一键启动说明（生产构建 + 静态托管）

本项目已提供一键脚本，适合比赛现场演示。

## 1. 先决条件

- Windows 环境
- Python 可用（命令 `py`）
- Node.js LTS 已安装（含 npm）

## 2. 一键启动

在项目根目录 `D:\opencode code\proj 1` 双击或执行：

```bat
run_app_prod.bat
```

脚本会自动执行：

1. 前端生产构建（`frontend-demo/dist`）
2. 启动后端 FastAPI（`0.0.0.0:8000`）
3. 启动前端静态托管（`0.0.0.0:5173`）

## 3. 访问地址

- 本机访问：
  - 前端：`http://127.0.0.1:5173`
  - 后端：`http://127.0.0.1:8000`

- 局域网评委访问：
  - 前端：`http://你的局域网IP:5173`
  - 后端：`http://你的局域网IP:8000`

脚本运行后会在终端打印检测到的局域网 IP。

## 4. 防火墙放行（如他人无法访问）

管理员权限运行：

```bat
enable_firewall_ports.bat
```

## 5. 停止服务

执行：

```bat
stop_app.bat
```

## 6. 仅构建检查（不启动服务）

```bat
run_app_prod.bat --check
```
