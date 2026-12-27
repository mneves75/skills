/**
 * @fileoverview File helpers for discovery, language detection and check runners
 * @module kb-tools/lib/files
 *
 * Every helper answers "absent" (false or null) instead of throwing, so an unreadable
 * file counts as a missing one.
 */

import { statSync } from "node:fs";
import { lstat } from "node:fs/promises";

export const MAX_SCAN_BYTES = 1024 * 1024;

export async function fileExists(filepath: string): Promise<boolean> {
	try {
		return await Bun.file(filepath).exists();
	} catch {
		return false;
	}
}

export function dirExists(dirpath: string): boolean {
	try {
		return statSync(dirpath).isDirectory();
	} catch {
		return false;
	}
}

export async function readJson<T>(filepath: string): Promise<T | null> {
	try {
		const file = Bun.file(filepath);
		if (!(await file.exists())) return null;
		return await file.json();
	} catch {
		return null;
	}
}

export async function readText(filepath: string): Promise<string | null> {
	try {
		const file = Bun.file(filepath);
		if (!(await file.exists())) return null;
		return await file.text();
	} catch {
		return null;
	}
}

/**
 * Read a regular (non-symlink) UTF-8 file only when its size is <= maxBytes.
 * Uses lstat before reading so symlinks, devices, and oversized files are never read.
 */
export async function readBoundedText(filepath: string, maxBytes = MAX_SCAN_BYTES): Promise<string | null> {
	try {
		const stat = await lstat(filepath);
		if (!stat.isFile() || stat.size > maxBytes) return null;
		return await Bun.file(filepath).text();
	} catch {
		return null;
	}
}
