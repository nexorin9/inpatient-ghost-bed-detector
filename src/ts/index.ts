/**
 * TypeScript CLI Entry Point
 * Command-line tool for loading and displaying detection results
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { loadDetectionResults, formatResults, printTable } from './data_loader';

const program = new Command();

program
  .name('ghost-bed-detector-cli')
  .description('挂床骗保风险检测结果查看工具 - CLI')
  .version('1.0.0');

program
  .option('-i, --input <path>', '输入 JSON 文件路径', 'output/detection_results.json')
  .option('-o, --output <path>', '输出报告路径')
  .option('-f, --format <type>', '输出格式: table, json, summary', 'table')
  .action(async (options) => {
    try {
      const results = loadDetectionResults(options.input);
      const formatted = formatResults(results);

      switch (options.format) {
        case 'json':
          console.log(JSON.stringify(formatted, null, 2));
          break;

        case 'summary':
          console.log(chalk.bold('\n=== 挂床骗保检测摘要 ===\n'));
          console.log(chalk.green(`总患者数: ${chalk.bold(formatted.totalPatients)}`));
          console.log(chalk.red(`违规患者数: ${chalk.bold(formatted.violationCount)}`));
          console.log(chalk.bgRed(`高风险: ${formatted.highRisk}`));
          console.log(chalk.keyword('yellow')(`中风险: ${formatted.mediumRisk}`));
          console.log(chalk.green(`低风险: ${formatted.lowRisk}`));
          break;

        case 'table':
        default:
          console.log(chalk.bold.bgBlack.green('\n=== 挂床骗保检测报告 ===\n'));
          console.log(chalk.cyan(`总患者数: ${chalk.white(formatted.totalPatients)}`));
          console.log(chalk.cyan(`违规患者数: ${chalk.white(formatted.violationCount)}`));
          console.log('');

          if (formatted.violationCount > 0) {
            printTable(results.violations);
          } else {
            console.log(chalk.green('未检测到违规行为'));
          }
          break;
      }

      if (options.output) {
        const fs = require('fs');
        fs.writeFileSync(options.output, JSON.stringify(formatted, null, 2));
        console.log(chalk.green(`\n报告已保存到: ${options.output}`));
      }

    } catch (error) {
      console.error(chalk.red(`\n错误: ${(error as Error).message}`));
      process.exit(1);
    }
  });

program.parse();
