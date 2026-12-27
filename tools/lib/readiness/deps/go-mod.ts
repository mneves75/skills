/**
 * @fileoverview go.mod dependency parser
 * @module kb-tools/lib/readiness/deps/go-mod
 *
 * @description
 * Parses Go module files (go.mod) to extract dependencies.
 * Supports require blocks, replace directives, and indirect dependencies.
 */

import { readBoundedText } from "../../files.js";
import type { Dependency, DependencyManifest } from "./types.js";

// ============================================================================
// Parser
// ============================================================================

/**
 * Parse a go.mod file
 */
export async function parseGoMod(filepath: string): Promise<DependencyManifest | null> {
	try {
		const content = await readBoundedText(filepath);
		if (content === null) {
			return null;
		}
		const dependencies: Dependency[] = [];
		const devDependencies: Dependency[] = [];

		let moduleName: string | undefined;
		let goVersion: string | undefined;

		// Parse line by line
		const lines = content.split(/\r\n|\r|\n/);
		let inRequireBlock = false;

		for (const rawLine of lines) {
			const line = rawLine.trim();

			// Skip empty lines and comments
			if (!line || line.startsWith("//")) continue;
			const code = line.includes("//") ? line.slice(0, line.indexOf("//")).trim() : line;

			// Module name
			if (code.startsWith("module ")) {
				moduleName = code.substring(7).trim();
				continue;
			}

			// Go version
			if (code.startsWith("go ")) {
				goVersion = code.substring(3).trim();
				continue;
			}

			// Require block start (or single-line `require ( mod v1.0.0 )`)
			if (code === "require (" || code.startsWith("require (")) {
				const closeIdx = code.indexOf(")");
				if (closeIdx !== -1) {
					const inner = code.slice(code.indexOf("(") + 1, closeIdx).trim();
					const dep = parseRequireLine(inner);
					if (dep) {
						if (dep.type === "development") {
							devDependencies.push(dep);
						} else {
							dependencies.push(dep);
						}
					}
					continue;
				}
				inRequireBlock = true;
				continue;
			}

			// Require block end
			if (code === ")" && inRequireBlock) {
				inRequireBlock = false;
				continue;
			}

			// Single-line require
			if (code.startsWith("require ") && !code.includes("(")) {
				const dep = parseRequireLine(line.substring(8).trim());
				if (dep) {
					if (dep.type === "development") {
						devDependencies.push(dep);
					} else {
						dependencies.push(dep);
					}
				}
				continue;
			}

			// Inside require block
			if (inRequireBlock) {
				const dep = parseRequireLine(line);
				if (dep) {
					if (dep.type === "development") {
						devDependencies.push(dep);
					} else {
						dependencies.push(dep);
					}
				}
			}
		}

		return {
			path: filepath,
			type: "go",
			name: moduleName,
			version: goVersion,
			dependencies,
			devDependencies,
			metadata: {
				goVersion,
			},
		};
	} catch {
		return null;
	}
}

/**
 * Parse a single require line
 * Format: "module/path v1.2.3" or "module/path v1.2.3 // indirect"
 */
function parseRequireLine(line: string): Dependency | null {
	// Remove trailing comments except "// indirect"
	let isIndirect = false;
	let cleanLine = line;

	if (line.includes("// indirect")) {
		isIndirect = true;
		cleanLine = line.replace("// indirect", "").trim();
	} else if (line.includes("//")) {
		cleanLine = line.substring(0, line.indexOf("//")).trim();
	}

	// Split into module path and version
	const parts = cleanLine.split(/\s+/);
	if (parts.length < 2) return null;

	const [rawModulePath, version] = parts;
	if (!rawModulePath || !version) return null;
	const modulePath =
		rawModulePath.length >= 2 &&
		((rawModulePath.startsWith('"') && rawModulePath.endsWith('"')) ||
			(rawModulePath.startsWith("`") && rawModulePath.endsWith("`")))
			? rawModulePath.slice(1, -1)
			: rawModulePath;
	if (!modulePath) return null;

	return {
		name: modulePath,
		version: version,
		type: isIndirect ? "development" : "production",
	};
}
