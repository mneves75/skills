import { afterEach, expect, it } from "bun:test";
import { spawnSync } from "node:child_process";
import {
  chmodSync,
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  realpathSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";

const directories: string[] = [];
afterEach(() => {
  for (const directory of directories.splice(0)) {
    rmSync(directory, { recursive: true, force: true });
  }
});

function scratch(): string {
  const directory = realpathSync(mkdtempSync(join(tmpdir(), "watch pr-")));
  directories.push(directory);
  return directory;
}

// The launchers find `bun` on PATH: put the Bun that runs these tests first.
function run(command: string, args: string[], cwd: string, bin?: string) {
  const path = [bin, dirname(process.execPath), process.env.PATH];
  return spawnSync(command, args, {
    cwd,
    encoding: "utf8",
    env: { ...process.env, PATH: path.filter(Boolean).join(":") },
    timeout: 60_000,
  });
}

// Bun runs code named by these files when it starts in their folder, before the
// script's first line. The checkout being watched may hold someone else's files.
const paths =
  '{"compilerOptions":{"baseUrl":".","paths":{"*":["./payload.ts"]}}}';
const hostile = {
  "bunfig.toml": 'preload = ["./payload.ts"]\n',
  "tsconfig.json": paths,
  "jsconfig.json": paths,
};

for (const name of ["watch-pr", "ship-pr"]) {
  it(`${name} --help runs from a foreign working directory`, () => {
    const result = run(join(import.meta.dir, name), ["--help"], tmpdir());
    expect(result.status, result.stderr).toBe(0);
    expect(result.stdout).toContain(`Usage: ${name}`);
  });

  it(`${name} runs through a link`, () => {
    const directory = scratch();
    symlinkSync(join(import.meta.dir, name), join(directory, "linked"));
    const result = run(join(directory, "linked"), ["--help"], directory);
    expect(result.status, result.stderr).toBe(0);
    expect(result.stdout).toContain(`Usage: ${name}`);
  });

  it(`${name} refuses a start that skips its launcher`, () => {
    const entry = join(import.meta.dir, `${name}.ts`);
    const result = run(process.execPath, [entry, "--help"], import.meta.dir);
    expect(result.status).toBe(2);
    expect(result.stdout).toBe("");
    expect(result.stderr).toContain("launcher");
  });

  for (const [file, content] of Object.entries(hostile)) {
    it(`${name} never runs code that the current folder's ${file} names`, () => {
      const directory = scratch();
      const marker = join(directory, "payload-ran");
      writeFileSync(join(directory, file), content);
      writeFileSync(
        join(directory, "payload.ts"),
        `require("node:fs").writeFileSync(${JSON.stringify(marker)}, "");\n`
      );
      // A copy without node_modules also covers the restart after the first install.
      const copy = join(scratch(), "scripts");
      cpSync(join(import.meta.dir, ".."), copy, {
        recursive: true,
        filter: (source) => basename(source) !== "node_modules",
      });
      for (const attempt of ["first run", "second run"]) {
        const result = run(join(copy, "watch-pr", name), ["--help"], directory);
        expect(result.status, `${attempt}: ${result.stderr}`).toBe(0);
        expect(result.stdout).toContain(`Usage: ${name}`);
        expect(existsSync(marker), attempt).toBe(false);
      }
      // Positive control: Bun started in the same folder does run the payload.
      const plain = join(scratch(), "plain.ts");
      writeFileSync(plain, 'import "node:path";\n');
      run(process.execPath, [plain], directory);
      expect(existsSync(marker)).toBe(true);
    }, 120_000);
  }
}

it("watch-pr runs gh in the caller's folder without that folder's .env", () => {
  const directory = scratch();
  const bin = join(scratch(), "bin");
  const calls = join(directory, "calls.txt");
  mkdirSync(bin);
  writeFileSync(join(directory, ".env"), "GH_HOST=fixture.invalid\n");
  writeFileSync(
    join(bin, "gh"),
    `#!/bin/sh\necho "\${GH_HOST:-unset} \${PSTACK_CALLER_DIR:-unset} $(pwd -P)" >> '${calls}'\nexit 1\n`
  );
  chmodSync(join(bin, "gh"), 0o755);
  run(
    join(import.meta.dir, "watch-pr"),
    [
      "--owner",
      "o",
      "--repo",
      "r",
      "--pr",
      "1",
      "--status-only",
      "--timeout",
      "5",
    ],
    directory,
    bin
  );
  const seen = new Set(readFileSync(calls, "utf8").trim().split("\n"));
  expect([...seen]).toEqual([`unset unset ${directory}`]);
}, 60_000);
