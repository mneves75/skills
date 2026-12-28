import { expect, test } from "bun:test";
import { mkdtemp, rm, symlink } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { sharedChecks } from "../../checks/shared.js";
import { parseCargoToml } from "./cargo-toml.js";
import { parseGoMod } from "./go-mod.js";
import { parsePackageJson } from "./package-json.js";

test("parsePackageJson extracts dependency kinds, metadata, and handles missing or invalid JSON", async () => {
	const dir = await mkdtemp(join(tmpdir(), "readiness-pkg-"));
	try {
		expect(await parsePackageJson(join(dir, "missing.json"))).toBeNull();

		const pkgPath = join(dir, "package.json");
		await Bun.write(pkgPath, "{invalid");
		expect(await parsePackageJson(pkgPath)).toBeNull();

		await Bun.write(
			pkgPath,
			JSON.stringify({
				name: "demo",
				version: "1.2.3",
				packageManager: "pnpm@9.0.0",
				workspaces: ["packages/*"],
				scripts: { test: "bun test" },
				dependencies: { hono: "^4.0.0" },
				peerDependencies: { zod: "^3.0.0" },
				optionalDependencies: { fsevents: "^2.0.0" },
				devDependencies: { typescript: "^7.0.0" },
			}),
		);
		const parsed = await parsePackageJson(pkgPath);
		expect(parsed).toMatchObject({
			name: "demo",
			version: "1.2.3",
			type: "pnpm",
			metadata: { packageManager: "pnpm@9.0.0", hasWorkspaces: true },
		});
		expect(parsed?.dependencies).toEqual([
			{ name: "hono", version: "^4.0.0", type: "production" },
			{ name: "zod", version: "^3.0.0", type: "peer" },
			{
				name: "fsevents",
				version: "^2.0.0",
				type: "optional",
				optional: true,
			},
		]);
		expect(parsed?.devDependencies).toEqual([{ name: "typescript", version: "^7.0.0", type: "development" }]);
	} finally {
		await rm(dir, { recursive: true, force: true });
	}
});

test("parsePackageJson detects package manager from lockfiles and packageManager prefixes", async () => {
	const cases = [
		{ field: "bun@1.5.0", lock: null, expected: "bun" },
		{ field: "yarn@4.0.0", lock: null, expected: "yarn" },
		{ field: "npm@10.0.0", lock: null, expected: "npm" },
		{ field: undefined, lock: "bun.lock", expected: "bun" },
		{ field: undefined, lock: "pnpm-lock.yaml", expected: "pnpm" },
		{ field: undefined, lock: "yarn.lock", expected: "yarn" },
		{ field: undefined, lock: null, expected: "npm" },
	] as const;

	for (const { field, lock, expected } of cases) {
		const dir = await mkdtemp(join(tmpdir(), "readiness-pm-"));
		try {
			const pkgPath = join(dir, "package.json");
			await Bun.write(pkgPath, JSON.stringify({ name: "pm", packageManager: field }));
			if (lock) await Bun.write(join(dir, lock), "");
			expect((await parsePackageJson(pkgPath))?.type).toBe(expected);
		} finally {
			await rm(dir, { recursive: true, force: true });
		}
	}
});

test("manifest parsers and shared package.json checks reject oversized and symlinked files", async () => {
	const nodeDir = await mkdtemp(join(tmpdir(), "readiness-bound-node-"));
	const otherDir = await mkdtemp(join(tmpdir(), "readiness-bound-other-"));
	const posDir = await mkdtemp(join(tmpdir(), "readiness-bound-pos-"));
	const outside = await mkdtemp(join(tmpdir(), "readiness-bound-outside-"));
	try {
		const pad = "x".repeat(1024 * 1024 + 16);
		const bigPkg = join(nodeDir, "package.json");
		const bigCargo = join(otherDir, "Cargo.toml");
		const bigGo = join(otherDir, "go.mod");
		await Bun.write(bigPkg, JSON.stringify({ name: "big", scripts: { setup: "echo hi", test: "bun test" }, pad }));
		await Bun.write(bigCargo, `[package]\nname = "big"\n#${pad}\n`);
		await Bun.write(bigGo, `module example.com/big\ngo 1.22\n// ${pad}\n`);
		expect(await parsePackageJson(bigPkg)).toBeNull();
		expect(await parseCargoToml(bigCargo)).toBeNull();
		expect(await parseGoMod(bigGo)).toBeNull();

		const makeCtx = (dirPath: string, manifestPath: string) => ({
			app: {
				id: "fixture",
				name: "fixture",
				path: dirPath,
				relativePath: ".",
				language: "typescript" as const,
				type: "app" as const,
				manifest: "package.json" as const,
				manifestPath,
				isRoot: true,
			},
			repoRoot: dirPath,
			options: { staticOnly: true, skipBuild: true, skipTests: true },
			depsCache: new Map(),
			commandCache: new Map(),
		});
		expect((await sharedChecks["task-definitions"]?.(makeCtx(nodeDir, bigPkg)))?.pass).toBe(false);
		expect((await sharedChecks["env-setup-script"]?.(makeCtx(nodeDir, bigPkg)))?.pass).toBe(false);

		const posPkg = join(posDir, "package.json");
		await Bun.write(posPkg, JSON.stringify({ name: "pos", scripts: { setup: "echo hi", test: "bun test" } }));
		expect((await sharedChecks["task-definitions"]?.(makeCtx(posDir, posPkg)))?.pass).toBe(true);
		expect((await sharedChecks["env-setup-script"]?.(makeCtx(posDir, posPkg)))?.pass).toBe(true);

		const extPkg = join(outside, "package.json");
		const extCargo = join(outside, "Cargo.toml");
		const extGo = join(outside, "go.mod");
		await Bun.write(extPkg, JSON.stringify({ name: "ext", scripts: { setup: "echo hi" } }));
		await Bun.write(extCargo, '[package]\nname = "ext"\n');
		await Bun.write(extGo, "module example.com/ext\ngo 1.22\n");
		const symNodeDir = await mkdtemp(join(tmpdir(), "readiness-bound-symnode-"));
		const symOtherDir = await mkdtemp(join(tmpdir(), "readiness-bound-symother-"));
		try {
			const symPkg = join(symNodeDir, "package.json");
			await symlink(extPkg, symPkg);
			await symlink(extCargo, join(symOtherDir, "Cargo.toml"));
			await symlink(extGo, join(symOtherDir, "go.mod"));
			expect(await parsePackageJson(symPkg)).toBeNull();
			expect(await parseCargoToml(join(symOtherDir, "Cargo.toml"))).toBeNull();
			expect(await parseGoMod(join(symOtherDir, "go.mod"))).toBeNull();
			expect((await sharedChecks["task-definitions"]?.(makeCtx(symNodeDir, symPkg)))?.pass).toBe(false);
			expect((await sharedChecks["env-setup-script"]?.(makeCtx(symNodeDir, symPkg)))?.pass).toBe(false);
		} finally {
			await rm(symNodeDir, { recursive: true, force: true });
			await rm(symOtherDir, { recursive: true, force: true });
		}
	} finally {
		await rm(nodeDir, { recursive: true, force: true });
		await rm(otherDir, { recursive: true, force: true });
		await rm(posDir, { recursive: true, force: true });
		await rm(outside, { recursive: true, force: true });
	}
});
