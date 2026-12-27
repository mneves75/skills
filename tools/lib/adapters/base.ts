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

export const LINE_SPLIT_RE = /\r\n|\r|\n|\u2028|\u2029/;

const MAKEFILE_TARGET_RE = /^[\w%$][\w./ \t%$()-]*:(?!:*=)/;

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
			for (const line of text.split(LINE_SPLIT_RE)) {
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
		for (const line of text.split(LINE_SPLIT_RE)) {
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
		for (const line of text.split(LINE_SPLIT_RE)) {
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
		for (const line of text.split(LINE_SPLIT_RE)) {
			const matched = typeof pattern === "function" ? pattern(line) : pattern.test(line);
			if (matched) return true;
		}
	}
	return false;
}

interface ShellToken {
	text: string;
	isEnv: boolean;
}

function isIdentStart(ch: string): boolean {
	return (ch >= "A" && ch <= "Z") || (ch >= "a" && ch <= "z") || ch === "_";
}

function isIdentChar(ch: string): boolean {
	return isIdentStart(ch) || (ch >= "0" && ch <= "9");
}

interface HeredocSpec {
	delimiter: string;
	stripTabs: boolean;
	quoted: boolean;
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function collectStepRuns(steps: unknown, seen: Set<object>, out: string[]): void {
	if (!Array.isArray(steps) || seen.has(steps)) return;
	seen.add(steps);
	for (const step of steps) {
		if (!isPlainRecord(step) || seen.has(step)) continue;
		seen.add(step);
		if (Object.hasOwn(step, "run") && typeof step["run"] === "string") {
			out.push(step["run"]);
		}
	}
}

function extractWorkflowRunScripts(parsed: unknown): string[] {
	if (!isPlainRecord(parsed)) return [];
	const out: string[] = [];
	const seen = new Set<object>([parsed]);
	if (Object.hasOwn(parsed, "steps")) {
		collectStepRuns(parsed["steps"], seen, out);
	}
	if (Object.hasOwn(parsed, "runs")) {
		const runs = parsed["runs"];
		if (isPlainRecord(runs) && !seen.has(runs) && Object.hasOwn(runs, "steps")) {
			seen.add(runs);
			collectStepRuns(runs["steps"], seen, out);
		}
	}
	if (Object.hasOwn(parsed, "jobs")) {
		const jobs = parsed["jobs"];
		if (isPlainRecord(jobs) && !seen.has(jobs)) {
			seen.add(jobs);
			for (const jobName of Object.keys(jobs)) {
				const job = jobs[jobName];
				if (!isPlainRecord(job) || seen.has(job)) continue;
				seen.add(job);
				if (Object.hasOwn(job, "steps")) {
					collectStepRuns(job["steps"], seen, out);
				}
			}
		}
	}
	return out;
}

function isShellWordStop(ch: string): boolean {
	return (
		ch === " " ||
		ch === "\t" ||
		ch === "\n" ||
		ch === "\r" ||
		ch === ";" ||
		ch === "|" ||
		ch === "&" ||
		ch === "<" ||
		ch === ">"
	);
}

function skipInlineSpaceAndContinuations(script: string, start: number): number {
	let p = start;
	while (p < script.length) {
		const ch = script[p] ?? "";
		if (ch === " " || ch === "\t") {
			p++;
		} else if (ch === "\\" && script[p + 1] === "\n") {
			p += 2;
		} else if (ch === "\\" && script[p + 1] === "\r" && script[p + 2] === "\n") {
			p += 3;
		} else {
			break;
		}
	}
	return p;
}

function parseHeredocOperator(
	script: string,
	start: number,
): { delimiter: string; stripTabs: boolean; quoted: boolean; nextIndex: number } | null {
	if (script[start + 2] === "<") return null;
	let p = start + 2;
	let stripTabs = false;
	if (script[p] === "-") {
		stripTabs = true;
		p++;
	}
	p = skipInlineSpaceAndContinuations(script, p);
	let delimiter = "";
	let quote: "" | "'" | '"' = "";
	let sawDelimiter = false;
	let quoted = false;
	while (p < script.length) {
		const ch = script[p] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			else delimiter += ch;
			p++;
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && p + 1 < script.length) {
				if (script[p + 1] === "\r" && script[p + 2] === "\n") {
					p += 3;
				} else if (script[p + 1] === "\n") {
					p += 2;
				} else {
					delimiter += script[p + 1] ?? "";
					p += 2;
				}
			} else if (ch === '"') {
				quote = "";
				p++;
			} else {
				delimiter += ch;
				p++;
			}
			continue;
		}
		if (ch === "\\" && p + 1 < script.length) {
			if (script[p + 1] === "\r" && script[p + 2] === "\n") {
				p += 3;
				continue;
			}
			if (script[p + 1] === "\n") {
				p += 2;
				continue;
			}
			sawDelimiter = true;
			quoted = true;
			delimiter += script[p + 1] ?? "";
			p += 2;
			continue;
		}
		if (ch === "'" || ch === '"') {
			sawDelimiter = true;
			quoted = true;
			quote = ch;
			p++;
			continue;
		}
		if (ch === "#" && !sawDelimiter) break;
		if (isShellWordStop(ch)) break;
		sawDelimiter = true;
		delimiter += ch;
		p++;
	}
	return sawDelimiter ? { delimiter, stripTabs, quoted, nextIndex: p } : null;
}

