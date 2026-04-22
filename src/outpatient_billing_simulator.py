"""
门诊收费数据模拟器
生成门诊收费记录，用于挂床检测系统
同一患者在门诊的收费记录，用于检测"住院登记在院但医嘱全部在门诊"的挂床模式
"""

import pandas as pd
from datetime import datetime, timedelta
import random


def generate_outpatient_records(patients: list = None, normal_ratio: float = 0.7, seed: int = 42) -> pd.DataFrame:
    """
    生成门诊收费记录

    Args:
        patients: 患者ID列表（若为None则从住院登记数据推断）
        normal_ratio: 正常门诊比例（用于模拟挂床场景：正常患者大部分费用在住院期间产生）
        seed: 随机种子，确保可复现

    Returns:
        DataFrame 包含以下字段：
        - patient_id: 患者ID (P + 6位序号)
        - visit_date: 就诊日期
        - item_type: 项目类型 (检查/药品/治疗/手术/化验)
        - amount: 费用金额 (CNY)
        - department: 科室
    """
    random.seed(seed)

    item_types = ['检查', '药品', '治疗', '手术', '化验']
    departments = ['内科', '外科', '儿科', '妇产科', '骨科', '神经科', '心血管科', '肿瘤科', '门诊部']

    # 费用范围配置
    item_amount_ranges = {
        '检查': (50, 500),
        '药品': (20, 300),
        '治疗': (30, 400),
        '手术': (200, 2000),
        '化验': (30, 200)
    }

    records = []

    # 如果没有提供患者列表，使用默认的患者ID范围
    if patients is None:
        # 从住院登记中推断患者ID范围（与data_simulator保持一致）
        num_patients = 500
        patients = [f"P{i+1:06d}" for i in range(num_patients)]

    # 计算各类患者数量
    num_patients = len(patients)
    ghost_patient_count = int(num_patients * (1 - normal_ratio))  # 挂床嫌疑患者

    for idx, patient_id in enumerate(patients):
        # 判断是否为挂床嫌疑患者（使用固定模式确保可复现）
        is_ghost = idx >= int(num_patients * normal_ratio)

        if is_ghost:
            # 挂床嫌疑患者：门诊费用占比高
            # 生成5-15条门诊记录，模拟在门诊产生大量费用
            num_records = random.randint(5, 15)
            for _ in range(num_records):
                visit_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
                item_type = random.choice(item_types)
                amount_range = item_amount_ranges[item_type]
                amount = round(random.uniform(amount_range[0], amount_range[1]), 2)
                department = random.choice(departments)

                records.append({
                    'patient_id': patient_id,
                    'visit_date': visit_date.strftime('%Y-%m-%d'),
                    'item_type': item_type,
                    'amount': amount,
                    'department': department
                })
        else:
            # 正常患者：门诊费用较少
            # 生成0-3条门诊记录，主要用于常规检查
            num_records = random.randint(0, 3)
            for _ in range(num_records):
                visit_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
                item_type = random.choice(item_types)
                amount_range = item_amount_ranges[item_type]
                amount = round(random.uniform(amount_range[0], amount_range[1]), 2)
                department = random.choice(departments)

                records.append({
                    'patient_id': patient_id,
                    'visit_date': visit_date.strftime('%Y-%m-%d'),
                    'item_type': item_type,
                    'amount': amount,
                    'department': department
                })

    df = pd.DataFrame(records)

    # 确保日期格式正确
    df['visit_date'] = pd.to_datetime(df['visit_date'])

    return df


def save_outpatient_records(df: pd.DataFrame, output_path: str):
    """保存门诊收费记录到CSV"""
    df.to_csv(output_path, index=False, encoding='utf-8')


if __name__ == '__main__':
    # 生成门诊记录
    df = generate_outpatient_records(normal_ratio=0.7)

    # 保存到 data/outpatient_records.csv
    output_path = 'data/outpatient_records.csv'
    save_outpatient_records(df, output_path)

    print(f"已生成 {len(df)} 条门诊收费记录")
    print(f"保存到: {output_path}")

    # 显示前5条记录
    print("\n前5条记录:")
    print(df.head().to_string())

    # 统计信息
    print(f"\n统计信息:")
    print(f"- 患者总数: {df['patient_id'].nunique()}")
    print(f"- 总费用: {df['amount'].sum():.2f} CNY")
    print(f"- 平均费用: {df['amount'].mean():.2f} CNY")