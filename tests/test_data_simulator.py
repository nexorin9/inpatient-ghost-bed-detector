"""
数据模拟器单元测试
测试住院登记、计费、门诊、医嘱等数据模拟器的正确性
"""

import pytest
import pandas as pd
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_simulator import generate_admission_records, save_admission_records
from his_billing_simulator import generate_billing_records, save_billing_records
from outpatient_billing_simulator import generate_outpatient_records, save_outpatient_records
from order_simulator import generate_order_records, save_order_records


class TestAdmissionSimulator:
    """测试住院登记数据模拟器"""

    def test_discharge_date_after_admission_date(self):
        """测试：出院日期 >= 入院日期"""
        df = generate_admission_records(num_records=100, seed=42)

        for _, row in df.iterrows():
            admission = pd.to_datetime(row['admission_date'])
            discharge = pd.to_datetime(row['discharge_date'])
            assert discharge >= admission, \
                f"患者 {row['patient_id']}: 出院日期 {discharge} 早于入院日期 {admission}"

    def test_required_columns_present(self):
        """测试：必需字段存在"""
        df = generate_admission_records(num_records=50, seed=42)

        required_columns = ['patient_id', 'admission_date', 'discharge_date', 'bed_number', 'department']
        for col in required_columns:
            assert col in df.columns, f"缺少必需字段: {col}"

    def test_patient_id_format(self):
        """测试：患者ID格式正确（P + 6位序号）"""
        df = generate_admission_records(num_records=100, seed=42)

        for pid in df['patient_id']:
            assert pid.startswith('P'), f"患者ID {pid} 应以 P 开头"
            assert len(pid) == 7, f"患者ID {pid} 应为7位（P + 6位序号）"
            assert pid[1:].isdigit(), f"患者ID {pid} 第2-7位应为数字"

    def test_bed_number_format(self):
        """测试：床位号格式正确（楼-楼层房间，如 A-101）"""
        df = generate_admission_records(num_records=100, seed=42)

        for bed in df['bed_number']:
            parts = bed.split('-')
            assert len(parts) == 2, f"床位号 {bed} 格式错误，应为 楼-房间"
            assert parts[0] in ['A', 'B', 'C'], f"床位号 {bed} 楼号应为 A/B/C"
            assert len(parts[1]) == 4, f"床位号 {bed} 房间号应为4位数字"

    def test_department_valid(self):
        """测试：科室在有效列表中"""
        df = generate_admission_records(num_records=100, seed=42)
        valid_departments = ['内科', '外科', '儿科', '妇产科', '骨科', '神经科', '心血管科', '肿瘤科']

        for dept in df['department']:
            assert dept in valid_departments, f"科室 {dept} 不在有效列表中"

    def test_record_count(self):
        """测试：生成记录数量符合预期（含分解住院会有两条记录）"""
        # 正常记录70% + 短期10% + 无检查10% + 分解住院10%共两次 = 90% + 10%*2 = 100%
        # 分解住院的患者会产生2条记录
        df = generate_admission_records(num_records=100, seed=42)

        # 预期记录数约为 num_records * (0.7 + 0.1 + 0.1 + 0.1*2) = 100 * 1.0 = 100
        # 但由于是随机，可能略有偏差
        assert len(df) >= 95, f"记录数 {len(df)} 少于预期（可能分解住院逻辑有问题）"
        assert len(df) <= 110, f"记录数 {len(df)} 多于预期"

    def test_split_admission_within_7_days(self):
        """测试：分解住院的两次入院间隔<7天"""
        df = generate_admission_records(num_records=100, seed=42)

        # 找出有多次住院记录的患者
        patient_counts = df['patient_id'].value_counts()
        split_patients = patient_counts[patient_counts > 1].index

        for pid in split_patients:
            patient_records = df[df['patient_id'] == pid].sort_values('admission_date')
            if len(patient_records) == 2:
                first_discharge = pd.to_datetime(patient_records.iloc[0]['discharge_date'])
                second_admission = pd.to_datetime(patient_records.iloc[1]['admission_date'])
                interval = (second_admission - first_discharge).days
                assert 2 <= interval <= 6, \
                    f"患者 {pid} 分解住院间隔 {interval} 天，应在2-6天内"


