"""
工业物联网场景 API 联调脚本（基于 requests）。

用途：
1) 上传演示数据文件到 /api/file_preview
2) 选择 sheet + column 调用 /api/analyze_file
3) 输出状态解释和关键风险指标（状态转移到故障临界状态的概率）

运行前：
- 先启动后端：py -m uvicorn hmm_api:app --host 0.0.0.0 --port 8000 --reload
- 确保已经生成数据文件：iiot_predictive_maintenance_demo.xlsx
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import requests


API_BASE = "http://127.0.0.1:8000"
DATA_FILE = Path(__file__).resolve().parent / "iiot_predictive_maintenance_demo.xlsx"


def rank_based_state_label(means: list[float]) -> dict[int, str]:
    """
    依据均值大小给隐藏状态贴业务标签：
    - 最小均值 -> normal_operation
    - 中间均值 -> mild_wear
    - 最大均值 -> critical_failure_risk
    """
    order = np.argsort(np.asarray(means))
    labels = ["normal_operation", "mild_wear", "critical_failure_risk"]
    mapping: dict[int, str] = {}
    for rank, state_idx in enumerate(order.tolist()):
        mapping[state_idx] = labels[min(rank, 2)]
    return mapping


def main() -> None:
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Demo file not found: {DATA_FILE}")

    # 1) 上传文件并拿到可选 sheet/column
    with DATA_FILE.open("rb") as f:
        files = {
            "file": (DATA_FILE.name, f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        }
        preview_resp = requests.post(f"{API_BASE}/api/file_preview", files=files, timeout=60)
    preview_resp.raise_for_status()
    preview = preview_resp.json()

    file_id = preview["file_id"]
    sheet_name = "spindle_monitoring"
    column_name = "spindle_vibration_hz"

    print("[Preview]")
    print("- file_id:", file_id)
    print("- sheets:", preview.get("sheets", []))
    print("- selected sheet/column:", sheet_name, column_name)

    # 2) 发起分析
    payload = {
        "file_id": file_id,
        "sheet_name": sheet_name,
        "column_name": column_name,
        "n_components": 3,
    }
    analyze_resp = requests.post(f"{API_BASE}/api/analyze_file", json=payload, timeout=120)
    analyze_resp.raise_for_status()
    data = analyze_resp.json()

    hidden_states = data["hidden_states"]
    trans = np.asarray(data["transition_matrix"], dtype=float)
    means = data["means"]
    variances = data["variances"]

    state_label_map = rank_based_state_label(means)
    critical_state = [k for k, v in state_label_map.items() if v == "critical_failure_risk"][0]

    print("\n[HMM Result]")
    print("- observations:", len(data["observations"]))
    print("- hidden_states:", len(hidden_states))
    print("- transition_matrix shape:", trans.shape)

    print("\n[State Interpretation]")
    for idx, (m, v) in enumerate(zip(means, variances)):
        print(f"- state {idx}: mean={m:.4f}, var={v:.4f}, label={state_label_map[idx]}")

    # 3) 风险解读：当前状态进入“故障临界”的一步转移概率
    current_state = hidden_states[-1]
    p_to_critical = trans[current_state, critical_state]

    print("\n[Maintenance Insight]")
    print(f"- current decoded state: S{current_state} ({state_label_map[current_state]})")
    print(f"- one-step transition probability to critical state: {p_to_critical:.4f}")

    if p_to_critical >= 0.30:
        print("- recommendation: High risk. Schedule maintenance ASAP.")
    elif p_to_critical >= 0.15:
        print("- recommendation: Medium risk. Plan maintenance in next cycle.")
    else:
        print("- recommendation: Low risk. Keep monitoring and trend tracking.")


if __name__ == "__main__":
    main()
