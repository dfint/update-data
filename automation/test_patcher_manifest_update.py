import hashlib
import pytest

from patcher_manifest_update import asset_dir_name, read_config


def test_asset_dir_name_groups_same_release_files():
    base_url = "https://github.com/dfint/df-translation-library/releases/download/0.2.4"
    expected_hash = hashlib.sha256(base_url.encode("utf-8")).hexdigest()[:8]
    expected_dir = f"0.2.4_{expected_hash}"

    urls = [
        f"{base_url}/libdf_translation_library.so",
        f"{base_url}/df_translation_cli",
        f"{base_url}/df_translation_library.dll",
        f"{base_url}/df_translation_cli.exe",
    ]
    assert [asset_dir_name(url) for url in urls] == [expected_dir] * 4


def test_asset_dir_name_supports_v_prefix_and_prerelease():
    url = "https://example.com/releases/v0.2.5-rc1/assets/patcher.dll"
    base_url = "https://example.com/releases/v0.2.5-rc1/assets"
    expected_hash = hashlib.sha256(base_url.encode("utf-8")).hexdigest()[:8]

    assert asset_dir_name(url) == f"v0.2.5-rc1_{expected_hash}"


def test_asset_dir_name_falls_back_when_no_version_in_path():
    url = "https://example.com/nightly/latest/patcher.dll"
    base_url = "https://example.com/nightly/latest"
    expected_hash = hashlib.sha256(base_url.encode("utf-8")).hexdigest()[:8]

    assert asset_dir_name(url) == f"latest_{expected_hash}"


def test_asset_dir_name_distinguishes_same_version_from_different_hosts():
    url_a = "https://github.com/org-a/repo/releases/download/0.2.4/patcher.dll"
    url_b = "https://github.com/org-b/repo/releases/download/0.2.4/patcher.dll"

    dir_a = asset_dir_name(url_a)
    dir_b = asset_dir_name(url_b)

    assert dir_a.startswith("0.2.4_")
    assert dir_b.startswith("0.2.4_")
    assert dir_a != dir_b


def test_read_config_groups_assets_and_validates(tmp_path):
    config = tmp_path / "patcher_manifest_config.toml"
    config.write_text(
        """
[[assets]]
platform = "linux"
type = "library"
df_checksum = "default"
url = "https://github.com/dfint/df-translation-library/releases/download/0.2.4/libdf_translation_library.so"

[[assets]]
platform = "windows"
type = "cli"
df_checksum = 12345
url = "https://github.com/dfint/df-translation-library/releases/download/0.2.4/df_translation_cli.exe"
""".strip(),
        encoding="utf-8",
    )

    entries = read_config(config)
    assert len(entries) == 2
    assert entries[0][4].parent == entries[1][4].parent
    assert entries[0][4].parent.name.startswith("0.2.4_")


def test_read_config_rejects_duplicate_key(tmp_path):
    config = tmp_path / "patcher_manifest_config.toml"
    config.write_text(
        """
[[assets]]
platform = "linux"
type = "library"
df_checksum = "default"
url = "https://example.com/0.2.4/a.so"

[[assets]]
platform = "linux"
type = "library"
df_checksum = "default"
url = "https://example.com/0.2.4/b.so"
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate asset key"):
        read_config(config)


def test_read_config_rejects_invalid_url(tmp_path):
    config = tmp_path / "patcher_manifest_config.toml"
    config.write_text(
        """
[[assets]]
platform = "linux"
type = "library"
df_checksum = "default"
url = "http://example.com/0.2.4/a.so"
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid HTTPS asset URL"):
        read_config(config)
