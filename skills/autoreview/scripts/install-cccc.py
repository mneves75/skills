#!/usr/bin/env python3
"""Install reviewed cccc release bytes at an explicit new path. Python 3.11+, stdlib.

No PATH edits, sudo, replacement or archive-wide extraction. Pins are in
cccc-release.json. Verify the upstream release assets before changing them.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
import urllib.request


MAX_ARCHIVE = 32 * 1024 * 1024
MAX_BINARY = 64 * 1024 * 1024


def release() -> dict:
    return json.loads(Path(__file__).with_name("cccc-release.json").read_text())


def target(system: str, machine: str) -> str:
    architectures = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x86_64"}
    operating_systems = {"Darwin": "apple-darwin", "Linux": "unknown-linux-musl"}
    if system not in operating_systems or machine not in architectures:
        raise ValueError(f"Unsupported platform: {system}/{machine}; use upstream installation docs")
    return f"{architectures[machine]}-{operating_systems[system]}"


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={
        "User-Agent": "autoreview-install-cccc"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Download redirected outside HTTPS")
        data = response.read(MAX_ARCHIVE + 1)
    if len(data) > MAX_ARCHIVE:
        raise ValueError("Archive exceeds download size limit")
    return data


def _validate_cache_dir(cache_dir: Path) -> None:
    if os.path.lexists(cache_dir) and (cache_dir.is_symlink() or not cache_dir.is_dir()):
        raise ValueError(f"Refusing invalid or symlinked cache directory: {cache_dir}")


def _load_cached_archive(cached: Path) -> bytes | None:
    if not os.path.lexists(cached):
        return None
    if cached.is_symlink() or not cached.is_file():
        raise ValueError(f"Cached archive must be a regular file: {cached}")
    if cached.stat().st_size > MAX_ARCHIVE:
        raise ValueError("Cached archive exceeds download size limit")
    return cached.read_bytes()


def _store_cached_archive(cache_dir: Path, asset: str, data: bytes) -> None:
    _validate_cache_dir(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    target_path = cache_dir / asset
    if os.path.lexists(target_path) and target_path.is_symlink():
        raise ValueError(f"Refusing symlinked cache entry: {target_path}")
    with tempfile.NamedTemporaryFile(dir=cache_dir, prefix=".cccc-cache-", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        try:
            tmp.write(data)
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise
    os.replace(tmp_path, target_path)


def install(
    destination: Path,
    pin: dict,
    system: str,
    machine: str,
    cache_dir: Path | None = None,
) -> None:
    triple = target(system, machine)
    # lexists also detects dangling symlinks. The final hard link is exclusive,
    # so another installer winning after this preflight cannot be overwritten.
    if os.path.lexists(destination):
        raise FileExistsError(f"Refusing to replace {destination}")
    if not destination.parent.is_dir():
        raise FileNotFoundError(f"Destination directory must already exist: {destination.parent}")
    if cache_dir is not None:
        _validate_cache_dir(cache_dir)
    asset = f"cccc-v{pin['version']}-{triple}.tar.gz"
    url = f"https://github.com/moznion/cccc/releases/download/v{pin['version']}/{asset}"
    cached = (cache_dir / asset) if cache_dir is not None else None
    from_cache = False
    data = _load_cached_archive(cached) if cached is not None else None
    if data is not None:
        from_cache = True
    else:
        data = download(url)
    if hashlib.sha256(data).hexdigest() != pin["sha256"][triple]:
        raise ValueError("SHA-256 mismatch; no binary installed")
    if cache_dir is not None and not from_cache:
        _store_cached_archive(cache_dir, asset, data)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as package:
        members = package.getmembers()
        binaries = [member for member in members if member.name == "cccc"]
        if len(binaries) != 1 or not binaries[0].isreg() or not 0 < binaries[0].size <= MAX_BINARY:
            raise ValueError("Archive must contain exactly one bounded regular cccc binary")
        content = package.extractfile(binaries[0])
        if content is None:
            raise ValueError("Archive binary is unreadable")
        with tempfile.TemporaryDirectory(prefix=".cccc-install-", dir=destination.parent) as temporary:
            staged = Path(temporary) / "cccc"
            with staged.open("xb") as output:
                output.write(content.read(MAX_BINARY + 1))
            staged.chmod(0o755)
            result = subprocess.run([str(staged.resolve()), "--version"], check=True,
                                    capture_output=True, text=True, timeout=15)
            if result.stdout.strip() != f"cccc {pin['version']}":
                raise ValueError("Unexpected cccc version; no binary installed")
            os.link(staged, destination)
    source = "cached archive" if from_cache else "download"
    print(f"Installed cccc {pin['version']}: {destination} ({triple}, {source}, SHA-256 verified)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new binary path in an existing directory")
    parser.add_argument("--cache-dir", type=Path, default=None,
                        help="optional directory caching the verified release archive")
    args = parser.parse_args()
    cache_dir = args.cache_dir.absolute() if args.cache_dir is not None else None
    try:
        install(args.destination.absolute(), release(), platform.system(), platform.machine(),
                cache_dir=cache_dir)
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
        print(f"cccc installation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
