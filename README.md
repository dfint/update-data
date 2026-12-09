# Update Data

Data backend for [dfint installer](https://github.com/dfint/installer).

- [`metadata/hook_v2.json`](metadata/hook_v2.json) contains info about releases of [df-steam-hook-rs](https://github.com/dfint/df-steam-hook-rs), info about [dfhooks](https://github.com/DFHack/dfhooks) library, configs, offset files for installer 0.2.0 and higher
- [`metadata/dict.json`](metadata/dict.json) contains info about localization languages: url of their csv files, font files, encoding specific configs
- [`metadata/dict_v4.json`](metadata/dict_v4.json) contains separate URLs for `hardcoded_csv`, `objects_csv`, `lua_csv`, and `text_set_csv` dictionaries. Missing resource CSVs have a `null` value.
- [`metadata/patcher.json`](metadata/patcher.json) lists patcher CLI and shared library files for Linux and Windows.
- [`store`](store) directory contains files referenced from metadata, like encoding specific configs, offsets for different DF versions, and other misc. stuff.

Legacy, not updated anymore:

- [`metadata/hook.json`](metadata/hook.json) contains metadata for installer older then 0.2.0.
