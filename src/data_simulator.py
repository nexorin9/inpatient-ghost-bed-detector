"""
住院登记数据模拟器
生成住院患者登记记录，用于挂床检测系统的测试数据
"""

import pandas as pd
from datetime import datetime, timedelta
import random


def generate_admission_records(num_records: int = 500, seed: int = 42) -> pd.DataFrame:
    """
    生成住院登记记录

    Args:
        num_records: 生成的记录数量
        seed: 随机种子，确保可复现

    Returns:
        DataFrame 包含以下字段：
        - patient_id: 患者ID (P + 6位序号)
        - admission_date: 入院日期
        - discharge_date: 出院日期
        - bed_number: 床位号 (如 A-101, B-205)
        - department: 科室 (如 内科, 外科, 儿科)
    """
    random.seed(seed)

    departments = ['内科', '外科', '儿科', '妇产科', '骨科', '神经科', '心血管科', '肿瘤科']
    buildings = ['A', 'B', 'C']

    records = []

    # 生成正常住院记录（住院天数1-30天）
    normal_count = int(num_records * 0.7)  # 70%正常
    for i in range(normal_count):
        patient_id = f"P{i+1:06d}"
        admission_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
        stay_days = random.randint(1, 30)
        discharge_date = admission_date + timedelta(days=stay_days)

        building = random.choice(buildings)
        floor = random.randint(1, 10)
        room = random.randint(1, 50)
        bed_number = f"{building}-{floor:02d}{room:02d}"

        department = random.choice(departments)

        records.append({
            'patient_id': patient_id,
            'admission_date': admission_date.strftime('%Y-%m-%d'),
            'discharge_date': discharge_date.strftime('%Y-%m-%d'),
            'bed_number': bed_number,
            'department': department
        })

    # 生成短期住院高费用记录（挂床嫌疑模式1：住院天数<结算费用覆盖时间）
    short_stay_count = int(num_records * 0.1)  # 10%短期住院
    for i in range(short_stay_count):
        patient_id = f"P{normal_count + i + 1:06d}"
        admission_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
        stay_days = random.randint(1, 3)  # 1-3天短期住院
        discharge_date = admission_date + timedelta(days=stay_days)

        building = random.choice(buildings)
        floor = random.randint(1, 10)
        room = random.randint(1, 50)
        bed_number = f"{building}-{floor:02d}{room:02d}"

        department = random.choice(departments)

        records.append({
            'patient_id': patient_id,
            'admission_date': admission_date.strftime('%Y-%m-%d'),
            'discharge_date': discharge_date.strftime('%Y-%m-%d'),
            'bed_number': bed_number,
            'department': department
        })

    # 生成无实质检查的住院记录（挂床嫌疑模式3）
    no_exam_count = int(num_records * 0.1)  # 10%无检查
    for i in range(no_exam_count):
        patient_id = f"P{normal_count + short_stay_count + i + 1:06d}"
        admission_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
        stay_days = random.randint(3, 15)  # 住院3天以上但无检查
        discharge_date = admission_date + timedelta(days=stay_days)

        building = random.choice(buildings)
        floor = random.randint(1, 10)
        room = random.randint(1, 50)
        bed_number = f"{building}-{floor:02d}{room:02d}"

        department = random.choice(departments)

        records.append({
            'patient_id': patient_id,
            'admission_date': admission_date.strftime('%Y-%m-%d'),
            'discharge_date': discharge_date.strftime('%Y-%m-%d'),
            'bed_number': bed_number,
            'department': department
        })

    # 生成分解住院记录（挂床嫌疑模式4：短期再次入院）
    split_count = int(num_records * 0.1)  # 10%分解住院
    for i in range(split_count):
        patient_id = f"P{normal_count + short_stay_count + no_exam_count + i + 1:06d}"
        admission_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
        first_stay_days = random.randint(1, 3)
        first_discharge = admission_date + timedelta(days=first_stay_days)

        # 7天内再次入院
        re_admission_days = random.randint(2, 6)
        second_admission = first_discharge + timedelta(days=re_admission_days)
        second_stay_days = random.randint(1, 5)
        second_discharge = second_admission + timedelta(days=second_stay_days)

        building = random.choice(buildings)
        floor = random.randint(1, 10)
        room = random.randint(1, 50)
        bed_number = f"{building}-{floor:02d}{room:02d}"

        department = random.choice(departments)

        # 同一患者两次住院记录
        records.append({
            'patient_id': patient_id,
            'admission_date': admission_date.strftime('%Y-%m-%d'),
            'discharge_date': first_discharge.strftime('%Y-%m-%d'),
            'bed_number': bed_number,
            'department': department
        })
        records.append({
            'patient_id': patient_id,
            'admission_date': second_admission.strftime('%Y-%m-%d'),
            'discharge_date': second_discharge.strftime('%Y-%m-%d'),
            'bed_number': bed_number,
            'department': department
        })

    df = pd.DataFrame(records)

    # 确保出院日期 >= 入院日期
    df['admission_date'] = pd.to_datetime(df['admission_date'])
    df['discharge_date'] = pd.to_datetime(df['discharge_date'])

    # 过滤不合规记录（理论上不应该有，但以防万一）
    df = df[df['discharge_date'] >= df['admission_date']]

    return df


def save_admission_records(df: pd.DataFrame, output_path: str):
    """保存住院登记记录到CSV"""
    df.to_csv(output_path, index=False, encoding='utf-8')


if __name__ == '__main__':
    # 生成500条记录
    df = generate_admission_records(num_records=500)

    # 保存到 data/admission_records.csv
    output_path = 'data/admission_records.csv'
    save_admission_records(df, output_path)

    print(f"已生成 {len(df)} 条住院登记记录")
    print(f"保存到: {output_path}")

    # 显示前5条记录
    print("\n前5条记录:")
    print(df.head().to_string())