function endsWithOddBackslashes(line: string): boolean {
	let count = 0;
	for (let i = line.length - 1; i >= 0 && line[i] === "\\"; i--) count++;
	return count % 2 === 1;
}

function consumeHeredocs(script: string, start: number, queue: readonly HeredocSpec[]): number {
	let p = start;
	for (const { delimiter, stripTabs, quoted } of queue) {
		let logicalLine = "";
		let tooLong = false;
		while (p < script.length) {
			const nl = script.indexOf("\n", p);
			const lineEnd = nl === -1 ? script.length : nl;
			let line = script.slice(p, lineEnd);
			if (line.endsWith("\r")) line = line.slice(0, -1);
			if (stripTabs) {
				let s = 0;
				while (s < line.length && line[s] === "\t") s++;
				line = line.slice(s);
			}
			p = nl === -1 ? script.length : nl + 1;
			if (!quoted && endsWithOddBackslashes(line)) {
				const part = line.slice(0, -1);
				if (!tooLong) {
					if (logicalLine.length + part.length > delimiter.length) {
						tooLong = true;
						logicalLine = "";
					} else {
						logicalLine += part;
					}
				}
				continue;
			}
			if (!tooLong) {
				if (logicalLine.length + line.length === delimiter.length && logicalLine + line === delimiter) {
					break;
				}
			}
			logicalLine = "";
			tooLong = false;
		}
	}
	return p;
}

function skipArithmetic(script: string, start: number): number {
	let depth = 2;
	let quote: "" | "'" | '"' = "";
	for (let p = start; p < script.length; p++) {
		const ch = script[p] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && p + 1 < script.length) p++;
			else if (ch === '"') quote = "";
			continue;
		}
		if (ch === "\\" && p + 1 < script.length) {
			p++;
			continue;
		}
		if (ch === "'" || ch === '"') {
			quote = ch;
			continue;
		}
		if (ch === "(") depth++;
		else if (ch === ")") {
			depth--;
			if (depth === 0) return p + 1;
		}
	}
	return script.length;
}

