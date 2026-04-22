"""
住院登记与计费交叉验证数据适配层
用于对齐不同数据源的时间窗口，为规则引擎提供统一的数据访问接口
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


class DataAdapter:
    """
    数据适配器：从 CSV 读取 4 类数据源，对齐时间窗口
    """

    def __init__(self, data_dir: str = 'data'):
        """
        初始化数据适配器

        Args:
            data_dir: CSV 数据文件所在目录
        """
        self.data_dir = data_dir
        self._admission_df = None
        self._billing_df = None
        self._outpatient_df = None
        self._order_df = None

    def load_all(self) -> None:
        """加载所有数据源"""
        self._admission_df = pd.read_csv(
            f'{self.data_dir}/admission_records.csv',
            parse_dates=['admission_date', 'discharge_date']
        )
        self._billing_df = pd.read_csv(
            f'{self.data_dir}/his_billing_records.csv',
            parse_dates=['billing_date']
        )
        self._outpatient_df = pd.read_csv(
            f'{self.data_dir}/outpatient_records.csv',
            parse_dates=['visit_date']
        )
        self._order_df = pd.read_csv(
            f'{self.data_dir}/order_records.csv',
            parse_dates=['order_date']
        )

    @property
    def admission_df(self) -> pd.DataFrame:
        if self._admission_df is None:
            self.load_all()
        return self._admission_df

    @property
    def billing_df(self) -> pd.DataFrame:
        if self._billing_df is None:
            self.load_all()
        return self._billing_df

    @property
    def outpatient_df(self) -> pd.DataFrame:
        if self._outpatient_df is None:
            self.load_all()
        return self._outpatient_df

    @property
    def order_df(self) -> pd.DataFrame:
        if self._order_df is None:
            self.load_all()
        return self._order_df

    def get_patient_admissions(self, patient_id: str) -> pd.DataFrame:
        """获取指定患者的住院登记记录"""
        return self.admission_df[self.admission_df['patient_id'] == patient_id].copy()

    def align_time_windows(self, patient_id: str) -> Dict[str, pd.DataFrame]:
        """
        对齐患者住院期间的所有关联记录

        Args:
            patient_id: 患者ID

        Returns:
            Dict，包含：
            - admissions: 住院登记记录
            - inpatient_billing: 住院期间计费记录
            - outpatient: 门诊记录
            - orders: 医嘱记录
        """
        admissions = self.get_patient_admissions(patient_id)

        result = {'admissions': admissions}

        if admissions.empty:
            result['inpatient_billing'] = pd.DataFrame()
            result['outpatient'] = pd.DataFrame()
            result['orders'] = pd.DataFrame()
            return result

        # 住院期间计费记录
        billing_list = []
        for _, adm in admissions.iterrows():
            adm_start = adm['admission_date']
            adm_end = adm['discharge_date']

            mask = (
                (self.billing_df['patient_id'] == patient_id) &
                (self.billing_df['billing_date'] >= adm_start) &
                (self.billing_df['billing_date'] <= adm_end)
            )
            billing_list.append(self.billing_df[mask])

        result['inpatient_billing'] = pd.concat(billing_list, ignore_index=True) if billing_list else pd.DataFrame()

        # 门诊记录（在住院日期范围内的所有门诊）
        outpatient_mask = (
            (self.outpatient_df['patient_id'] == patient_id)
        )
        result['outpatient'] = self.outpatient_df[outpatient_mask].copy()

        # 住院期间医嘱记录
        order_list = []
        for _, adm in admissions.iterrows():
            adm_start = adm['admission_date']
            adm_end = adm['discharge_date']

            mask = (
                (self.order_df['patient_id'] == patient_id) &
                (self.order_df['order_date'] >= adm_start) &
                (self.order_df['order_date'] <= adm_end)
            )
            order_list.append(self.order_df[mask])

        result['orders'] = pd.concat(order_list, ignore_index=True) if order_list else pd.DataFrame()

        return result

    def get_patient_timeline(self, patient_id: str) -> List[Dict]:
        """
        构建患者时间线（所有事件按时间排序）

        Args:
            patient_id: 患者ID

        Returns:
            List[Dict]，每个事件包含：date, event_type, details
        """
        timeline = []
        windows = self.align_time_windows(patient_id)

        # 住院登记事件
        for _, adm in windows['admissions'].iterrows():
            timeline.append({
                'date': adm['admission_date'],
                'event_type': 'admission',
                'details': {
                    'bed_number': adm['bed_number'],
                    'department': adm['department']
                }
            })
            timeline.append({
                'date': adm['discharge_date'],
                'event_type': 'discharge',
                'details': {
                    'department': adm['department']
                }
            })

        # 住院期间计费事件
        for _, row in windows['inpatient_billing'].iterrows():
            timeline.append({
                'date': row['billing_date'],
                'event_type': 'billing',
                'details': {
                    'item_type': row['item_type'],
                    'amount': row['amount']
                }
            })

        # 门诊事件
        for _, row in windows['outpatient'].iterrows():
            timeline.append({
                'date': row['visit_date'],
                'event_type': 'outpatient',
                'details': {
                    'item_type': row['item_type'],
                    'amount': row['amount']
                }
            })

        # 医嘱事件
        for _, row in windows['orders'].iterrows():
            timeline.append({
                'date': row['order_date'],
                'event_type': 'order',
                'details': {
                    'order_type': row['order_type'],
                    'item_name': row['item_name']
                }
            })

        # 按日期排序
        timeline.sort(key=lambda x: x['date'])

        return timeline

    def get_all_patients(self) -> List[str]:
        """获取所有患者ID列表"""
        return sorted(self.admission_df['patient_id'].unique().tolist())

    def get_patient_summary(self, patient_id: str) -> Dict:
        """
        获取患者摘要信息

        Args:
            patient_id: 患者ID

        Returns:
            Dict，包含患者的基本统计信息
        """
        admissions = self.get_patient_admissions(patient_id)
        windows = self.align_time_windows(patient_id)

        total_stay_days = 0
        for _, adm in admissions.iterrows():
            stay_days = (adm['discharge_date'] - adm['admission_date']).days
            total_stay_days += stay_days

        billing_total = windows['inpatient_billing']['amount'].sum() if not windows['inpatient_billing'].empty else 0
        outpatient_total = windows['outpatient']['amount'].sum() if not windows['outpatient'].empty else 0
        order_count = len(windows['orders'])

        # 统计医嘱类型
        order_types = {}
        if not windows['orders'].empty:
            order_types = windows['orders']['order_type'].value_counts().to_dict()

        return {
            'patient_id': patient_id,
            'admission_count': len(admissions),
            'total_stay_days': total_stay_days,
            'total_billing': billing_total,
            'outpatient_total': outpatient_total,
            'order_count': order_count,
            'order_types': order_types
        }
