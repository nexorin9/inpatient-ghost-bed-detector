/**
 * Web Server Entry Point - TypeScript Web Visualization Service
 * Provides API endpoints for viewing detection results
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

// Initialize Express app
const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Default paths
const defaultOutputPath = path.join(__dirname, '../../output/detection_results.json');
const defaultPublicPath = path.join(__dirname, '../../public');

/**
 * Load detection results from JSON file
 */
function loadDetectionResults(): DetectionResult | null {
  try {
    if (!fs.existsSync(defaultOutputPath)) {
      return null;
    }
    const content = fs.readFileSync(defaultOutputPath, 'utf-8');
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
  const htmlPath = path.join(defaultPublicPath, 'index.html');
  if (fs.existsSync(htmlPath)) {
    res.sendFile(htmlPath);
  } else {
    res.status(404).send('Report page not found. Please run Python main program first.');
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
    res.status(404).json({ error: 'Detection results not found. Please run the detection first.' });
  }
});

/**
 * GET /api/summary - Return violation summary statistics
 */
app.get('/api/summary', (req: Request, res: Response) => {
  const results = loadDetectionResults();
  if (results) {
    res.json({
      total_patients: results.total_patients,
      total_violations: results.violations.length,
      ...results.summary
    });
  } else {
    res.status(404).json({ error: 'Detection results not found.' });
  }
});

/**
 * Health check endpoint
 */
app.get('/api/health', (req: Request, res: Response) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

/**
 * Start web server
 */
function startServer() {
  app.listen(PORT, () => {
    console.log(`Web visualization server running at http://localhost:${PORT}`);
    console.log(`API endpoints:`);
    console.log(`  - GET /              : HTML report page`);
    console.log(`  - GET /api/results   : Detection results JSON`);
    console.log(`  - GET /api/summary   : Summary statistics`);
    console.log(`  - GET /api/health    : Health check`);
  });
}

// Run server
startServer();