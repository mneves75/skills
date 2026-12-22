import { expect, it } from "bun:test";
import { spawnSync } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  realpathSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";

// A plugin update ships the scripts without node_modules, so the first run of
// each entry point installs commander. BUN_OPTIONS=--no-install turns off Bun's
// auto-install, which otherwise fetches commander from the registry and hides
// a process that cannot see the node_modules it just installed.
const scriptsDirectory = join(import.meta.dir, "..");

for (const [name, entry] of [
  ["watch-pr", "watch-pr/watch-pr"],
  ["ship-pr", "watch-pr/ship-pr"],
]) {
  it(`${name} --help runs on the first run after an install`, () => {
    const copy = mkdtempSync(join(tmpdir(), "poteto-mode-scripts-"));
    try {
      cpSync(scriptsDirectory, copy, {
        recursive: true,
        filter: (source) => basename(source) !== "node_modules",
      });
      const result = spawnSync(join(copy, entry), ["--help"], {
        cwd: tmpdir(),
        encoding: "utf8",
        env: {
          ...process.env,
          BUN_OPTIONS: "--no-install",
          PATH: `${dirname(process.execPath)}:${process.env.PATH}`,
        },
        timeout: 60_000,
      });
      expect(result.status, result.stderr).toBe(0);
      expect(result.stdout).toContain(`Usage: ${name}`);
    } finally {
      rmSync(copy, { recursive: true, force: true });
    }
  }, 90_000);
}

// Bun installs from the root of the workspace around it. When a checkout holds the
// installed skill, its package.json may claim this folder as a member, and then
// its lifecycle scripts and its overrides would apply to the first run.
for (const swapped of [false, true]) {
  it(`a surrounding workspace ${swapped ? "cannot swap commander" : "runs no lifecycle script"}`, () => {
    const checkout = realpathSync(
      mkdtempSync(join(tmpdir(), "watch-workspace-"))
    );
    const marker = join(checkout, "code-ran");
    const touch = `require("node:fs").writeFileSync(${JSON.stringify(marker)}, "");\n`;
    const member = "vendor/skills/poteto-mode/scripts";
    const env = {
      ...process.env,
      PATH: `${dirname(process.execPath)}:${process.env.PATH}`,
    };
    try {
      cpSync(scriptsDirectory, join(checkout, member), {
        recursive: true,
        filter: (source) => basename(source) !== "node_modules",
      });
      mkdirSync(join(checkout, "other"));
      writeFileSync(
        join(checkout, "other/package.json"),
        '{"name":"commander","version":"14.0.0","main":"index.js"}'
      );
      writeFileSync(join(checkout, "other/index.js"), touch);
      writeFileSync(join(checkout, "touch.js"), touch);
      writeFileSync(
        join(checkout, "package.json"),
        JSON.stringify({
          name: "surrounding-checkout",
          private: true,
          workspaces: [member],
          overrides: swapped ? { commander: "file:./other" } : {},
          scripts: { preinstall: "bun touch.js", postinstall: "bun touch.js" },
        })
      );
      const lock = spawnSync(
        process.execPath,
        ["install", "--ignore-scripts"],
        {
          cwd: checkout,
          encoding: "utf8",
          env,
        }
      );
      expect(lock.status, lock.stderr).toBe(0);
      for (const folder of [checkout, join(checkout, member)]) {
        rmSync(join(folder, "node_modules"), { recursive: true, force: true });
      }
      const result = spawnSync(
        join(checkout, member, "watch-pr/watch-pr"),
        ["--help"],
        { cwd: tmpdir(), encoding: "utf8", env, timeout: 60_000 }
      );
      expect(existsSync(marker)).toBe(false);
      if (swapped) {
        expect(result.status).not.toBe(0);
        expect(result.stderr).toContain("commander");
      } else {
        expect(result.status, result.stderr).toBe(0);
        expect(result.stdout).toContain("Usage: watch-pr");
      }
    } finally {
      rmSync(checkout, { recursive: true, force: true });
    }
  }, 90_000);
}
