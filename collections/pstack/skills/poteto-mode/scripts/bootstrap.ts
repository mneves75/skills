import { createHash } from "node:crypto";
import {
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

function commanderDigest(directory = commanderDirectory): string {
  const hash = createHash("sha256");
  try {
    const files = readdirSync(directory, { recursive: true })
      .map((name) => String(name).replaceAll("\\", "/"))
      .filter((name) => statSync(join(directory, name)).isFile())
      .sort();
    for (const name of files) {
      const content = readFileSync(join(directory, name));
      hash.update(`${name}\0${content.length}\0`).update(content);
    }
  } catch (error) {
    // Missing, or being replaced by another first run.
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return "";
    throw error;
  }
  return hash.digest("hex");
}

// First runs can overlap. A rename onto a folder with files fails, so a finished
// copy is never taken away from a process that is using it; only a wrong one is.
function installCommander(unpacked: string, staging: string): void {
  let failure: unknown;
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      renameSync(unpacked, commanderDirectory);
      return;
    } catch (error) {
      failure = error;
    }
    if (commanderDigest() === COMMANDER_SHA256) return;
    try {
      renameSync(commanderDirectory, join(staging, `replaced-${attempt}`));
    } catch (error) {
      failure = error;
    }
  }
  throw failure;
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

async function downloadCommander(): Promise<Buffer> {
  try {
    const response = await fetch(COMMANDER_URL, {
      signal: AbortSignal.timeout(60_000),
    });
    if (!response.ok) throw new Error(`the server answered ${response.status}`);
    return Buffer.from(await response.arrayBuffer());
  } catch (error) {
    console.error(
      `The first run downloads one package and could not: ${(error as Error).message}\nTo install it by hand, unpack ${COMMANDER_URL} and move its "package" folder to ${commanderDirectory}`
    );
    process.exit(1);
  }
}

// `bun install` obeys the package.json and bunfig.toml of a workspace around this
// folder: lifecycle scripts, overrides, a security scanner. Any of them can run
// code, so fetch the one pinned release directly and check it before unpacking.
export async function ensureDependenciesInstalled(): Promise<void> {
  if (commanderDigest() === COMMANDER_SHA256) return;

  const archive = await downloadCommander();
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
    const release = join(staging, "package");
    if (commanderDigest(release) !== COMMANDER_SHA256) {
      throw new Error("the unpacked commander does not match its pinned files");
    }
    installCommander(release, staging);
  } finally {
    rmSync(staging, { recursive: true, force: true });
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
