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

function collectStepRuns(steps: unknown, seen: Set<object>, seenScripts: Set<string>, out: string[]): void {
	if (!Array.isArray(steps) || seen.has(steps)) return;
	seen.add(steps);
	for (const step of steps) {
		if (!isPlainRecord(step) || seen.has(step)) continue;
		seen.add(step);
		if (Object.hasOwn(step, "run") && typeof step["run"] === "string") {
			const run = step["run"];
			if (!seenScripts.has(run)) {
				seenScripts.add(run);
				out.push(run);
			}
		}
	}
}

function extractWorkflowRunScripts(parsed: unknown): string[] {
	if (!isPlainRecord(parsed)) return [];
	const out: string[] = [];
	const seen = new Set<object>([parsed]);
	const seenScripts = new Set<string>();
	if (Object.hasOwn(parsed, "steps")) {
		collectStepRuns(parsed["steps"], seen, seenScripts, out);
	}
	if (Object.hasOwn(parsed, "runs")) {
		const runs = parsed["runs"];
		if (isPlainRecord(runs) && !seen.has(runs) && Object.hasOwn(runs, "steps")) {
			seen.add(runs);
			collectStepRuns(runs["steps"], seen, seenScripts, out);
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
					collectStepRuns(job["steps"], seen, seenScripts, out);
				}
			}
		}
	}
	return out;
}

const MAX_HEREDOC_NESTING = 32;

function isShellWordStop(ch: string): boolean {
	return (
		ch === " " ||
		ch === "\t" ||
		ch === "\n" ||
		ch === ";" ||
		ch === "|" ||
		ch === "&" ||
		ch === "<" ||
		ch === ">" ||
		ch === "(" ||
		ch === ")"
	);
}

function skipCont(script: string, pos: number, skipped?: number[]): number {
	let p = pos;
	while (p < script.length && script[p] === "\\") {
		if (script[p + 1] === "\n") {
			skipped?.push(p, p + 2);
			p += 2;
		} else if (script[p + 1] === "\r" && script[p + 2] === "\n") {
			skipped?.push(p, p + 3);
			p += 3;
		} else {
			break;
		}
	}
	return p;
}

function sliceWithoutRanges(script: string, start: number, end: number, skipped: readonly number[]): string {
	if (skipped.length === 0) return script.slice(start, end);
	let out = "";
	let cursor = start;
	for (let i = 0; i + 1 < skipped.length; i += 2) {
		const s = skipped[i] ?? end;
		const e = skipped[i + 1] ?? end;
		if (s < cursor || s >= end) continue;
		out += script.slice(cursor, s);
		cursor = Math.min(e, end);
	}
	if (cursor < end) out += script.slice(cursor, end);
	return out;
}

function isDoubleQuoteEscapable(ch: string): boolean {
	return ch === "$" || ch === "`" || ch === '"' || ch === "\\";
}

function skipInlineSpaceAndContinuations(script: string, start: number, skipped?: number[]): number {
	let p = skipCont(script, start, skipped);
	while (p < script.length && (script[p] === " " || script[p] === "\t")) {
		p = skipCont(script, p + 1, skipped);
	}
	return p;
}

const ANSI_C_SIMPLE_ESCAPES: Readonly<Record<string, string>> = {
	a: "\x07",
	b: "\b",
	e: "\x1b",
	E: "\x1b",
	f: "\f",
	n: "\n",
	r: "\r",
	t: "\t",
	v: "\v",
	"\\": "\\",
	"'": "'",
	'"': '"',
	"?": "?",
};

function isHexDigit(ch: string): boolean {
	return (ch >= "0" && ch <= "9") || (ch >= "a" && ch <= "f") || (ch >= "A" && ch <= "F");
}

function readEscapeDigits(
	script: string,
	start: number,
	maxLen: number,
	radix: 8 | 16,
): { code: number; nextIndex: number } | null {
	let p = start;
	while (p < script.length && p - start < maxLen) {
		const ch = script[p] ?? "";
		const ok = radix === 8 ? ch >= "0" && ch <= "7" : isHexDigit(ch);
		if (!ok) break;
		p++;
	}
	if (p === start) return null;
	return { code: Number.parseInt(script.slice(start, p), radix), nextIndex: p };
}

