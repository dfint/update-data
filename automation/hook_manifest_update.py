import binascii
import json
from pathlib import Path

from utils import get_from_url

repo_root = Path(__file__).parent.parent.resolve()
HOST_PREFIX = "https://dfint.github.io/update-data/"
PATH_PREFIX = "/update-data/"


def read_asset(ref: str) -> bytes:
    """Read an asset from the local repository when it points under update-data."""
    if ref.startswith(HOST_PREFIX):
        rel = ref.removeprefix(HOST_PREFIX)
    elif ref.startswith(PATH_PREFIX):
        rel = ref.removeprefix(PATH_PREFIX)
    else:
        return get_from_url(ref)

    local_path = (repo_root / rel).resolve()
    if not local_path.is_relative_to(repo_root):
        raise ValueError(f"Asset path escapes repository root: {ref}")
    return local_path.read_bytes()


def recalculate_manifest(manifest_rel_path: str, label: str) -> None:
    print(f"Recalculating checksums for manifest {label}:")
    path = repo_root / manifest_rel_path
    manifest = json.loads(path.read_text(encoding="utf-8"))

    for item in manifest:
        print(f"Recalculating checksum for {item['df']=}...")
        try:
            data = (
                read_asset(item["lib"])
                + read_asset(item["config"])
                + read_asset(item["offsets"])
                + read_asset(item["dfhooks"])
            )
            item["checksum"] = binascii.crc32(data)
        except Exception:
            print(f"Failed on recalculation {item['df']=}")
            raise

    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    recalculate_manifest("metadata/hook_v2.json", "v2")
    recalculate_manifest("metadata/hook_v3.json", "v3")


if __name__ == "__main__":
    main()
