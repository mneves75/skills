import {
  ensureDependenciesInstalled,
  enterCallerDirectory,
} from "../bootstrap.ts";

ensureDependenciesInstalled();
const { main } = await import("./cli.ts");
enterCallerDirectory();
process.exitCode = await main(process.argv.slice(2));
