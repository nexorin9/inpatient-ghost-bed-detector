"""
证据链生成器单元测试
测试证据评分逻辑和多违规叠加
"""

import pytest
import pandas as pd
import sys
import os
from datetime import datetime, timedelta

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from evidence_generator import EvidenceGenerator


class TestSingleViolationEvidence:
    """测试单一违规模式的证据评分"""

    def test_short_stay_high_billing_evidence(self):
        """测试：住院天数极短的证据评分"""
        generator = EvidenceGenerator()

        violation_record = {
            'patient_id': 'P000001',
            'stay_days': 2,
            'total_billing': 6000.0,
            'admission_date': datetime(2024, 1, 1),
            'discharge_date': datetime(2024, 1, 3)
        }

        result = generator.generate_evidence(violation_record, 'short_stay_high_billing')

        assert result['patient_id'] == 'P000001'
        assert result['evidence_score'] == 30  # 住院天数<3天 +30
        assert result['risk_level'] == '低'
        assert len(result['evidence_details']) > 0

    def test_short_stay_normal_billing_not_scored(self):
        """测试：住院天数正常不加分"""
        generator = EvidenceGenerator()

        violation_record = {
            'patient_id': 'P000001',
            'stay_days': 5,
            'total_billing': 3000.0,
            'admission_date': datetime(2024, 1, 1),
            'discharge_date': datetime(2024, 1, 6)
        }

        result = generator.generate_evidence(violation_record, 'short_stay_high_billing')

        # stay_days=5 不<3，所以不加 SHORT_STAY 分
        # 但有费用信息作为上下文
        assert result['evidence_score'] == 0
        assert result['risk_level'] == '低'

    def test_high_outpatient_ratio_evidence(self):
        """测试：门诊比例极高的证据评分"""
        generator = EvidenceGenerator()

        violation_record = {
            'patient_id': 'P000001',
            'outpatient_ratio': 0.9,
            'outpatient_total': 9000,
            'inpatient_total': 1000,
            'inpatient_days': 5
        }

        result = generator.generate_evidence(violation_record, 'inpatient_outpatient_mismatch')

        assert result['patient_id'] == 'P000001'
        assert result['evidence_score'] == 30  # 门诊占比>80% +30
        assert result['risk_level'] == '低'

    def test_no_substantial_exams_evidence(self):
        """测试：无实质检查的证据评分"""
        generator = EvidenceGenerator()

        violation_record = {
            'patient_id': 'P000001',
            'stay_days': 5,
            'order_count': 0,
            'substantial_exam_count': 0,
            'admission_date': datetime(2024, 1, 1),
            'discharge_date': datetime(2024, 1, 6)
        }

        result = generator.generate_evidence(violation_record, 'no_substantial_exams')

        assert result['patient_id'] == 'P000001'
        assert result['evidence_score'] == 40  # 无实质检查 +40
        assert result['risk_level'] == '低'  # 40分属于低风险

    def test_split_admission_evidence(self):
        """测试：分解住院的证据评分"""
        generator = EvidenceGenerator()

        violation_record = {
            'patient_id': 'P000001',
            'interval_days': 3,
            'first_admission_date': datetime(2024, 1, 1),
            'first_discharge_date': datetime(2024, 1, 5),
            'second_admission_date': datetime(2024, 1, 8)
        }

        result = generator.generate_evidence(violation_record, 'split_admission')

        assert result['patient_id'] == 'P000001'
        assert result['evidence_score'] == 20  # 分解住院 +20
        assert result['risk_level'] == '低'


class TestMultipleViolationEvidence:
    """测试多种违规模式叠加的证据评分"""

    def test_multiple_violations_add_score(self):
        """测试：多违规叠加增加评分"""
        generator = EvidenceGenerator()

        # 模拟多违规：短期住院 + 高门诊占比
        violations = {
            'short_stay_high_billing': pd.DataFrame([{
                'patient_id': 'P000001',
                'stay_days': 2,
                'total_billing': 6000.0,
                'admission_date': datetime(2024, 1, 1),
                'discharge_date': datetime(2024, 1, 3)
            }]),
            'inpatient_outpatient_mismatch': pd.DataFrame([{
                'patient_id': 'P000001',
                'outpatient_ratio': 0.9,
                'outpatient_total': 9000,
                'inpatient_total': 1000,
                'inpatient_days': 2
            }])
        }

        results = generator.generate_evidence_batch(violations)

        assert len(results) == 1
        assert results[0]['patient_id'] == 'P000001'
        # 短期住院 +30，高门诊占比 +30，多违规叠加 +100 = 160，但上限100
        assert results[0]['evidence_score'] == 100
        assert results[0]['risk_level'] == '高'

    def test_multiple_violations_tracked(self):
        """测试：多违规患者的违规类型被正确记录"""
        generator = EvidenceGenerator()

        violations = {
            'short_stay_high_billing': pd.DataFrame([{
                'patient_id': 'P000001',
                'stay_days': 2,
                'total_billing': 6000.0
            }]),
            'split_admission': pd.DataFrame([{
                'patient_id': 'P000001',
                'interval_days': 3
            }])
        }

        results = generator.generate_evidence_batch(violations)

        assert results[0]['violation_count'] == 2
        assert 'short_stay_high_billing' in results[0]['violation_types']
        assert 'split_admission' in results[0]['violation_types']


