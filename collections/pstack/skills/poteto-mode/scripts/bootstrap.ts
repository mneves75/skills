import { createHash } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  renameSync,
  rmSync,
  statSync,
} from "node:fs";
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
// The release and checksum that bun.lock pins, and the SHA-256 of its files as
// commanderDigest() computes it. Update all three together with bun.lock.
const COMMANDER_URL =
  "https://registry.npmjs.org/commander/-/commander-14.0.0.tgz";
const COMMANDER_SHA512 =
  "2uM9rYjPvyq39NwLRqaiLtWHyDC1FvryJDa2ATTVims5YAS4PupsEQsDvP14FqhFr0P49CYDugi59xaxJlTXRA==";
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

// `bun install` obeys the package.json and bunfig.toml of a workspace around this
// folder: lifecycle scripts, overrides, a security scanner. Any of them can run
// code, so fetch the one pinned release directly and check it before unpacking.
export async function ensureDependenciesInstalled(): Promise<void> {
  if (commanderDigest() === COMMANDER_SHA256) return;

  const response = await fetch(COMMANDER_URL);
  if (!response.ok) {
    throw new Error(`${COMMANDER_URL} answered ${response.status}`);
  }
  const archive = Buffer.from(await response.arrayBuffer());
  const checksum = createHash("sha512").update(archive).digest("base64");
  if (checksum !== COMMANDER_SHA512) {
    throw new Error(`${COMMANDER_URL} does not match its pinned checksum`);
  }
  mkdirSync(nodeModulesDirectory, { recursive: true });
  const staging = mkdtempSync(join(nodeModulesDirectory, ".commander-"));
  try {
    const unpacked = Bun.spawnSync(["tar", "-xzf", "-"], {
      cwd: staging,
      stdin: archive,
    });
    if (unpacked.exitCode !== 0) {
      throw new Error(`tar could not unpack commander: ${unpacked.stderr}`);
    }
    rmSync(commanderDirectory, { recursive: true, force: true });
    renameSync(join(staging, "package"), commanderDirectory);
  } finally {
    rmSync(staging, { recursive: true, force: true });
  }
  if (commanderDigest() !== COMMANDER_SHA256) {
    throw new Error(`${commanderDirectory} does not match its pinned files`);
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
