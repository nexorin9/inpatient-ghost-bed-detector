"""
挂床骗保检测系统 - 主程序入口
整合所有模块，提供命令行接口
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal


class DateTimeEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理 pandas Timestamp 和 Decimal"""

    def default(self, obj):
        from pandas import Timestamp
        if isinstance(obj, Timestamp):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# 导入项目模块
from src.data_adapter import DataAdapter
from src.rule_engine import RuleEngine
from src.evidence_generator import EvidenceGenerator
from src.cli_reporter import CLIReporter

# HTML 报告生成器（延迟导入，避免 Jinja2 未安装时影响 CLI）
try:
    from src.html_reporter import HTMLReporter
    HTML_REPORTER_AVAILABLE = True
except ImportError:
    HTML_REPORTER_AVAILABLE = False


class GhostBedDetector:
    """
    挂床骗保检测系统主类
    整合数据加载、规则引擎、证据链生成和报告输出
    """

    def __init__(self, input_dir: str, output_dir: str = None, min_evidence_score: int = 0, config_path: str = None):
        """
        初始化检测系统

        Args:
            input_dir: 数据输入目录
            output_dir: 报告输出目录（可选）
            min_evidence_score: 最小证据评分阈值（仅显示 >= 此值的记录）
            config_path: 规则配置文件路径（可选）
        """
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir) if output_dir else None
        self.min_evidence_score = min_evidence_score
        self.config_path = config_path

        # 初始化数据适配器
        self.data_adapter = None

        # 初始化各模块
        self.rule_engine = None
        self.evidence_generator = None
        self.cli_reporter = CLIReporter(use_color=True)

        # 检测结果
        self.violations = None
        self.evidence_reports = None
        self.summary_stats = None

    def load_data(self) -> bool:
        """
        加载数据

        Returns:
            是否加载成功
        """
        try:
            print("正在加载数据...")
            self.data_adapter = DataAdapter(str(self.input_dir))

            # 验证数据文件存在
            required_files = [
                'admission_records.csv',
                'his_billing_records.csv',
                'outpatient_records.csv',
                'order_records.csv'
            ]

            for filename in required_files:
                file_path = self.input_dir / filename
                if not file_path.exists():
                    print(f"警告：数据文件 {filename} 不存在")
                    return False

            print(f"  数据加载完成：")
            print(f"    - 住院登记记录: {len(self.data_adapter.get_all_patients())} 患者")
            return True

        except Exception as e:
            print(f"数据加载失败: {e}")
            return False

    def run_detection(self) -> bool:
        """
        运行规则引擎检测

        Returns:
            是否成功
        """
        try:
            print("正在运行规则引擎...")

            # 初始化规则引擎
            self.rule_engine = RuleEngine(self.data_adapter, config_path=self.config_path)

            # 运行所有检测规则
            self.violations = self.rule_engine.detect_all()

            # 统计各类型违规数量
            total_violations = sum(len(df) for df in self.violations.values() if df is not None and not df.empty)
            print(f"  检测到 {total_violations} 条可疑记录")

            for vtype, df in self.violations.items():
                if df is not None and not df.empty:
                    print(f"    - {vtype}: {len(df)} 条")

            return True

        except Exception as e:
            print(f"规则引擎运行失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def generate_evidence(self) -> bool:
        """
        生成证据链

        Returns:
            是否成功
        """
        try:
            print("正在生成证据链...")

            # 初始化证据链生成器
            self.evidence_generator = EvidenceGenerator(self.data_adapter)

            # 批量生成证据链
            self.evidence_reports = self.evidence_generator.generate_evidence_batch(self.violations)

            # 按最小证据评分过滤
            if self.min_evidence_score > 0:
                original_count = len(self.evidence_reports)
                self.evidence_reports = [
                    r for r in self.evidence_reports
                    if r['evidence_score'] >= self.min_evidence_score
                ]
                filtered_count = original_count - len(self.evidence_reports)
                if filtered_count > 0:
                    print(f"  过滤掉 {filtered_count} 条评分低于 {self.min_evidence_score} 的记录")

            # 生成汇总统计
            self.summary_stats = self.evidence_generator.get_summary_stats(self.evidence_reports)

            print(f"  生成 {len(self.evidence_reports)} 条证据链报告")
            print(f"  高风险: {self.summary_stats['high_risk_count']}  "
                  f"中风险: {self.summary_stats['medium_risk_count']}  "
                  f"低风险: {self.summary_stats['low_risk_count']}")

            return True

        except Exception as e:
            print(f"证据链生成失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def output_reports(self) -> bool:
        """
        输出报告（CLI 和 HTML）

        Returns:
            是否成功
        """
        try:
            # 输出 CLI 报告
            print("\n" + "=" * 60)
            self.cli_reporter.print_violation_report(self.evidence_reports, self.summary_stats)

            # 输出 JSON 结果
            if self.output_dir:
                self.output_dir.mkdir(parents=True, exist_ok=True)

                # 保存 JSON 结果
                json_output = self.output_dir / 'detection_results.json'
                with open(json_output, 'w', encoding='utf-8') as f:
                    json.dump({
                        'generated_at': datetime.now().isoformat(),
                        'summary': self.summary_stats,
                        'reports': self.evidence_reports
                    }, f, ensure_ascii=False, indent=2, cls=DateTimeEncoder)
                print(f"\n[JSON 结果已保存到: {json_output}]")

                # 生成 HTML 报告（如果 Jinja2 可用）
                if HTML_REPORTER_AVAILABLE:
                    try:
                        html_output = self.output_dir / 'detection_report.html'
                        html_reporter = HTMLReporter()
                        html_reporter.generate_html_report(
                            self.evidence_reports,
                            self.summary_stats,
                            str(html_output)
                        )
                        print(f"[HTML 报告已保存到: {html_output}]")
                    except Exception as e:
                        print(f"HTML 报告生成失败: {e}")

            return True

        except Exception as e:
            print(f"报告输出失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def run(self) -> bool:
        """
        运行完整检测流程

        Returns:
            是否全部成功
        """
        print("=" * 60)
        print("挂床骗保风险检测系统")
        print("=" * 60)
        print()

        # 1. 加载数据
        if not self.load_data():
            return False

        print()

        # 2. 运行检测
        if not self.run_detection():
            return False

        print()

        # 3. 生成证据链
        if not self.generate_evidence():
            return False

        print()

        # 4. 输出报告
        if not self.output_reports():
            return False

        print()
        print("=" * 60)
        print("检测完成")
        print("=" * 60)

        return True


def main():
    """
    命令行入口
    """
    parser = argparse.ArgumentParser(
        description='挂床骗保风险检测系统 - 用确定性规则检测住院骗保行为',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m src.main --input-dir data
  python -m src.main --input-dir data --output-dir output
  python -m src.main --input-dir data --min-evidence-score 50
        """
    )

    parser.add_argument(
        '--input-dir',
        type=str,
        default='data',
        help='数据输入目录（包含 admission_records.csv, his_billing_records.csv, outpatient_records.csv, order_records.csv）'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default=None,
        help='报告输出目录（可选，指定后生成 JSON 和 HTML 报告）'
    )

    parser.add_argument(
        '--min-evidence-score',
        type=int,
        default=0,
        help='最小证据评分阈值（仅显示 >= 此值的记录，默认 0 显示全部）'
    )

    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='规则配置文件路径（YAML格式，默认使用内置规则）'
    )

    args = parser.parse_args()

    # 创建并运行检测系统
    detector = GhostBedDetector(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        min_evidence_score=args.min_evidence_score,
        config_path=args.config
    )

    success = detector.run()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()