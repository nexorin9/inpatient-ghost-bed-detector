"""
规则引擎 - 挂床骗保检测
用确定性规则检测多种挂床骗保模式
支持 YAML 配置文件驱动
"""

import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path


class RuleEngine:
    """
    规则引擎：检测挂床骗保的多种模式
    支持 YAML 配置文件驱动
    """

    def __init__(self, data_adapter, config_path: str = None):
        """
        初始化规则引擎

        Args:
            data_adapter: DataAdapter 实例，提供统一的数据访问接口
            config_path: 规则配置文件路径（可选）
        """
        self.data_adapter = data_adapter

        # 加载配置文件
        self.config = self._load_config(config_path)

    def _load_config(self, config_path: str = None) -> dict:
        """
        加载 YAML 配置文件

        Args:
            config_path: 配置文件路径（可选）

        Returns:
            配置字典
        """
        default_config = {
            'short_stay_high_billing': {
                'enabled': True,
                'min_stay_days': 3,
                'min_billing_threshold': 5000.0
            },
            'inpatient_outpatient_mismatch': {
                'enabled': True,
                'outpatient_ratio_threshold': 0.8
            },
            'no_substantial_exams': {
                'enabled': True,
                'min_stay_days': 3,
                'substantial_order_types': ['检查', '检验', '手术']
            },
            'split_admission': {
                'enabled': True,
                'split_days_threshold': 7
            },
            'global': {
                'min_evidence_score': 0
            }
        }

        if config_path is None:
            return default_config

        config_file = Path(config_path)
        if not config_file.exists():
            print(f"警告：配置文件 {config_path} 不存在，使用默认配置")
            return default_config

        try:
            import yaml
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f)

            # 合并配置
            for key, value in user_config.items():
                if key in default_config:
                    if isinstance(value, dict):
                        default_config[key].update(value)
                    else:
                        default_config[key] = value
                else:
                    default_config[key] = value

            return default_config
        except ImportError:
            print("警告：PyYAML 未安装，使用默认配置")
            return default_config
        except Exception as e:
            print(f"警告：配置文件加载失败 ({e})，使用默认配置")
            return default_config

    def detect_short_stay_high_billing(self, min_stay_days: int = None, min_billing_threshold: float = None) -> pd.DataFrame:
        """
        挂床模式1：住院天数与结算费用不匹配
        检测住院天数过短但产生了大量费用的记录

        Args:
            min_stay_days: 最短住院天数阈值（低于此值视为异常）
            min_billing_threshold: 最低计费阈值（高于此值且住院天数短视为异常）

        Returns:
            DataFrame，违规记录（含 patient_id、admission_date、discharge_date、total_billing、stay_days）
        """
        # 从配置读取默认值
        if min_stay_days is None:
            min_stay_days = self.config['short_stay_high_billing']['min_stay_days']
        if min_billing_threshold is None:
            min_billing_threshold = self.config['short_stay_high_billing']['min_billing_threshold']

        violations = []

        for patient_id in self.data_adapter.get_all_patients():
            admissions = self.data_adapter.get_patient_admissions(patient_id)
            windows = self.data_adapter.align_time_windows(patient_id)
            inpatient_billing = windows['inpatient_billing']

            for _, adm in admissions.iterrows():
                stay_days = (adm['discharge_date'] - adm['admission_date']).days

                if stay_days < min_stay_days and not inpatient_billing.empty:
                    total_billing = inpatient_billing['amount'].sum()

                    if total_billing > min_billing_threshold:
                        violations.append({
                            'patient_id': patient_id,
                            'admission_date': adm['admission_date'],
                            'discharge_date': adm['discharge_date'],
                            'total_billing': total_billing,
                            'stay_days': stay_days,
                            'violation_type': 'short_stay_high_billing'
                        })

        return pd.DataFrame(violations)

    def detect_inpatient_outpatient_mismatch(self, outpatient_ratio_threshold: float = None) -> pd.DataFrame:
        """
        挂床模式2：在院但医嘱全在门诊
        检测住院登记在院但医嘱全部或大部分在门诊收费的记录

        Args:
            outpatient_ratio_threshold: 门诊占比阈值（高于此值视为异常）

        Returns:
            DataFrame，违规记录（含 patient_id、inpatient_days、outpatient_ratio）
        """
        # 从配置读取默认值
        if outpatient_ratio_threshold is None:
            outpatient_ratio_threshold = self.config['inpatient_outpatient_mismatch']['outpatient_ratio_threshold']

        violations = []

        for patient_id in self.data_adapter.get_all_patients():
            admissions = self.data_adapter.get_patient_admissions(patient_id)
            windows = self.data_adapter.align_time_windows(patient_id)
            outpatient_records = windows['outpatient']
            inpatient_billing = windows['inpatient_billing']

            if admissions.empty or outpatient_records.empty:
                continue

            # 计算住院总天数
            total_inpatient_days = 0
            for _, adm in admissions.iterrows():
                stay_days = (adm['discharge_date'] - adm['admission_date']).days
                total_inpatient_days += stay_days

            # 计算门诊总费用
            outpatient_total = outpatient_records['amount'].sum()

            # 计算住院期间总费用
            inpatient_total = inpatient_billing['amount'].sum() if not inpatient_billing.empty else 0

            # 计算门诊占比
            total_amount = outpatient_total + inpatient_total
            if total_amount > 0:
                outpatient_ratio = outpatient_total / total_amount
            else:
                outpatient_ratio = 0

            if outpatient_ratio > outpatient_ratio_threshold:
                violations.append({
                    'patient_id': patient_id,
                    'inpatient_days': total_inpatient_days,
                    'outpatient_total': outpatient_total,
                    'inpatient_total': inpatient_total,
                    'outpatient_ratio': outpatient_ratio,
                    'violation_type': 'inpatient_outpatient_mismatch'
                })

        return pd.DataFrame(violations)

    def detect_no_substantial_exams(self, min_stay_days: int = None) -> pd.DataFrame:
        """
        挂床模式3：无实质检查记录
        检测住院登记后无任何实质检查记录（检验/影像/手术）的记录

        Args:
            min_stay_days: 最短住院天数阈值（低于此值的住院不检测）

        Returns:
            DataFrame，违规记录（含 patient_id、admission_date、stay_days、order_count）
        """
        # 从配置读取默认值
        if min_stay_days is None:
            min_stay_days = self.config['no_substantial_exams']['min_stay_days']
        substantial_order_types = self.config['no_substantial_exams']['substantial_order_types']

        violations = []

        for patient_id in self.data_adapter.get_all_patients():
            admissions = self.data_adapter.get_patient_admissions(patient_id)
            windows = self.data_adapter.align_time_windows(patient_id)
            orders = windows['orders']

            for _, adm in admissions.iterrows():
                stay_days = (adm['discharge_date'] - adm['admission_date']).days

                if stay_days < min_stay_days:
                    continue

                # 检查是否有实质检查医嘱
                if orders.empty:
                    violations.append({
                        'patient_id': patient_id,
                        'admission_date': adm['admission_date'],
                        'discharge_date': adm['discharge_date'],
                        'stay_days': stay_days,
                        'order_count': 0,
                        'substantial_exam_count': 0,
                        'violation_type': 'no_substantial_exams'
                    })
                else:
                    substantial_count = orders[orders['order_type'].isin(substantial_order_types)].shape[0]

                    if substantial_count == 0:
                        violations.append({
                            'patient_id': patient_id,
                            'admission_date': adm['admission_date'],
                            'discharge_date': adm['discharge_date'],
                            'stay_days': stay_days,
                            'order_count': len(orders),
                            'substantial_exam_count': 0,
                            'violation_type': 'no_substantial_exams'
                        })

        return pd.DataFrame(violations)

    def detect_split_admission(self, split_days_threshold: int = None) -> pd.DataFrame:
        """
        挂床模式4：分解住院
        检测出院后短期内再次入院的记录（间隔<split_days_threshold天）

        Args:
            split_days_threshold: 分解住院阈值（出院后再次入院间隔小于此值）

        Returns:
            DataFrame，违规记录（含 patient_id、first_admission、second_admission、interval_days）
        """
        # 从配置读取默认值
        if split_days_threshold is None:
            split_days_threshold = self.config['split_admission']['split_days_threshold']

        violations = []

        for patient_id in self.data_adapter.get_all_patients():
            admissions = self.data_adapter.get_patient_admissions(patient_id)

            if len(admissions) < 2:
                continue

            # 按入院日期排序
            admissions = admissions.sort_values('admission_date').reset_index(drop=True)

            for i in range(len(admissions) - 1):
                first_discharge = admissions.loc[i, 'discharge_date']
                second_admission = admissions.loc[i + 1, 'admission_date']

                interval_days = (second_admission - first_discharge).days

                if 0 < interval_days < split_days_threshold:
                    violations.append({
                        'patient_id': patient_id,
                        'first_admission_date': admissions.loc[i, 'admission_date'],
                        'first_discharge_date': first_discharge,
                        'second_admission_date': second_admission,
                        'interval_days': interval_days,
                        'violation_type': 'split_admission'
                    })

        return pd.DataFrame(violations)

    def detect_all(self) -> Dict[str, pd.DataFrame]:
        """
        运行所有检测规则（根据配置启用/禁用）

        Returns:
            Dict，包含各违规类型的检测结果
        """
        results = {}

        if self.config['short_stay_high_billing']['enabled']:
            results['short_stay_high_billing'] = self.detect_short_stay_high_billing()
        else:
            results['short_stay_high_billing'] = pd.DataFrame()

        if self.config['inpatient_outpatient_mismatch']['enabled']:
            results['inpatient_outpatient_mismatch'] = self.detect_inpatient_outpatient_mismatch()
        else:
            results['inpatient_outpatient_mismatch'] = pd.DataFrame()

        if self.config['no_substantial_exams']['enabled']:
            results['no_substantial_exams'] = self.detect_no_substantial_exams()
        else:
            results['no_substantial_exams'] = pd.DataFrame()

        if self.config['split_admission']['enabled']:
            results['split_admission'] = self.detect_split_admission()
        else:
            results['split_admission'] = pd.DataFrame()

        return results
