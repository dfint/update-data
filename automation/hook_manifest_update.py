import binascii
import json
from pathlib import Path

from utils import get_from_url

repo_root = Path(__file__).parent.parent.resolve()
HOST_PREFIX = "https://dfint.github.io/update-data/"
PATH_PREFIX = "/update-data/"


def read_asset(ref: str, expected_prefix: str) -> bytes:
    """Read an asset from the local repository when it matches the expected prefix."""
    if ref.startswith(expected_prefix):
        rel = ref.removeprefix(expected_prefix)
        local_path = (repo_root / rel).resolve()
        if not local_path.is_relative_to(repo_root):
            raise ValueError(f"Asset path escapes repository root: {ref}")
        return local_path.read_bytes()

    if expected_prefix == HOST_PREFIX and ref.startswith(("http://", "https://")):
        return get_from_url(ref)

    raise ValueError(f"Unexpected asset reference {ref!r} (expected prefix {expected_prefix!r})")


def recalculate_manifest(manifest_rel_path: str, label: str, expected_prefix: str) -> None:
    print(f"Recalculating checksums for manifest {label}:")
    path = repo_root / manifest_rel_path
    manifest = json.loads(path.read_text(encoding="utf-8"))

    for item in manifest:
        print(f"Recalculating checksum for {item['df']=}...")
        try:
            data = (
                read_asset(item["lib"], expected_prefix)
                + read_asset(item["config"], expected_prefix)
                + read_asset(item["offsets"], expected_prefix)
                + read_asset(item["dfhooks"], expected_prefix)
            )
            item["checksum"] = binascii.crc32(data)
        except Exception:
            print(f"Failed on recalculation {item['df']=}")
            raise

    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    recalculate_manifest("metadata/hook_v2.json", "v2", HOST_PREFIX)
    recalculate_manifest("metadata/hook_v3.json", "v3", PATH_PREFIX)


if __name__ == "__main__":
    main()