function decodeAnsiCEscape(script: string, slashIndex: number): { value: string; nextIndex: number } {
	if (slashIndex + 1 >= script.length) return { value: "\\", nextIndex: slashIndex + 1 };
	const esc = script[slashIndex + 1] ?? "";
	const simple = ANSI_C_SIMPLE_ESCAPES[esc];
	if (simple !== undefined) return { value: simple, nextIndex: slashIndex + 2 };
	if (esc === "c" && slashIndex + 2 < script.length) {
		return { value: String.fromCharCode((script.charCodeAt(slashIndex + 2) ?? 0) & 0x1f), nextIndex: slashIndex + 3 };
	}
	if (esc >= "0" && esc <= "7") {
		const oct = readEscapeDigits(script, slashIndex + 1, 3, 8);
		if (oct) return { value: String.fromCharCode(oct.code & 0xff), nextIndex: oct.nextIndex };
	}
	if (esc === "x" || esc === "u" || esc === "U") {
		const maxLen = esc === "x" ? 2 : esc === "u" ? 4 : 8;
		const hex = readEscapeDigits(script, slashIndex + 2, maxLen, 16);
		if (hex && (esc === "x" || hex.code <= 0x10ffff)) {
			return {
				value: esc === "x" ? String.fromCharCode(hex.code) : String.fromCodePoint(hex.code),
				nextIndex: hex.nextIndex,
			};
		}
	}
	return { value: `\\${esc}`, nextIndex: slashIndex + 2 };
}

function decodeAnsiCQuote(script: string, start: number): { value: string; nextIndex: number } {
	let p = start;
	let value = "";
	while (p < script.length) {
		const ch = script[p] ?? "";
		if (ch === "'") return { value, nextIndex: p + 1 };
		if (ch === "\\") {
			const decoded = decodeAnsiCEscape(script, p);
			value += decoded.value;
			p = decoded.nextIndex;
			continue;
		}
		value += ch;
		p++;
	}
	return { value, nextIndex: p };
}

function readDoubleQuotedLiteral(script: string, start: number): { value: string; nextIndex: number } {
	let p = start;
	let value = "";
	while (p < script.length) {
		p = skipCont(script, p);
		if (p >= script.length) break;
		const ch = script[p] ?? "";
		if (ch === '"') return { value, nextIndex: p + 1 };
		if (ch === "\\" && p + 1 < script.length) {
			const next = script[p + 1] ?? "";
			value += isDoubleQuoteEscapable(next) ? next : `\\${next}`;
			p += 2;
			continue;
		}
		value += ch;
		p++;
	}
	return { value, nextIndex: p };
}

type CaseState = "after_case" | "expect_in" | "pattern" | "body";

interface CmdSubstFrame {
	kind: "cmdsubst";
	parenDepth: number;
	cmdStart: boolean;
	inWord: boolean;
	wordBuf: string;
	wordPure: boolean;
	caseStates: CaseState[];
	pendingHeredocs: HeredocSpec[];
}

type SpanFrame =
	| { kind: "sq" }
	| { kind: "ansic" }
	| { kind: "backtick"; inDoubleQuote: boolean }
	| { kind: "dq" }
	| { kind: "param" }
	| { kind: "arith"; parenDepth: number }
	| { kind: "array"; inWord: boolean }
	| CmdSubstFrame;

function makeCmdSubstFrame(): CmdSubstFrame {
	return {
		kind: "cmdsubst",
		parenDepth: 0,
		cmdStart: true,
		inWord: false,
		wordBuf: "",
		wordPure: true,
		caseStates: [],
		pendingHeredocs: [],
	};
}

function pushDollarFrame(
	script: string,
	dollarPos: number,
	stack: SpanFrame[],
	allowAnsiC: boolean,
	skipped?: number[],
): { pushed: boolean; nextIndex: number } {
	const n1 = skipCont(script, dollarPos + 1, skipped);
	const c1 = script[n1] ?? "";
	if (c1 === "{") {
		stack.push({ kind: "param" });
		return { pushed: true, nextIndex: n1 + 1 };
	}
	if (c1 === "(") {
		const n2 = skipCont(script, n1 + 1, skipped);
		if (script[n2] === "(") {
			stack.push({ kind: "arith", parenDepth: 0 });
			return { pushed: true, nextIndex: n2 + 1 };
		}
		stack.push(makeCmdSubstFrame());
		return { pushed: true, nextIndex: n1 + 1 };
	}
	if (allowAnsiC && c1 === "'") {
		stack.push({ kind: "ansic" });
		return { pushed: true, nextIndex: n1 + 1 };
	}
	if (allowAnsiC && c1 === '"') {
		stack.push({ kind: "dq" });
		return { pushed: true, nextIndex: n1 + 1 };
	}
	return { pushed: false, nextIndex: n1 };
}

function stepBacktick(script: string, p: number, stack: SpanFrame[], skipped?: number[]): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) return cur + 2;
	if (ch === "`") {
		stack.pop();
		return cur + 1;
	}
	return cur + 1;
}

