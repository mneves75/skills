/**
 * @fileoverview Prototype-safe TOML parsing backed by Bun.TOML.parse
 * @module kb-tools/lib/readiness/deps/toml
 */

const UNSAFE_TOML_KEYS = new Set(["__proto__", "constructor", "prototype"]);

function isTomlScalarObject(value: object): boolean {
	if (value instanceof Date) return true;
	const proto = Object.getPrototypeOf(value);
	if (proto === null || proto === Object.prototype) return false;
	return Object.prototype.toString.call(value).startsWith("[object Temporal.");
}

function sanitizeTomlValue(value: unknown): unknown {
	if (Array.isArray(value)) {
		return value.map(sanitizeTomlValue);
	}
	if (typeof value !== "object" || value === null || isTomlScalarObject(value)) {
		return value;
	}
	const out: Record<string, unknown> = Object.create(null);
	for (const key of Object.getOwnPropertyNames(value)) {
		if (UNSAFE_TOML_KEYS.has(key)) {
			throw new Error(`Unsafe TOML key: ${key}`);
		}
		const desc = Object.getOwnPropertyDescriptor(value, key);
		if (desc && "value" in desc) {
			out[key] = sanitizeTomlValue(desc.value);
		}
	}
	return out;
}

/**
 * Parse TOML with Bun's native parser, rejecting prototype-polluting keys
 * and returning null-prototype objects. Returns null on parse or safety error.
 */
export function parseSafeToml(content: string): Record<string, unknown> | null {
	try {
		const parsed: unknown = Bun.TOML.parse(content);
		const sanitized = sanitizeTomlValue(parsed);
		if (
			typeof sanitized !== "object" ||
			sanitized === null ||
			Array.isArray(sanitized)
		) {
			return null;
		}
		return sanitized as Record<string, unknown>;
	} catch {
		return null;
	}
}
