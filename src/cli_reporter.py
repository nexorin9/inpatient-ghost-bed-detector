"""
Python CLI 彩色报告模块 - 挂床骗保检测
输出违规检测结果到终端，使用彩色输出
"""

import sys
from typing import List, Dict, Any
from colorama import init, Fore, Style

# 初始化 colorama（Windows 兼容）
init(autoreset=True)


class CLIReporter:
    """
    CLI 彩色报告输出模块
    使用 colorama 实现彩色终端输出
    """

    # 风险等级颜色映射
    RISK_COLORS = {
        '高': Fore.RED,
        '中': Fore.YELLOW,
        '低': Fore.GREEN
    }

    # 违规类型中文映射
    VIOLATION_TYPE_NAMES = {
        'short_stay_high_billing': '住院天数与结算费用不匹配',
        'inpatient_outpatient_mismatch': '在院但医嘱全在门诊',
        'no_substantial_exams': '无实质检查记录',
        'split_admission': '分解住院'
    }

    def __init__(self, use_color: bool = True):
        """
        初始化 CLI 报告器

        Args:
            use_color: 是否使用彩色输出（默认 True）
        """
        self.use_color = use_color

    def _color(self, text: str, color: str) -> str:
        """
        给文本添加颜色

        Args:
            text: 原始文本
            color: 颜色（Fore.RED 等）

        Returns:
            带颜色的文本（如果 use_color=True）
        """
        if self.use_color:
            return f"{color}{text}{Style.RESET_ALL}"
        return text

    def _format_violation_type(self, vtype: str) -> str:
        """格式化违规类型名称"""
        return self.VIOLATION_TYPE_NAMES.get(vtype, vtype)

    def print_header(self, title: str = "挂床骗保风险检测报告") -> None:
        """
        打印报告头部

        Args:
            title: 报告标题
        """
        width = 80
        border = "=" * width
        print()
        print(self._color(border, Fore.CYAN))
        print(self._color(f"{title:^{width}}", Fore.CYAN + Style.BRIGHT))
        print(self._color(border, Fore.CYAN))
        print()

    def print_summary(self, summary_stats: Dict[str, Any]) -> None:
        """
        打印汇总统计

        Args:
            summary_stats: 汇总统计数据
        """
        print(self._color("【汇总统计】", Style.BRIGHT))
        print("-" * 50)

        total = summary_stats.get('total_patients', 0)
        high = summary_stats.get('high_risk_count', 0)
        medium = summary_stats.get('medium_risk_count', 0)
        low = summary_stats.get('low_risk_count', 0)
        avg_score = summary_stats.get('avg_evidence_score', 0)
        max_score = summary_stats.get('max_evidence_score', 0)

        print(f"  可疑患者总数：{self._color(str(total), Fore.CYAN + Style.BRIGHT)}")
        print(f"  高风险：{self._color(str(high), Fore.RED + Style.BRIGHT)}  "
              f"中风险：{self._color(str(medium), Fore.YELLOW + Style.BRIGHT)}  "
              f"低风险：{self._color(str(low), Fore.GREEN + Style.BRIGHT)}")
        print(f"  平均证据评分：{avg_score:.2f}  最高评分：{max_score}")
        print()

    def print_violation_table_header(self) -> None:
        """打印违规表格表头"""
        header = (
            f"{'患者ID':<12} "
            f"{'违规类型':<28} "
            f"{'证据评分':<10} "
            f"{'风险等级':<8} "
            f"{'住院天数':<10}"
        )
        print(self._color(header, Style.BRIGHT))
        print(self._color("-" * 80, Fore.WHITE))

    def print_violation_record(self, record: Dict[str, Any]) -> None:
        """
        打印单条违规记录

        Args:
            record: 违规记录字典
        """
        patient_id = record.get('patient_id', 'UNKNOWN')
        violation_types = record.get('violation_types', [])
        evidence_score = record.get('evidence_score', 0)
        risk_level = record.get('risk_level', '低')
        stay_days = record.get('stay_days', record.get('interval_days', '-'))

        # 格式化违规类型（取第一个，多个用+表示）
        if len(violation_types) > 1:
            vtype_str = self._format_violation_type(violation_types[0]) + f" +{len(violation_types)-1}种"
        elif len(violation_types) == 1:
            vtype_str = self._format_violation_type(violation_types[0])
        else:
            vtype_str = '未知'

        # 颜色
        risk_color = self.RISK_COLORS.get(risk_level, Fore.WHITE)
        score_color = Fore.RED if evidence_score >= 80 else (Fore.YELLOW if evidence_score >= 50 else Fore.GREEN)

        # 格式化住院天数
        stay_days_str = str(stay_days) if isinstance(stay_days, (int, float)) else stay_days

        row = (
            f"{self._color(patient_id, Fore.CYAN):<12} "
            f"{vtype_str:<28} "
            f"{self._color(f'{evidence_score}', score_color + Style.BRIGHT):<10} "
            f"{self._color(risk_level, risk_color + Style.BRIGHT):<8} "
            f"{stay_days_str:<10}"
        )
        print(row)

    def print_violation_details(self, record: Dict[str, Any]) -> None:
        """
        打印违规记录详细信息

        Args:
            record: 违规记录字典
        """
        print(self._color("  证据详情:", Style.DIM))
        evidence_details = record.get('evidence_details', [])

        for detail in evidence_details:
            factor = detail.get('factor', '')
            desc = detail.get('detail', '')
            contribution = detail.get('score_contribution', 0)

            if contribution > 0:
                contrib_str = self._color(f"[+{contribution}分]", Fore.YELLOW)
            else:
                contrib_str = ""

            print(f"    • {factor}：{desc} {contrib_str}")

        # 打印日期信息
        admission_date = record.get('admission_date')
        discharge_date = record.get('discharge_date')
        if admission_date:
            print(f"    入院日期：{admission_date}")
        if discharge_date:
            print(f"    出院日期：{discharge_date}")

        print()

    def print_violation_report(self, evidence_reports: List[Dict[str, Any]],
                                summary_stats: Dict[str, Any] = None) -> None:
        """
        打印完整的违规检测报告

        Args:
            evidence_reports: 证据链报告列表
            summary_stats: 汇总统计数据（可选）
        """
        self.print_header()

        # 打印汇总统计
        if summary_stats:
            self.print_summary(summary_stats)

        if not evidence_reports:
            print(self._color("  未检测到违规记录", Fore.GREEN))
            print()
            return

        # 打印违规表格
        print(self._color("【可疑患者清单】", Style.BRIGHT))
        print()
        self.print_violation_table_header()

        for record in evidence_reports:
            self.print_violation_record(record)

        print()

        # 打印详细信息（高风险患者）
        high_risk_records = [r for r in evidence_reports if r.get('risk_level') == '高']

        if high_risk_records:
            print(self._color("【高风险患者详情】", Fore.RED + Style.BRIGHT))
            print()
            for i, record in enumerate(high_risk_records[:10], 1):  # 最多显示10条
                print(self._color(f"  #{i} 患者ID: {record.get('patient_id')}", Fore.RED + Style.BRIGHT))
                self.print_violation_details(record)

            if len(high_risk_records) > 10:
                print(self._color(f"  ... 还有 {len(high_risk_records) - 10} 条高风险记录", Fore.YELLOW))
                print()

        # 打印风险分布
        print(self._color("【风险分布】", Style.BRIGHT))
        print("-" * 50)

        if summary_stats:
            total = summary_stats.get('total_patients', 0)
            if total > 0:
                high = summary_stats.get('high_risk_count', 0)
                medium = summary_stats.get('medium_risk_count', 0)
                low = summary_stats.get('low_risk_count', 0)

                # 风险分布条形图
                bar_width = 40
                high_bar = int(high / total * bar_width) if total > 0 else 0
                medium_bar = int(medium / total * bar_width) if total > 0 else 0
                low_bar = bar_width - high_bar - medium_bar

                print(f"  {self._color('█', Fore.RED)} 高风险 {high}人 "
                      f"({high/total*100:.1f}%)")
                print(f"  {self._color('█', Fore.YELLOW)} 中风险 {medium}人 "
                      f"({medium/total*100:.1f}%)")
                print(f"  {self._color('█', Fore.GREEN)} 低风险 {low}人 "
                      f"({low/total*100:.1f}%)")

        print()
        print(self._color("=" * 80, Fore.CYAN))
        print(self._color(f"{'报告生成时间: ' + evidence_reports[0].get('generated_at', '') if evidence_reports else '':^{80}}",
                          Fore.CYAN))
        print(self._color("=" * 80, Fore.CYAN))
        print()

    def print_simple_report(self, evidence_reports: List[Dict[str, Any]]) -> None:
        """
        打印简化版报告（适合日志输出）

        Args:
            evidence_reports: 证据链报告列表
        """
        if not evidence_reports:
            print(self._color("[+] 未检测到违规记录", Fore.GREEN))
            return

        print(self._color(f"[!] 检测到 {len(evidence_reports)} 条可疑记录", Fore.YELLOW))
        print()

        for record in evidence_reports:
            patient_id = record.get('patient_id', 'UNKNOWN')
            risk_level = record.get('risk_level', '低')
            score = record.get('evidence_score', 0)
            risk_color = self.RISK_COLORS.get(risk_level, Fore.WHITE)

            violation_types = record.get('violation_types', [])
            vtype_str = "/".join([self._format_violation_type(v) for v in violation_types])

            print(
                f"  [{self._color(risk_level, risk_color + Style.BRIGHT)}] "
                f"{patient_id}: {vtype_str} (评分:{score})"
            )

        print()


