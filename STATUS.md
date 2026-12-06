# Accessible CK3 (No OCR): what works today and what is missing

Mod version: **0.10.0 experimental**. Game version: **Crusader Kings III 1.21.1.1**. Status reviewed on 6 December 2026.

This document tries to be honest: it says what the mod already lets you do with a screen reader, what cannot be done yet, and the known bugs. The keys for each window are in [KEYS.md](KEYS.md). Spanish version: `ESTADO.md`.

**Language: the mod speaks the game's language in every window.** Texts that come from the game are read in the game's language. The translation of the mod's own words (labels, counts, notices) into English started in 0.9.2; since 0.9.5 it covers every window, the county view included. Since 0.10.0 the installer speaks English, whatever the language of the game or of Windows. See "Language" below.

## What it is

Accessible CK3 (No OCR) makes Crusader Kings III playable with a screen reader and the keyboard alone. It is developed by a blind person, who is also the one who tests it.

It has two parts:

- **The mod**: adapts the game's windows so they can be browsed with the keyboard. It reads the game's real texts, tooltips and buttons, and presses the same buttons a mouse click would. It does not simplify the game or decide for you: requirements, costs, confirmations and chances are kept.
- **The companion program**: runs alongside the game and sends to NVDA what the mod tells it.

It uses no OCR, no image recognition, no artificial intelligence during play and no internet connection. It does not use the mouse either, with a single exception explained below.

So far more than 70 in-game windows and panels have their own reading, plus the main menu, New Game and the pause menu. The project started on 23 September 2026 and has had more than a hundred releases.

## Before you start: requirements and limits

- **Windows** and **NVDA**. NVDA is the only screen reader tested. The companion speaks through the Tolk library, which in theory supports other screen readers, but nobody has checked.
- **CK3 1.21.1.1 from Steam, exactly that version.** The installer refuses to install the mod with any other version. After each game patch you have to wait for the mod to be adapted.
- **Always start with `start.bat`**, with NVDA already running, not from Steam or the Paradox launcher. Otherwise the companion does not start and you will hear nothing.
- **Single player only.** In multiplayer the mod does nothing.
- **Language**: the mod speaks in the game's language when it has a translation for it: English and Spanish for now. With the game in any other language it uses English. The translation started in 0.9.2 and now covers almost all of the mod:
  - the campaign summary (Alt+Z) and the clock (Shift+Z, Space, Z and X);
  - decimal numbers and ages in every window ("+1.7", "41 years");
  - the companion's own speech: icon names, error notices, loading, the map, stationing and the echo while typing;
  - since 0.9.3: the character window (F1), the top panel (Tab, alerts, diplomacy, domicile), events, the pause menu, saving and loading, settings, the main menu and New Game;
  - since 0.9.4: every other window except the county view: realm, title, faith, culture, house, domicile, diarchy, army, wars, council, court, activities, marriage, interactions, the sidebar, schemes, factions, plagues, decisions, the geographic exploration and the New Game rules;
  - since 0.9.5: the county view, with its county, construction and holding type sheets;
  - common words in every window, such as "No additional information", "None" or "1 of 4".

  With the game in English, nothing of the mod is left in Spanish. Earlier versions of this page listed the names of the shortcuts as pending, but nothing reads them aloud; the installer is in English since 0.10.0. The player tested most of what was translated in 0.9.4 with the game in English; the county view (0.9.5) was tested in English too: county, baronies, districts and construction. Texts that come from the game are read in the game's language. The player tested the summary, the clock, the companion's speech, F1, Tab, the pause menu, saving, settings and the main menu with the game in English; events and New Game have not been tested in English yet. Almost all testing has been done with the game in Spanish.
- **Ironman, achievements and other mods**: not checked, and nothing is promised. The mod replaces many game windows, so it is likely to clash with other interface mods.
- **Memory**: in the developer's measurements, CK3 uses about 9 GB in a campaign with the mod, against about 8 GB without it.
- **The mouse exception**: the game only lets you station men-at-arms with a click on the map. In that case, when you ask for it with the keyboard, the companion makes that click at the point the game itself sets, checks the result and tells you, including if it fails. Then it puts the pointer back.
- **It is experimental**: there may be bugs and the occasional game crash. Further down you will find which logs help to track them down.