class TestHISBillingSimulator:
    """测试HIS计费数据模拟器"""

    def test_billing_records_linked_to_admission(self):
        """测试：计费记录与住院登记关联"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        billing_df = generate_billing_records(admission_df, seed=42)

        # 所有计费记录的患者ID应在住院登记中
        admission_patients = set(admission_df['patient_id'])
        billing_patients = set(billing_df['patient_id'])

        assert billing_patients.issubset(admission_patients), \
            f"计费记录中有患者ID不在住院登记中: {billing_patients - admission_patients}"

    def test_billing_date_within_admission_period(self):
        """测试：计费日期在住院期间（需检查患者的所有住院记录，分解住院患者有多条）"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        billing_df = generate_billing_records(admission_df, seed=42)

        for _, billing in billing_df.iterrows():
            patient_id = billing['patient_id']
            billing_date = pd.to_datetime(billing['billing_date'])

            patient_admissions = admission_df[admission_df['patient_id'] == patient_id]
            if len(patient_admissions) > 0:
                # 检查计费日期是否在任一住院期间（适用于分解住院患者）
                found = False
                for _, admission in patient_admissions.iterrows():
                    admission_dt = pd.to_datetime(admission['admission_date'])
                    discharge_dt = pd.to_datetime(admission['discharge_date'])
                    if admission_dt <= billing_date <= discharge_dt:
                        found = True
                        break
                assert found, \
                    f"患者 {patient_id} 的计费日期 {billing_date} 不在任何住院期间 {[(str(a), str(d)) for a, d in zip(patient_admissions['admission_date'], patient_admissions['discharge_date'])]}"

    def test_billing_amount_positive(self):
        """测试：计费金额为正数"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        billing_df = generate_billing_records(admission_df, seed=42)

        assert (billing_df['amount'] > 0).all(), "存在计费金额小于等于0的记录"

    def test_billing_item_types(self):
        """测试：计费项目类型在有效列表中"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        billing_df = generate_billing_records(admission_df, seed=42)
        valid_types = ['检查', '药品', '护理', '手术', '床位', '化验', '耗材']

        for item_type in billing_df['item_type']:
            assert item_type in valid_types, f"计费项目类型 {item_type} 不在有效列表中"


