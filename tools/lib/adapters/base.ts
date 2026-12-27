/**
 * @fileoverview Adapter base factory
 * @module kb-tools/lib/adapters/base
 *
 * @description
 * Factory for creating language adapters with automatic fallback to shared checks.
 * Reduces boilerplate by allowing adapters to only implement language-specific checks
 * while inheriting common patterns from the shared check library.
 */

import { readdir } from "node:fs/promises";
import path from "node:path";
import type { CheckResult, CheckRunner, LanguageAdapter } from "../check-registry.js";
import { sharedChecks } from "../checks/shared.js";
import { fileExists, readBoundedText } from "../files.js";
import type { Language } from "../language-detection.js";

// ============================================================================
// Types
// ============================================================================

/**
 * Configuration for creating a language adapter
 */
export interface AdapterConfig {
	/** Language identifier */
	language: Language;
	/** Human-readable display name */
	displayName: string;
	/** Language-specific check runners */
	runners: Record<string, CheckRunner>;
}

// ============================================================================
// Factory Function
// ============================================================================

/**
 * Creates a language adapter with automatic fallback to shared checks.
 *
 * Language-specific checks take precedence over shared checks with the same ID.
 * This allows adapters to override common patterns when needed while still
 * benefiting from shared implementations for truly universal checks.
 *
 * @example
 * ```typescript
 * const goAdapter = createLanguageAdapter({
 *   language: "go",
 *   displayName: "Go",
 *   runners: {
 *     "linter-exists": async (ctx) => { ... },
 *     "type-checker-strict": async (ctx) => { ... },
 *   },
 * });
 * ```
 */
export function createLanguageAdapter(config: AdapterConfig): LanguageAdapter {
	const { language, displayName, runners } = config;

	return {
		language,
		displayName,

		getRunner(checkId: string): CheckRunner | undefined {
			// Language-specific runners take precedence
			if (runners[checkId]) {
				return runners[checkId];
			}

			// Fall back to shared checks
			if (sharedChecks[checkId]) {
				return sharedChecks[checkId];
			}

			return undefined;
		},
	};
}

// ============================================================================
// Source scanning
// ============================================================================

/** Directories that hold vendored, generated or environment files, not the project's own code. */
const SCAN_SKIP_DIRS = new Set([
	"node_modules",
	"vendor",
	"venv",
	"dist",
	"build",
	"target",
	"__pycache__",
	"site-packages",
]);

/**
 * A string literal (group 1) or a comment running to the end of the line. Scanning left to right,
 * strings before the comment are blanked and the comment is kept whole, quotes included.
 */
