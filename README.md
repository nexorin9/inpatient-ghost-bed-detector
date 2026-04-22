# 挂床骗保风险检测系统

> 挂床骗保风险纯规则检测与证据链生成系统

## 项目概述

本系统用于检测医疗机构中的「挂床骗保」风险行为。采用纯规则引擎（无 LLM）检测以下模式：

- **住院天数 < 结算费用覆盖时间**：住院天数过短但产生大量费用
- **在院但医嘱全在门诊**：住院登记显示在院，但医嘱全部或大部分在门诊收费
- **无实质检查记录**：住院期间无任何检验、检查、手术医嘱
- **分解住院**：出院后短期内再次入院（间隔 < 7 天）

输出违规证据链和风险评分，供医保办主动防控使用。

## 核心模块

| 模块 | 说明 |
|------|------|
| `src/data_simulator.py` | 数据模拟器，生成测试用住院/门诊/医嘱数据 |
| `src/data_adapter.py` | 数据适配层，对齐多数据源时间窗口 |
| `src/rule_engine.py` | 规则引擎，检测4种挂床骗保模式 |
| `src/evidence_generator.py` | 证据链生成器，计算违规证据强度评分 |
| `src/cli_reporter.py` | CLI 彩色报告输出模块 |
| `src/html_reporter.py` | HTML 可视化报告生成器 |
| `src/risk_visualizer.py` | 风险评分可视化模块 |
| `src/exporter.py` | 数据导出功能（CSV/Excel） |
| `src/audit_logger.py` | 审计日志模块 |

## 技术栈

- **Python 3.10+**：数据处理、规则引擎、CLI
- **TypeScript + Node.js**：Web 可视化服务
- **Pandas + NumPy**：数据处理
- **Jinja2 + Chart.js**：HTML 报告可视化
- **Colorama**：终端彩色输出

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
npm install
```

### 生成模拟数据

```bash
python -m src.data_simulator
```

### 运行检测

```bash
python -m src.main --input-dir data --output-dir output
```

### 查看 HTML 报告

```bash
# 启动 Web 服务
npm run start

# 访问 http://localhost:3000
```

## 命令行参数

| 参数 | 说明 |
|------|------|
| `--input-dir` | 输入数据目录（默认：data） |
| `--output-dir` | 输出报告目录（默认：output） |
| `--min-evidence-score` | 最低证据评分阈值（默认：50） |
| `--config` | 规则配置文件路径（默认：config/rules.yaml） |

## 规则配置

规则阈值可在 `config/rules.yaml` 中调整：

- `short_stay_threshold_days`：短住院天数阈值（默认：3）
- `short_stay_billing_threshold`：短住院高费用阈值（默认：5000 元）
- `outpatient_ratio_threshold`：门诊费用占比阈值（默认：0.8）
- `no_exam_stay_days`：无检查住院天数阈值（默认：3）
- `split_admission_interval_days`：分解住院间隔天数（默认：7）

## 输出报告

- **CLI 报告**：终端彩色输出违规摘要
- **HTML 报告**：`output/report.html`，包含风险分布饼图和患者列表
- **CSV 导出**：`output/violations.csv`

## 项目结构

```
inpatient-ghost-bed-detector/
├── README.md
├── requirements.txt
├── package.json
├── tsconfig.json
├── .gitignore
├── buymeacoffee.png
├── data/           # 模拟数据
├── src/            # Python 源码
│   ├── __init__.py
│   ├── main.py
│   ├── data_simulator.py
│   ├── data_adapter.py
│   ├── rule_engine.py
│   ├── evidence_generator.py
│   ├── cli_reporter.py
│   ├── html_reporter.py
│   ├── risk_visualizer.py
│   ├── exporter.py
│   └── audit_logger.py
├── templates/       # Jinja2 模板
│   └── report.html
├── public/          # Web 静态资源
│   └── index.html
├── config/          # 规则配置
│   └── rules.yaml
├── tests/           # 单元测试
└── output/          # 输出报告
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