function consumeShellWord(script: string, start: number): number {
	let p = skipInlineSpaceAndContinuations(script, start);
	let quote: "" | "'" | '"' = "";
	let sawWord = false;
	while (p < script.length) {
		const ch = script[p] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			p++;
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && p + 1 < script.length) {
				if (script[p + 1] === "\r" && script[p + 2] === "\n") {
					p += 3;
				} else if (script[p + 1] === "\n") {
					p += 2;
				} else {
					sawWord = true;
					p += 2;
				}
			} else {
				if (ch === '"') quote = "";
				p++;
			}
			continue;
		}
		if (ch === "\\" && p + 1 < script.length) {
			if (script[p + 1] === "\r" && script[p + 2] === "\n") {
				p += 3;
				continue;
			}
			if (script[p + 1] === "\n") {
				p += 2;
				continue;
			}
			sawWord = true;
			p += 2;
			continue;
		}
		if (ch === "$" && script[p + 1] === "(" && script[p + 2] === "(") {
			sawWord = true;
			p = skipArithmetic(script, p + 3);
			continue;
		}
		if (ch === "'" || ch === '"') {
			sawWord = true;
			quote = ch;
			p++;
			continue;
		}
		if (ch === "#" && !sawWord) break;
		if (isShellWordStop(ch)) break;
		sawWord = true;
		p++;
	}
	return p;
}

function isDigitsOnly(value: string): boolean {
	if (!value) return false;
	for (let i = 0; i < value.length; i++) {
		const ch = value[i] ?? "";
		if (ch < "0" || ch > "9") return false;
	}
	return true;
}

function splitShellCommands(script: string): ShellToken[][] {
	const commands: ShellToken[][] = [];
	const pendingHeredocs: HeredocSpec[] = [];
	let current: ShellToken[] = [];
	let text = "";
	let inToken = false;
	let quote: "" | "'" | '"' = "";
	let envPrefixValid = true;
	let isEnv = false;

	const flushToken = (): void => {
		if (!inToken) return;
		current.push({ text, isEnv });
		text = "";
		inToken = false;
		envPrefixValid = true;
		isEnv = false;
	};
	const flushOrDropFd = (): void => {
		if (inToken && !isEnv && isDigitsOnly(text)) {
			text = "";
			inToken = false;
			envPrefixValid = true;
			return;
		}
		flushToken();
	};
	const flushCommand = (): void => {
		flushToken();
		if (current.length > 0) {
			commands.push(current);
			current = [];
		}
	};

	for (let i = 0; i < script.length; i++) {
		const ch = script[i] ?? "";
		const next = script[i + 1] ?? "";
		if (quote === "'") {
			if (ch === "'") quote = "";
			else text += ch;
			continue;
		}
		if (quote === '"') {
			if (ch === "\\" && i + 1 < script.length) {
				if (next === "\r" && script[i + 2] === "\n") {
					i += 2;
				} else if (next === "\n") {
					i++;
				} else {
					text += next;
					i++;
				}
			} else if (ch === '"') {
				quote = "";
			} else {
				text += ch;
			}
			continue;
		}
		if (ch === "\\" && i + 1 < script.length) {
			if (next === "\r" && script[i + 2] === "\n") {
				i += 2;
				continue;
			}
			if (next === "\n") {
				i++;
				continue;
			}
			envPrefixValid = false;
			inToken = true;
			text += next;
			i++;
			continue;
		}
		if (ch === "$" && next === "(" && script[i + 2] === "(") {
			const end = skipArithmetic(script, i + 3);
			if (!isEnv) envPrefixValid = false;
			inToken = true;
			text += script.slice(i, end);
			i = end - 1;
			continue;
		}
		if (ch === "(" && !inToken && next === "(") {
			const end = skipArithmetic(script, i + 2);
			inToken = true;
			envPrefixValid = false;
			text += script.slice(i, end);
			flushToken();
			i = end - 1;
			continue;
		}
		if (ch === "'" || ch === '"') {
			if (!isEnv) envPrefixValid = false;
			inToken = true;
			quote = ch;
			continue;
		}
		if (ch === "#" && !inToken) {
			while (i + 1 < script.length && script[i + 1] !== "\n") i++;
			continue;
		}
		if (ch === "<" && next === "<") {
			flushOrDropFd();
			if (script[i + 2] === "<") {
				i = consumeShellWord(script, i + 3) - 1;
				continue;
			}
			const parsed = parseHeredocOperator(script, i);
			if (parsed) {
				pendingHeredocs.push({
					delimiter: parsed.delimiter,
					stripTabs: parsed.stripTabs,
					quoted: parsed.quoted,
				});
				i = parsed.nextIndex - 1;
				continue;
			}
			i++;
			continue;
		}
		if (ch === "&" && next === ">") {
			flushToken();
			const opEnd = script[i + 2] === ">" ? i + 3 : i + 2;
			i = consumeShellWord(script, opEnd) - 1;
			continue;
		}
		if (ch === "<" || ch === ">") {
			flushOrDropFd();
			const twoChar =
				(ch === ">" && (next === ">" || next === "&" || next === "|")) ||
				(ch === "<" && (next === "&" || next === ">"));
			i = consumeShellWord(script, i + (twoChar ? 2 : 1)) - 1;
			continue;
		}
		if (ch === "\r" && next === "\n") {
			continue;
		}
		if (ch === "\n") {
			flushCommand();
			if (pendingHeredocs.length > 0) {
				i = consumeHeredocs(script, i + 1, pendingHeredocs) - 1;
				pendingHeredocs.length = 0;
			}
			continue;
		}
		if (ch === " " || ch === "\t") {
			flushToken();
			continue;
		}
		if ((ch === "&" && next === "&") || (ch === "|" && next === "|")) {
			flushCommand();
			i++;
			continue;
		}
		if (ch === ";" || ch === "|") {
			flushCommand();
			continue;
		}
		if (!isEnv && envPrefixValid) {
			if (ch === "=" && text.length > 0) {
				isEnv = true;
			} else if (!(text.length === 0 ? isIdentStart(ch) : isIdentChar(ch))) {
				envPrefixValid = false;
			}
		}
		inToken = true;
		text += ch;
	}
	flushCommand();
	return commands;
}