// shortcut: multi-line strings, and a stray quote before a comment that holds another quote (a regex literal `/'/` or
// JSX text "Don't"), are misread; use a tokenizer if they skew counts.
const PYTHON_STRING_OR_COMMENT = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|#.*/g;
const C_STRING_OR_COMMENT = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|\/[/*].*/g;

export interface SourceScanOptions {
	excludeFile?: (filename: string) => boolean;
	includeFile?: (filename: string) => boolean;
}

/** Files under `dir` with one of `extensions`; skipped and hidden directories are never entered, symlinks never followed. */
async function* sourceFiles(
	dir: string,
	extensions: ReadonlySet<string>,
	options?: SourceScanOptions,
): AsyncGenerator<string> {
	const entries = await readdir(dir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(dir, entry.name);
		if (entry.isDirectory()) yield* sourceFiles(full, extensions, options);
		else if (
			entry.isFile() &&
			extensions.has(path.extname(entry.name).slice(1)) &&
			(!options?.includeFile || options.includeFile(entry.name)) &&
			!options?.excludeFile?.(entry.name)
		) {
			yield full;
		}
	}
}

/**
 * Return true when any regular file under `root` matches `predicate`.
 * Hidden directories, SCAN_SKIP_DIRS, and symlinks are skipped.
 */
export async function hasMatchingFile(root: string, predicate: (filename: string) => boolean): Promise<boolean> {
	const entries = await readdir(root, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(root, entry.name);
		if (entry.isDirectory()) {
			if (await hasMatchingFile(full, predicate)) return true;
		} else if (entry.isFile() && predicate(entry.name)) {
			return true;
		}
	}
	return false;
}

function stripStringLiterals(line: string, file: string): string {
	const code = file.endsWith(".py") || file.endsWith(".pyi") ? PYTHON_STRING_OR_COMMENT : C_STRING_OR_COMMENT;
	return line.replace(code, (match, literal) => (literal === undefined ? match : '""'));
}

/**
 * Return true when any regular file under `root` matching `predicate` has a line matching `pattern`.
 * Hidden directories, SCAN_SKIP_DIRS, symlinks, and files larger than MAX_SCAN_BYTES are skipped.
 */
export async function hasMatchingFileContent(
	root: string,
	predicate: (filename: string) => boolean,
	pattern: RegExp,
): Promise<boolean> {
	const entries = await readdir(root, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (entry.name.startsWith(".") || SCAN_SKIP_DIRS.has(entry.name)) continue;
		const full = path.join(root, entry.name);
		if (entry.isDirectory()) {
			if (await hasMatchingFileContent(full, predicate, pattern)) return true;
		} else if (entry.isFile() && predicate(entry.name)) {
			const text = await readBoundedText(full);
			if (text === null) continue;
			for (const line of text.split("\n")) {
				if (pattern.test(line)) return true;
			}
		}
	}
	return false;
}

/**
 * Count source lines under `root` matching `pattern` in files with the given extensions.
 * String literals are ignored. Hidden directories (`.git`, `.venv`) and SCAN_SKIP_DIRS are not scanned; unreadable files are skipped.
 */
export async function countSourceMatches(
	root: string,
	extensions: readonly string[],
	pattern: RegExp,
	options?: SourceScanOptions,
): Promise<number> {
	let count = 0;
	for await (const file of sourceFiles(root, new Set(extensions), options)) {
		const text = await readBoundedText(file);
		if (text === null) continue;
		for (const line of text.split("\n")) {
			if (pattern.test(stripStringLiterals(line, file))) count++;
		}
	}
	return count;
}

/**
 * Return true when any source line under `root` matches `pattern`.
 * Short-circuits on first match; string literals, hidden dirs, SCAN_SKIP_DIRS, and symlinks are skipped.
 */
export async function hasSourceMatch(
	root: string,
	extensions: readonly string[],
	pattern: RegExp,
	options?: SourceScanOptions,
): Promise<boolean> {
	for await (const file of sourceFiles(root, new Set(extensions), options)) {
		const text = await readBoundedText(file);
		if (text === null) continue;
		for (const line of text.split("\n")) {
			if (pattern.test(stripStringLiterals(line, file))) return true;
		}
	}
	return false;
}

/**
 * Return true when any regular `.yml`/`.yaml` file directly inside `workflowsDir` has a line matching `pattern`.
 */
export async function hasWorkflowMatch(
	workflowsDir: string,
	pattern: RegExp | ((line: string) => boolean),
): Promise<boolean> {
	const entries = await readdir(workflowsDir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (!entry.isFile()) continue;
		if (!entry.name.endsWith(".yml") && !entry.name.endsWith(".yaml")) continue;
		const text = await readBoundedText(path.join(workflowsDir, entry.name));
		if (text === null) continue;
		for (const line of text.split("\n")) {
			const matched = typeof pattern === "function" ? pattern(line) : pattern.test(line);
			if (matched) return true;
		}
	}
	return false;
}

function stripOuterQuotes(value: string): string {
	if (value.length >= 2) {
		const first = value[0];
		const last = value[value.length - 1];
		if ((first === "'" && last === "'") || (first === '"' && last === '"')) {
			return value.slice(1, -1);
		}
	}
	return value;
}

function matchesCommandLine(rawLine: string, predicate: (cmd: string, args: readonly string[]) => boolean): boolean {
	const stripped = rawLine
		.trim()
		.replace(/(?:^|[ \t])#.*$/, "")
		.trim();
	if (!stripped) return false;
	for (const segment of stripped.split(/&&|\|\||[;|]/)) {
		const tokens = segment
			.trim()
			.split(/[ \t]+/)
			.filter(Boolean);
		let idx = 0;
		while (idx < tokens.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(tokens[idx] ?? "")) {
			idx++;
		}
		const cmd = tokens[idx];
		if (cmd && predicate(cmd, tokens.slice(idx + 1))) return true;
	}
	return false;
}

/**
 * Return true when any regular `.yml`/`.yaml` workflow directly inside `workflowsDir` executes a `run:` command
 * matching `predicate`. Comments, `name:`/`id:`/`uses:` values, and non-command lines are ignored.
 */
export async function hasWorkflowCommand(
	workflowsDir: string,
	predicate: (cmd: string, args: readonly string[]) => boolean,
): Promise<boolean> {
	const entries = await readdir(workflowsDir, { withFileTypes: true }).catch(() => []);
	for (const entry of entries) {
		if (!entry.isFile()) continue;
		if (!entry.name.endsWith(".yml") && !entry.name.endsWith(".yaml")) continue;
		const text = await readBoundedText(path.join(workflowsDir, entry.name));
		if (text === null) continue;
		let inRunBlock = false;
		let runIndent = 0;
		for (const rawLine of text.split("\n")) {
			const line = rawLine.endsWith("\r") ? rawLine.slice(0, -1) : rawLine;
			if (inRunBlock) {
				if (!line.trim()) continue;
				const indent = line.length - line.trimStart().length;
				if (indent > runIndent) {
					if (matchesCommandLine(line, predicate)) return true;
					continue;
				}
				inRunBlock = false;
			}
			const runMatch = /^([ \t]*(?:-[ \t]+)?)run:[ \t]*(.*)$/.exec(line);
			if (!runMatch) continue;
			const keyIndent = (runMatch[1] ?? "").length;
			const value = (runMatch[2] ?? "").trim();
			if (/^[|>][+-]?\d*$/.test(value)) {
				inRunBlock = true;
				runIndent = keyIndent;
				continue;
			}
			if (matchesCommandLine(stripOuterQuotes(value), predicate)) return true;
		}
	}
	return false;
}

/**
 * Find a task runner an agent can list tasks from: Makefile targets, a justfile, a Taskfile,
 * or one of `extraFiles` (the language's own runners).
 */
export async function findTaskRunner(appPath: string, extraFiles: readonly string[] = []): Promise<CheckResult> {
	// A rule line is `name [name...]:` or `::`; `NAME :=`, `::=` and `:::=` assign variables.
	const targets =
		(await readBoundedText(path.join(appPath, "Makefile")))?.match(/^[\w%$][\w./ \t%$()-]*:(?!:*=)/gm)?.length ?? 0;
	if (targets > 0)
		return {
			pass: true,
			configPath: "Makefile",
			details: `${targets} Makefile targets`,
		};
	for (const file of ["justfile", "Justfile", "Taskfile.yml", "Taskfile.yaml", ...extraFiles]) {
		if (await fileExists(path.join(appPath, file))) return { pass: true, configPath: file };
	}
	return { pass: false, details: "No task runner configured" };
}