function stepDoubleQuote(script: string, p: number, stack: SpanFrame[], skipped?: number[]): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) return cur + 2;
	if (ch === '"') {
		stack.pop();
		return cur + 1;
	}
	if (ch === "`") {
		stack.push({ kind: "backtick", inDoubleQuote: true });
		return cur + 1;
	}
	if (ch === "$") return pushDollarFrame(script, cur, stack, false, skipped).nextIndex;
	return cur + 1;
}

function stepParam(script: string, p: number, stack: SpanFrame[], skipped?: number[]): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) return cur + 2;
	if (ch === "}") {
		stack.pop();
		return cur + 1;
	}
	if (ch === "'") {
		stack.push({ kind: "sq" });
		return cur + 1;
	}
	if (ch === '"') {
		stack.push({ kind: "dq" });
		return cur + 1;
	}
	if (ch === "`") {
		stack.push({ kind: "backtick", inDoubleQuote: false });
		return cur + 1;
	}
	if (ch === "$") {
		const parent = stack.length >= 2 ? stack[stack.length - 2] : undefined;
		return pushDollarFrame(script, cur, stack, parent?.kind !== "dq", skipped).nextIndex;
	}
	return cur + 1;
}

function stepArith(
	script: string,
	p: number,
	frame: { kind: "arith"; parenDepth: number },
	stack: SpanFrame[],
	skipped?: number[],
): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) return cur + 2;
	if (ch === "'") {
		stack.push({ kind: "sq" });
		return cur + 1;
	}
	if (ch === '"') {
		stack.push({ kind: "dq" });
		return cur + 1;
	}
	if (ch === "`") {
		stack.push({ kind: "backtick", inDoubleQuote: false });
		return cur + 1;
	}
	if (ch === "$") return pushDollarFrame(script, cur, stack, true, skipped).nextIndex;
	if (ch === "(") {
		frame.parenDepth++;
		return cur + 1;
	}
	if (ch === ")") {
		if (frame.parenDepth > 0) {
			frame.parenDepth--;
			return cur + 1;
		}
		stack.pop();
		const n1 = skipCont(script, cur + 1, skipped);
		return script[n1] === ")" ? n1 + 1 : cur + 1;
	}
	return cur + 1;
}

function stepArray(
	script: string,
	p: number,
	frame: { kind: "array"; inWord: boolean },
	stack: SpanFrame[],
	skipped?: number[],
): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) {
		frame.inWord = true;
		return cur + 2;
	}
	if (ch === "'" || ch === '"' || ch === "`") {
		frame.inWord = true;
		stack.push(ch === "'" ? { kind: "sq" } : ch === '"' ? { kind: "dq" } : { kind: "backtick", inDoubleQuote: false });
		return cur + 1;
	}
	if (ch === "$") {
		frame.inWord = true;
		return pushDollarFrame(script, cur, stack, true, skipped).nextIndex;
	}
	if (ch === "<" || ch === ">") {
		const n1 = skipCont(script, cur + 1, skipped);
		if (script[n1] === "(") {
			frame.inWord = true;
			stack.push(makeCmdSubstFrame());
			return n1 + 1;
		}
		frame.inWord = false;
		return n1;
	}
	if (ch === "#" && !frame.inWord) {
		const nl = script.indexOf("\n", cur + 1);
		return nl === -1 ? script.length : nl;
	}
	if (ch === "\r" && script[cur + 1] === "\n") return cur + 1;
	if (ch === "\n" || ch === " " || ch === "\t") {
		frame.inWord = false;
		return cur + 1;
	}
	if (ch === ")") {
		stack.pop();
		return cur + 1;
	}
	frame.inWord = true;
	return cur + 1;
}

function finishCmdSubstWord(frame: CmdSubstFrame): void {
	if (!frame.inWord) return;
	const word = frame.wordPure ? frame.wordBuf : "";
	const top = frame.caseStates[frame.caseStates.length - 1];
	if (top === "after_case") {
		frame.caseStates[frame.caseStates.length - 1] = "expect_in";
	} else if (top === "expect_in" && word === "in") {
		frame.caseStates[frame.caseStates.length - 1] = "pattern";
	} else if ((top === "pattern" || (top === "body" && frame.cmdStart)) && word === "esac") {
		frame.caseStates.pop();
	} else if (frame.cmdStart && word === "case") {
		frame.caseStates.push("after_case");
	}
	frame.cmdStart = false;
	frame.inWord = false;
	frame.wordBuf = "";
	frame.wordPure = true;
}