const MAKE_NOOP_LONG = new Set([
	"--help",
	"--version",
	"--just-print",
	"--dry-run",
	"--recon",
	"--question",
	"--touch",
]);
const MAKE_NOOP_SHORT = new Set(["h", "v", "n", "q", "t"]);
const MAKE_VALUE_LONG = new Set([
	"--directory",
	"--file",
	"--makefile",
	"--include-dir",
	"--old-file",
	"--assume-old",
	"--what-if",
	"--new-file",
	"--assume-new",
	"--eval",
	"--NeXT-option",
]);
const MAKE_VALUE_SHORT = new Set(["C", "f", "I", "o", "W", "E", "N"]);
const MAKE_OPT_NUM_LONG = new Set(["--jobs", "--load-average", "--max-load"]);
const NUMERIC_ARG_RE = /^\d+(?:\.\d+)?$/;

export function hasMakeTarget(args: readonly string[], targets: readonly string[]): boolean {
	let afterDoubleDash = false;
	let matched = false;
	for (let i = 0; i < args.length; i++) {
		const arg = args[i] ?? "";
		if (!afterDoubleDash) {
			if (arg === "--") {
				afterDoubleDash = true;
				continue;
			}
			if (MAKE_NOOP_LONG.has(arg)) return false;
			if (MAKE_VALUE_LONG.has(arg)) {
				i++;
				continue;
			}
			if (MAKE_OPT_NUM_LONG.has(arg)) {
				if (NUMERIC_ARG_RE.test(args[i + 1] ?? "")) i++;
				continue;
			}
			if (arg.startsWith("--")) continue;
			if (arg.startsWith("-") && arg.length > 1) {
				for (let k = 1; k < arg.length; k++) {
					const ch = arg[k] ?? "";
					if (MAKE_NOOP_SHORT.has(ch)) return false;
					if (ch === "j" || ch === "l") {
						if (k === arg.length - 1 && NUMERIC_ARG_RE.test(args[i + 1] ?? "")) i++;
						break;
					}
					if (MAKE_VALUE_SHORT.has(ch)) {
						if (k === arg.length - 1) i++;
						break;
					}
				}
				continue;
			}
		}
		if (arg.includes("=")) continue;
		if (targets.includes(arg)) matched = true;
	}
	return matched;
}

