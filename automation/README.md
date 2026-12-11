# automation

Entry points:

- [hook_manifest_update.py](hook_manifest_update.py): updates the checksums in the hook manifest
- [hook_manifest_add.py](hook_manifest_add.py): adds new entries to the hook manifest
- [dict_manifest_generate.py](dict_manifest_update.py): regenerates dictionary manifests
- [generate_encoding_config.py](generate_encoding_config.py): generates the encoding configuration file
- [check_mirror.py](check_mirror.py): check availabilty of mainfests and validate urls in manifests

## Patcher manifest

To update the patcher, edit the asset URLs in
[`patcher_manifest_config.toml`](patcher_manifest_config.toml) and run
`python automation/patcher_manifest_update.py` from the repository root with
Python 3.12 or later.

Each `(type, platform, df_checksum)` must be unique. Set the required
`df_checksum` to `"default"` for a fallback entry or to the CRC32 of a specific
Dwarf Fortress file. The generator writes fallback checksums as JSON `null`.

The generator downloads the configured assets on every run. It saves each file
under `store/patcher/<version>_<url-hash>/<filename>`, where `<version>` is
extracted from the URL path and `<url-hash>` is the first 8 hex digits of the
SHA-256 of the source URL without the filename. It writes paths beginning with
`/update-data/store/patcher/` in
`metadata/patcher.json`. Prepend the chosen mirror's scheme and host to resolve
a path. The numeric `file_checksum` is the CRC32 of the individual asset.

A CRC32 mismatch for a previously published URL is critical and may indicate
that the upstream file was replaced. Generation stops before changing the
manifest or stored files. If the upstream replacement is intentional and has
been verified, delete `metadata/patcher.json` locally and rerun the generator.