## Install, play and uninstall

The usual way is the release package: a zip with `install.bat`, `start.bat` and `uninstall.bat`. It carries everything it needs, so there is nothing else to install. Its `README.txt` file repeats these steps.

1. Unzip it into a folder of your own, for example in Documents, not inside the game folder. Keep that folder while you use the mod: `start.bat` and `uninstall.bat` need it.
2. Close CK3 and run `install.bat`. It looks for the game in your Steam libraries, checks that it is version 1.21.1.1, copies the mod into the game's mod folder (inside Documents) and enables it. It takes about 20 seconds. When it finishes it says the result and waits for you to press a key.
3. To play, start NVDA and run `start.bat`. It starts CK3 and the companion.
4. To uninstall, close CK3 and run `uninstall.bat`. It removes the mod and disables it. Your saves and your other mods are kept.

The installer's messages are in English (since 0.10.0), whatever the language of the game or of Windows. If something fails, it says so in a line that starts with "Error:". The most likely cases:

- **CK3 is running**: close it; the installer does not close it.
- **A different game version**: it says which version the mod is for and which one you have, and installs nothing. You have to wait for a version of the mod for your game version.
- **A game file different from the one the mod expects**: it names the file. Verify the integrity of the game files in Steam and try again.
- **The game is not in a Steam library**: tell it the folder. In File Explorer, with the package folder open, press Alt+D, type `cmd` and press Enter; in the console, type `install.bat -GameRoot "D:\Games\Crusader Kings III"` with your path. `start.bat` accepts the same option.

**Updating the mod**: unzip the new package into another folder and run its `install.bat`, which replaces the previous version. Then you can delete the old folder.

**After a CK3 patch**, `start.bat` refuses to start with the mod. Until there is an adapted version, uninstall it with `uninstall.bat` to play without it from Steam.

**From source code**, like the developer, you need Python 3 (tested with 3.12) with numpy and Pillow. `dev_install.bat` generates the mod from your copy of CK3, because the repository contains no game files, and takes about two minutes. After that you use `start.bat` (or `dev_start.bat`, which starts the game in debug mode) and `dev_uninstall.bat`.

## How the status of each feature is shown

- **Tested**: the developer has used it in a campaign with a screen reader and it worked.
- **Partly tested**: the main part was tested; some specific action could not be tested yet (it says which).
- **Unconfirmed**: it is done and passes the project's automated tests, but has not been used in a real campaign yet. It may well work; nobody has checked it yet.

### Note about game version 1.21

Almost everything marked "Tested" was tested with CK3 1.20. On 5 December 2026 the mod was adapted to 1.21.1. That adaptation was checked with the automated tests, and in the game the character window (F1), Tips, arranging a marriage, the districts and construction of the county view, and Activities have been tested again. The rest should work the same, but has not been tested again in 1.21. The windows the patch changed a lot (domicile, knights, inventory and the ledger) have not been reviewed in depth.

### What you hear for a window the mod does not read

If a game window opens that the mod does not adapt yet, you will hear "Game window not read yet". The mod window you had open waits, and Escape closes the unreadable window.

## What you can already do

### Main menu and saved games

- **Tested**: browsing the main menu by sections: the menu, the Character of the Week, social media, DLC and version, with the game's tooltips.
- **Tested**: Continue the last campaign.
- **Unconfirmed**: the notice that the campaign has not started loading 15 seconds after pressing Continue.
- **Tested**: Load Game and Settings from the main menu.
- The other menu options (multiplayer, achievements, encyclopedia, credits, account) and the Start and Game Rules buttons of the Character of the Week **are only read**: the mod does not let you activate them yet.

### Starting a new campaign

