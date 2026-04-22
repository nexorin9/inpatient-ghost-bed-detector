/**
 * Data Loader Module
 * Loads and formats Python detection results
 */

import * as fs from 'fs';

export interface ViolationRecord {
  patient_id: string;
  admission_date: string;
  discharge_date: string;
  violation_types: string[];
  evidence_score: number;
  risk_level: string;
}

export interface DetectionResult {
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
export function loadDetectionResults(jsonPath: string): DetectionResult {
  if (!fs.existsSync(jsonPath)) {
    throw new Error(`File not found: ${jsonPath}`);
  }
  const content = fs.readFileSync(jsonPath, 'utf-8');
  return JSON.parse(content);
}

/**
 * Format evidence score with risk indicator
 */
export function formatEvidenceScore(score: number): string {
  if (score >= 80) return `高(${score})`;
  if (score >= 60) return `中(${score})`;
  if (score >= 40) return `中低(${score})`;
  return `低(${score})`;
}

/**
 * Format violation types as comma-separated string
 */
export function formatViolationTypes(types: string[]): string {
  return types.join(', ');
}

/**
 * Format detection results for display
 */
export function formatResults(results: DetectionResult): {
  totalPatients: number;
  violationCount: number;
  highRisk: number;
  mediumRisk: number;
  lowRisk: number;
  formattedViolations: Array<{
    patientId: string;
    admissionDate: string;
    dischargeDate: string;
    violationTypes: string;
    evidenceScore: string;
    riskLevel: string;
  }>;
} {
  return {
    totalPatients: results.total_patients,
    violationCount: results.violations.length,
    highRisk: results.summary.high_risk,
    mediumRisk: results.summary.medium_risk,
    lowRisk: results.summary.low_risk,
    formattedViolations: results.violations.map(v => ({
      patientId: v.patient_id,
      admissionDate: v.admission_date,
      dischargeDate: v.discharge_date,
      violationTypes: formatViolationTypes(v.violation_types),
      evidenceScore: formatEvidenceScore(v.evidence_score),
      riskLevel: v.risk_level,
    })),
  };
}

/**
 * Print violation table to console
 */
export function printTable(violations: ViolationRecord[]): void {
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