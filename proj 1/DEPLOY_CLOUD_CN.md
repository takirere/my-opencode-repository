# 公网部署方案（稳定比赛版）

你当前没有域名，但可接受少量云费用。推荐方案：

- 云服务器：2核2G（Ubuntu 22.04）
- 域名：任意注册商购买（约 50-100 RMB/年）
- 部署方式：Docker Compose + Caddy 自动 HTTPS
- 提交给评委：单一网址（长期可访问）

---

## 1. 购买与基础准备

1) 购买云服务器（阿里云/腾讯云/华为云均可）
2) 购买域名（例如 `your-demo.com`）
3) 域名解析添加 A 记录：
   - 主机记录：`hmm-demo`
   - 记录值：你的服务器公网 IP
4) 云服务器安全组放行：`80`、`443`

---

## 2. 服务器初始化命令

登录服务器后执行：

```bash
sudo apt update
sudo apt install -y git curl

# 安装 Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# 重新登录一次后继续
docker --version
docker compose version
```

---

## 3. 上传代码

方式 A（推荐）：推 GitHub 后在服务器拉取

```bash
git clone <你的仓库地址> hmm-app
cd hmm-app/deploy
```

方式 B：本地压缩上传到服务器再解压。

---

## 4. 修改域名配置

编辑：`deploy/Caddyfile`

把：

```txt
hmm-demo.example.com {
```

改为你的真实域名，例如：

```txt
hmm-demo.your-demo.com {
```

---

## 5. 一键启动

在 `deploy` 目录执行：

```bash
docker compose up -d --build
```

查看状态：

```bash
docker compose ps
docker compose logs -f
```

首次启动后 Caddy 会自动申请 HTTPS 证书。

---

## 6. 验收

- 前端：`https://hmm-demo.your-demo.com`
- 后端健康：`https://hmm-demo.your-demo.com/api/`
- 后端文档：`https://hmm-demo.your-demo.com/docs`

> 注意：你现在前端 API 基址已改为 `/api`，同域代理可直接工作。

---

## 7. 比赛提交建议

提交单一链接：

`https://hmm-demo.your-demo.com`

并在首页说明里加入：
- 示例文件下载（你生成的工业数据）
- 3 步使用流程
- 风险解读说明

---

## 8. 常用运维命令

```bash
# 重启
docker compose restart

# 更新后重建
docker compose up -d --build

# 停止
docker compose down

# 查看日志
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f caddy
```
