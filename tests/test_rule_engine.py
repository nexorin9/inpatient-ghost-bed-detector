"""
规则引擎单元测试
测试四种挂床骗保模式检测的正确性
"""

import pytest
import pandas as pd
import sys
import os
from datetime import datetime, timedelta

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from rule_engine import RuleEngine
from data_adapter import DataAdapter


class MockDataAdapter:
    """模拟 DataAdapter 用于测试"""

    def __init__(self, admission_df, billing_df=None, outpatient_df=None, order_df=None):
        self._admission_df = admission_df
        self._billing_df = billing_df if billing_df is not None else pd.DataFrame()
        self._outpatient_df = outpatient_df if outpatient_df is not None else pd.DataFrame()
        self._order_df = order_df if order_df is not None else pd.DataFrame()

    def get_all_patients(self):
        return self._admission_df['patient_id'].unique().tolist()

    def get_patient_admissions(self, patient_id):
        return self._admission_df[self._admission_df['patient_id'] == patient_id]

    def align_time_windows(self, patient_id):
        billing = self._billing_df if not self._billing_df.empty else pd.DataFrame(columns=['patient_id', 'billing_date', 'item_type', 'amount', 'department'])
        outpatient = self._outpatient_df if not self._outpatient_df.empty else pd.DataFrame(columns=['patient_id', 'visit_date', 'item_type', 'amount'])
        orders = self._order_df if not self._order_df.empty else pd.DataFrame(columns=['patient_id', 'order_date', 'order_type', 'item_name', 'department'])
        return {
            'inpatient_billing': billing[billing['patient_id'] == patient_id] if 'patient_id' in billing.columns else billing,
            'outpatient': outpatient[outpatient['patient_id'] == patient_id] if 'patient_id' in outpatient.columns else outpatient,
            'orders': orders[orders['patient_id'] == patient_id] if 'patient_id' in orders.columns else orders
        }