class TestOutpatientBillingSimulator:
    """测试门诊收费数据模拟器"""

    def test_outpatient_patients_subset_of_admission(self):
        """测试：门诊记录与住院记录患者 ID 交叉"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        patients = admission_df['patient_id'].tolist()

        outpatient_df = generate_outpatient_records(patients=patients, normal_ratio=0.7, seed=42)

        # 门诊记录的患者ID应在住院登记患者列表中
        admission_patients = set(patients)
        outpatient_patients = set(outpatient_df['patient_id'])

        assert outpatient_patients.issubset(admission_patients), \
            f"门诊记录中有患者ID不在住院登记中: {outpatient_patients - admission_patients}"

    def test_outpatient_amount_positive(self):
        """测试：门诊收费金额为正数"""
        outpatient_df = generate_outpatient_records(normal_ratio=0.7, seed=42)

        assert (outpatient_df['amount'] > 0).all(), "存在门诊收费金额小于等于0的记录"

    def test_outpatient_item_types(self):
        """测试：门诊项目类型在有效列表中"""
        outpatient_df = generate_outpatient_records(normal_ratio=0.7, seed=42)
        valid_types = ['检查', '药品', '治疗', '手术', '化验']

        for item_type in outpatient_df['item_type']:
            assert item_type in valid_types, f"门诊项目类型 {item_type} 不在有效列表中"

    def test_ghost_patient_has_more_records(self):
        """测试：挂床嫌疑患者（normal_ratio外）有更多门诊记录"""
        admission_df = generate_admission_records(num_records=100, seed=42)
        patients = admission_df['patient_id'].tolist()

        normal_ratio = 0.7
        outpatient_df = generate_outpatient_records(patients=patients, normal_ratio=normal_ratio, seed=42)

        # 计算每个患者的门诊记录数
        patient_counts = outpatient_df.groupby('patient_id').size()

        # 按 patient_id 的索引判断是否为挂床嫌疑
        normal_count = int(len(patients) * normal_ratio)

        ghost_patient_ids = patients[normal_count:]
        normal_patient_ids = patients[:normal_count]

        ghost_avg = patient_counts[ghost_patient_ids].mean() if ghost_patient_ids else 0
        normal_avg = patient_counts[[p for p in normal_patient_ids if p in patient_counts.index]].mean() if normal_patient_ids else 0

        assert ghost_avg > normal_avg, \
            f"挂床嫌疑患者平均门诊记录数 {ghost_avg} 应多于正常患者 {normal_avg}"


class TestOrderSimulator:
    """测试医嘱记录数据模拟器"""

    def test_order_records_linked_to_admission(self):
        """测试：医嘱记录与住院登记关联"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        order_df = generate_order_records(admission_records=admission_df, order_rate=0.7, seed=42)

        # 医嘱记录的患者ID应在住院登记中
        admission_patients = set(admission_df['patient_id'])
        order_patients = set(order_df['patient_id'])

        assert order_patients.issubset(admission_patients), \
            f"医嘱记录中有患者ID不在住院登记中: {order_patients - admission_patients}"

    def test_order_date_within_admission_period(self):
        """测试：医嘱日期在住院期间（需检查患者的所有住院记录，分解住院患者有多条）"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        order_df = generate_order_records(admission_records=admission_df, order_rate=0.7, seed=42)

        for _, order in order_df.iterrows():
            patient_id = order['patient_id']
            order_date = pd.to_datetime(order['order_date'])

            patient_admissions = admission_df[admission_df['patient_id'] == patient_id]
            if len(patient_admissions) > 0:
                # 检查医嘱日期是否在任一住院期间（适用于分解住院患者）
                found = False
                for _, admission in patient_admissions.iterrows():
                    admission_dt = pd.to_datetime(admission['admission_date'])
                    discharge_dt = pd.to_datetime(admission['discharge_date'])
                    if admission_dt <= order_date <= discharge_dt:
                        found = True
                        break
                assert found, \
                    f"患者 {patient_id} 的医嘱日期 {order_date} 不在任何住院期间 {[(str(a), str(d)) for a, d in zip(patient_admissions['admission_date'], patient_admissions['discharge_date'])]}"

    def test_order_types_valid(self):
        """测试：医嘱类型在有效列表中"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        order_df = generate_order_records(admission_records=admission_df, order_rate=0.7, seed=42)
        valid_types = ['药品', '检查', '手术', '护理']

        for order_type in order_df['order_type']:
            assert order_type in valid_types, f"医嘱类型 {order_type} 不在有效列表中"

    def test_short_stay_has_few_orders(self):
        """测试：短期住院患者医嘱较少"""
        admission_df = generate_admission_records(num_records=100, seed=42)
        order_df = generate_order_records(admission_records=admission_df, order_rate=0.7, seed=42)

        # 找出短期住院患者（住院天数<3）
        short_stay_patients = []
        for _, row in admission_df.iterrows():
            admission = pd.to_datetime(row['admission_date'])
            discharge = pd.to_datetime(row['discharge_date'])
            if (discharge - admission).days < 3:
                short_stay_patients.append(row['patient_id'])

        # 统计短期住院患者的医嘱数
        short_stay_orders = order_df[order_df['patient_id'].isin(short_stay_patients)]
        avg_short_stay_orders = short_stay_orders.groupby('patient_id').size().mean()

        # 短期住院患者平均医嘱应少于正常患者
        normal_patients = [p for p in admission_df['patient_id'] if p not in short_stay_patients]
        normal_orders = order_df[order_df['patient_id'].isin(normal_patients)]
        avg_normal_orders = normal_orders.groupby('patient_id').size().mean()

        assert avg_short_stay_orders < avg_normal_orders, \
            f"短期住院患者平均医嘱数 {avg_short_stay_orders} 应少于正常患者 {avg_normal_orders}"


class TestDataCrossValidation:
    """测试数据交叉验证"""

    def test_all_data_sources_share_patient_ids(self):
        """测试：所有数据源共享的患者ID一致"""
        admission_df = generate_admission_records(num_records=50, seed=42)
        billing_df = generate_billing_records(admission_df, seed=42)
        outpatient_df = generate_outpatient_records(patients=admission_df['patient_id'].tolist(), normal_ratio=0.7, seed=42)
        order_df = generate_order_records(admission_records=admission_df, order_rate=0.7, seed=42)

        admission_patients = set(admission_df['patient_id'])
        billing_patients = set(billing_df['patient_id'])
        outpatient_patients = set(outpatient_df['patient_id'])
        order_patients = set(order_df['patient_id'])

        # 计费、门诊、医嘱的患者ID都应是住院登记患者的子集
        assert billing_patients.issubset(admission_patients), "计费记录患者ID不在住院登记中"
        assert outpatient_patients.issubset(admission_patients), "门诊记录患者ID不在住院登记中"
        assert order_patients.issubset(admission_patients), "医嘱记录患者ID不在住院登记中"

    def test_no_duplicate_records(self):
        """测试：住院登记中同一患者同一日期只有一条记录"""
        admission_df = generate_admission_records(num_records=100, seed=42)

        for patient_id in admission_df['patient_id'].unique():
            patient_records = admission_df[admission_df['patient_id'] == patient_id]
            dates = patient_records['admission_date'].tolist()
            assert len(dates) == len(set(dates)), \
                f"患者 {patient_id} 有重复的入院日期: {dates}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])