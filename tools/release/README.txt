Alfred's Accessible CK3 {version}

Crusader Kings III accessibility for blind players with NVDA, using the keyboard only. It is experimental.

Instrucciones en español: LEEME.txt.

Language: the mod speaks the game's language (English or Spanish; English for any other game language) in every window. Texts that come from the game are read in the game's language. The translation of the mod's own words started in version 0.9.2; since version 0.9.5 it covers every window, the county view included. The installer's messages are in English.


REQUIREMENTS

- 64-bit Windows and NVDA.
- Crusader Kings III {game_version} from Steam, exactly that version.
- You do not need to install Python: the package carries its own in the app folder.


INSTALL

1. Unzip the package into a folder of your own, for example in Documents. Do not put it inside the game folder.
2. Close CK3.
3. Run install.bat. It looks for the game in your Steam libraries, checks that it is version {game_version}, copies the mod into the game's mod folder (inside Documents) and enables it. It takes about 20 seconds. When it finishes it says the result and waits for you to press a key.

If something fails, it says so in a line that starts with "Error:":

- If CK3 is running, close it and try again. The installer does not close it.
- If your copy of CK3 is a different version, it says which version the mod is for and which one you have, and installs nothing. You have to wait for a version of the mod for your game version.
- If a game file is not the one the mod expects, it names the file and installs nothing. Verify the integrity of the game files in Steam and try again.
- If the game is not in a Steam library, tell it where it is. In File Explorer, with this folder open, press Alt+D, type cmd and press Enter. In the console, type this command with your path:
  install.bat -GameRoot "D:\Games\Crusader Kings III"
  start.bat accepts the same option.


PLAY

With NVDA running, run start.bat. It starts CK3 and the companion program, which is what talks to NVDA.

Do not start the game from Steam or from the Paradox launcher: the companion would not start and you would hear nothing.


UNINSTALL

Close CK3 and run uninstall.bat. It removes the mod and disables it. Your saves and your other mods are kept.

Keep this folder while you use the mod: start.bat and uninstall.bat need it.


UPDATING THE MOD

Unzip the new package into another folder, close CK3 and run its install.bat. It replaces the previous version. Then you can delete the old folder.


AFTER A CK3 PATCH

If the game changes version, start.bat refuses to start with the mod. You have to wait for a version of the mod adapted to the patch. In the meantime, if you want to play without the mod from Steam, uninstall it with uninstall.bat.


MORE INFORMATION

The documentation is in the documents folder: in English in documents\english and in Spanish in documents\spanish.

- documents\english\STATUS.md: what works today, what is missing and the known bugs.
- documents\english\KEYS.md: the keys, window by window.
- If something goes wrong, save the logs before playing again, because start.bat empties them. They are in Documents\Paradox Interactive\Crusader Kings III: aac-dev-logs\current\reader.jsonl, logs\debug.log and logs\error.log, and the crashes folder if the game closed suddenly.
- To report a bug, open an issue at https://github.com/aefren/alfreds-accessible-ck3/issues (you need a free GitHub account). Say which window you had open, which key you pressed and what you heard, and attach the logs. The logs may show your Windows user name inside folder paths.
- LICENSE and documents\english\THIRD-PARTY-NOTICES.md: the licenses of the mod and of the components it includes.
