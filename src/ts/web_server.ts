/**
 * Web Server - TypeScript Express Server
 * Serves HTML report page and API endpoints for detection results visualization
 */

import express, { Request, Response } from 'express';
import cors from 'cors';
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

interface SummaryStats {
  total_patients: number;
  total_violations: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
}

// Initialize Express app
const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Paths
const outputPath = path.join(__dirname, '../../output/detection_results.json');
const publicPath = path.join(__dirname, '../../public');
const htmlPagePath = path.join(publicPath, 'index.html');

/**
 * Load detection results from JSON file
 */
function loadDetectionResults(): DetectionResult | null {
  try {
    if (!fs.existsSync(outputPath)) {
      console.warn(`Detection results file not found: ${outputPath}`);
      return null;
    }
    const content = fs.readFileSync(outputPath, 'utf-8');
    return JSON.parse(content);
  } catch (error) {
    console.error('Failed to load detection results:', (error as Error).message);
    return null;
  }
}

/**
 * GET / - Serve HTML report page
 */
app.get('/', (req: Request, res: Response) => {
  if (fs.existsSync(htmlPagePath)) {
    res.sendFile(htmlPagePath);
  } else {
    res.status(404).send(`
      <html>
        <head><title>Report Not Found</title></head>
        <body>
          <h1>Report page not found</h1>
          <p>Please run the Python main program first to generate detection results.</p>
          <p>Expected path: ${htmlPagePath}</p>
        </body>
      </html>
    `);
  }
});

/**
 * GET /api/results - Return detection results as JSON
 */
app.get('/api/results', (req: Request, res: Response) => {
  const results = loadDetectionResults();
  if (results) {
    res.json(results);
  } else {
    res.status(404).json({
      error: 'Detection results not found. Please run the detection first.',
      hint: 'Run: python -m src.main --input-dir data --output-dir output'
    });
  }
});

/**
 * GET /api/summary - Return violation summary statistics
 */
app.get('/api/summary', (req: Request, res: Response) => {
  const results = loadDetectionResults();
  if (results) {
    const summary: SummaryStats = {
      total_patients: results.total_patients,
      total_violations: results.violations.length,
      high_risk: results.summary.high_risk,
      medium_risk: results.summary.medium_risk,
      low_risk: results.summary.low_risk
    };
    res.json(summary);
  } else {
    res.status(404).json({ error: 'Detection results not found.' });
  }
});

/**
 * GET /api/health - Health check endpoint
 */
app.get('/api/health', (req: Request, res: Response) => {
  res.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    server: 'inpatient-ghost-bed-detector-web'
  });
});

/**
 * Start web server
 */
function startServer(): void {
  app.listen(PORT, () => {
    console.log(`Web visualization server running at http://localhost:${PORT}`);
    console.log(`API endpoints:`);
    console.log(`  - GET /              : HTML report page`);
    console.log(`  - GET /api/results   : Detection results JSON`);
    console.log(`  - GET /api/summary   : Summary statistics`);
    console.log(`  - GET /api/health    : Health check`);
  });
}

// Run server if this is the main module
startServer();

export { app, loadDetectionResults };