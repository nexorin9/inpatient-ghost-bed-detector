# Inpatient Ghost Bed Fraud Detection System

> A pure rule-based detection and evidence chain generation system for ghost bed insurance fraud

## Project Overview

This system is designed to detect "ghost bed" fraud behaviors in medical institutions. Using a pure rule engine (no LLM), it detects the following patterns:

- **Hospital stay days < Billing coverage time**: Short hospital stays generating high costs
- **Inpatient registered but all orders are outpatient**: Patient is registered as inpatient, but all orders are billed as outpatient
- **No substantive examination records**: No laboratory tests, examinations, or surgical orders during hospitalization
- **Split admission**: Readmission within a short period after discharge (interval < 7 days)

Outputs violation evidence chains and risk scores for proactive prevention by the medical insurance office.

## Core Modules

| Module | Description |
|--------|-------------|
| `src/data_simulator.py` | Data simulator, generates test inpatient/outpatient/order data |
| `src/data_adapter.py` | Data adapter layer, aligns multi-source data time windows |
| `src/rule_engine.py` | Rule engine, detects 4 types of ghost bed fraud patterns |
| `src/evidence_generator.py` | Evidence chain generator, calculates violation evidence strength scores |
| `src/cli_reporter.py` | CLI color report output module |
| `src/html_reporter.py` | HTML visualization report generator |
| `src/risk_visualizer.py` | Risk score visualization module |
| `src/exporter.py` | Data export functionality (CSV/Excel) |
| `src/audit_logger.py` | Audit logging module |

## Tech Stack

- **Python 3.10+**: Data processing, rule engine, CLI
- **TypeScript + Node.js**: Web visualization service
- **Pandas + NumPy**: Data processing
- **Jinja2 + Chart.js**: HTML report visualization
- **Colorama**: Terminal color output

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
npm install
```

### Generate Simulated Data

```bash
python -m src.data_simulator
```

### Run Detection

```bash
python -m src.main --input-dir data --output-dir output
```

### View HTML Report

```bash
# Start Web service
npm run start

# Visit http://localhost:3000
```

## Command Line Arguments

| Argument | Description |
|----------|-------------|
| `--input-dir` | Input data directory (default: data) |
| `--output-dir` | Output report directory (default: output) |
| `--min-evidence-score` | Minimum evidence score threshold (default: 50) |
| `--config` | Rule configuration file path (default: config/rules.yaml) |

## Rule Configuration

Rule thresholds can be adjusted in `config/rules.yaml`:

- `short_stay_threshold_days`: Short stay day threshold (default: 3)
- `short_stay_billing_threshold`: Short stay high billing threshold (default: 5000 CNY)
- `outpatient_ratio_threshold`: Outpatient billing ratio threshold (default: 0.8)
- `no_exam_stay_days`: No examination stay day threshold (default: 3)
- `split_admission_interval_days`: Split admission interval days (default: 7)

## Output Reports

- **CLI Report**: Terminal color output of violation summary
- **HTML Report**: `output/report.html`, contains risk distribution pie chart and patient list
- **CSV Export**: `output/violations.csv`

## Project Structure

```
inpatient-ghost-bed-detector/
├── README.md
├── README_EN.md
├── requirements.txt
├── package.json
├── tsconfig.json
├── .gitignore
├── buymeacoffee.png
├── data/           # Simulated data
├── src/            # Python source code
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
├── templates/       # Jinja2 templates
│   └── report.html
├── public/          # Web static resources
│   └── index.html
├── config/          # Rule configuration
│   └── rules.yaml
├── tests/           # Unit tests
└── output/          # Output reports
```
