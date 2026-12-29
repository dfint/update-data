import binascii
import json
from pathlib import Path

from hook_manifest_update import update_latest_manifest


def test_update_latest_manifest_generates_win64_and_linux64(tmp_path: Path) -> None:
    (tmp_path / "automation").mkdir()
    (tmp_path / "metadata").mkdir()
    (tmp_path / "store/libs/hook/0.4.1").mkdir(parents=True)
    (tmp_path / "store/libs/dfhooks/2026-11-10").mkdir(parents=True)
    (tmp_path / "store/libs/dfhooks/2026-05-22").mkdir(parents=True)

    (tmp_path / "automation/hook_manifest_add.toml").write_text(
        '[win64]\nlib = "0.4.1/hook_0.4.1.dll"\ndfhooks = "2026-11-10/dfhooks.dll"\n\n'
        '[linux64]\nlib = "0.4.1/hook_0.4.1.so"\ndfhooks = "2026-05-22/libdfhooks.so"\n',
        encoding="utf-8",
    )

    cfg = b"config-bytes"
    win_lib = b"win-lib"
    win_dfhooks = b"win-dfhooks"
    lin_lib = b"lin-lib"
    lin_dfhooks = b"lin-dfhooks"

    (tmp_path / "store/config.toml").write_bytes(cfg)
    (tmp_path / "store/libs/hook/0.4.1/hook_0.4.1.dll").write_bytes(win_lib)
    (tmp_path / "store/libs/dfhooks/2026-11-10/dfhooks.dll").write_bytes(win_dfhooks)
    (tmp_path / "store/libs/hook/0.4.1/hook_0.4.1.so").write_bytes(lin_lib)
    (tmp_path / "store/libs/dfhooks/2026-05-22/libdfhooks.so").write_bytes(lin_dfhooks)

    update_latest_manifest(root=tmp_path)

    result = json.loads((tmp_path / "metadata/hook_latest.json").read_text(encoding="utf-8"))
    assert result == {
        "win64": {
            "checksum": binascii.crc32(win_lib + cfg + win_dfhooks),
            "lib": "/update-data/store/libs/hook/0.4.1/hook_0.4.1.dll",
            "config": "/update-data/store/config.toml",
            "dfhooks": "/update-data/store/libs/dfhooks/2026-11-10/dfhooks.dll",
        },
        "linux64": {
            "checksum": binascii.crc32(lin_lib + cfg + lin_dfhooks),
            "lib": "/update-data/store/libs/hook/0.4.1/hook_0.4.1.so",
            "config": "/update-data/store/config.toml",
            "dfhooks": "/update-data/store/libs/dfhooks/2026-05-22/libdfhooks.so",
        },
    }
