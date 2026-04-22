"""
证据链生成器 - 挂床骗保检测
为每条违规记录生成量化证据强度评分（0-100）
"""

import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime


class EvidenceGenerator:
    """
    证据链生成器：为违规记录生成量化证据强度评分
    证据强度评分规则：
    - 同时满足多种违规模式+100
    - 住院天数极短（<3天）+30
    - 无任何检查+40
    - 门诊比例极高（>90%）+30
    - 分解住院（间隔<7天）+20
    """

    # 证据评分阈值常量
    SHORT_STAY_THRESHOLD = 3  # 住院天数极短阈值
    VERY_SHORT_STAY_DAYS = 3  # 住院天数<3天视为极短
    HIGH_OUTPATIENT_RATIO = 0.9  # 门诊比例>90%视为极高
    VERY_HIGH_OUTPATIENT_RATIO = 0.8  # 门诊比例>80%
    SPLIT_ADMISSION_THRESHOLD = 7  # 分解住院阈值（天）
    NO_EXAM_THRESHOLD = 3  # 无检查记录时的住院天数阈值

    # 证据分值常量
    SCORE_MULTIPLE_VIOLATIONS = 100  # 多违规叠加
    SCORE_SHORT_STAY = 30  # 住院天数极短
    SCORE_NO_EXAM = 40  # 无任何检查
    SCORE_HIGH_OUTPATIENT = 30  # 门诊比例极高
    SCORE_SPLIT_ADMISSION = 20  # 分解住院

    def __init__(self, data_adapter=None):
        """
        初始化证据链生成器

        Args:
            data_adapter: DataAdapter 实例（可选，用于获取额外上下文信息）
        """
        self.data_adapter = data_adapter

    def generate_evidence(self, violation_record: Dict[str, Any], violation_type: str) -> Dict[str, Any]:
        """
        为单条违规记录生成证据链

        Args:
            violation_record: 违规记录字典
            violation_type: 违规类型（short_stay_high_billing/inpatient_outpatient_mismatch/no_substantial_exams/split_admission）

        Returns:
            证据链报告（含 patient_id、violation_types、evidence_score、evidence_details）
        """
        evidence_score = 0
        evidence_details = []
        violation_types = [violation_type]

        # 提取基础信息
        patient_id = violation_record.get('patient_id', 'UNKNOWN')
        admission_date = violation_record.get('admission_date')
        discharge_date = violation_record.get('discharge_date')

        # 证据1：住院天数极短
        if violation_type == 'short_stay_high_billing':
            stay_days = violation_record.get('stay_days', 0)
            if stay_days < self.SHORT_STAY_THRESHOLD:
                evidence_score += self.SCORE_SHORT_STAY
                evidence_details.append({
                    'factor': '极短住院天数',
                    'detail': f'住院{stay_days}天（阈值<{self.SHORT_STAY_THRESHOLD}天）',
                    'score_contribution': self.SCORE_SHORT_STAY
                })

            # 费用过高
            total_billing = violation_record.get('total_billing', 0)
            if total_billing > 0:
                per_day_billing = total_billing / max(stay_days, 1)
                evidence_details.append({
                    'factor': '日均费用异常',
                    'detail': f'总费用{total_billing:.2f}元，日均{per_day_billing:.2f}元',
                    'score_contribution': 0  # 已在规则中体现，此处仅提供上下文
                })

        # 证据2：门诊比例极高
        if violation_type == 'inpatient_outpatient_mismatch':
            outpatient_ratio = violation_record.get('outpatient_ratio', 0)
            if outpatient_ratio > self.VERY_HIGH_OUTPATIENT_RATIO:
                evidence_score += self.SCORE_HIGH_OUTPATIENT
                evidence_details.append({
                    'factor': '门诊费用占比异常',
                    'detail': f'门诊占比{int(outpatient_ratio*100)}%（阈值>{int(self.VERY_HIGH_OUTPATIENT_RATIO*100)}%）',
                    'score_contribution': self.SCORE_HIGH_OUTPATIENT
                })

            outpatient_total = violation_record.get('outpatient_total', 0)
            inpatient_total = violation_record.get('inpatient_total', 0)
            evidence_details.append({
                'factor': '门诊vs住院费用',
                'detail': f'门诊{int(outpatient_total)}元 vs 住院{int(inpatient_total)}元',
                'score_contribution': 0
            })

        # 证据3：无实质检查记录
        if violation_type == 'no_substantial_exams':
            stay_days = violation_record.get('stay_days', 0)
            substantial_exam_count = violation_record.get('substantial_exam_count', 0)

            if substantial_exam_count == 0 and stay_days >= self.NO_EXAM_THRESHOLD:
                evidence_score += self.SCORE_NO_EXAM
                evidence_details.append({
                    'factor': '无实质检查记录',
                    'detail': f'住院{stay_days}天无检验/检查/手术记录',
                    'score_contribution': self.SCORE_NO_EXAM
                })
            elif substantial_exam_count == 0:
                evidence_details.append({
                    'factor': '检查记录缺失',
                    'detail': f'住院{stay_days}天但无实质检查（住院天数不足{self.NO_EXAM_THRESHOLD}天，不计入核心证据）',
                    'score_contribution': 0
                })

        # 证据4：分解住院
        if violation_type == 'split_admission':
            interval_days = violation_record.get('interval_days', 0)
            if 0 < interval_days < self.SPLIT_ADMISSION_THRESHOLD:
                evidence_score += self.SCORE_SPLIT_ADMISSION
                evidence_details.append({
                    'factor': '分解住院',
                    'detail': f'出院{interval_days}天后再次入院（阈值<{self.SPLIT_ADMISSION_THRESHOLD}天）',
                    'score_contribution': self.SCORE_SPLIT_ADMISSION
                })

        # 多违规模式叠加评分
        # 注意：此方法为单条记录设计，多违规叠加在 generate_evidence_batch 中处理

        # 限制证据评分范围 0-100
        evidence_score = min(evidence_score, 100)

        # 计算风险等级
        risk_level = self._calculate_risk_level(evidence_score)

        return {
            'patient_id': patient_id,
            'violation_types': violation_types,
            'evidence_score': evidence_score,
            'risk_level': risk_level,
            'evidence_details': evidence_details,
            'admission_date': admission_date,
            'discharge_date': discharge_date,
            'generated_at': datetime.now().isoformat()
        }

    def generate_evidence_batch(self, violations: Dict[str, pd.DataFrame]) -> List[Dict[str, Any]]:
        """
        批量为所有违规记录生成证据链，并检测多违规叠加

        Args:
            violations: Dict[str, DataFrame]，各违规类型的检测结果

        Returns:
            证据链报告列表
        """
        # 第一步：收集所有违规记录并标记违规类型
        all_violations = []  # (patient_id, violation_record, violation_type)

        for violation_type, df in violations.items():
            if df is None or df.empty:
                continue
            for _, row in df.iterrows():
                violation_record = row.to_dict()
                all_violations.append((violation_record.get('patient_id'), violation_record, violation_type))

        # 第二步：按 patient_id 分组，找出多违规患者
        patient_violations = {}  # patient_id -> [(violation_record, violation_type), ...]

        for patient_id, violation_record, violation_type in all_violations:
            if patient_id not in patient_violations:
                patient_violations[patient_id] = []
            patient_violations[patient_id].append((violation_record, violation_type))

        # 第三步：生成证据链
        evidence_reports = []

        for patient_id, violation_list in patient_violations.items():
            if len(violation_list) == 0:
                continue

            # 检查是否有多违规
            violation_types_set = set(vt for _, vt in violation_list)
            is_multiple_violation = len(violation_types_set) > 1

            # 基础证据评分（取各违规类型评分的最大值）
            base_scores = []
            for violation_record, violation_type in violation_list:
                evidence = self.generate_evidence(violation_record, violation_type)
                base_scores.append(evidence['evidence_score'])

            base_evidence_score = max(base_scores) if base_scores else 0

            # 多违规叠加评分
            additional_score = 0
            additional_factors = []

            if is_multiple_violation:
                additional_score = self.SCORE_MULTIPLE_VIOLATIONS
                additional_factors.append({
                    'factor': '多违规模式叠加',
                    'detail': f'同时触发{len(violation_types_set)}种违规：{"/".join(violation_types_set)}',
                    'score_contribution': self.SCORE_MULTIPLE_VIOLATIONS
                })

            # 合并证据详情
            merged_evidence_details = []
            for violation_record, violation_type in violation_list:
                evidence = self.generate_evidence(violation_record, violation_type)
                merged_evidence_details.extend(evidence['evidence_details'])

            # 添加多违规因子
            merged_evidence_details.extend(additional_factors)

            # 计算最终评分
            final_evidence_score = base_evidence_score + additional_score
            final_evidence_score = min(final_evidence_score, 100)  # 上限100

            # 获取入院/出院日期（取第一条记录）
            first_record = violation_list[0][0]
            admission_date = first_record.get('admission_date') or first_record.get('first_admission_date')
            discharge_date = first_record.get('discharge_date') or first_record.get('first_discharge_date')

            # 计算风险等级
            risk_level = self._calculate_risk_level(final_evidence_score)

            evidence_reports.append({
                'patient_id': patient_id,
                'violation_types': list(violation_types_set),
                'violation_count': len(violation_types_set),
                'evidence_score': final_evidence_score,
                'risk_level': risk_level,
                'evidence_details': merged_evidence_details,
                'admission_date': admission_date,
                'discharge_date': discharge_date,
                'generated_at': datetime.now().isoformat()
            })

        # 按证据评分降序排序
        evidence_reports.sort(key=lambda x: x['evidence_score'], reverse=True)

        return evidence_reports

    def _calculate_risk_level(self, evidence_score: int) -> str:
        """
        根据证据评分计算风险等级

        Args:
            evidence_score: 证据评分（0-100）

        Returns:
            风险等级：高/中/低
        """
        if evidence_score >= 80:
            return '高'
        elif evidence_score >= 50:
            return '中'
        else:
            return '低'

    def get_summary_stats(self, evidence_reports: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取证据链汇总统计

        Args:
            evidence_reports: 证据链报告列表

        Returns:
            汇总统计数据
        """
        if not evidence_reports:
            return {
                'total_patients': 0,
                'high_risk_count': 0,
                'medium_risk_count': 0,
                'low_risk_count': 0,
                'avg_evidence_score': 0,
                'max_evidence_score': 0,
                'min_evidence_score': 0
            }

        total = len(evidence_reports)
        high_risk = sum(1 for r in evidence_reports if r['risk_level'] == '高')
        medium_risk = sum(1 for r in evidence_reports if r['risk_level'] == '中')
        low_risk = sum(1 for r in evidence_reports if r['risk_level'] == '低')

        scores = [r['evidence_score'] for r in evidence_reports]
        avg_score = sum(scores) / len(scores) if scores else 0

        return {
            'total_patients': total,
            'high_risk_count': high_risk,
            'medium_risk_count': medium_risk,
            'low_risk_count': low_risk,
            'avg_evidence_score': round(avg_score, 2),
            'max_evidence_score': max(scores) if scores else 0,
            'min_evidence_score': min(scores) if scores else 0
        }
