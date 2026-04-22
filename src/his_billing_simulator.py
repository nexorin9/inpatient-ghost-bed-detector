"""
HIS计费数据模拟器
生成住院期间的费用明细，用于挂床检测系统的测试数据
"""

import pandas as pd
from datetime import datetime, timedelta
import random


def generate_billing_records(admission_records: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """
    生成HIS计费记录

    Args:
        admission_records: 住院登记记录 DataFrame
        seed: 随机种子，确保可复现

    Returns:
        DataFrame 包含以下字段：
        - patient_id: 患者ID
        - billing_date: 计费日期
        - item_type: 项目类型 (检查/药品/护理/手术/床位/化验/耗材)
        - amount: 费用金额
        - department: 执行科室
    """
    random.seed(seed)

    item_types = ['检查', '药品', '护理', '手术', '床位', '化验', '耗材']
    # 各类型费用的参考范围（min, max, weight）
    item_ranges = {
        '检查': (50, 800, 0.15),      # 检查费 50-800元，权重15%
        '药品': (20, 500, 0.25),      # 药品费 20-500元，权重25%
        '护理': (10, 100, 0.15),      # 护理费 10-100元，权重15%
        '手术': (200, 3000, 0.10),    # 手术费 200-3000元，权重10%
        '床位': (30, 150, 0.15),     # 床位费 30-150元/天，权重15%
        '化验': (20, 300, 0.15),      # 化验费 20-300元，权重15%
        '耗材': (10, 400, 0.05),      # 耗材费 10-400元，权重5%
    }

    records = []

    for _, admission in admission_records.iterrows():
        patient_id = admission['patient_id']
        admission_date = pd.to_datetime(admission['admission_date'])
        discharge_date = pd.to_datetime(admission['discharge_date'])
        department = admission['department']

        stay_days = (discharge_date - admission_date).days
        if stay_days < 1:
            stay_days = 1

        # 根据住院天数生成计费项目数量
        # 每天生成 3-8 个计费项目
        items_per_day = random.randint(3, 8)
        num_items = stay_days * items_per_day

        for _ in range(num_items):
            # 随机选择项目类型（加权随机）
            item_type = random.choices(
                list(item_ranges.keys()),
                weights=[item_ranges[t][2] for t in item_ranges.keys()]
            )[0]

            # 根据类型生成费用金额
            min_amt, max_amt, _ = item_ranges[item_type]
            amount = round(random.uniform(min_amt, max_amt), 2)

            # 随机生成计费日期（在住院期间）
            billing_offset = random.randint(0, stay_days - 1) if stay_days > 1 else 0
            billing_date = admission_date + timedelta(days=billing_offset)

            records.append({
                'patient_id': patient_id,
                'billing_date': billing_date.strftime('%Y-%m-%d'),
                'item_type': item_type,
                'amount': amount,
                'department': department
            })

    df = pd.DataFrame(records)
    return df


def save_billing_records(df: pd.DataFrame, output_path: str):
    """保存计费记录到CSV"""
    df.to_csv(output_path, index=False, encoding='utf-8')


if __name__ == '__main__':
    from data_simulator import generate_admission_records, save_admission_records

    # 先加载住院登记记录
    admission_path = 'data/admission_records.csv'
    try:
        admission_df = pd.read_csv(admission_path)
        print(f"已加载 {len(admission_df)} 条住院登记记录")
    except FileNotFoundError:
        # 如果不存在，先生成
        admission_df = generate_admission_records(num_records=500)
        save_admission_records(admission_df, admission_path)
        print(f"已生成并保存 {len(admission_df)} 条住院登记记录")

    # 生成计费记录
    billing_df = generate_billing_records(admission_df)

    # 保存到 data/his_billing_records.csv
    output_path = 'data/his_billing_records.csv'
    save_billing_records(billing_df, output_path)

    print(f"已生成 {len(billing_df)} 条HIS计费记录")
    print(f"保存到: {output_path}")

    # 显示统计信息
    print(f"\n费用统计:")
    print(f"  总费用: {billing_df['amount'].sum():.2f} 元")
    print(f"  平均费用: {billing_df['amount'].mean():.2f} 元")
    print(f"\n各类型费用分布:")
    for item_type in billing_df['item_type'].unique():
        type_total = billing_df[billing_df['item_type'] == item_type]['amount'].sum()
        type_count = len(billing_df[billing_df['item_type'] == item_type])
        print(f"  {item_type}: {type_count} 笔, 合计 {type_total:.2f} 元")

    # 显示前5条记录
    print("\n前5条记录:")
    print(billing_df.head().to_string())
