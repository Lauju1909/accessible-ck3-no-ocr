# Third-party components

Alfred's Accessible CK3's own code is distributed under the GNU General Public License, version 3 ([LICENSE](LICENSE)). The project also includes or uses the following components, and each keeps its own license. The full license texts are in the [LICENSES](LICENSES) folder. In a release package, `LICENSE` and the `LICENSES` folder are in the main folder.

Spanish version: `COMPONENTES-DE-TERCEROS.md`.

## Tolk

- File: `mod/Tolk.dll` (version 1.0.0.0, 64-bit), unmodified.
- Author: © 2014-2019 Davy Kager.
- License: GNU Lesser General Public License, version 3 ([LICENSES/LGPL-3.0.txt](LICENSES/LGPL-3.0.txt)), which supplements the GNU General Public License, version 3 ([LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt)).
- Source code: <https://github.com/dkager/tolk>.
- Use: the companion program loads the library to send text to the screen reader.

## NVDA Controller Client

- File: `mod/nvdaControllerClient64.dll` (64-bit), unmodified.
- Author: © NV Access Limited.
- License: GNU Lesser General Public License, version 2.1 ([LICENSES/LGPL-2.1.txt](LICENSES/LGPL-2.1.txt)).
- Source code: <https://github.com/nvaccess/nvda> (folder `extras/controllerClient`).
- Use: Tolk loads it to talk to NVDA.

Both libraries are distributed as separate, unmodified files: you can replace them with another compatible version. If you need their exact source code and cannot get it from the addresses above, ask the author of this project. In a release package they are in `app/mod/`.

## Python (release package only)

A release package includes a Python interpreter in `app/python/` so that players do not need to install it. The companion program and the game version check use it. It is an unmodified copy of the official Python for Windows, with no added libraries; the exact version is listed in `app/aac-release.json`. The source code repository does not include it.

- **Python** (CPython): © 2001 and later years, Python Software Foundation. License: PSF License Agreement, in `app/python/LICENSE.txt`, which includes the redistribution terms for the Microsoft Visual C++ code shipped with the Windows version. Source code: <https://www.python.org/downloads/source/>.

The mod generator, used only when installing from source code, also needs numpy and Pillow. They are not included: install them separately.

## Crusader Kings III

Crusader Kings III is © Paradox Interactive AB. This project is not affiliated with or endorsed by Paradox Interactive.

The source code repository **does not include game files**: when installing from source code, the mod is generated from each player's own copy of CK3.

A release package includes in `app/payload/` the mod already generated for the CK3 version stated in `app/aac-release.json`: adapted copies of the game's interface files (`.gui`) and texts derived from its localization, whose originals are © Paradox Interactive AB. It is distributed free of charge, does not include the game executable or any game textures, models or sounds, and only works with a copy of Crusader Kings III: the installer checks the game version and files before copying it. These files are not under the project's GPL license.