- **Tested**: reading and closing the tutorial welcome.
- **Tested**: choosing the date, scenario and featured character, with their full sheet (traits, skills, lineage, history, companions) and tooltips.
- **Tested**: choosing any ruler on the map by browsing regions, kingdoms, duchies and counties, without a mouse.
- **Tested**: reading, changing and applying the Game Rules. Rule categories and presets are not adapted.
- **Tested**: viewing the DLC list (read only, as in the game).
- **Unconfirmed**: changing the difficulty and turning Ironman on or off.
- **Tested**: starting the campaign.

### In the campaign: time, map and notices

- **Tested**: checking the date, speed and pause; speed and pause changes are announced.
- **Tested**: the resource summary: gold with its balance, prestige and fame level, piety and devotion level, renown, soldiers, domain limit and more.
- **Tested**: moving around the map without a mouse, county by county: the current county with its culture, faith and ruler; the ten neighbouring counties clockwise, with their ruler; opening the view of any of them; going back to the capital. **It is not a free cursor on the map**: you move from neighbour to neighbour.
- **Tested**: Tips and Alerts, with a third category for diplomatic offers and battle results. "New tip" and "New alert" are announced. The "New diplomatic notice" announcement is **unconfirmed**.
- **Tested**: the game's notices that appear and disappear on their own (those in the middle of the screen and those in the message log) are read when they appear, and the Message Log keeps the last 75 to read them again.
- **Tested**: the outliner: pinned characters, armies, holdings, domicile and titles.
- **Tested**: anyone's interaction menu, with its categories, its difficulty and the reason for unavailable ones.
- **Partly tested**: tutorial lessons and tips. They are read, but the Next, Skip, Back and Repeat buttons are untested.

### Events, proposals and confirmations

- **Tested**: events are read in full: title, description, options (also unavailable ones) and their consequences. You can check the characters involved, with their opinion, and open their sheet. It also works with event chains and with the hold court event.
- **Tested**: naming a newborn child, with the game's suggestions.
- **Tested**: proposals another character sends you (alliance, marriage, call to war, joining a war…), with their letter, effects and answers. **Escape no longer rejects a proposal by accident.**
- **Tested**: the game's confirmations ("Are you sure you want to…?").

### Characters (F1)

- **Tested**: any character's sheet: identity, opinion of you with its breakdown, traits, skills, faith and culture, family and key people with their portrait icons (hostage, with hooks, heir…), realm and resources, titles, rights, diplomacy, modifiers and deaths, and location (direction and number of counties from your capital).
- **Unconfirmed**: the character's memories (with the option to copy them to the clipboard).
- **Tested**: going from one sheet to another and back to the previous one.
- **Tested**: the family's empty slots: find a spouse, find a concubine, educate a child, offer a ward or a guardian.
- **Partly tested**: the realm neighbours menu: the rulers around your realm, with their direction. The current version, which separates them by land and by sea and says their soldiers and whether they are at war, is **unconfirmed**.
- **Unconfirmed**: the detailed Diplomacy view.
- **Partly tested**: lifestyle and a child's education focus. Not tested: unlocking and resetting perks, and choosing a child's focus.
- **Tested**: a character's wars, including other people's, and the war overview.
- **Not read yet**: the new rows of the sheet in 1.21 (merchants, trading posts, company).

### House and dynasty

- **Tested**: house and dynasty, with their members, legacies (also unlocking them) and the history of relations between houses.
- **Unconfirmed**: house aspiration, house unity and other houses.
- **Tested** in 1.20: the domicile (Japanese estate): buildings, upgrades and construction. In 1.21 the window changed and has not been reviewed.

### Your realm (F2) and territory