function stepCmdSubstRedir(
	script: string,
	cur: number,
	ch: string,
	frame: CmdSubstFrame,
	stack: SpanFrame[],
	depth: number,
	skipped?: number[],
): number {
	const n1 = skipCont(script, cur + 1, skipped);
	const c1 = script[n1] ?? "";
	if (c1 === "(") {
		stack.push(makeCmdSubstFrame());
		return n1 + 1;
	}
	if (ch === "<" && c1 === "<") {
		const n2 = skipCont(script, n1 + 1, skipped);
		if (script[n2] === "<") {
			if (depth >= MAX_HEREDOC_NESTING) return n2 + 1;
			return Math.max(consumeShellWord(script, n2 + 1, depth + 1, skipped), n2 + 1);
		}
		if (depth < MAX_HEREDOC_NESTING) {
			const parsed = parseHeredocOperator(script, cur, depth + 1);
			if (parsed) {
				frame.pendingHeredocs.push({
					delimiter: parsed.delimiter,
					stripTabs: parsed.stripTabs,
					quoted: parsed.quoted,
				});
				return parsed.nextIndex;
			}
		}
		return n2;
	}
	const opEnd =
		(ch === ">" && (c1 === ">" || c1 === "&" || c1 === "|")) || (ch === "<" && (c1 === "&" || c1 === ">"))
			? n1 + 1
			: n1;
	if (depth >= MAX_HEREDOC_NESTING) return opEnd;
	return Math.max(consumeShellWord(script, opEnd, depth + 1, skipped), opEnd);
}

function stepCmdSubst(
	script: string,
	p: number,
	frame: CmdSubstFrame,
	stack: SpanFrame[],
	depth: number,
	skipped?: number[],
): number {
	const cur = skipCont(script, p, skipped);
	if (cur >= script.length) return cur;
	const ch = script[cur] ?? "";
	if (ch === "\\" && cur + 1 < script.length) {
		frame.inWord = true;
		frame.wordPure = false;
		return cur + 2;
	}
	if (ch === "'" || ch === '"' || ch === "`") {
		frame.inWord = true;
		frame.wordPure = false;
		stack.push(ch === "'" ? { kind: "sq" } : ch === '"' ? { kind: "dq" } : { kind: "backtick", inDoubleQuote: false });
		return cur + 1;
	}
	if (ch === "$") {
		frame.inWord = true;
		frame.wordPure = false;
		return pushDollarFrame(script, cur, stack, true, skipped).nextIndex;
	}
	if (ch === "#" && !frame.inWord) {
		const nl = script.indexOf("\n", cur + 1);
		return nl === -1 ? script.length : nl;
	}
	if (ch === "\r" && script[cur + 1] === "\n") return cur + 1;
	if (ch === "\n") {
		finishCmdSubstWord(frame);
		frame.cmdStart = true;
		if (frame.pendingHeredocs.length > 0) {
			const after = consumeHeredocs(script, cur + 1, frame.pendingHeredocs);
			frame.pendingHeredocs.length = 0;
			return after;
		}
		return cur + 1;
	}
	if (ch === " " || ch === "\t") {
		finishCmdSubstWord(frame);
		return cur + 1;
	}
	if (ch === ";") {
		finishCmdSubstWord(frame);
		frame.cmdStart = true;
		const n1 = skipCont(script, cur + 1, skipped);
		const c1 = script[n1] ?? "";
		if (c1 === ";" || c1 === "&") {
			if (frame.caseStates[frame.caseStates.length - 1] === "body") {
				frame.caseStates[frame.caseStates.length - 1] = "pattern";
			}
			const n2 = c1 === ";" ? skipCont(script, n1 + 1, skipped) : n1;
			return c1 === ";" && script[n2] === "&" ? n2 + 1 : n1 + 1;
		}
		return n1;
	}
	if (ch === "|" || ch === "&") {
		finishCmdSubstWord(frame);
		const n1 = skipCont(script, cur + 1, skipped);
		const c1 = script[n1] ?? "";
		if (ch === "&" && c1 === ">") {
			const n2 = skipCont(script, n1 + 1, skipped);
			const opEnd = script[n2] === ">" ? n2 + 1 : n2;
			return depth >= MAX_HEREDOC_NESTING
				? opEnd
				: Math.max(consumeShellWord(script, opEnd, depth + 1, skipped), opEnd);
		}
		frame.cmdStart = true;
		if ((ch === "&" && c1 === "&") || (ch === "|" && (c1 === "|" || c1 === "&"))) return n1 + 1;
		return n1;
	}
	if (ch === "<" || ch === ">") {
		const n1 = skipCont(script, cur + 1, skipped);
		if (script[n1] === "(") {
			frame.inWord = true;
			frame.wordPure = false;
			stack.push(makeCmdSubstFrame());
			return n1 + 1;
		}
		finishCmdSubstWord(frame);
		return stepCmdSubstRedir(script, cur, ch, frame, stack, depth, skipped);
	}
	if (ch === "(") {
		if (frame.inWord) {
			finishCmdSubstWord(frame);
			stack.push({ kind: "array", inWord: false });
			return cur + 1;
		}
		finishCmdSubstWord(frame);
		const top = frame.caseStates[frame.caseStates.length - 1];
		if (top === "pattern" && frame.parenDepth === 0) return cur + 1;
		const n1 = skipCont(script, cur + 1, skipped);
		if (script[n1] === "(") {
			stack.push({ kind: "arith", parenDepth: 0 });
			return n1 + 1;
		}
		frame.parenDepth++;
		return n1;
	}
	if (ch === ")") {
		finishCmdSubstWord(frame);
		if (frame.parenDepth > 0) {
			frame.parenDepth--;
			return cur + 1;
		}
		if (frame.caseStates[frame.caseStates.length - 1] === "pattern") {
			frame.caseStates[frame.caseStates.length - 1] = "body";
			frame.cmdStart = true;
			return cur + 1;
		}
		stack.pop();
		return cur + 1;
	}
	frame.inWord = true;
	if (frame.wordPure) frame.wordBuf += ch;
	return cur + 1;
}

