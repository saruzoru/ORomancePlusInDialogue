# ORomance+ in Dialogue

Skyrim SE/AE mod. Adds a "Something else... (Romance)" topic to NPC dialogue that opens the
[ORomance Plus](https://www.nexusmods.com/skyrimspecialedition/mods/81635) options as dialogue choices, or opens the
ORomance Plus menu.

## Contents

| Path | What |
|---|---|
| `Scripts/Source/ORDO_*.psc` | Papyrus scripts. |
| `MCM/Config/ORomanceDialogueOpener/config.json` | MCM Helper page. |
| `build_plugin.py` | Writes `ORomanceDialogueOpener.esp` and `SEQ/ORomanceDialogueOpener.seq`. |
| `compile_stubs/*.psc` | Interfaces of ORomance, ORomance Plus and MCM Helper scripts, for compiling only. Do not ship. |

## Build

Requirements: Creation Kit Papyrus compiler with the vanilla and SKSE script sources, PapyrusUtil SE script sources,
Python 3.9+.

```
mkdir out\Scripts
PapyrusCompiler.exe Scripts\Source -all -f=<Data>\Source\Scripts\TESV_Papyrus_Flags.flg ^
  -i="Scripts\Source;compile_stubs;<PapyrusUtil>\Scripts\Source;<Data>\Source\Scripts" -o=out\Scripts
python build_plugin.py out
```

Then copy `Scripts/Source` and `MCM` into `out`. Install layout:

```
ORomanceDialogueOpener.esp
SEQ/ORomanceDialogueOpener.seq
MCM/Config/ORomanceDialogueOpener/config.json
Scripts/ORDO_*.pex
Scripts/Source/ORDO_*.psc
```

## License

Copyright (C) 2026 Saruzoru

GPL-3.0. See [LICENSE](LICENSE). This program is distributed without any warranty.
`ORDO_TreeScript.psc` and `ORDO_QuestScript.psc` contain code adapted from ORomance Plus by Sranger (GPL-3.0),
which is based on ORomance by Sairion, and are GPL-3.0-only. The other files are GPL-3.0-or-later.
