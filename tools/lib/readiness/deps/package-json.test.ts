import { expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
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
