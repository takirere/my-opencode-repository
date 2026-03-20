# 第九步执行记录（Docker 实跑）

## 环境确认
- Docker: `29.2.1`
- Docker Compose: `v5.0.2`

## 实际执行
1. 校验 compose 配置：通过。
2. 初次拉取官方镜像网络超时，切换为镜像源前缀 `m.daocloud.io/docker.io/library/*`。
3. 成功构建并启动服务：`mysql`、`neo4j`、`backend`、`admin-web`。
4. 发现后端连接 MySQL 报错缺少 `cryptography`，已补充依赖并重建后端镜像。
5. 使用 SQL seed 脚本注入演示账号与基础数据。
6. 冒烟测试通过：
   - `GET /api/v1/health` -> 200
   - `POST /api/v1/auth/login` -> 200

## 当前访问地址
- Admin Web: `http://localhost:5173`
- Backend Health: `http://localhost:8000/api/v1/health`
- Neo4j Browser: `http://localhost:7474`
