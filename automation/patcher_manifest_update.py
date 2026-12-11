import binascii
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, urlunsplit
from urllib.request import urlopen


REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = "automation/patcher_manifest_config.toml"
MANIFEST_PATH = "metadata/patcher.json"
MIRROR_PREFIX = "/update-data/"
VERSION_SEGMENT_RE = re.compile(r"v?\d+(?:\.\d+)+(?:-[A-Za-z0-9_.-]+)?")


def asset_dir_name(source_url):
    """Build a `<version>_<short-hash>` directory name from the asset's base URL."""
    parts = urlsplit(source_url)
    base_path = parts.path.rsplit("/", 1)[0] if "/" in parts.path else ""
    base_url = urlunsplit((parts.scheme, parts.netloc, base_path, parts.query, ""))
    url_hash = hashlib.sha256(base_url.encode("utf-8")).hexdigest()[:8]

    segments = [segment for segment in base_path.split("/") if segment]
    version = next(
        (segment for segment in reversed(segments) if VERSION_SEGMENT_RE.fullmatch(segment)),
        "",
    )
    if not version and segments:
        version = re.sub(r"[^A-Za-z0-9_.-]+", "_", segments[-1]).strip("_")
    return f"{version}_{url_hash}" if version else url_hash


class ChecksumMismatch(ValueError):
    pass


def read_config(path):
    entries = []
    keys = set()
    source_urls = {}
    for entry in tomllib.loads(path.read_text(encoding="utf-8"))["assets"]:
        platform = entry["platform"]
        asset_type = entry["type"]
        df_checksum = entry["df_checksum"]
        if platform not in ("linux", "windows") or asset_type not in ("library", "cli"):
            raise ValueError(f"Invalid platform or type: {platform!r}, {asset_type!r}")
        if df_checksum == "default":
            df_checksum = None
        elif type(df_checksum) is not int or not 0 <= df_checksum <= 0xFFFFFFFF:
            raise ValueError(f"Invalid df_checksum: {df_checksum!r}")

        key = (asset_type, platform, df_checksum)
        if key in keys:
            raise ValueError(f"Duplicate asset key (type, platform, df_checksum): {key!r}")
        keys.add(key)

        source_url = entry["url"]
        parts = urlsplit(source_url)
        filename = parts.path.rsplit("/", 1)[-1]
        if (
            parts.scheme != "https"
            or not parts.hostname
            or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", filename)
            or parts.fragment
        ):
            raise ValueError(f"Invalid HTTPS asset URL: {source_url!r}")
        target = Path("store/patcher") / asset_dir_name(source_url) / filename
        if source_urls.setdefault(target, source_url) != source_url:
            raise ValueError(f"Asset path collision for {target}")
        entries.append((platform, asset_type, df_checksum, source_url, target))
    return entries


def update_manifest(root):
    entries = read_config(root / CONFIG_PATH)
    manifest_path = root / MANIFEST_PATH
    previous = {}
    if manifest_path.exists():
        for item in json.loads(manifest_path.read_text(encoding="utf-8")):
            url, checksum = item["url"], item["file_checksum"]
            if previous.setdefault(url, checksum) != checksum:
                raise ValueError(f"Conflicting checksums in existing manifest for {url}")

    manifest = []
    checksums = {}
    staged_files = {}
    with TemporaryDirectory(prefix=".patcher-", dir=root) as tmp:
        staging = Path(tmp)
        for platform, asset_type, df_checksum, source_url, target in entries:
            url = MIRROR_PREFIX + target.as_posix()
            if target not in checksums:
                with urlopen(source_url, timeout=60) as response:
                    data = response.read()
                checksum = binascii.crc32(data)
                if url in previous and previous[url] != checksum:
                    raise ChecksumMismatch(
                        f"CRC32 mismatch for {source_url} "
                        f"(expected {previous[url]}, got {checksum}). "
                        "The upstream file may have been replaced."
                    )
                checksums[target] = checksum

                destination = root / target
                if not destination.is_file() or destination.read_bytes() != data:
                    staged = staging / str(len(staged_files))
                    staged.write_bytes(data)
                    staged_files[destination] = staged

            manifest.append({
                "platform": platform,
                "type": asset_type,
                "df_checksum": df_checksum,
                "file_checksum": checksums[target],
                "url": url,
            })

        manifest_data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
        staged_manifest = staging / "manifest.json"
        staged_manifest.write_bytes(manifest_data)
        for destination, staged in staged_files.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            staged.replace(destination)
        if not manifest_path.is_file() or manifest_path.read_bytes() != manifest_data:
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            staged_manifest.replace(manifest_path)


def main():
    try:
        update_manifest(REPO_ROOT)
    except ChecksumMismatch as exc:
        print(f"CRITICAL: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError) as exc:
        print(f"Could not update patcher manifest: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
