import { expect, test } from "bun:test";
import type { DetectedApp } from "./app-discovery.js";
import { type CheckResultWithMeta, defineCheck } from "./check-registry.js";
import { type AppScore, aggregateOrgScore, calculatePillarScores, getTopRecommendations } from "./scoring.js";

function makeApp(id: string): DetectedApp {
	return {
		id,
		name: id,
		path: `/tmp/${id}`,
		relativePath: id,
		type: "app",
		language: "typescript",
		manifest: "package.json",
		manifestPath: `/tmp/${id}/package.json`,
		isRoot: false,
	};
}

function makeResult(
	id: string,
	pillar: "style" | "build" | "testing" | "documentation" | "product",
	level: 1 | 2 | 3 | 4 | 5,
	pass: boolean,
	skipped = false,
): CheckResultWithMeta {
	return {
		pass,
		skipped,
		check: defineCheck(id, pillar, level, id),
	};
}

test("calculatePillarScores groups by pillar, excludes skipped checks, and preserves pillar order", () => {
	const scores = calculatePillarScores([
		makeResult("p1", "testing", 2, true),
		makeResult("p2", "testing", 3, false),
		makeResult("p3", "testing", 4, true, true),
		makeResult("s1", "style", 1, true),
		makeResult("b1", "build", 1, false, true),
	]);
	expect(scores.map((s) => s.pillar)).toEqual(["style", "build", "testing"]);
	expect(scores[0]).toMatchObject({
		passed: 1,
		total: 1,
		score: 100,
		level: 5,
	});
	expect(scores[1]).toMatchObject({ passed: 0, total: 0, score: 0, level: 1 });
	expect(scores[2]).toMatchObject({ passed: 1, total: 2, score: 50, level: 3 });
});

test("aggregateOrgScore handles empty input, multi-app averaging, modes, and skipped checks", () => {
	expect(aggregateOrgScore([], { mode: "strict" })).toMatchObject({
		apps: [],
		pillars: [],
		level: 1,
		score: 0,
		mode: "strict",
		totalChecks: 0,
		totalPassed: 0,
	});

	const appAChecks = [
		makeResult("s1", "style", 1, true),
		makeResult("t1", "testing", 2, true),
		makeResult("t2", "testing", 3, true, true),
	];
	const appBChecks = [makeResult("s1", "style", 1, false), makeResult("t1", "testing", 2, true)];
	const apps: AppScore[] = [
		{
			app: makeApp("a"),
			pillars: calculatePillarScores(appAChecks),
			level: 5,
			score: 100,
			checks: appAChecks,
			durationMs: 10,
		},
		{
			app: makeApp("b"),
			pillars: calculatePillarScores(appBChecks),
			level: 3,
			score: 50,
			checks: appBChecks,
			durationMs: 20,
		},
	];

	const weighted = aggregateOrgScore(apps, {
		mode: "weighted",
		pillarWeights: { style: 1, testing: 3 },
	});
	expect(weighted.totalChecks).toBe(4);
	expect(weighted.totalPassed).toBe(3);
	expect(weighted.score).toBe(87.5);
	expect(weighted.level).toBe(5);
	expect(weighted.pillars.map((p) => p.pillar)).toEqual(["style", "testing"]);
	expect(weighted.pillars[0]).toMatchObject({
		averageScore: 50,
		passed: 1,
		total: 2,
		level: 3,
	});

	const strict = aggregateOrgScore(apps, { mode: "strict" });
	expect(strict.level).toBe(3);
	expect(strict.score).toBe(75);

	const average = aggregateOrgScore(apps, { mode: "average" });
	expect(average.level).toBe(4);
	expect(average.score).toBe(75);
});

test("getTopRecommendations ranks failing non-skipped checks by weight and level and assigns impact", () => {
	const checks = [
		makeResult("doc-l1", "documentation", 1, false),
		makeResult("style-l2", "style", 2, false),
		makeResult("prod-l5", "product", 5, false),
		makeResult("doc-pass", "documentation", 1, true),
		makeResult("doc-skip", "documentation", 1, false, true),
	];
	const appScore: AppScore = {
		app: makeApp("web"),
		pillars: calculatePillarScores(checks),
		level: 2,
		score: 40,
		checks,
		durationMs: 5,
	};
	const recs = getTopRecommendations(appScore, 3);
	expect(recs.map((r) => ({ id: r.check.id, impact: r.impact }))).toEqual([
		{ id: "doc-l1", impact: "high" },
		{ id: "style-l2", impact: "medium" },
		{ id: "prod-l5", impact: "low" },
	]);
});