class TestEvidenceScoreBoundary:
    """测试证据评分边界情况"""

    def test_max_score_capped_at_100(self):
        """测试：证据评分上限100"""
        generator = EvidenceGenerator()

        # 创建一个有多重违规的患者，应该达到或接近100分
        violations = {
            'short_stay_high_billing': pd.DataFrame([{
                'patient_id': 'P000001',
                'stay_days': 1,  # +30
                'total_billing': 10000.0
            }]),
            'inpatient_outpatient_mismatch': pd.DataFrame([{
                'patient_id': 'P000001',
                'outpatient_ratio': 0.95,  # +30
                'outpatient_total': 9500,
                'inpatient_total': 500,
                'inpatient_days': 1
            }]),
            'no_substantial_exams': pd.DataFrame([{
                'patient_id': 'P000001',
                'stay_days': 5,  # +40
                'order_count': 0,
                'substantial_exam_count': 0
            }]),
            'split_admission': pd.DataFrame([{
                'patient_id': 'P000001',
                'interval_days': 2  # +20
            }])
        }

        results = generator.generate_evidence_batch(violations)

        # 基础分 max(30, 30, 40, 20) = 40，多违规叠加 +100 = 140，上限100
        assert results[0]['evidence_score'] == 100
        assert results[0]['risk_level'] == '高'

    def test_single_low_violation(self):
        """测试：单一低风险违规"""
        generator = EvidenceGenerator()

        violations = {
            'split_admission': pd.DataFrame([{
                'patient_id': 'P000001',
                'interval_days': 5  # +20
            }])
        }

        results = generator.generate_evidence_batch(violations)

        assert results[0]['evidence_score'] == 20
        assert results[0]['risk_level'] == '低'


class TestRiskLevel:
    """测试风险等级计算"""

    def test_risk_level_high(self):
        """测试：高风险等级（>=80）"""
        generator = EvidenceGenerator()
        assert generator._calculate_risk_level(80) == '高'
        assert generator._calculate_risk_level(100) == '高'

    def test_risk_level_medium(self):
        """测试：中风险等级（50-79）"""
        generator = EvidenceGenerator()
        assert generator._calculate_risk_level(50) == '中'
        assert generator._calculate_risk_level(79) == '中'

    def test_risk_level_low(self):
        """测试：低风险等级（<50）"""
        generator = EvidenceGenerator()
        assert generator._calculate_risk_level(49) == '低'
        assert generator._calculate_risk_level(0) == '低'


class TestSummaryStats:
    """测试汇总统计"""

    def test_summary_stats_empty(self):
        """测试：空报告列表的统计"""
        generator = EvidenceGenerator()
        stats = generator.get_summary_stats([])

        assert stats['total_patients'] == 0
        assert stats['high_risk_count'] == 0
        assert stats['medium_risk_count'] == 0
        assert stats['low_risk_count'] == 0

    def test_summary_stats_calculation(self):
        """测试：统计计算正确性"""
        generator = EvidenceGenerator()

        reports = [
            {'patient_id': 'P001', 'evidence_score': 90, 'risk_level': '高'},
            {'patient_id': 'P002', 'evidence_score': 60, 'risk_level': '中'},
            {'patient_id': 'P003', 'evidence_score': 30, 'risk_level': '低'},
            {'patient_id': 'P004', 'evidence_score': 85, 'risk_level': '高'}
        ]

        stats = generator.get_summary_stats(reports)

        assert stats['total_patients'] == 4
        assert stats['high_risk_count'] == 2
        assert stats['medium_risk_count'] == 1
        assert stats['low_risk_count'] == 1
        assert stats['avg_evidence_score'] == 66.25
        assert stats['max_evidence_score'] == 90
        assert stats['min_evidence_score'] == 30


if __name__ == '__main__':
    pytest.main([__file__, '-v'])