const JUST_NOOP_LONG = new Set([
	"--help",
	"--version",
	"--dry-run",
	"--list",
	"--summary",
	"--evaluate",
	"--show",
	"--dump",
	"--choose",
	"--fmt",
	"--init",
	"--variables",
	"--groups",
	"--changelog",
	"--completions",
	"--man",
	"--usage",
	"--command",
]);
const JUST_NOOP_SHORT = new Set(["h", "V", "n", "l", "e", "s", "c"]);
const JUST_VALUE_LONG = new Set([
	"--justfile",
	"--working-directory",
	"--color",
	"--dotenv-filename",
	"--dotenv-path",
	"--shell",
	"--shell-arg",
	"--tempdir",
	"--command-color",
	"--list-heading",
	"--list-prefix",
]);
const JUST_VALUE_SHORT = new Set(["f", "d"]);

export function hasJustRecipe(args: readonly string[], recipes: readonly string[]): boolean {
	let afterDoubleDash = false;
	let matched = false;
	for (let i = 0; i < args.length; i++) {
		const arg = args[i] ?? "";
		if (!afterDoubleDash) {
			if (arg === "--") {
				afterDoubleDash = true;
				continue;
			}
			if (JUST_NOOP_LONG.has(arg)) return false;
			if (arg === "--set") {
				i += 2;
				continue;
			}
			if (JUST_VALUE_LONG.has(arg)) {
				i++;
				continue;
			}
			if (arg.startsWith("--")) continue;
			if (arg.startsWith("-") && arg.length > 1) {
				for (let k = 1; k < arg.length; k++) {
					const ch = arg[k] ?? "";
					if (JUST_NOOP_SHORT.has(ch)) return false;
					if (JUST_VALUE_SHORT.has(ch)) {
						if (k === arg.length - 1) i++;
						break;
					}
				}
				continue;
			}
		}
		if (arg.includes("=")) continue;
		if (recipes.includes(arg)) matched = true;
	}
	return matched;
}

function matchesCommandScript(script: string, predicate: (cmd: string, args: readonly string[]) => boolean): boolean {
	for (const tokens of splitShellCommands(script)) {
		let idx = 0;
		while (idx < tokens.length && tokens[idx]?.isEnv) {
			idx++;
		}
		const cmd = tokens[idx];
		if (
			cmd &&
			predicate(
				cmd.text,
				tokens.slice(idx + 1).map((t) => t.text),
			)
		) {
			return true;
		}
	}
	return false;
}

/**
 * Return true when any regular `.yml`/`.yaml` workflow directly inside `workflowsDir` executes a `run:` command
 * matching `predicate`. Uses Bun.YAML.parse and inspects only step `run` scripts (ignoring `env.run`, `name:`,
 * `id:`, `uses:`, folded non-command text, and quoted multiline strings).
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
		let parsed: unknown;
		try {
			parsed = Bun.YAML.parse(text);
		} catch {
			continue;
		}
		for (const script of extractWorkflowRunScripts(parsed)) {
			if (matchesCommandScript(script, predicate)) return true;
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
	const makefile = await readBoundedText(path.join(appPath, "Makefile"));
	let targets = 0;
	if (makefile) {
		for (const line of makefile.split(LINE_SPLIT_RE)) {
			if (MAKEFILE_TARGET_RE.test(line)) targets++;
		}
	}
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
