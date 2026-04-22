/**
 * CLI Entry Point - TypeScript CLI Tool
 * Loads Python detection results and displays formatted output
 */

import * as fs from 'fs';
import * as path from 'path';

interface ViolationRecord {
  patient_id: string;
  admission_date: string;
  discharge_date: string;
  violation_types: string[];
  evidence_score: number;
  risk_level: string;
}

interface DetectionResult {
  total_patients: number;
  violations: ViolationRecord[];
  summary: {
    high_risk: number;
    medium_risk: number;
    low_risk: number;
  };
}

/**
 * Load detection results from JSON file
 */
function loadDetectionResults(jsonPath: string): DetectionResult {
  if (!fs.existsSync(jsonPath)) {
    throw new Error(`File not found: ${jsonPath}`);
  }
  const content = fs.readFileSync(jsonPath, 'utf-8');
  return JSON.parse(content);
}

/**
 * Format evidence score with color indicator
 */
function formatEvidenceScore(score: number): string {
  if (score >= 80) return `[${score}]`;
  if (score >= 60) return `[${score}]`;
  if (score >= 40) return `[${score}]`;
  return `[${score}]`;
}

/**
 * Format violation types as tags
 */
function formatViolationTypes(types: string[]): string {
  return types.join(', ');
}

/**
 * Print formatted violation table
 */
function printViolationTable(violations: ViolationRecord[]): void {
  console.log('\n=== 违规检测结果 ===\n');
  console.log('患者ID      | 入院日期   | 出院日期   | 违规类型                              | 证据评分 | 风险等级');
  console.log('------------|------------|------------|---------------------------------------|----------|----------');

  for (const v of violations) {
    const patientId = v.patient_id.padEnd(10);
    const admissionDate = v.admission_date.padEnd(10);
    const dischargeDate = v.discharge_date.padEnd(10);
    const violationTypes = v.violation_types.join('/').substring(0, 37).padEnd(39);
    const evidenceScore = formatEvidenceScore(v.evidence_score).padEnd(8);
    const riskLevel = v.risk_level;

    console.log(`${patientId} | ${admissionDate} | ${dischargeDate} | ${violationTypes} | ${evidenceScore} | ${riskLevel}`);
  }
}

/**
 * Print summary statistics
 */
function printSummary(summary: DetectionResult['summary']): void {
  console.log('\n=== 风险统计 ===\n');
  console.log(`高风险人数: ${summary.high_risk}`);
  console.log(`中风险人数: ${summary.medium_risk}`);
  console.log(`低风险人数: ${summary.low_risk}`);
}

/**
 * Main CLI function
 */
function main() {
  // Default paths
  const defaultInputPath = path.join(__dirname, '../../output/detection_results.json');

  // Check if results file exists, if not show placeholder
  if (!fs.existsSync(defaultInputPath)) {
    console.log('TypeScript CLI 工具已就绪');
    console.log('请先运行 Python 主程序生成检测结果: python -m src.main');
    console.log(`期待输入文件: ${defaultInputPath}`);
    return;
  }

  try {
    const results = loadDetectionResults(defaultInputPath);
    console.log(`\n检测完成: 共 ${results.total_patients} 名住院患者，发现 ${results.violations.length} 条违规记录\n`);
    printSummary(results.summary);
    printViolationTable(results.violations);
  } catch (error) {
    console.error('加载结果失败:', (error as Error).message);
  }
}

// Run CLI
main();