class TestShortStayHighBilling:
    """测试挂床模式1：住院天数与结算费用不匹配"""

    def test_detect_short_stay_high_billing(self):
        """测试：住院天数<3天但费用>5000元的记录被检测"""
        # 创建测试数据：1个短期住院高费用患者，1个正常患者
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001', 'P000002'],
            'admission_date': [base_date, base_date],
            'discharge_date': [base_date + timedelta(days=2), base_date + timedelta(days=10)],
            'bed_number': ['A-0101', 'A-0102'],
            'department': ['内科', '内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 高费用患者：2天住院，6000元费用
        # 正常患者：10天住院，8000元费用
        billing_data = {
            'patient_id': ['P000001', 'P000001', 'P000002'] * 3,
            'billing_date': [base_date + timedelta(days=i // 3) for i in range(9)],
            'item_type': ['检查', '药品', '床位'] * 3,
            'amount': [2000, 3000, 500] + [2000, 3000, 500] + [1500, 2500, 1000],
            'department': ['内科'] * 9
        }
        billing_df = pd.DataFrame(billing_data)

        adapter = MockDataAdapter(admission_df, billing_df)
        engine = RuleEngine(adapter)

        results = engine.detect_short_stay_high_billing(min_stay_days=3, min_billing_threshold=5000)

        assert len(results) == 1, f"应检测到1条违规，实际检测到 {len(results)} 条"
        assert results.iloc[0]['patient_id'] == 'P000001'
        assert results.iloc[0]['stay_days'] == 2

    def test_normal_patient_not_flagged(self):
        """测试：正常住院患者不会被标记"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=10)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 10天住院，4000元费用（低于阈值）
        billing_data = {
            'patient_id': ['P000001'] * 5,
            'billing_date': [base_date + timedelta(days=i) for i in range(5)],
            'item_type': ['床位'] * 5,
            'amount': [800] * 5,
            'department': ['内科'] * 5
        }
        billing_df = pd.DataFrame(billing_data)

        adapter = MockDataAdapter(admission_df, billing_df)
        engine = RuleEngine(adapter)

        results = engine.detect_short_stay_high_billing(min_stay_days=3, min_billing_threshold=5000)

        assert len(results) == 0, "正常患者不应被标记"


class TestInpatientOutpatientMismatch:
    """测试挂床模式2：在院但医嘱全在门诊"""

    def test_inpatient_outpatient_mismatch(self):
        """测试：门诊费用占比>80%的患者被检测"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=5)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 住院期间几乎无住院费用，门诊费用占比90%
        billing_df = pd.DataFrame({
            'patient_id': ['P000001'],
            'billing_date': [base_date + timedelta(days=2)],
            'item_type': ['床位'],
            'amount': [500],  # 住院费用仅500
            'department': ['内科']
        })

        outpatient_df = pd.DataFrame({
            'patient_id': ['P000001'] * 9,
            'visit_date': [base_date + timedelta(days=i) for i in range(9)],
            'item_type': ['检查'] * 9,
            'amount': [500] * 9  # 门诊费用4500，占比90%
        })

        adapter = MockDataAdapter(admission_df, billing_df, outpatient_df)
        engine = RuleEngine(adapter)

        results = engine.detect_inpatient_outpatient_mismatch(outpatient_ratio_threshold=0.8)

        assert len(results) == 1, f"应检测到1条违规，实际检测到 {len(results)} 条"
        assert results.iloc[0]['outpatient_ratio'] > 0.8

    def test_normal_outpatient_ratio_not_flagged(self):
        """测试：门诊费用占比正常的患者不被标记"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=5)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 住院费用和门诊费用各占50%
        billing_df = pd.DataFrame({
            'patient_id': ['P000001'] * 5,
            'billing_date': [base_date + timedelta(days=i) for i in range(5)],
            'item_type': ['床位'] * 5,
            'amount': [1000] * 5,  # 住院费用5000
            'department': ['内科'] * 5
        })

        outpatient_df = pd.DataFrame({
            'patient_id': ['P000001'] * 5,
            'visit_date': [base_date + timedelta(days=i) for i in range(5)],
            'item_type': ['检查'] * 5,
            'amount': [1000] * 5  # 门诊费用5000
        })

        adapter = MockDataAdapter(admission_df, billing_df, outpatient_df)
        engine = RuleEngine(adapter)

        results = engine.detect_inpatient_outpatient_mismatch(outpatient_ratio_threshold=0.8)

        assert len(results) == 0, "门诊占比50%不应被标记"


class TestNoSubstantialExams:
    """测试挂床模式3：无实质检查记录"""

    def test_no_substantial_exams(self):
        """测试：住院>=3天但无实质检查的患者被检测"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=5)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 只有护理医嘱，没有检查/检验/手术
        order_df = pd.DataFrame({
            'patient_id': ['P000001'] * 3,
            'order_date': [base_date + timedelta(days=i) for i in range(3)],
            'order_type': ['护理', '护理', '护理'],
            'item_name': ['基础护理', '输液', '测体温'],
            'department': ['内科'] * 3
        })

        adapter = MockDataAdapter(admission_df, order_df=order_df)
        engine = RuleEngine(adapter)

        results = engine.detect_no_substantial_exams(min_stay_days=3)

        assert len(results) == 1, f"应检测到1条违规，实际检测到 {len(results)} 条"

    def test_with_substantial_exams_not_flagged(self):
        """测试：有实质检查的患者不被标记"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=5)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        }
        admission_df = pd.DataFrame(admission_data)

        # 有检查医嘱
        order_df = pd.DataFrame({
            'patient_id': ['P000001'] * 2,
            'order_date': [base_date + timedelta(days=1), base_date + timedelta(days=3)],
            'order_type': ['检查', '手术'],
            'item_name': ['CT检查', '小手术'],
            'department': ['内科'] * 2
        })

        adapter = MockDataAdapter(admission_df, order_df=order_df)
        engine = RuleEngine(adapter)

        results = engine.detect_no_substantial_exams(min_stay_days=3)

        assert len(results) == 0, "有实质检查的患者不应被标记"


class TestSplitAdmission:
    """测试挂床模式4：分解住院"""

    def test_split_admission_detected(self):
        """测试：出院后7天内再次入院的患者被检测"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001', 'P000001'],
            'admission_date': [base_date, base_date + timedelta(days=5)],
            'discharge_date': [base_date + timedelta(days=3), base_date + timedelta(days=10)],
            'bed_number': ['A-0101', 'A-0102'],
            'department': ['内科', '内科']
        }
        admission_df = pd.DataFrame(admission_data)

        adapter = MockDataAdapter(admission_df)
        engine = RuleEngine(adapter)

        results = engine.detect_split_admission(split_days_threshold=7)

        assert len(results) == 1, f"应检测到1条违规，实际检测到 {len(results)} 条"
        assert results.iloc[0]['interval_days'] == 2  # 1月5日 - 1月3日 = 2天

    def test_normal_readmission_not_flagged(self):
        """测试：正常间隔再次入院不被标记"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001', 'P000001'],
            'admission_date': [base_date, base_date + timedelta(days=15)],
            'discharge_date': [base_date + timedelta(days=3), base_date + timedelta(days=25)],
            'bed_number': ['A-0101', 'A-0102'],
            'department': ['内科', '内科']
        }
        admission_df = pd.DataFrame(admission_data)

        adapter = MockDataAdapter(admission_df)
        engine = RuleEngine(adapter)

        results = engine.detect_split_admission(split_days_threshold=7)

        assert len(results) == 0, "间隔15天再次入院不应被标记"

    def test_same_day_readmission(self):
        """测试：当天再次入院（间隔0天）被检测"""
        base_date = datetime(2024, 1, 1)
        admission_data = {
            'patient_id': ['P000001', 'P000001'],
            'admission_date': [base_date, base_date],
            'discharge_date': [base_date - timedelta(days=1), base_date + timedelta(days=3)],  # 第一条是前一天出院（模拟数据）
            'bed_number': ['A-0101', 'A-0102'],
            'department': ['内科', '内科']
        }
        admission_df = pd.DataFrame(admission_data)

        adapter = MockDataAdapter(admission_df)
        engine = RuleEngine(adapter)

        results = engine.detect_split_admission(split_days_threshold=7)

        # 间隔0天 < 7天，应被检测
        assert len(results) == 1, f"应检测到1条违规，实际检测到 {len(results)} 条"
        assert results.iloc[0]['interval_days'] == 1


class TestRuleEngineConfig:
    """测试规则引擎配置"""

    def test_default_config(self):
        """测试：默认配置"""
        base_date = datetime(2024, 1, 1)
        admission_df = pd.DataFrame({
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=5)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        })

        adapter = MockDataAdapter(admission_df)
        engine = RuleEngine(adapter)

        assert engine.config['short_stay_high_billing']['enabled'] == True
        assert engine.config['short_stay_high_billing']['min_stay_days'] == 3
        assert engine.config['short_stay_high_billing']['min_billing_threshold'] == 5000.0

    def test_disabled_rule(self):
        """测试：禁用的规则不返回结果"""
        base_date = datetime(2024, 1, 1)
        admission_df = pd.DataFrame({
            'patient_id': ['P000001'],
            'admission_date': [base_date],
            'discharge_date': [base_date + timedelta(days=2)],
            'bed_number': ['A-0101'],
            'department': ['内科']
        })
        billing_df = pd.DataFrame({
            'patient_id': ['P000001'] * 3,
            'billing_date': [base_date + timedelta(days=i) for i in range(3)],
            'item_type': ['检查'] * 3,
            'amount': [3000] * 3,
            'department': ['内科'] * 3
        })

        adapter = MockDataAdapter(admission_df, billing_df)
        engine = RuleEngine(adapter)

        # 手动禁用 short_stay_high_billing 规则
        engine.config['short_stay_high_billing']['enabled'] = False

        results = engine.detect_all()

        assert results['short_stay_high_billing'].empty


if __name__ == '__main__':
    pytest.main([__file__, '-v'])