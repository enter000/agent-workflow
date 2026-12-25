import { readFileSync } from "node:fs";
import plugin from "../english-commits.js";

const { tool_input: input } = JSON.parse(readFileSync(0, "utf8"));
const found = plugin.problem(input?.command ?? "");
if (found) {
  console.error(found);
  process.exit(2);
}
