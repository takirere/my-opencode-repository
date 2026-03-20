"""
生成工业物联网场景的预测性维护演示数据。

输出文件：
1) iiot_predictive_maintenance_demo.xlsx  (多 sheet)
2) iiot_spindle_vibration_demo.csv        (单列快速演示)

核心列：
- spindle_vibration_hz: 机床主轴震动频率时序（建议前端选这列做 HMM）
- hidden_state_true:    仅用于离线对照，线上推理不使用
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def build_dataset(n_total: int = 1000, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)

    # 三段状态：正常 -> 轻微磨损 -> 故障临界
    lengths = [350, 350, 300]
    states = np.concatenate(
        [
            np.zeros(lengths[0], dtype=int),
            np.ones(lengths[1], dtype=int),
            np.full(lengths[2], 2, dtype=int),
        ]
    )

    # 主轴震动频率（Hz）设定：磨损越严重，均值更高、波动更大
    seg0 = rng.normal(loc=50.0, scale=0.35, size=lengths[0])
    seg1 = rng.normal(loc=51.8, scale=0.65, size=lengths[1])
    seg2 = rng.normal(loc=54.5, scale=1.15, size=lengths[2])

    # 故障临界段叠加缓慢恶化趋势 + 偶发冲击峰值
    seg2 += np.linspace(0.0, 1.8, lengths[2])
    shock_idx = rng.choice(lengths[2], size=12, replace=False)
    seg2[shock_idx] += rng.uniform(1.2, 3.5, size=shock_idx.size)

    spindle_vibration = np.concatenate([seg0, seg1, seg2])

    # 构造其他辅助传感器（用于展示“可选列”）
    temperature = 58 + 0.8 * states + rng.normal(0, 0.35, n_total)
    motor_current = 10.5 + 0.9 * states + rng.normal(0, 0.22, n_total)

    start_time = pd.Timestamp("2026-01-01 00:00:00")
    ts = pd.date_range(start=start_time, periods=n_total, freq="h")

    state_name_map = {
        0: "normal_operation",
        1: "mild_wear",
        2: "critical_failure_risk",
    }
    state_name = [state_name_map[int(s)] for s in states]

    main_df = pd.DataFrame(
        {
            "timestamp": ts,
            "spindle_vibration_hz": spindle_vibration.round(4),
            "temperature_c": temperature.round(3),
            "motor_current_a": motor_current.round(3),
            "hidden_state_true": states,
            "state_name": state_name,
        }
    )

    # 附加 sheet：传感器说明与业务解释（给评委看）
    meta_df = pd.DataFrame(
        {
            "field": [
                "spindle_vibration_hz",
                "hidden_state_true",
                "state_0",
                "state_1",
                "state_2",
                "business_value",
            ],
            "description": [
                "Main spindle vibration frequency time series (Hz)",
                "Ground-truth hidden state label for offline validation",
                "Normal operation",
                "Mild wear",
                "Critical failure risk",
                "Use transition matrix to forecast entry into critical state and schedule maintenance before breakdown",
            ],
        }
    )

    return main_df, meta_df


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    xlsx_path = out_dir / "iiot_predictive_maintenance_demo.xlsx"
    csv_path = out_dir / "iiot_spindle_vibration_demo.csv"

    main_df, meta_df = build_dataset()

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        main_df.to_excel(writer, sheet_name="spindle_monitoring", index=False)
        meta_df.to_excel(writer, sheet_name="readme", index=False)

    # 给“仅选一列”的快速演示用
    main_df[["spindle_vibration_hz"]].to_csv(csv_path, index=False)

    print(f"Generated: {xlsx_path}")
    print(f"Generated: {csv_path}")
    print("Suggested front-end selection: sheet='spindle_monitoring', column='spindle_vibration_hz'")


if __name__ == "__main__":
    main()