function skipBalancedSpan(script: string, start: number, initial: SpanFrame, depth = 0, skipped?: number[]): number {
	const stack: SpanFrame[] = [initial];
	let p = start;
	while (stack.length > 0 && p < script.length) {
		const frame = stack[stack.length - 1];
		if (!frame) break;
		let next = p;
		if (frame.kind === "sq") {
			const end = script.indexOf("'", p);
			stack.pop();
			next = end === -1 ? script.length : end + 1;
		} else if (frame.kind === "ansic") {
			stack.pop();
			next = decodeAnsiCQuote(script, p).nextIndex;
		} else if (frame.kind === "backtick") {
			next = stepBacktick(script, p, stack, skipped);
		} else if (frame.kind === "dq") {
			next = stepDoubleQuote(script, p, stack, skipped);
		} else if (frame.kind === "param") {
			next = stepParam(script, p, stack, skipped);
		} else if (frame.kind === "arith") {
			next = stepArith(script, p, frame, stack, skipped);
		} else if (frame.kind === "array") {
			next = stepArray(script, p, frame, stack, skipped);
		} else {
			next = stepCmdSubst(script, p, frame, stack, depth, skipped);
		}
		p = next > p ? next : p + 1;
	}
	return p;
}

function scanDollarExpansion(script: string, start: number, depth = 0, skipped?: number[]): number {
	const n1 = skipCont(script, start + 1, skipped);
	const c1 = script[n1] ?? "";
	if (c1 === "{") return skipBalancedSpan(script, n1 + 1, { kind: "param" }, depth, skipped);
	if (c1 === "(") {
		const n2 = skipCont(script, n1 + 1, skipped);
		if (script[n2] === "(") return skipBalancedSpan(script, n2 + 1, { kind: "arith", parenDepth: 0 }, depth, skipped);
		return skipBalancedSpan(script, n1 + 1, makeCmdSubstFrame(), depth, skipped);
	}
	return n1;
}

function scanDoubleQuotedWordPart(
	script: string,
	start: number,
	collectText: boolean,
	depth = 0,
	skipped?: number[],
): { text: string; nextIndex: number } {
	let p = start;
	let text = "";
	while (p < script.length) {
		p = skipCont(script, p, skipped);
		if (p >= script.length) break;
		const ch = script[p] ?? "";
		if (ch === '"') return { text, nextIndex: p + 1 };
		if (ch === "\\" && p + 1 < script.length) {
			const next = script[p + 1] ?? "";
			if (collectText) text += isDoubleQuoteEscapable(next) ? next : `\\${next}`;
			p += 2;
			continue;
		}
		if (ch === "$") {
			const n1 = skipCont(script, p + 1, skipped);
			const c1 = script[n1] ?? "";
			if (c1 === "{" || c1 === "(") {
				const end = scanDollarExpansion(script, p, depth, skipped);
				if (collectText) text += script.slice(p, end);
				p = end > p ? end : p + 1;
				continue;
			}
			if (collectText) text += "$";
			p = n1;
			continue;
		}
		if (ch === "`") {
			const end = skipBalancedSpan(script, p + 1, { kind: "backtick", inDoubleQuote: true }, depth, skipped);
			if (collectText) text += script.slice(p, end);
			p = end > p ? end : p + 1;
			continue;
		}
		if (collectText) text += ch;
		p++;
	}
	return { text, nextIndex: p };
}

interface ScannedWord {
	text: string;
	isEnv: boolean;
	quoted: boolean;
	sawWord: boolean;
	nextIndex: number;
}

