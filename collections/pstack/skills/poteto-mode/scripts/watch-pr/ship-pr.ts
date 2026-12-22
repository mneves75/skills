import {
  ensureDependenciesInstalled,
  enterCallerDirectory,
} from "../bootstrap.ts";

await ensureDependenciesInstalled();
const { main } = await import("./shipping-cli.ts");
enterCallerDirectory();
process.exitCode = await main(process.argv.slice(2));
