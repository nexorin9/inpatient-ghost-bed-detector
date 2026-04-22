"""
HTML 报告生成器 - 挂床骗保检测
使用 Jinja2 模板生成可视化 HTML 报告
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


class HTMLReporter:
    """
    HTML 报告生成器
    使用 Jinja2 模板生成可视化报告，包含：
    - 违规摘要统计卡片
    - 风险分布饼图（Chart.js）
    - 可疑患者列表（带证据强度条）
    """

    def __init__(self, template_dir: str = None):
        """
        初始化 HTML 报告生成器

        Args:
            template_dir: 模板目录路径（可选，默认为项目根目录的 templates/）
        """
        if template_dir:
            self.template_dir = Path(template_dir)
        else:
            # 默认为项目根目录的 templates/
            self.template_dir = Path(__file__).parent.parent / 'templates'

        self.template_file = self.template_dir / 'report.html'

        # 检查 Jinja2 是否可用
        self.jinja2_available = False
        try:
            from jinja2 import Environment, FileSystemLoader, select_autoescape
            self.jinja2_available = True
            self.env = Environment(
                loader=FileSystemLoader(str(self.template_dir)),
                autoescape=select_autoescape(['html', 'xml'])
            )
        except ImportError:
            # Jinja2 不可用，使用内置模板生成
            pass

    def generate_html_report(
        self,
        evidence_reports: List[Dict[str, Any]],
        summary_stats: Dict[str, Any],
        output_path: str
    ) -> bool:
        """
        生成 HTML 报告

        Args:
            evidence_reports: 证据链报告列表
            summary_stats: 汇总统计数据
            output_path: 输出文件路径

        Returns:
            是否生成成功
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # 准备报告数据
            report_data = self._prepare_report_data(evidence_reports, summary_stats)

            if self.jinja2_available and self.template_file.exists():
                # 使用 Jinja2 模板生成
                html_content = self._render_with_jinja2(report_data)
            else:
                # 使用内置模板生成
                html_content = self._render_with_internal_template(report_data)

            # 写入文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            return True

        except Exception as e:
            print(f"HTML 报告生成失败: {e}")
            raise

    def _prepare_report_data(
        self,
        evidence_reports: List[Dict[str, Any]],
        summary_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        准备报告数据

        Args:
            evidence_reports: 证据链报告列表
            summary_stats: 汇总统计数据

        Returns:
            报告数据字典
        """
        # 处理患者列表，添加序号和格式化
        patient_list = []
        for idx, report in enumerate(evidence_reports, 1):
            patient = {
                'index': idx,
                'patient_id': report.get('patient_id', 'UNKNOWN'),
                'violation_types': self._format_violation_types(report.get('violation_types', [])),
                'violation_count': report.get('violation_count', 0),
                'evidence_score': report.get('evidence_score', 0),
                'risk_level': report.get('risk_level', '低'),
                'admission_date': self._format_date(report.get('admission_date')),
                'discharge_date': self._format_date(report.get('discharge_date')),
                'evidence_details': self._prepare_evidence_details(report.get('evidence_details', [])),
                'risk_level_class': self._get_risk_level_class(report.get('risk_level', '低'))
            }
            patient_list.append(patient)

        # 准备风险分布数据（用于饼图）
        risk_distribution = {
            'high': summary_stats.get('high_risk_count', 0),
            'medium': summary_stats.get('medium_risk_count', 0),
            'low': summary_stats.get('low_risk_count', 0)
        }

        # 准备违规类型分布
        violation_type_counts = {}
        for report in evidence_reports:
            for vtype in report.get('violation_types', []):
                violation_type_counts[vtype] = violation_type_counts.get(vtype, 0) + 1

        return {
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'summary': {
                'total_patients': summary_stats.get('total_patients', 0),
                'high_risk_count': summary_stats.get('high_risk_count', 0),
                'medium_risk_count': summary_stats.get('medium_risk_count', 0),
                'low_risk_count': summary_stats.get('low_risk_count', 0),
                'avg_evidence_score': summary_stats.get('avg_evidence_score', 0),
                'max_evidence_score': summary_stats.get('max_evidence_score', 0),
                'min_evidence_score': summary_stats.get('min_evidence_score', 0)
            },
            'risk_distribution': risk_distribution,
            'violation_type_counts': violation_type_counts,
            'patient_list': patient_list
        }

    def _format_violation_types(self, violation_types: List[str]) -> str:
        """
        格式化违规类型名称（英文 -> 中文）

        Args:
            violation_types: 违规类型列表

        Returns:
            中文格式的违规类型字符串
        """
        type_mapping = {
            'short_stay_high_billing': '住院天数与费用不匹配',
            'inpatient_outpatient_mismatch': '在院但医嘱全在门诊',
            'no_substantial_exams': '无实质检查记录',
            'split_admission': '分解住院'
        }

        chinese_types = [type_mapping.get(vt, vt) for vt in violation_types]
        return ' / '.join(chinese_types)

    def _format_date(self, date_value) -> str:
        """
        格式化日期

        Args:
            date_value: 日期值

        Returns:
            格式化后的日期字符串
        """
        if date_value is None:
            return '-'
        if isinstance(date_value, str):
            # 尝试解析 ISO 格式日期
            try:
                dt = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                return dt.strftime('%Y-%m-%d')
            except:
                return date_value
        if hasattr(date_value, 'strftime'):
            return date_value.strftime('%Y-%m-%d')
        return str(date_value)

    def _prepare_evidence_details(self, evidence_details: List[Dict]) -> List[Dict]:
        """
        准备证据详情，添加中文标签

        Args:
            evidence_details: 证据详情列表

        Returns:
            处理后的证据详情
        """
        factor_mapping = {
            '极短住院天数': 'short_stay',
            '日均费用异常': 'daily_billing',
            '门诊费用占比异常': 'outpatient_ratio',
            '门诊vs住院费用': 'billing_comparison',
            '无实质检查记录': 'no_exam',
            '检查记录缺失': 'exam_missing',
            '分解住院': 'split_admission',
            '多违规模式叠加': 'multiple_violation'
        }

        result = []
        for detail in evidence_details:
            factor = detail.get('factor', '')
            result.append({
                'factor': factor,
                'factor_class': factor_mapping.get(factor, 'default'),
                'detail': detail.get('detail', ''),
                'score_contribution': detail.get('score_contribution', 0)
            })
        return result

    def _get_risk_level_class(self, risk_level: str) -> str:
        """
        获取风险等级对应的 CSS 类名

        Args:
            risk_level: 风险等级

        Returns:
            CSS 类名
        """
        mapping = {
            '高': 'risk-high',
            '中': 'risk-medium',
            '低': 'risk-low'
        }
        return mapping.get(risk_level, 'risk-low')

    def _render_with_jinja2(self, report_data: Dict[str, Any]) -> str:
        """
        使用 Jinja2 模板渲染

        Args:
            report_data: 报告数据

        Returns:
            HTML 字符串
        """
        template = self.env.get_template('report.html')
        return template.render(**report_data)

    def _render_with_internal_template(self, report_data: Dict[str, Any]) -> str:
        """
        使用内置模板渲染（Jinja2 不可用时）

        Args:
            report_data: 报告数据

        Returns:
            HTML 字符串
        """
        # 风险等级颜色配置
        risk_colors = {
            '高': '#dc3545',  # 红色
            '中': '#ffc107',  # 黄色
            '低': '#28a745'   # 绿色
        }

        # 饼图数据
        pie_chart_data = {
            'labels': ['高风险', '中风险', '低风险'],
            'data': [
                report_data['risk_distribution']['high'],
                report_data['risk_distribution']['medium'],
                report_data['risk_distribution']['low']
            ],
            'colors': [risk_colors['高'], risk_colors['中'], risk_colors['低']]
        }

        # 违规类型数据
        violation_types_html = ''
        for vtype, count in report_data['violation_type_counts'].items():
            violation_types_html += f'<li class="list-group-item">{vtype}: <strong>{count}</strong> 例</li>'

        # 患者列表HTML
        patient_rows_html = ''
        for patient in report_data['patient_list']:
            score_percent = patient['evidence_score']
            risk_color = risk_colors.get(patient['risk_level'], risk_colors['低'])

            evidence_items_html = ''
            for detail in patient['evidence_details']:
                if detail['score_contribution'] > 0:
                    evidence_items_html += f'<span class="evidence-tag">{detail["factor"]} +{detail["score_contribution"]}</span>'

            patient_rows_html += f'''
            <tr class="{patient['risk_level_class']}">
                <td>{patient['index']}</td>
                <td><code>{patient['patient_id']}</code></td>
                <td>{patient['violation_types']}</td>
                <td>{patient['admission_date']}</td>
                <td>{patient['discharge_date']}</td>
                <td>
                    <div class="evidence-bar-container">
                        <div class="evidence-bar" style="width: {score_percent}%; background-color: {risk_color};"></div>
                        <span class="evidence-score">{patient['evidence_score']}</span>
                    </div>
                </td>
                <td><span class="badge badge-{patient['risk_level_class']}">{patient['risk_level']}</span></td>
                <td>{evidence_items_html}</td>
            </tr>
            '''

        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>挂床骗保风险检测报告</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@4.6.2/dist/css/bootstrap.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        body {{
            padding: 20px;
            background-color: #f8f9fa;
        }}
        .report-header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .stat-card.high-risk {{ border-left: 4px solid #dc3545; }}
        .stat-card.medium-risk {{ border-left: 4px solid #ffc107; }}
        .stat-card.low-risk {{ border-left: 4px solid #28a745; }}
        .stat-value {{
            font-size: 2.5rem;
            font-weight: bold;
        }}
        .chart-container {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .patient-table {{
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .patient-table th {{
            background-color: #343a40;
            color: white;
        }}
        .evidence-bar-container {{
            position: relative;
            height: 20px;
            background-color: #e9ecef;
            border-radius: 10px;
            overflow: hidden;
        }}
        .evidence-bar {{
            position: absolute;
            top: 0;
            left: 0;
            height: 100%;
            border-radius: 10px;
            transition: width 0.3s ease;
        }}
        .evidence-score {{
            position: absolute;
            right: 5px;
            top: 50%;
            transform: translateY(-50%);
            font-size: 0.75rem;
            font-weight: bold;
            color: #333;
        }}
        .badge-risk-high {{ background-color: #dc3545; }}
        .badge-risk-medium {{ background-color: #ffc107; color: #333; }}
        .badge-risk-low {{ background-color: #28a745; }}
        .evidence-tag {{
            display: inline-block;
            background-color: #e9ecef;
            padding: 2px 8px;
            margin: 2px;
            border-radius: 4px;
            font-size: 0.8rem;
        }}
        .risk-high {{ background-color: rgba(220, 53, 69, 0.1); }}
        .risk-medium {{ background-color: rgba(255, 193, 7, 0.1); }}
        .risk-low {{ background-color: rgba(40, 167, 69, 0.1); }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            color: #6c757d;
        }}
    </style>
</head>
<body>
    <div class="container-fluid">
        <!-- 报告头部 -->
        <div class="report-header">
            <h1>🏥 挂床骗保风险检测报告</h1>
            <p class="mb-0">生成时间: {report_data['generated_at']}</p>
        </div>

        <!-- 统计卡片 -->
        <div class="row">
            <div class="col-md-3">
                <div class="stat-card">
                    <h5>可疑患者总数</h5>
                    <div class="stat-value text-primary">{report_data['summary']['total_patients']}</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card high-risk">
                    <h5>高风险</h5>
                    <div class="stat-value" style="color: #dc3545;">{report_data['summary']['high_risk_count']}</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card medium-risk">
                    <h5>中风险</h5>
                    <div class="stat-value" style="color: #ffc107;">{report_data['summary']['medium_risk_count']}</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stat-card low-risk">
                    <h5>低风险</h5>
                    <div class="stat-value" style="color: #28a745;">{report_data['summary']['low_risk_count']}</div>
                </div>
            </div>
        </div>

        <!-- 图表区域 -->
        <div class="row">
            <div class="col-md-6">
                <div class="chart-container">
                    <h5>风险分布</h5>
                    <canvas id="riskPieChart"></canvas>
                </div>
            </div>
            <div class="col-md-6">
                <div class="chart-container">
                    <h5>违规类型统计</h5>
                    <ul class="list-group">
                        {violation_types_html if violation_types_html else '<li class="list-group-item">暂无数据</li>'}
                    </ul>
                </div>
            </div>
        </div>

        <!-- 患者列表 -->
        <div class="patient-table">
            <table class="table table-striped table-hover mb-0">
                <thead>
                    <tr>
                        <th>序号</th>
                        <th>患者ID</th>
                        <th>违规类型</th>
                        <th>入院日期</th>
                        <th>出院日期</th>
                        <th style="width: 150px;">证据评分</th>
                        <th>风险等级</th>
                        <th>证据详情</th>
                    </tr>
                </thead>
                <tbody>
                    {patient_rows_html if patient_rows_html else '<tr><td colspan="8" class="text-center">暂无数据</td></tr>'}
                </tbody>
            </table>
        </div>

        <!-- 页脚 -->
        <div class="footer">
            <p>挂床骗保风险检测系统 | 数据仅供参考，以人工复核为准</p>
        </div>
    </div>

    <script>
        // 风险分布饼图
        const ctx = document.getElementById('riskPieChart').getContext('2d');
        new Chart(ctx, {{
            type: 'pie',
            data: {{
                labels: {pie_chart_data['labels']},
                datasets: [{{
                    data: {pie_chart_data['data']},
                    backgroundColor: {pie_chart_data['colors']},
                    borderWidth: 2,
                    borderColor: '#fff'
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'bottom'
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const value = context.raw;
                                const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0;
                                return context.label + ': ' + value + ' (' + percentage + '%)';
                            }}
                        }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>'''
        return html