def main():
    """CLI 报告模块测试"""
    from datetime import datetime

    # 模拟数据
    sample_reports = [
        {
            'patient_id': 'P001',
            'violation_types': ['short_stay_high_billing'],
            'evidence_score': 30,
            'risk_level': '低',
            'stay_days': 2,
            'admission_date': '2026-01-01',
            'discharge_date': '2026-01-03',
            'evidence_details': [
                {'factor': '极短住院天数', 'detail': '住院2天（阈值<3天）', 'score_contribution': 30}
            ],
            'generated_at': datetime.now().isoformat()
        },
        {
            'patient_id': 'P999',
            'violation_types': ['short_stay_high_billing', 'inpatient_outpatient_mismatch', 'no_substantial_exams'],
            'evidence_score': 100,
            'risk_level': '高',
            'stay_days': 1,
            'admission_date': '2026-01-10',
            'discharge_date': '2026-01-11',
            'evidence_details': [
                {'factor': '极短住院天数', 'detail': '住院1天（阈值<3天）', 'score_contribution': 30},
                {'factor': '多违规模式叠加', 'detail': '同时触发3种违规', 'score_contribution': 100}
            ],
            'generated_at': datetime.now().isoformat()
        }
    ]

    sample_summary = {
        'total_patients': 2,
        'high_risk_count': 1,
        'medium_risk_count': 0,
        'low_risk_count': 1,
        'avg_evidence_score': 65.0,
        'max_evidence_score': 100,
        'min_evidence_score': 30
    }

    # 测试彩色报告
    reporter = CLIReporter(use_color=True)
    reporter.print_violation_report(sample_reports, sample_summary)

    print("\n" + "=" * 80)
    print("简化版报告：")
    print("=" * 80 + "\n")
    reporter.print_simple_report(sample_reports)


if __name__ == '__main__':
    main()