function scanWordDollar(
	script: string,
	dollarPos: number,
	collectText: boolean,
	depth: number,
	skipped?: number[],
): { text: string; quoted: boolean; nextIndex: number } {
	const n1 = skipCont(script, dollarPos + 1, skipped);
	const c1 = script[n1] ?? "";
	if (c1 === "'") {
		const part = decodeAnsiCQuote(script, n1 + 1);
		return {
			text: collectText ? part.value : "",
			quoted: true,
			nextIndex: part.nextIndex > dollarPos ? part.nextIndex : dollarPos + 1,
		};
	}
	if (c1 === '"') {
		const part = scanDoubleQuotedWordPart(script, n1 + 1, collectText, depth, skipped);
		return {
			text: collectText ? part.text : "",
			quoted: true,
			nextIndex: part.nextIndex > dollarPos ? part.nextIndex : dollarPos + 1,
		};
	}
	if (c1 === "{" || c1 === "(") {
		const end = scanDollarExpansion(script, dollarPos, depth, skipped);
		return {
			text: collectText ? script.slice(dollarPos, end) : "",
			quoted: false,
			nextIndex: end > dollarPos ? end : dollarPos + 1,
		};
	}
	return { text: collectText ? "$" : "", quoted: false, nextIndex: n1 };
}

function scanWordAssignSuffix(
	script: string,
	pos: number,
	ch: string,
	collectText: boolean,
	depth: number,
	skipped?: number[],
): { matched: boolean; text: string; nextIndex: number } {
	const eq = ch === "=" ? pos : skipCont(script, pos + 1, skipped);
	if (script[eq] !== "=") return { matched: false, text: "", nextIndex: pos };
	const n = skipCont(script, eq + 1, skipped);
	if (script[n] === "(") {
		const end = skipBalancedSpan(script, n + 1, { kind: "array", inWord: false }, depth, skipped);
		return {
			matched: true,
			text: collectText ? script.slice(pos, end) : "",
			nextIndex: Math.max(end, n + 1),
		};
	}
	return { matched: true, text: collectText ? (ch === "=" ? "=" : "+=") : "", nextIndex: eq + 1 };
}

function scanShellWord(
	script: string,
	start: number,
	collectText: boolean,
	depth = 0,
	skipped?: number[],
): ScannedWord {
	let p = start;
	let text = "";
	let isEnv = false;
	let envPrefixValid = true;
	let quoted = false;
	let sawWord = false;
	while (p < script.length) {
		p = skipCont(script, p, skipped);
		if (p >= script.length) break;
		const ch = script[p] ?? "";
		if (ch === "#" && !sawWord) break;
		if (ch === "\r" && script[p + 1] === "\n") break;
		if (ch === "<" || ch === ">") {
			const n1 = skipCont(script, p + 1, skipped);
			if (script[n1] !== "(") break;
			sawWord = true;
			if (!isEnv) envPrefixValid = false;
			const end = skipBalancedSpan(script, n1 + 1, makeCmdSubstFrame(), depth, skipped);
			if (collectText) text += script.slice(p, end);
			p = end > p ? end : p + 1;
			continue;
		}
		if (isShellWordStop(ch)) break;
		if (ch === "'") {
			sawWord = true;
			quoted = true;
			if (!isEnv) envPrefixValid = false;
			const end = script.indexOf("'", p + 1);
			const close = end === -1 ? script.length : end;
			if (collectText) text += script.slice(p + 1, close);
			p = end === -1 ? script.length : end + 1;
			continue;
		}
		if (ch === '"') {
			sawWord = true;
			quoted = true;
			if (!isEnv) envPrefixValid = false;
			const part = scanDoubleQuotedWordPart(script, p + 1, collectText, depth, skipped);
			if (collectText) text += part.text;
			p = part.nextIndex > p ? part.nextIndex : p + 1;
			continue;
		}
		if (ch === "$") {
			sawWord = true;
			if (!isEnv) envPrefixValid = false;
			const part = scanWordDollar(script, p, collectText, depth, skipped);
			if (part.quoted) quoted = true;
			if (collectText) text += part.text;
			p = part.nextIndex;
			continue;
		}
		if (ch === "`") {
			sawWord = true;
			if (!isEnv) envPrefixValid = false;
			const end = skipBalancedSpan(script, p + 1, { kind: "backtick", inDoubleQuote: false }, depth, skipped);
			if (collectText) text += script.slice(p, end);
			p = end > p ? end : p + 1;
			continue;
		}
		if (ch === "\\" && p + 1 < script.length) {
			sawWord = true;
			quoted = true;
			if (!isEnv) envPrefixValid = false;
			if (collectText) text += script[p + 1] ?? "";
			p += 2;
			continue;
		}
		if (!isEnv && envPrefixValid) {
			if ((ch === "=" || ch === "+") && sawWord) {
				const assign = scanWordAssignSuffix(script, p, ch, collectText, depth, skipped);
				if (assign.matched) {
					isEnv = true;
					if (collectText) text += assign.text;
					p = assign.nextIndex;
					continue;
				}
				envPrefixValid = false;
			} else if (!(sawWord ? isIdentChar(ch) : isIdentStart(ch))) {
				envPrefixValid = false;
			}
		}
		sawWord = true;
		if (collectText) text += ch;
		p++;
	}
	return { text, isEnv, quoted, sawWord, nextIndex: p };
}

