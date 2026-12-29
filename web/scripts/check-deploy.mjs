// Production upload gate. Run from web/ after Astro finishes.
import { appendFileSync } from "node:fs";
import { checkDeployBudget } from "./deploy-budget.mjs";

const { measurement, failures, types, largest } = checkDeployBudget("dist");
const report = [
  `## Pages artifact — ${failures.length ? "failed" : "passed"}`,
  "",
  measurement,
  "",
  ...failures.map((line) => `    ${line}`),
  "",
  "### Largest file types by total size",
  "",
  ...types.map((line) => `    ${line}`),
  "",
  "### Largest files in web/dist",
  "",
  ...largest.map((line) => `    ${line}`),
  "",
].join("\n");
console.log(report);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, report);
if (failures.length) process.exitCode = 1;
