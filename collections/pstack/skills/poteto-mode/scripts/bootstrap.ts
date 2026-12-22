import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

// This tooling is bun-only (import.meta.dir, Bun.spawnSync, bun.lock). Fail with a
// clear message instead of an opaque `import.meta.dir is undefined` crash under node.
if (typeof Bun === "undefined") {
  console.error(
    "pstack poteto-mode tooling requires bun (https://bun.sh). Install bun, then re-run."
  );
  process.exit(1);
}

const scriptsDirectory = import.meta.dir;
const nodeModulesDirectory = join(scriptsDirectory, "node_modules");
const commanderDirectory = join(nodeModulesDirectory, "commander");
// SHA-256 of every file in commander 14.0.0, the version bun.lock pins, as
// commanderDigest() computes it. Update it together with bun.lock.
const COMMANDER_SHA256 =
  "0ae8456cbd8a4ef2dc45b83fb273a03614936f1ec37d3e13183ba9d4f78aaca3";

function commanderDigest(): string {
  if (!existsSync(commanderDirectory)) return "";
  const hash = createHash("sha256");
  const files = readdirSync(commanderDirectory, { recursive: true })
    .map((name) => String(name).replaceAll("\\", "/"))
    .filter((name) => statSync(join(commanderDirectory, name)).isFile())
    .sort();
  for (const name of files) {
    const content = readFileSync(join(commanderDirectory, name));
    hash.update(`${name}\0${content.length}\0`).update(content);
  }
  return hash.digest("hex");
}

// The launchers start Bun in their own folder, because Bun runs code named by
// settings files in the folder it starts in. Call this after every import.
export function enterCallerDirectory(): void {
  const caller = process.env.PSTACK_CALLER_DIR;
  if (!caller) {
    console.error(
      "Start this command with its launcher, the file of the same name without .ts."
    );
    process.exit(2);
  }
  delete process.env.PSTACK_CALLER_DIR;
  process.chdir(caller);
  process.env.PWD = process.cwd();
}

export function ensureDependenciesInstalled(): void {
  if (commanderDigest() === COMMANDER_SHA256) return;

  // Bun may install from a workspace around this folder, with that workspace's
  // scripts and overrides. So run no scripts, and check what was installed.
  const result = Bun.spawnSync(
    [
      process.execPath,
      "install",
      "--frozen-lockfile",
      "--production",
      "--ignore-scripts",
    ],
    { cwd: scriptsDirectory }
  );
  if (result.exitCode !== 0) {
    process.stdout.write(result.stdout);
    process.stderr.write(result.stderr);
    throw new Error(
      `bun install --frozen-lockfile exited with status ${result.exitCode}`
    );
  }
  if (commanderDigest() !== COMMANDER_SHA256) {
    throw new Error(
      `${commanderDirectory} is not the pinned commander release, so it was not loaded. A package.json above this folder may replace it. Install the skill outside that project, or remove the folder and run again.`
    );
  }

  const restarted = Bun.spawnSync([process.execPath, ...process.argv.slice(1)], {
    cwd: process.cwd(),
    env: process.env,
    stdin: "inherit",
    stdout: "inherit",
    stderr: "inherit",
  });
  process.exit(restarted.exitCode ?? 1);
}