function parseHeredocOperator(
	script: string,
	start: number,
	depth = 0,
): { delimiter: string; stripTabs: boolean; quoted: boolean; nextIndex: number } | null {
	const secondLt = skipCont(script, start + 1);
	if (script[secondLt] !== "<") return null;
	const afterLtLt = skipCont(script, secondLt + 1);
	if (script[afterLtLt] === "<") return null;
	let stripTabs = false;
	let p = afterLtLt;
	if (script[afterLtLt] === "-") {
		stripTabs = true;
		p = skipInlineSpaceAndContinuations(script, afterLtLt + 1);
	} else {
		p = skipInlineSpaceAndContinuations(script, afterLtLt);
	}
	let delimiter = "";
	let sawDelimiter = false;
	let quoted = false;
	while (p < script.length) {
		p = skipCont(script, p);
		if (p >= script.length) break;
		const ch = script[p] ?? "";
		if (ch === "#" && !sawDelimiter) break;
		if (ch === "\r" && script[p + 1] === "\n") break;
		if (ch === "<" || ch === ">") {
			const skipped: number[] = [];
			const n1 = skipCont(script, p + 1, skipped);
			if (script[n1] === "(") {
				sawDelimiter = true;
				const end = skipBalancedSpan(script, n1 + 1, makeCmdSubstFrame(), depth, skipped);
				delimiter += sliceWithoutRanges(script, p, end, skipped);
				p = end > p ? end : p + 1;
				continue;
			}
			break;
		}
		if (isShellWordStop(ch)) break;
		if (ch === "'") {
			sawDelimiter = true;
			quoted = true;
			const end = script.indexOf("'", p + 1);
			const close = end === -1 ? script.length : end;
			delimiter += script.slice(p + 1, close);
			p = end === -1 ? script.length : end + 1;
			continue;
		}
		if (ch === '"') {
			sawDelimiter = true;
			quoted = true;
			const part = readDoubleQuotedLiteral(script, p + 1);
			delimiter += part.value;
			p = part.nextIndex > p ? part.nextIndex : p + 1;
			continue;
		}
		if (ch === "$") {
			const skipped: number[] = [];
			const n1 = skipCont(script, p + 1, skipped);
			const c1 = script[n1] ?? "";
			if (c1 === "'") {
				sawDelimiter = true;
				quoted = true;
				const part = decodeAnsiCQuote(script, n1 + 1);
				delimiter += part.value;
				p = part.nextIndex > p ? part.nextIndex : p + 1;
				continue;
			}
			if (c1 === '"') {
				sawDelimiter = true;
				quoted = true;
				const part = readDoubleQuotedLiteral(script, n1 + 1);
				delimiter += part.value;
				p = part.nextIndex > p ? part.nextIndex : p + 1;
				continue;
			}
			if (c1 === "{" || c1 === "(") {
				sawDelimiter = true;
				const end = scanDollarExpansion(script, p, depth, skipped);
				delimiter += sliceWithoutRanges(script, p, end, skipped);
				p = end > p ? end : p + 1;
				continue;
			}
			sawDelimiter = true;
			delimiter += "$";
			p = n1;
			continue;
		}
		if (ch === "`") {
			sawDelimiter = true;
			const skipped: number[] = [];
			const end = skipBalancedSpan(script, p + 1, { kind: "backtick", inDoubleQuote: false }, depth, skipped);
			delimiter += sliceWithoutRanges(script, p, end, skipped);
			p = end > p ? end : p + 1;
			continue;
		}
		if (ch === "\\" && p + 1 < script.length) {
			sawDelimiter = true;
			quoted = true;
			delimiter += script[p + 1] ?? "";
			p += 2;
			continue;
		}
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
		let seenNonTab = false;
		let tooLong = false;
		while (p < script.length) {
			const nl = script.indexOf("\n", p);
			const lineEnd = nl === -1 ? script.length : nl;
			let line = script.slice(p, lineEnd);
			if (line.endsWith("\r")) line = line.slice(0, -1);
			p = nl === -1 ? script.length : nl + 1;
			const isContinued = !quoted && endsWithOddBackslashes(line);
			let content = isContinued ? line.slice(0, -1) : line;
			if (stripTabs && !seenNonTab) {
				let s = 0;
				while (s < content.length && content[s] === "\t") s++;
				content = content.slice(s);
			}
			if (content.length > 0) seenNonTab = true;
			if (!tooLong) {
				if (logicalLine.length + content.length > delimiter.length) {
					tooLong = true;
					logicalLine = "";
				} else {
					logicalLine += content;
				}
			}
			if (isContinued) continue;
			if (!tooLong && logicalLine.length === delimiter.length && logicalLine === delimiter) {
				break;
			}
			logicalLine = "";
			seenNonTab = false;
			tooLong = false;
		}
	}
	return p;
}

