"""
数据模拟配置模块
控制模拟数据规模、违规比例、异常参数
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DataScaleConfig:
    """数据规模配置"""
    num_admission_records: int = 500  # 住院登记记录数
    num_billing_records_per_patient: int = 20  # 每患者平均计费记录数
    num_outpatient_records_per_patient: int = 5  # 每患者平均门诊记录数
    num_order_records_per_patient: int = 10  # 每患者平均医嘱记录数


@dataclass
class ViolationRatioConfig:
    """违规比例配置"""
    short_stay_high_billing_ratio: float = 0.10  # 短住高费比例
    inpatient_outpatient_mismatch_ratio: float = 0.08  # 在院但门诊比例
    no_substantial_exams_ratio: float = 0.07  # 无实质检查比例
    split_admission_ratio: float = 0.05  # 分解住院比例
    normal_patient_ratio: float = 0.70  # 正常患者比例（其余为挂床嫌疑）


@dataclass
class RuleThresholdConfig:
    """规则引擎阈值配置"""
    # 模式1：短住高费
    short_stay_max_days: int = 3  # 住院天数上限
    short_stay_min_billing: float = 5000.0  # 短住高费阈值（费用下限）

    # 模式2：在院但医嘱全在门诊
    outpatient_ratio_threshold: float = 0.80  # 门诊占比阈值

    # 模式3：无实质检查
    min_stay_days_for_exams: int = 3  # 无检查模式最小住院天数
    min_exam_orders: int = 1  # 最小检查医嘱数

    # 模式4：分解住院
    split_admission_max_interval_days: int = 7  # 分解住院间隔天数上限

    # 证据链评分
    evidence_score_short_stay: int = 30  # 短住高费证据分
    evidence_score_no_exams: int = 40  # 无检查证据分
    evidence_score_high_outpatient: int = 30  # 高门诊占比证据分
    evidence_score_split: int = 20  # 分解住院证据分
    evidence_score_multi_violation: int = 100  # 多重违规叠加证据分

    # 风险等级阈值
    risk_high_threshold: int = 80  # 高风险证据分下限
    risk_medium_threshold: int = 50  # 中风险证据分下限


@dataclass
class Config:
    """数据模拟配置主类"""
    scale: DataScaleConfig = field(default_factory=DataScaleConfig)
    violation: ViolationRatioConfig = field(default_factory=ViolationRatioConfig)
    rules: RuleThresholdConfig = field(default_factory=RuleThresholdConfig)

    # 随机种子（用于复现）
    random_seed: Optional[int] = 42

    # 输出配置
    output_dir: str = "data"
    admission_file: str = "admission_records.csv"
    billing_file: str = "his_billing_records.csv"
    outpatient_file: str = "outpatient_records.csv"
    order_file: str = "order_records.csv"

    # 报告配置
    min_evidence_score: int = 30  # 最小证据分（用于过滤低风险记录）
    output_format: str = "html"  # html 或 json

    def get_admission_output_path(self) -> str:
        return f"{self.output_dir}/{self.admission_file}"

    def get_billing_output_path(self) -> str:
        return f"{self.output_dir}/{self.billing_file}"

    def get_outpatient_output_path(self) -> str:
        return f"{self.output_dir}/{self.outpatient_file}"

    def get_order_output_path(self) -> str:
        return f"{self.output_dir}/{self.order_file}"


# 默认配置实例
default_config = Config()
