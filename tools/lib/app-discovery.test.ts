import { afterEach, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { discoverApps } from "./app-discovery.js";

const directories: string[] = [];

afterEach(async () => {
	for (const directory of directories.splice(0)) {
		await rm(directory, { recursive: true, force: true });
	}
});

test("pnpm discovery bounds crafted lines and preserves ordinary quoted patterns", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-discovery-"));
	directories.push(directory);
	await Bun.write(
		join(directory, "pnpm-workspace.yaml"),
		[
			"packages:",
			`  - 'apps/${" ".repeat(65536)}tail'`,
			`  - '${"x".repeat(4096)}'`,
			"  - 'apps/*'   ",
			'  - "packages/*"\t',
			"  - modules/*",
		].join("\n"),
	);
	const start = performance.now();
	const result = await discoverApps(directory);
	expect(performance.now() - start).toBeLessThan(500);
	expect(result.workspaceConfig?.patterns).toEqual(["apps/*", "packages/*", "modules/*"]);
});

test("pnpm workspace keeps patterns across blank lines and comments", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-pnpm-"));
	directories.push(directory);
	await Bun.write(
		join(directory, "pnpm-workspace.yaml"),
		[
			"packages:",
			"  - 'apps/*' # app packages",
			"",
			"# separator comment",
			'  - "packages/*"',
			"catalog:",
			"  lodash: 4.17.21",
		].join("\n"),
	);
	const result = await discoverApps(directory);
	expect(result.workspaceConfig?.patterns).toEqual(["apps/*", "packages/*"]);
});

test("cargo workspace ignores comments and default-members and reads multiple members per line", async () => {
	const directory = await mkdtemp(join(tmpdir(), "readiness-cargo-ws-"));
	directories.push(directory);
	await Bun.write(
		join(directory, "Cargo.toml"),
		[
			"[workspace]",
			'# members = ["ignored"]',
			'default-members = ["only-default"]',
			"members = [",
			'  "crates/a", "crates/b",',
			'  "crates/c" # trailing comment',
			"]",
			"[package]",
			'name = "root"',
		].join("\n"),
	);
	const result = await discoverApps(directory);
	expect(result.workspaceConfig?.patterns).toEqual(["crates/a", "crates/b", "crates/c"]);
});

test("pnpm workspace preserves unquoted '#' inside paths and cargo preserves quoted ']' in members", async () => {
	const pnpmDir = await mkdtemp(join(tmpdir(), "readiness-pnpm-hash-"));
	directories.push(pnpmDir);
	await Bun.write(
		join(pnpmDir, "pnpm-workspace.yaml"),
		["packages:", "  - packages/a#1 # trailing comment"].join("\n"),
	);
	expect((await discoverApps(pnpmDir)).workspaceConfig?.patterns).toEqual(["packages/a#1"]);

	const cargoDir = await mkdtemp(join(tmpdir(), "readiness-cargo-bracket-"));
	directories.push(cargoDir);
	await Bun.write(join(cargoDir, "Cargo.toml"), ["[workspace]", "members = [\"crates/[a]\", 'crates/b']"].join("\n"));
	expect((await discoverApps(cargoDir)).workspaceConfig?.patterns).toEqual(["crates/[a]", "crates/b"]);
});

test("standalone cargo crate mentioning [workspace] in comment or description is not a monorepo", async () => {
	const commentDir = await mkdtemp(join(tmpdir(), "readiness-cargo-comment-"));
	directories.push(commentDir);
	await Bun.write(
		join(commentDir, "Cargo.toml"),
		["[package]", 'name = "solo"', 'version = "0.1.0"', "# [workspace]"].join("\n"),
	);
	const commentRes = await discoverApps(commentDir);
	expect(commentRes.workspaceConfig).toBeUndefined();
	expect(commentRes.isMonorepo).toBe(false);
	expect(commentRes.apps[0]?.type).toBe("app");

	const descDir = await mkdtemp(join(tmpdir(), "readiness-cargo-desc-"));
	directories.push(descDir);
	await Bun.write(
		join(descDir, "Cargo.toml"),
		["[package]", 'name = "solo"', 'version = "0.1.0"', 'description = "not a [workspace]"'].join("\n"),
	);
	const descRes = await discoverApps(descDir);
	expect(descRes.workspaceConfig).toBeUndefined();
	expect(descRes.isMonorepo).toBe(false);
	expect(descRes.apps[0]?.type).toBe("app");
});

test("discoverApps handles blank-line-heavy Cargo and pyproject manifests in linear time", async () => {
	const dir = await mkdtemp(join(tmpdir(), "readiness-blank-manifests-"));
	directories.push(dir);
	const blanks = "\n".repeat(160000);
	await Bun.write(join(dir, "Cargo.toml"), `[package]\n${blanks}name = "linear-rs"\nversion = "0.1.0"\n`);
	const start = Date.now();
	const res = await discoverApps(dir);
	expect(res.apps[0]?.name).toBe("linear-rs");
	expect(Date.now() - start).toBeLessThan(1000);
});

test("discoverApps skips oversized package.json, Cargo.toml, and pyproject.toml manifests", async () => {
	const pad = "x".repeat(1024 * 1024 + 16);

	const nodeDir = await mkdtemp(join(tmpdir(), "readiness-big-node-"));
	directories.push(nodeDir);
	await Bun.write(join(nodeDir, "package.json"), JSON.stringify({ name: "oversized-node", pad }));
	const nodeRes = await discoverApps(nodeDir);
	expect(nodeRes.apps[0]?.name).not.toBe("oversized-node");

	const rustDir = await mkdtemp(join(tmpdir(), "readiness-big-rust-"));
	directories.push(rustDir);
	await Bun.write(join(rustDir, "Cargo.toml"), `[package]\nname = "oversized-rust"\n#${pad}\n`);
	const rustRes = await discoverApps(rustDir);
	expect(rustRes.apps[0]?.name).not.toBe("oversized-rust");

	const pyDir = await mkdtemp(join(tmpdir(), "readiness-big-py-"));
	directories.push(pyDir);
	await Bun.write(join(pyDir, "pyproject.toml"), `[project]\nname = "oversized-py"\n#${pad}\n`);
	const pyRes = await discoverApps(pyDir);
	expect(pyRes.apps[0]?.name).not.toBe("oversized-py");
});