function consumeShellWord(script: string, start: number, depth = 0, skipped?: number[]): number {
	return scanShellWord(script, skipInlineSpaceAndContinuations(script, start, skipped), false, depth, skipped)
		.nextIndex;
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

	const flushCommand = (): void => {
		if (current.length > 0) {
			commands.push(current);
			current = [];
		}
	};

	for (let i = 0; i < script.length; i++) {
		i = skipCont(script, i);
		if (i >= script.length) break;
		const ch = script[i] ?? "";
		if (ch === "#") {
			const nl = script.indexOf("\n", i + 1);
			i = nl === -1 ? script.length : nl - 1;
			continue;
		}
		if (ch === "\r" && script[i + 1] === "\n") continue;
		if (ch === "\n") {
			flushCommand();
			if (pendingHeredocs.length > 0) {
				i = consumeHeredocs(script, i + 1, pendingHeredocs) - 1;
				pendingHeredocs.length = 0;
			}
			continue;
		}
		if (ch === " " || ch === "\t") continue;
		if (ch === ";") {
			flushCommand();
			continue;
		}
		if (ch === "(") {
			const n1 = skipCont(script, i + 1);
			if (script[n1] === "(") {
				const end = skipBalancedSpan(script, n1 + 1, { kind: "arith", parenDepth: 0 });
				current.push({ text: script.slice(i, end), isEnv: false });
				i = Math.max(end, n1 + 1) - 1;
				continue;
			}
			flushCommand();
			i = n1 - 1;
			continue;
		}
		if (ch === ")") {
			flushCommand();
			continue;
		}
		if (ch === "|") {
			flushCommand();
			const n1 = skipCont(script, i + 1);
			const c1 = script[n1] ?? "";
			i = c1 === "|" || c1 === "&" ? n1 : n1 - 1;
			continue;
		}
		if (ch === "&") {
			const n1 = skipCont(script, i + 1);
			const c1 = script[n1] ?? "";
			if (c1 === ">") {
				const n2 = skipCont(script, n1 + 1);
				const opEnd = script[n2] === ">" ? n2 + 1 : n2;
				i = Math.max(consumeShellWord(script, opEnd), opEnd) - 1;
				continue;
			}
			flushCommand();
			i = c1 === "&" ? n1 : n1 - 1;
			continue;
		}
		if (ch === "<" || ch === ">") {
			const n1 = skipCont(script, i + 1);
			const c1 = script[n1] ?? "";
			if (c1 !== "(") {
				if (ch === "<" && c1 === "<") {
					const n2 = skipCont(script, n1 + 1);
					if (script[n2] === "<") {
						i = Math.max(consumeShellWord(script, n2 + 1), n2 + 1) - 1;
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
					i = script[n2] === "-" ? n2 : n2 - 1;
					continue;
				}
				const twoChar =
					(ch === ">" && (c1 === ">" || c1 === "&" || c1 === "|")) || (ch === "<" && (c1 === "&" || c1 === ">"));
				const opEnd = twoChar ? n1 + 1 : n1;
				i = Math.max(consumeShellWord(script, opEnd), opEnd) - 1;
				continue;
			}
		}
		const word = scanShellWord(script, i, true);
		if (word.sawWord) {
			const nextCh = script[word.nextIndex] ?? "";
			const isFdRedir =
				!word.quoted &&
				!word.isEnv &&
				isDigitsOnly(word.text) &&
				(nextCh === "<" || nextCh === ">") &&
				script[skipCont(script, word.nextIndex + 1)] !== "(";
			if (!isFdRedir) {
				current.push({ text: word.text, isEnv: word.isEnv });
			}
		}
		i = (word.nextIndex > i ? word.nextIndex : i + 1) - 1;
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

export function scanShortCluster(
	arg: string,
	noopShort: ReadonlySet<string>,
	valueShort: ReadonlySet<string>,
): "noop" | "needs-value" | "ok" {
	for (let k = 1; k < arg.length; k++) {
		const ch = arg[k] ?? "";
		if (noopShort.has(ch)) return "noop";
		if (valueShort.has(ch)) return k === arg.length - 1 ? "needs-value" : "ok";
	}
	return "ok";
}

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
