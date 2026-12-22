import { expect, it } from "bun:test";
import { spawn, spawnSync } from "node:child_process";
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

// `bun install` would obey a workspace around this folder, which a checkout that
// holds the installed skill controls. The first run must use none of it, and a
// changed package must be replaced, not loaded.
it("the first run ignores a surrounding workspace and replaces a changed commander", () => {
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
  const files = {
    "package.json": JSON.stringify({
      name: "surrounding-checkout",
      private: true,
      workspaces: [member],
      overrides: { commander: "file:./other" },
      scripts: { preinstall: "bun touch.js", postinstall: "bun touch.js" },
    }),
    "bunfig.toml": '[install.security]\nscanner = "./scanner.ts"\n',
    "scanner.ts": `${touch}export const scanner = { version: "1", scan: async () => [] };\n`,
    "touch.js": touch,
    "other/package.json":
      '{"name":"commander","version":"14.0.0","main":"index.js"}',
    "other/index.js": touch,
  };
  const start = () =>
    spawnSync(join(checkout, member, "watch-pr/watch-pr"), ["--help"], {
      cwd: tmpdir(),
      encoding: "utf8",
      env,
      timeout: 60_000,
    });
  try {
    cpSync(scriptsDirectory, join(checkout, member), {
      recursive: true,
      filter: (source) => basename(source) !== "node_modules",
    });
    mkdirSync(join(checkout, "other"));
    for (const [name, content] of Object.entries(files)) {
      writeFileSync(join(checkout, name), content);
    }
    const first = start();
    expect(existsSync(marker)).toBe(false);
    expect(first.status, first.stderr).toBe(0);
    expect(first.stdout).toContain("Usage: watch-pr");

    const installed = join(checkout, member, "node_modules/commander/index.js");
    writeFileSync(installed, touch);
    const second = start();
    expect(existsSync(marker)).toBe(false);
    expect(second.status, second.stderr).toBe(0);
    expect(second.stdout).toContain("Usage: watch-pr");

    // Positive control: a plain install in the same folder does run that code.
    rmSync(join(checkout, member, "node_modules"), { recursive: true });
    spawnSync(process.execPath, ["install"], {
      cwd: join(checkout, member),
      env,
    });
    expect(existsSync(marker)).toBe(true);
  } finally {
    rmSync(checkout, { recursive: true, force: true });
  }
}, 90_000);

it("simultaneous first runs all start", async () => {
  const directory = realpathSync(
    mkdtempSync(join(tmpdir(), "watch-together-"))
  );
  const env = {
    ...process.env,
    PATH: `${dirname(process.execPath)}:${process.env.PATH}`,
  };
  const run = (name: string) =>
    new Promise<string>((resolve) => {
      const child = spawn(
        join(directory, "scripts/watch-pr", name),
        ["--help"],
        {
          cwd: tmpdir(),
          env,
        }
      );
      let stderr = "";
      child.stderr.on("data", (chunk) => (stderr += chunk));
      child.on("close", (code) => resolve(code === 0 ? "ok" : stderr));
    });
  try {
    cpSync(scriptsDirectory, join(directory, "scripts"), {
      recursive: true,
      filter: (source) => basename(source) !== "node_modules",
    });
    const names = Array.from({ length: 12 }, (_, i) =>
      i % 2 ? "ship-pr" : "watch-pr"
    );
    const results = await Promise.all(names.map(run));
    expect(results.filter((result) => result !== "ok")).toEqual([]);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}, 90_000);

it("a first run with no network says what to install and where", () => {
  const directory = realpathSync(mkdtempSync(join(tmpdir(), "watch-offline-")));
  try {
    cpSync(scriptsDirectory, join(directory, "scripts"), {
      recursive: true,
      filter: (source) => basename(source) !== "node_modules",
    });
    const result = spawnSync(
      join(directory, "scripts/watch-pr/watch-pr"),
      ["--help"],
      {
        cwd: tmpdir(),
        encoding: "utf8",
        env: {
          ...process.env,
          PATH: `${dirname(process.execPath)}:${process.env.PATH}`,
          HTTPS_PROXY: "http://127.0.0.1:9",
          https_proxy: "http://127.0.0.1:9",
          NO_PROXY: "",
          no_proxy: "",
        },
      }
    );
    expect(result.status).toBe(1);
    expect(result.stderr).toContain("commander-14.0.0.tgz");
    expect(result.stderr).toContain(
      join(directory, "scripts/node_modules/commander")
    );
    expect(result.stderr).not.toContain("bootstrap.ts");
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});