- **Tested** in 1.20: the summary, domain and income of My Realm. In 1.21 development became prosperity and the domain is grouped by markets; that adaptation is **unconfirmed**.
- **Tested**: laws: reading each group and enacting a new law, with its confirmation.
- **Partly tested**: succession and subjects (vassals with their contracts and opinion). Not tested: actions on each subject (give a directive, release a tributary, modify the contract) and the kurultai.
- **Partly tested**: the diarchy. Not tested: moving the balance and ending or securing the regency.
- **Tested**: the county view: data, baronies, modifiers, selected holding and, in 1.21, districts and construction (choose a building, build, upgrade, cancel and queue).
- **Tested**: a title's view (duchy, kingdom, empire): holder, vassals, succession and claimants.
- **Unconfirmed**: the title view's actions (create, usurp, destroy, make primary).
- **Tested**: council tasks that the game asks you to pick on the map, such as Fabricate Claim or Integrate Title: they apply to the county you are in.
- **Partly tested**: transferring a vassal, title elections and the vassal contract, opened from Tips. They are read, but sending each one has not been tested.

### Army and war

- **Tested**: the military window (F3): soldiers, levies, men-at-arms, regiments, knights, mercenaries and holy orders; raising armies; hiring mercenaries.
- **Tested**: stationing men-at-arms in a barony of your domain, knowing what the regiment gains in each (with the map click explained above).
- **Unconfirmed**: automated armies: turning them on and their settings.
- **Tested**: the window of a selected army and of an ongoing battle, **read only**: status, attrition, supply, commander, troops, phase, advantage, terrain… The game's keys to merge, split or stop armies still work; whether the mod announces them is **unconfirmed**.
- **Tested**: declaring war (casus belli, targets, costs) and the list of your wars.
- **Unconfirmed**: offering or demanding peace with terms, choosing prisoners, the attacker's allies and the declare-war notices.
- **Unconfirmed**: calling an ally to war and intervening in someone else's war.
- **Partly tested**: the summary of a finished battle.

### Council, court, intrigue, factions and decisions

- **Tested**: the council (F4): each position with its councillor, opinion and skill; appointing and replacing councillors; choosing their tasks.
- **Tested**: the court (F6): courtiers, prisoners and court positions (appointing and their tasks). The buttons to invite champions or claimants are read.
- **Unconfirmed**: the current reading of each courtier in three lines (identity, skills, house and traits), and sorting and filtering courtiers.
- **Tested**: intrigue (F7): schemes, hooks and secrets.
- **Tested**: factions (F8): joining, leaving, pressing demands and creating a faction.
- **Partly tested**: decisions (F9) and their detail, also those with options, such as Isolate Capital. Choosing an option and taking the decision remain to be tested.
- **Tested**: the royal court: header, tabs, Throne Room and holding court.
- **Tested**: almost all interactions with other characters (ask for an alliance, invite to court, accuse, schemes…) with their expected answer, cost and effects.
- **Tested**: arranging a marriage: candidates, sorting and filtering, and sending the proposal.
- **Unconfirmed**: the full detail of the marriage proposal (alliances with their military strength, offspring and congenital traits).

### Religion and culture

- **Tested**: the faith and culture views: doctrines, tenets, virtues and sins, holy sites, traditions, eras and innovations.
- **Partly tested**: creating or reforming a faith. Actually creating one remains to be tested, because it takes a lot of piety.
- **Unconfirmed**: diverging from your culture.
- **Partly tested**: personal beliefs: adopting and changing a dogma. Not tested: rejecting a dogma and the Doctrines tab.

### Activities, situations and epidemics

- **Tested**: the activity list, each activity's detail and the planner: type, location (without a mouse) and options, up to starting it.
- **Unconfirmed**: answering an activity invitation.
- **Tested**: ongoing situations and each situation's window.
- **Tested**: epidemics in your realm, nearby and worldwide, with the detail of each outbreak and its infection level.

### Pause menu

- **Tested**: the pause menu, saving (typing the name), loading and quitting to the menu or to the desktop.
- **Tested**: Settings. The language, screen mode, resolution, monitor and graphics card lists are only read; so are the interface and render scales. Sliders (volumes and delays) change step by step.

## What cannot be done yet

These features are not available yet, but they will come in future versions. They are listed from most to least important for playing.

