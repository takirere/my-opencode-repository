# 第四步简要说明（数据层落地）

## 本步完成
- 对齐 MySQL schema 与 ORM 字段。
- 增加 Alembic 迁移骨架与初始迁移脚本。
- 新增 Neo4j 关系写入与查询 API。
- 提供 demo seed 脚本用于联调演示。

## 核心接口
- `POST /api/v1/graph/relations`
- `GET /api/v1/graph/relations/{photo_id}`

## 下一步
- 第五步进入 API 文档精简版 + 鉴权中间件统一。
