import binascii
import json
import tomllib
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


def recalculate_manifest(
    manifest_rel_path: str,
    label: str,
    expected_prefix: str,
    include_config: bool = True,
    include_dfhooks: bool = True,
) -> None:
    print(f"Recalculating checksums for manifest {label}:")
    path = repo_root / manifest_rel_path
    manifest = json.loads(path.read_text(encoding="utf-8"))

    for item in manifest:
        print(f"Recalculating checksum for {item['df']=}...")
        try:
            data = read_asset(item["lib"], expected_prefix)
            if include_config:
                data += read_asset(item["config"], expected_prefix)
            data += read_asset(item["offsets"], expected_prefix)
            if include_dfhooks:
                data += read_asset(item["dfhooks"], expected_prefix)
            item["checksum"] = binascii.crc32(data)
        except Exception:
            print(f"Failed on recalculation {item['df']=}")
            raise

    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def update_latest_manifest(
    root: Path = repo_root,
    config_rel_path: str = "automation/hook_manifest_add.toml",
    output_rel_path: str = "metadata/hook_latest.json",
) -> None:
    print("Updating latest hook manifest:")
    config_path = root / config_rel_path
    add_config = tomllib.loads(config_path.read_text(encoding="utf-8"))

    latest: dict[str, dict[str, str | int]] = {}

    for platform in ("win64", "linux64"):
        section = add_config[platform]
        lib_rel = f"store/libs/hook/{section['lib']}"
        data = (root / lib_rel).read_bytes()
        latest[platform] = {
            "checksum": binascii.crc32(data),
            "lib": f"{PATH_PREFIX}{lib_rel}",
        }

    output_path = root / output_rel_path
    output_path.write_text(
        json.dumps(latest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def update_dfhooks_latest_manifest(
    root: Path = repo_root,
    config_rel_path: str = "automation/hook_manifest_add.toml",
    output_rel_path: str = "metadata/dfhooks_latest.json",
) -> None:
    print("Updating latest dfhooks manifest:")
    config_path = root / config_rel_path
    add_config = tomllib.loads(config_path.read_text(encoding="utf-8"))

    latest: dict[str, dict[str, str | int]] = {}

    for platform in ("win64", "linux64"):
        section = add_config[platform]
        dfhooks_rel = f"store/libs/dfhooks/{section['dfhooks']}"
        data = (root / dfhooks_rel).read_bytes()
        latest[platform] = {
            "checksum": binascii.crc32(data),
            "dfhooks": f"{PATH_PREFIX}{dfhooks_rel}",
        }

    output_path = root / output_rel_path
    output_path.write_text(
        json.dumps(latest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    recalculate_manifest("metadata/hook_v2.json", "v2", HOST_PREFIX)
    recalculate_manifest("metadata/hook_v3.json", "v3", PATH_PREFIX)
    recalculate_manifest(
        "metadata/hook_v4.json",
        "v4",
        PATH_PREFIX,
        include_config=False,
        include_dfhooks=False,
    )
    update_latest_manifest()
    update_dfhooks_latest_manifest()


if __name__ == "__main__":
    main()
