"""
医嘱记录数据模拟器
生成住院期间的医嘱明细，用于挂床检测系统
用于检测"住院登记后无任何实质检查记录"等挂床模式
"""

import pandas as pd
from datetime import datetime, timedelta
import random


def generate_order_records(admission_records: pd.DataFrame = None, order_rate: float = 0.7, seed: int = 42) -> pd.DataFrame:
    """
    生成住院期间医嘱记录

    Args:
        admission_records: 住院登记记录DataFrame（包含 patient_id, admission_date, discharge_date）
                           若为None则使用默认患者ID范围
        order_rate: 正常医嘱比例（用于模拟挂床场景：低医嘱率=挂床嫌疑）
                    order_rate=1.0 表示全部正常患者有足够医嘱
                    order_rate=0.3 表示70%的患者医嘱不足（挂床嫌疑）
        seed: 随机种子，确保可复现

    Returns:
        DataFrame 包含以下字段：
        - patient_id: 患者ID (P + 6位序号)
        - order_date: 医嘱日期
        - order_type: 医嘱类型 (药品/检查/手术/护理)
        - item_name: 医嘱项目名称
        - department: 执行科室
    """
    random.seed(seed)

    # 医嘱类型配置
    order_types = ['药品', '检查', '手术', '护理']

    # 各类型医嘱的子项目
    order_items = {
        '药品': ['头孢类抗生素', '布洛芬', '阿司匹林', '维生素C', '氯化钠注射液',
                '葡萄糖注射液', '奥美拉唑', '氨溴索', '甲硝唑', '地塞米松'],
        '检查': ['血常规', '尿常规', '生化全套', '凝血功能', '心电图',
                '胸片', '腹部B超', 'CT平扫', 'MRI检查', '超声心动图'],
        '手术': ['阑尾切除术', '胆囊切除术', '疝修补术', '骨折内固定术',
                '清创缝合术', '腹腔镜探查', '包皮环切术', '痔切除术'],
        '护理': ['一级护理', '二级护理', '三级护理', '特级护理',
                '术前准备', '术后护理', '管道护理', '伤口护理']
    }

    # 费用范围配置（用于后续验证）
    order_amount_ranges = {
        '药品': (20, 500),
        '检查': (50, 800),
        '手术': (500, 5000),
        '护理': (30, 200)
    }

    departments = ['内科', '外科', '儿科', '妇产科', '骨科', '神经科', '心血管科', '肿瘤科']

    records = []

    # 如果没有提供住院登记记录，使用默认的患者ID范围
    if admission_records is None:
        # 从住院登记中推断患者ID范围（与data_simulator保持一致）
        num_patients = 500
        patient_ids = [f"P{i+1:06d}" for i in range(num_patients)]
        # 创建模拟的住院登记数据框架
        admission_data = []
        for i, pid in enumerate(patient_ids):
            admission_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 300))
            stay_days = random.randint(1, 30)
            discharge_date = admission_date + timedelta(days=stay_days)
            admission_data.append({
                'patient_id': pid,
                'admission_date': admission_date,
                'discharge_date': discharge_date
            })
        admission_records = pd.DataFrame(admission_data)

    # 计算患者类别（基于住院天数和是否有分解住院）
    # 住院天数<3天: 短期住院（挂床嫌疑）
    # 住院天数>=3天但无实质检查: 无检查（挂床嫌疑）
    # 分解住院: 短期再次入院（挂床嫌疑）
    # 正常住院: 住院天数>=3天，有足够检查

    patient_profiles = {}  # patient_id -> profile type

    for _, row in admission_records.iterrows():
        patient_id = row['patient_id']
        admission_date = row['admission_date']
        discharge_date = row['discharge_date']

        # 转换为datetime（如果是字符串）
        if isinstance(admission_date, str):
            admission_date = pd.to_datetime(admission_date)
        if isinstance(discharge_date, str):
            discharge_date = pd.to_datetime(discharge_date)

        stay_days = (discharge_date - admission_date).days

        # 判断患者类型
        if stay_days < 3:
            profile = 'short_stay'
        else:
            profile = 'normal'

        # 记录患者档案
        if patient_id in patient_profiles:
            # 同一患者多次住院，保留最可疑的类型
            existing = patient_profiles[patient_id]
            if profile == 'short_stay' or existing == 'short_stay':
                patient_profiles[patient_id] = 'short_stay'
            else:
                patient_profiles[patient_id] = 'normal'
        else:
            patient_profiles[patient_id] = profile

    # 为每个患者生成医嘱记录
    for patient_id, profile in patient_profiles.items():
        # 获取该患者的住院记录
        patient_admissions = admission_records[admission_records['patient_id'] == patient_id]

        for _, admission in patient_admissions.iterrows():
            admission_date = admission['admission_date']
            discharge_date = admission['discharge_date']

            # 转换为datetime（如果是字符串）
            if isinstance(admission_date, str):
                admission_date = pd.to_datetime(admission_date)
            if isinstance(discharge_date, str):
                discharge_date = pd.to_datetime(discharge_date)

            stay_days = (discharge_date - admission_date).days

            if profile == 'short_stay':
                # 短期住院患者：生成少量医嘱（药品为主，检查很少）
                # 模拟挂床场景：住院天数很短，产生的医嘱很少
                num_orders = random.randint(1, 3)

                for _ in range(num_orders):
                    order_date = admission_date + timedelta(days=random.randint(0, max(0, stay_days - 1)))
                    order_type = random.choice(['药品', '药品', '护理'])  # 主要是药品和护理
                    item_name = random.choice(order_items[order_type])
                    department = random.choice(departments)

                    records.append({
                        'patient_id': patient_id,
                        'order_date': order_date.strftime('%Y-%m-%d'),
                        'order_type': order_type,
                        'item_name': item_name,
                        'department': department
                    })
            else:
                # 正常住院患者：根据住院天数生成足够医嘱
                # 每天1-4条医嘱，包含各类检查
                num_orders = random.randint(stay_days, stay_days * 4)

                for _ in range(num_orders):
                    order_date = admission_date + timedelta(days=random.randint(0, max(0, stay_days - 1)))
                    order_type = random.choice(order_types)
                    item_name = random.choice(order_items[order_type])
                    department = random.choice(departments)

                    records.append({
                        'patient_id': patient_id,
                        'order_date': order_date.strftime('%Y-%m-%d'),
                        'order_type': order_type,
                        'item_name': item_name,
                        'department': department
                    })

    df = pd.DataFrame(records)

    # 确保日期格式正确
    df['order_date'] = pd.to_datetime(df['order_date'])

    return df


