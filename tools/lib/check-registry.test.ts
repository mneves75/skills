import { expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { type CheckContext, CheckRegistry, defineCheck, runCachedCommand, runWithTimeout } from "./check-registry.js";
import { getContextDependencies } from "./readiness/deps/index.js";

test("timeout kills its subprocess and awaits exit before rejecting", async () => {
	const child = Bun.spawn([process.execPath, "-e", 'console.log("ready"); setInterval(() => {}, 1000)'], {
		stdout: "pipe",
		stderr: "pipe",
	});
	try {
		const reader = child.stdout.getReader();
		await reader.read();
		reader.releaseLock();
		await expect(
			runWithTimeout(child.exited, 20, async () => {
				child.kill("SIGKILL");
				await child.exited;
			}),
		).rejects.toThrow("Timeout");
		expect(child.signalCode).toBe("SIGKILL");
	} finally {
		child.kill("SIGKILL");
		await child.exited;
	}
});

test("fast work returns its output without cancellation", async () => {
	let cancelled = false;
	expect(
		await runWithTimeout(Promise.resolve("command output"), 1000, async () => {
			cancelled = true;
		}),
	).toBe("command output");
	expect(cancelled).toBe(false);
});

for (const outcome of ['Promise.resolve("output")', 'Promise.reject(new Error("failed"))']) {
	test(`settled work clears its deadline timer: ${outcome}`, async () => {
		const script = `
			import { runWithTimeout } from ${JSON.stringify(new URL("./check-registry.ts", import.meta.url).pathname)};
			try { await runWithTimeout(${outcome}, 60000, async () => {}); } catch {}
			console.log("settled");
		`;
		const child = Bun.spawn([process.execPath, "--eval", script], {
			stdout: "pipe",
			stderr: "pipe",
		});
		let guard: ReturnType<typeof setTimeout> | undefined;
		try {
			const reader = child.stdout.getReader();
			await reader.read();
			reader.releaseLock();
			const exitCode = await Promise.race([
				child.exited,
				new Promise<null>((resolve) => {
					guard = setTimeout(() => resolve(null), 500);
				}),
			]);
			expect(exitCode).toBe(0);
		} finally {
			clearTimeout(guard);
			child.kill("SIGKILL");
			await child.exited;
		}
	});
}

test("CheckRegistry.runAllChecks bounds concurrency, preserves order, isolates failures, and memoizes depsCache", async () => {
	const registry = new CheckRegistry();
	const count = 10;
	const gates = Array.from({ length: count }, () => Promise.withResolvers<void>());
	let inFlight = 0;
	let peak = 0;
	let serialInFlight = 0;
	let serialPeak = 0;
	const order: string[] = [];
	const checks = [
		...gates.map((_, i) => defineCheck(`c${i}`, "style", 1, `Check ${i}`)),
		defineCheck("s0", "testing", 2, "Serial 0", { serial: true }),
		defineCheck("s1", "testing", 2, "Serial 1", { serial: true }),
	];
	registry.registerChecks(checks);
	registry.registerAdapter({
		language: "typescript",
		displayName: "TypeScript",
		getRunner(checkId) {
			if (checkId.startsWith("s")) {
				return async () => {
					serialInFlight++;
					serialPeak = Math.max(serialPeak, serialInFlight);
					await Promise.resolve();
					order.push(checkId);
					serialInFlight--;
					return { pass: true, details: checkId };
				};
			}
			const idx = Number(checkId.slice(1));
			return async () => {
				inFlight++;
				peak = Math.max(peak, inFlight);
				if (inFlight === 6 || idx >= 6) {
					for (const g of gates) g.resolve();
				}
				await gates[idx]?.promise;
				order.push(checkId);
				inFlight--;
				if (idx === 3) throw new Error("boom");
				return { pass: true, details: checkId };
			};
		},
	});
	const dir = await mkdtemp(join(tmpdir(), "readiness-reg-"));
	try {
		await Bun.write(join(dir, "package.json"), '{"name":"memo"}');
		const ctx: CheckContext = {
			app: {
				id: ".",
				name: "memo",
				path: dir,
				relativePath: ".",
				type: "app",
				language: "typescript",
				manifest: "package.json",
				manifestPath: join(dir, "package.json"),
				isRoot: true,
			},
			repoRoot: dir,
			options: {},
		};
		const results = await registry.runAllChecks(ctx);
		expect(peak).toBeGreaterThan(1);
		expect(peak).toBeLessThanOrEqual(6);
		expect(serialPeak).toBe(1);
		expect(order.slice(-2)).toEqual(["s0", "s1"]);
		expect(results.map((r) => r.check.id)).toEqual([...gates.map((_, i) => `c${i}`), "s0", "s1"]);
		expect(results[3]?.pass).toBe(false);
		expect(results[3]?.details).toBe("boom");
		expect(results.filter((r) => r.check.id !== "c3").every((r) => r.pass)).toBe(true);
		const first = getContextDependencies(ctx);
		const second = getContextDependencies(ctx);
		expect(second).toBe(first);
		expect((await first)?.name).toBe("memo");
		let runs = 0;
		const cmd1 = await runCachedCommand(ctx, "bun test", async () => {
			runs++;
		});
		const cmd2 = await runCachedCommand(ctx, "bun test", async () => {
			runs++;
		});
		expect(runs).toBe(1);
		expect(cmd1.ok).toBe(true);
		expect(cmd2.ok).toBe(true);
	} finally {
		await rm(dir, { recursive: true, force: true });
	}
});
