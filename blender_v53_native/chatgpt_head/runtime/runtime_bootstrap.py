"""Verified Blender runtime bootstrap for Linux GitHub runners.
No archive extraction or execution until a trusted digest is explicitly pinned.
Usage: python runtime_bootstrap.py runtime_lock.json CACHE_DIR INSTALL_DIR
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def validate_lock(lock):
    if lock.get("status") != "VERIFIED_PIN":
        raise ValueError("Runtime lock is not yet approved; no download or execution")
    for k in ("archive_sha256", "checksum_file_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(lock.get(k, ""))):
            raise ValueError("Missing trusted SHA256: " + k)
    if (lock["version"], lock["build_hash"], lock["platform"]) != ("5.3.0","02f0899d78e3","linux-x64"):
        raise ValueError("Unreviewed runtime version or build")
    if lock["archive"] != "blender-5.3.0-linux-x64.tar.xz" or lock["checksum_file"] != "blender-5.3.0.sha256":
        raise ValueError("Unexpected filenames")
    if lock["release_tag"] != "blender-runtime-5.3.0" or lock["official_base"] != "https://download.blender.org/release/Blender5.3":
        raise ValueError("Unexpected source")

def checksum_entry(path, filename):
    matches = []
    for line in path.read_text(encoding="ascii").splitlines():
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(.+)", line.strip())
        if m and m.group(2) == filename:
            matches.append(m.group(1).lower())
    if len(matches) != 1:
        raise ValueError("Missing or duplicate checksum entry")
    return matches[0]

def acquire(name, sha, cache, bases):
    dest = cache / name
    if dest.is_file() and digest(dest) == sha:
        return dest, "verified-cache"
    errors = []
    for base in bases:
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
            tmp = pathlib.Path(f.name)
        try:
            subprocess.run(["curl", "--fail", "--location", "--retry", "2", "--connect-timeout", "20",
                            "--max-time", "600", "--output", str(tmp), base+"/"+name], check=True)
            if digest(tmp) != sha:
                raise ValueError("Checksum mismatch")
            tmp.replace(dest)
            return dest, base
        except (OSError, ValueError, subprocess.CalledProcessError) as e:
            errors.append(str(e))
        finally:
            tmp.unlink(missing_ok=True)
    raise RuntimeError("No verified runtime asset available: " + name + "; " + "; ".join(errors))

def main():
    lock_path, cache, install = map(pathlib.Path, sys.argv[1:])
    lock = json.loads(lock_path.read_text())
    validate_lock(lock)
    cache.mkdir(parents=True, exist_ok=True)
    bases = ["https://github.com/Neragon09/DMV/releases/download/"+lock["release_tag"],lock["official_base"]]
    check, csource = acquire(lock["checksum_file"],lock["checksum_file_sha256"],cache,bases)
    if checksum_entry(check,lock["archive"]) != lock["archive_sha256"]:
        raise ValueError("Official checksum entry contradicts trusted archive pin")
    archive, asource = acquire(lock["archive"],lock["archive_sha256"],cache,bases)
    install.mkdir(parents=True, exist_ok=False)
    subprocess.run(["tar","-xJf",str(archive),"-C",str(install),"--strip-components=1","--no-same-owner","--no-same-permissions"],check=True)
    exe = install / "blender"
    version = subprocess.check_output([str(exe),"--version"],text=True)
    if "Blender 5.3.0" not in version or lock["build_hash"] not in version:
        raise ValueError("Runtime build mismatch")
    receipt = dict(status="VERIFIED_RUNTIME",version=lock["version"],build_hash=lock["build_hash"],
                   archive_sha256=digest(archive),checksum_file_sha256=digest(check),
                   archive_transport=asource,checksum_transport=csource,executable=str(exe.resolve()))
    (install/"runtime_receipt.json").write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))
if __name__=="__main__":
    main()