1. **Moving armies.** Marching orders cannot be given with the keyboard yet: the game's interface offers no way to do it without the mouse. Today the only way to wage war is with **automated armies**. From the army window you also cannot merge several armies, reorganise them or choose a commander, because that requires selecting several armies with the mouse. The **siege** window is not read.
2. **Trade (F5)** and the **construction queue** (comma key), new in 1.21. The **roads** of the county view are not read either.
3. **Searching the map.** There is no character finder (C) or title finder (V), and map modes are not read. To reach a place you move from neighbour to neighbour or open it from a sheet, a tip or your realm.
4. **Large windows without reading**: the ledger (Shift+F1), government administration (Alt+F1), encyclopedia (F10), legends (L), dynasty tree, inventory and artifacts, College of Cardinals (Alt+G), great holy war, great projects, travel, a struggle's own window, confederations, the Silk Road, tax collectors, rally points, the ongoing activity (Alt+A) and the results of a war.
5. **Interactions with their own window**: revoking a title, granting titles or appointments, blackmailing or exposing a secret, making someone a concubine, asking for or granting a council or court position, starting a claimant faction and migrating. When you open them you will hear "Game window not read yet".
6. **Decisions that ask you to choose** a character, a county, a faith or a title.
7. **Succession and treasury**: changing the succession law, designating an heir (only announced), provincial laws and the treasury budget.
8. **Faith and culture**: hybridising or reforming a culture, converting to another faith, comparing faiths, saints, and choosing the name, icon or colour of a new faith or culture.
9. **Royal court**: the Grandeur, Artifacts and Visuals tabs say "Reading pending".
10. **Court**: the spouse's council position, which in 1.21 appears in the list of positions, is not read; that is why positions no longer say "1 of N".
11. **Activities**: the guest window, the intent window and the planner's travel panel. Also, the place where your character is does not appear in the list of locations.
12. **Army**: phase changes and the end of a battle are not announced on their own; you have to browse the window.
13. **Others**: the ruler designer, portrait customisation, multiplayer, rule categories and presets, Start and Game Rules from the Character of the Week, and theocratic titles, holy orders and mercenary companies in the title view.

## Known bugs

Bugs recorded in the development log that are still not fixed:

- **Epidemics**: after closing it with Escape, the window opens again by itself about two seconds later.
- **Tips**: when closing with Escape a title view opened from Tips, you sometimes hear "Game window not read yet" with no such window, and the next Escape closes Tips.
- **Quitting the campaign**: with an event open underneath, the confirmation does not respond to the arrow keys.
- **Events**: when a text contains an icon the mod does not know yet, the element says "This part of the event could not be read". If it is an option, Enter does not choose it, because the mod does not let you choose something it could not read to you. They are fixed case by case; about 450 game icons remain to be recognised.
- **Construction**: "Queued construction" may be announced even though the construction was not queued, and the mod does not read the construction queue yet. The first time construction is opened a reading is sometimes missing, and the first pass over the possible districts may not say "you cannot afford it".
- **County view**: Enter on "Selected holding" does nothing and does not say so.
- **Arranging a marriage**: the faith and possible alliance row takes about 3 seconds to be read (the delay comes from the game).
- **Settings**: if you hold Left or Right on a slider it sounds many times, but the value only moves one step every few seconds. Press once per step.
- **Game translation**: in the opinion breakdown, the house relation is heard without its level. It is a bug in CK3's Spanish translation, also visible on screen.

## If something goes wrong

The logs are emptied each time you start with `start.bat`, so save them before playing again. They are in the CK3 folder inside Documents (`Documents\Paradox Interactive\Crusader Kings III`):

- `aac-dev-logs\current\reader.jsonl`: what the companion received and what it said.
- `logs\debug.log` and `logs\error.log`: the game's logs.
- `crashes\`: if the game closed suddenly, the crash folder.

Report bugs in the project's GitHub issues: https://github.com/aefren/accessible-ck3-no-ocr/issues (you need a free GitHub account). It helps a lot to say which window you had open, which key you pressed and what you heard, and to attach the logs. The logs may show your Windows user name inside folder paths.