def save_order_records(df: pd.DataFrame, output_path: str):
    """保存医嘱记录到CSV"""
    df.to_csv(output_path, index=False, encoding='utf-8')


def load_admission_records(csv_path: str) -> pd.DataFrame:
    """加载住院登记记录"""
    df = pd.read_csv(csv_path, parse_dates=['admission_date', 'discharge_date'])
    return df


if __name__ == '__main__':
    # 加载住院登记记录以获取正确的患者和时间范围
    admission_csv_path = 'data/admission_records.csv'

    try:
        admission_records = load_admission_records(admission_csv_path)
        print(f"已加载 {len(admission_records)} 条住院登记记录")
    except FileNotFoundError:
        print("住院登记记录不存在，使用默认配置生成医嘱记录")
        admission_records = None

    # 生成医嘱记录
    df = generate_order_records(admission_records=admission_records, order_rate=0.7)

    # 保存到 data/order_records.csv
    output_path = 'data/order_records.csv'
    save_order_records(df, output_path)

    print(f"已生成 {len(df)} 条医嘱记录")
    print(f"保存到: {output_path}")

    # 显示前5条记录
    print("\n前5条记录:")
    print(df.head().to_string())

    # 统计信息
    print(f"\n统计信息:")
    print(f"- 患者总数: {df['patient_id'].nunique()}")
    print(f"- 医嘱类型分布:")
    print(df['order_type'].value_counts().to_string())

    # 检查无医嘱患者（挂床嫌疑）
    all_patients = set()
    if admission_records is not None:
        all_patients = set(admission_records['patient_id'].unique())

    patients_with_orders = set(df['patient_id'].unique())
    patients_without_orders = all_patients - patients_with_orders

    print(f"- 有医嘱患者数: {len(patients_with_orders)}")
    print(f"- 无医嘱患者数: {len(patients_without_orders)}")
