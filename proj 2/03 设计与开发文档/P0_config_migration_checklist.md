# P0 任务清单：配置与迁移规范化

## 目标
- 完成环境配置分层（dev/prod 示例）。
- 固化迁移脚本与一键启动迁移流程。
- 保证新机器可复现部署。

## 已落地项
- 新增 `backend/.env.dev.example` 与 `backend/.env.prod.example`。
- 配置加载支持 `.env + .env.<APP_ENV>`。
- 新增迁移脚本：
  - `backend/scripts/migrate_db.py`
  - `scripts/migrate_db.ps1`
- 启动脚本增加迁移步骤：`scripts/start_all.ps1`。

## 验证命令
```bash
python -m compileall app scripts
pytest -q
python scripts/migrate_db.py
```

## 验收标准
- 切换 `APP_ENV` 后配置可生效。
- `alembic upgrade head` 可重复执行不报错。
- 关键表（projector_task/dialog_session/eval_snapshot）存在。
