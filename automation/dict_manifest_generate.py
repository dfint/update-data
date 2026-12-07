import binascii
import json
from pathlib import Path
from pydantic import BaseModel, Field
import requests
import strictyaml

from utils import get_from_url

CURRENT_DIRECTORY = Path(__file__).parent
CONFIG_PATH = CURRENT_DIRECTORY / "dict_manifest_config.yaml"
REPO_ROOT = CURRENT_DIRECTORY.parent
ORG = "dfint"
CURRENT_REPO = "update-data"
DEFAULT_MIRROR = "https://dfint.github.io"


class FileLocationInfo(BaseModel):
    repo: str
    branch: str = "main"
    path: str


class FileInfo(BaseModel):
    name: str
    repo: str | None = None
    branch: str = "main"
    path: str | None = None
    full_path: str | None = None
    repo_is_explicit: bool = False


class DictManifestConfigEntry(BaseModel):
    language: str
    code: str | None = None
    files: list[FileInfo]
    checksum: int | None = None
    checksum_v4: int | None = None
    files_v4: list[FileInfo] = Field(default_factory=list)


class Config(BaseModel):
    file_locations: dict[str, FileLocationInfo]
    languages: list[DictManifestConfigEntry]


V4_CSV_FILE_LOCATIONS = {
    "hardcoded_csv": "csv_hardcoded",
    "objects_csv": "objects_csv",
    "lua_csv": "lua_csv",
    "text_set_csv": "text_set_csv",
}


def load_config() -> Config:
    yaml = strictyaml.load(CONFIG_PATH.read_text())
    return Config.model_validate(yaml.data)


def get_file_data(file: FileInfo) -> bytes:
    if file.repo == CURRENT_REPO:
        return (REPO_ROOT / file.full_path).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/{ORG}/{file.repo}/refs/heads/{file.branch}/{file.full_path}"
        return get_from_url(url)


def fill_file_locations(config: Config) -> None:
    for entry in config.languages:
        for file in entry.files:
            if file.repo:
                file.repo_is_explicit = True
                file.full_path = file.full_path or file.path
                continue

            default_location = config.file_locations.get(file.name)
            file.repo = default_location.repo
            file.branch = default_location.branch
            file.full_path = default_location.path + file.path


def get_v4_files(
    entry: DictManifestConfigEntry,
    file_locations: dict[str, FileLocationInfo],
) -> list[FileInfo]:
    csv_file = next(file for file in entry.files if file.name == "csv")
    if csv_file.repo_is_explicit or csv_file.path is None:
        csv_files = [csv_file.model_copy(update={"name": "hardcoded_csv"})]
        csv_files.extend(
            FileInfo(name=name)
            for name in ("objects_csv", "lua_csv", "text_set_csv")
        )
    else:
        csv_files = []
        for name, location_name in V4_CSV_FILE_LOCATIONS.items():
            location = file_locations[location_name]
            csv_files.append(
                FileInfo(
                    name=name,
                    repo=location.repo,
                    branch=location.branch,
                    full_path=location.path + csv_file.path,
                )
            )

    other_files = [file for file in entry.files if file.name in {"font", "encoding"}]
    return [*csv_files, *other_files]


def calculate_checksum(files: list[FileInfo]) -> int:
    data = b""
    for file in files:
        data += get_file_data(file)
    return binascii.crc32(data)


def calculate_checksums(config: Config) -> None:
    for entry in config.languages:
        entry.checksum = calculate_checksum(entry.files)
        files_v4 = []
        checksum_data = b""
        for file in get_v4_files(entry, config.file_locations):
            if file.repo is None or file.full_path is None:
                files_v4.append(file)
                continue

            try:
                file_data = get_file_data(file)
            except requests.HTTPError as ex:
                if (
                    file.name in V4_CSV_FILE_LOCATIONS
                    and ex.response is not None
                    and ex.response.status_code == 404
                ):
                    print(f"Setting missing {file.name} to null for {entry.language}")
                    files_v4.append(FileInfo(name=file.name))
                    continue
                raise

            files_v4.append(file)
            checksum_data += file_data

        entry.files_v4 = files_v4
        entry.checksum_v4 = binascii.crc32(checksum_data)


def write_dict_manifest_v1(config: Config) -> None:
    manifest_data = []
    for entry in config.languages:
        language_info = {
            "language": entry.language,
        }

        if entry.code:
            language_info["code"] = entry.code

        for file in entry.files:
            language_info[file.name] = f"{DEFAULT_MIRROR}/{file.repo}/{file.full_path}"

        language_info["checksum"] = entry.checksum
        manifest_data.append(language_info)

    dict_json_path = REPO_ROOT / "metadata/dict.json"
    dict_json_path.write_text(
        json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def write_dict_manifest_v3(config: Config) -> None:
    manifest_data = []
    for entry in config.languages:
        language_info = {
            "language": entry.language,
        }

        if entry.code:
            language_info["code"] = entry.code

        for file in entry.files:
            language_info[file.name] = f"/{file.repo}/{file.full_path}"

        language_info["checksum"] = entry.checksum
        manifest_data.append(language_info)

    dict_json_path = REPO_ROOT / "metadata/dict_v3.json"
    dict_json_path.write_text(
        json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def write_dict_manifest_v4(config: Config) -> None:
    manifest_data = []
    for entry in config.languages:
        language_info = {
            "language": entry.language,
        }

        if entry.code:
            language_info["code"] = entry.code

        for file in entry.files_v4:
            language_info[file.name] = (
                f"/{file.repo}/{file.full_path}" if file.repo is not None and file.full_path is not None else None
            )

        language_info["checksum"] = entry.checksum_v4
        manifest_data.append(language_info)

    dict_json_path = REPO_ROOT / "metadata/dict_v4.json"
    dict_json_path.write_text(
        json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main() -> None:
    print("Loading config...")
    config = load_config()
    fill_file_locations(config)
    print("Calculating checksums...")
    calculate_checksums(config)
    print("Writing dict manifest v1...")
    write_dict_manifest_v1(config)
    print("Writing dict manifest v3...")
    write_dict_manifest_v3(config)
    print("Writing dict manifest v4...")
    write_dict_manifest_v4(config)
    print("Done.")


if __name__ == "__main__":
    main()
