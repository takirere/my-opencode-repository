# 第八步简要说明（测试与稳定性）

## 本步完成
- 新增后端接口级测试用例，覆盖认证、权限、核心流程与异常路径。
- 新增测试隔离夹具（dependency override），避免依赖真实数据库进行接口行为验证。
- 修复测试环境配置，新增 `pytest.ini` 统一测试路径与 `pythonpath`。
- 增加 `smoke_test.py`，用于演示环境快速冒烟检查。

## 测试结果
- 执行命令：`pytest -q`
- 结果：`15 passed in 4.26s`

## 覆盖范围（重点）
- 认证：登录成功、`/auth/me` 未授权/已授权。
- 权限：患者访问家属接口返回 `403`。
- 业务：素材列表/创建、放映任务创建/查询、信箱会话全流程。
- 看板：概览与趋势接口。
- 异常：任务不存在、会话不存在返回 `404`。

## 可复现命令
```bash
pip install -r requirements.txt
pytest -q
python scripts/smoke_test.py
```
