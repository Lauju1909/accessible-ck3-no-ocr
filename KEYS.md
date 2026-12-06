# Alfred's Accessible CK3 keyboard guide

Mod version: **0.9.3 experimental**. Game version: **Crusader Kings III 1.21.1.1**. Reviewed on 6 December 2026.

This guide explains how to play CK3 with the mod, window by window. What already works and what is missing is in [STATUS.md](STATUS.md). Spanish version: `ATAJOS.md`.

Keys marked **(game)** are CK3's own: the mod does not change them, but it reads the window they open or announces what they do. The rest are added by the mod.

Many of the mod's own spoken messages are still in Spanish. The translation into the game's language started in 0.9.2 with the campaign summary (Alt+Z), the clock, numbers and the companion's speech; 0.9.3 adds the character window (F1), the top panel, events and the menus. Where this guide quotes something you will hear in Spanish, it gives the Spanish words followed by their meaning in English.

## How it works

The mod has its own cursor in the window that has the focus, and NVDA reads each element. You need neither the mouse nor the Windows focus: keys act on the window the mod has just announced.

Two rules apply almost everywhere:

- **Enter chooses, opens or expands.** It opens a person's sheet, expands a group, picks an option from a list. It never does anything that cannot be undone.
- **Ctrl+Enter performs the final action**: sending an interaction, appointing someone, declaring a war, taking a decision, building, saving or loading. If the action is not available, Ctrl+Enter tells you why.

If a game window opens that the mod does not read yet, you will hear «Ventana del juego sin lectura todavía» (game window not readable yet). Escape closes it.

## Common keys in windows

- **Up and Down**: previous and next element.
- **Page Up and Page Down**: previous and next category or section. Its name is said when it changes.
- **Ctrl+Home and Ctrl+End**: first and last element of the category (in the F1 character sheet, faith, culture, diverge culture, create faith and personal beliefs).
- **Enter**: choose, open or expand. On a person, opens their sheet.
- **Ctrl+Enter**: final action.
- **Shift+V**: reads the game's tooltip for the element: breakdowns, requirements and the reason for an "unavailable".
- **Alt+V**: repeats the current element. Exception: in New Game, in Choose another character and among marriage candidates, Alt+V opens the focused character's sheet.
- **Shift+Enter**: opens the interaction menu of the focused person.
- **Ctrl+1, Ctrl+2, Ctrl+3 (game)**: switch tabs in the open window; the mod announces the tab.
- **Escape (game)**: closes the window and goes back to the previous one or to the campaign.
- **X**: in character lists with filters (marriage, courtiers, heir choice, elections), resets the filters.

## Main menu

- **Up and Down**: browse the section.
- **Page Up and Page Down**: switch section: Menu, Character of the Week, Social media, DLC and Version.
- **Enter**: activates Continue, New Game, Load and Settings. The other options are only read.
- **Shift+V**: the element's tooltip. On Continue it says the saved game and its warnings (Ironman, missing DLC, achievements).

Since CK3 1.21 the 1, 2, 3, 4 and 0 keys do nothing in the main menu: use the arrows and Enter.

**Load**: Up and Down browse the saves and buttons, Enter chooses a save, Shift+V reads its data, Ctrl+Enter loads it and Escape goes back to the menu.

**Settings**: the same keys as from the pause menu (see "Settings" below).

## New Game

**Tutorial welcome**: Up and Down browse the text; Enter on Close closes it.

**Selection screen**:

- **Left and Right**: move between the summary, dates, scenarios, characters, Options and Back.
- **Up and Down**: browse the elements of each section.
- **Enter**: chooses the date, scenario or character. On Back, returns to the main menu.
- **Shift+V**: tooltip of the focused character, without having to choose them.
- **Alt+V**: selects the focused character and opens their full sheet. Inside, Up and Down browse the data, Page Up and Page Down switch category (including "related characters") and Escape goes back.
- **Ctrl+Enter**: starts the campaign with the chosen character. Enter never starts the campaign, so it cannot happen by accident.

**Options** (section of the selection screen):

- **Enter on Rules**: opens the rules. Up and Down browse them, Left and Right change the rule, Home and End go to the start and the end, Page Up and Page Down jump 20 at a time. After the last rule come Apply and Close (Enter).
- **Enter on Ironman**: turns it on or off.
- **Enter on DLC**: opens the list. Up and Down browse it, Home and End, Page Up and Page Down 20 at a time; Enter or Escape on Close closes it.

**Choose another character** (Right from Characters to the button, then Enter):

- **G**: opens the list of all regions.
- **Up and Down**: browse. **Enter**: goes into a region, kingdom, duchy or county. **Backspace**: back to the previous level.
- **Alt+V**: the ruler's sheet. **Shift+V**: their tooltip.
- **X and Z**: raise and lower the difficulty.
- **Alt+R**: opens the Rules.
- **Ctrl+Enter**: starts with the selected character.
- **Escape**: back to the main menu.

## In the campaign: general keys

They work in the campaign when no mod window has the focus; the map keys also work with a county view open. When you return to the campaign you hear «Campaña» (campaign).

**Time**

- **Shift+Z**: says the date, the speed and whether the game is paused.
- **Space (game)**: pauses or resumes; the mod says the result.
- **Z and X (game)**: lower and raise the speed; the mod says the new speed.

**Resources**

- **Alt+Z**: says your gold and its balance and opens the summary: prestige, piety, renown, soldiers, domain limit, date, speed and other resources depending on your government. Up and Down browse it, Shift+V gives the breakdown and Alt+Z or Escape close it.

**Map**

- **Alt+X**: says the current county (the one in the open view or, if none, your capital's) with its culture, faith and ruler. **Alt+X twice without releasing Alt** opens its view.
- **Ctrl+Shift+1 to Ctrl+Shift+0**: say the ten neighbouring counties of the current county, clockwise from the north, with their ruler. **The same number again without releasing Ctrl+Shift** opens that county's view and centres the camera; from then on Alt+X and the neighbours start from it.
- **Home (game)**: takes the camera to your capital; the mod announces it and Alt+X starts from the capital again.

**Panels and lists**

- **Tab (game)**: Tips and Alerts.
- **M (game)**: message settings; **Ctrl+2** switches to the Message Log.
- **Ctrl+Shift+Q**: the outliner (it shows it if it was hidden).
- **Ctrl+Shift+W**: list of your wars.
- **Alt+W (game)**: war overview.
- **Ctrl+Shift+T**: reads the open tutorial lesson.
- **Escape (game)**: pause menu.
- **Alt+F4**: opens the quit confirmation, which is read.

## Keys that open windows

All are the game's except Shift+F9. The mod reads the window when it opens.

- **F1**: your character's sheet.
- **F2**: My Realm.
- **F3**: military.
- **F4**: council.
- **F6**: court.
- **F7**: intrigue.
- **F8**: factions.
- **F9**: decisions.
- **Shift+F9 (mod)**: activities. Pressing it again closes the window.
- **Shift+F2**: royal court.
- **Ctrl+Alt+R**: personal beliefs.
- **P**: epidemics.
- **0**: situations.
- **Alt+R**: faith. **Alt+T**: culture. **Alt+S**: your capital's view. **Alt+D**: domicile. These four windows have been tested by opening them from inside the mod (faith and culture from F1, the county view from My Realm or the neighbours, the domicile from House). With the game key they should be read the same way, but this is **unconfirmed**. The domicile also changed in 1.21 and has not been reviewed. Note: inside the F1 sheet, Alt+D does something else (see F1).

Game keys whose windows **are not read yet**: F5 (trade), F10 (encyclopedia), Shift+F1 (ledger), Alt+F1 (administration), Alt+G (College of Cardinals), Alt+A (ongoing activity), C (find character), V (find title), L (legends) and comma (construction queue).

## Events

When an event appears it takes the focus and says its title. While it is open, the campaign keys are blocked so they do not act behind it.

- **Up and Down**: browse the title, description, characters involved, options and their consequences.
- **Home and End**: title and last element.
- **Enter on an option** (also the numeric keypad Enter): chooses it. On the text it does nothing.
- **Enter on a character involved**: opens their sheet; Escape goes back to the event at the same place.
- **Alt+E (game)**: expands or collapses the consequences of all options. **Escape**, with them expanded, collapses them.
- **Alt+V**: repeats.
- **Naming a child**: Enter on the name starts editing it (each letter is announced), Enter again applies it and Escape cancels. The game's name suggestions are read too.

## Proposals and confirmations

**Proposals another character sends you** (alliance, marriage, call to war…):

- **Ctrl+Enter on Accept, Decline, OK or Block**: answers.
- **Ctrl+1, Ctrl+2, Ctrl+3 (game)**: change the effects shown.
- **Shift+V on the signature**: the sender's relation with you.
- **Escape does not close an unanswered proposal**, because closing it would decline it. Those that only ask for "OK" do close with Escape.

**Game confirmations** ("Are you sure…?"): **Ctrl+Enter** accepts and **Escape** cancels.

## Tips and Alerts (Tab)

- **Up and Down**: browse the tips.
- **Page Up and Page Down**: move between Tips, Alerts and Diplomacy (offers, commitments and battle results).
- **Enter**: carries out the tip or alert, or expands a group. On an offer or a battle, opens it.
- **Delete**: dismisses the tip. **Shift+Delete**: restores dismissed ones. **In Diplomacy, Delete does nothing**, because in the game that declines the offer.
- **Alt+R (game)**: marks everything as read.
- **Shift+V**: tooltip, with the keys instead of the click.

## Outliner (Ctrl+Shift+Q)

- **Up and Down**: pinned characters, armies, holdings, domicile and pinned titles.
- **Enter**: expands or collapses a group, or opens the row like a click (a character's sheet, an army's window, a holding's view).
- **Shift+Enter**: interactions with the character.
- **Escape**: back to the campaign.

## Interaction menu (Shift+Enter)

- **Up and Down**: categories and interactions, with their difficulty or "will not accept".
- **Enter**: opens the interaction or says why it cannot be done. On "N more…" expands the rest.
- **Shift+V**: requirements and acceptance.

**An interaction's window** (ask for an alliance, invite, accuse…):

- **Enter**: chooses the required character or toggles an option.
- **Ctrl+1, Ctrl+2, Ctrl+3 (game)**: effects if they accept or if they decline.
- **Shift+V on the answer**: why they will accept or not.
- **Ctrl+Enter**: sends.

## Character sheet (F1)

- **Up and Down**, **Page Up and Page Down**, **Ctrl+Home and Ctrl+End**: data and categories.
- **Ctrl+1 to Ctrl+4 (game)**: the sheet's tabs.
- **Enter on a person**: opens their sheet. **Backspace (game)**: back to the previous sheet.
- **Enter on House or Dynasty**: house and dynasty. **On Faith or Culture**: their views. **On Memories**: the memories. **On the lifestyle**: its window. **On an empty slot** ("Find spouse"…): the interaction.
- **Location**: **Enter** centres the camera and opens that place's view; **Ctrl+Enter** centres the camera, closes the sheet and says «Cámara en» (camera on).
- **A war (Diplomacy category)**: **Enter** opens the other side's sheet; **Ctrl+Enter** opens the war overview.
- **Ctrl+Shift+G**: realm neighbours.
- **Ctrl+Shift+L**: lifestyle (or education focus, for a child).
- **Alt+D**: opens and closes the detailed Diplomacy view.
- **Shift+Enter**: interactions with the sheet's character or with the focused person.
- **Escape**: closes the sheet.

**Courtiers** (Ctrl+3 in the sheet): each courtier takes three lines (identity, skills, house and traits). Page Down from the list leads to "Sort and filter"; X resets the filters.

**Realm neighbours** (Ctrl+Shift+G): Up and Down browse; Right expands a ruler's vassals and Left collapses them; Page Up and Page Down move between neighbours by land and by sea; Enter opens the sheet.

**Lifestyle** (Ctrl+Shift+L): Enter opens a lifestyle; Shift+V says the experience and requirements; Ctrl+Enter chooses a focus, unlocks a perk or resets the perks. For a child's education, Enter selects a focus and Ctrl+Enter chooses it. Ctrl+L remains the game's legends map mode.

**Memories**: each memory with its date (Shift+V, its type). Enter on the actions reverses the order, copies all memories to the clipboard or pins the window.

## My Realm (F2)

- **Ctrl+1 to Ctrl+4 (game)**: tabs. Ctrl+1 summary, domain and income; Ctrl+2 subjects; Ctrl+3 laws; Ctrl+4 succession.
- **Enter on the title, a duchy or a county**: opens its view. **On a market**: collapses or expands it. **On an income**: expands its breakdown. **On your liege**: their sheet. **On the diarchy**: its window.
- **Shift+V**: the game's tooltip; on a county, the detail of its prosperity, control and popular opinion.

**Laws** (Ctrl+3): Enter expands a group's levels; **Ctrl+Enter enacts** the focused law, with the game's confirmation.

**Subjects** (Ctrl+2): three lines per subject. Enter opens their sheet, Shift+Enter their interactions and **Ctrl+Enter** performs the line's action: give a directive (line 1), release the tributary (line 2) or modify the contract (line 3).

**Succession** (Ctrl+4): Enter on a title opens its view.

**Diarchy**: Enter chooses a mandate or expands a breakdown; Ctrl+Enter appoints the candidate as regent.

## County view

It opens with Enter on a holding in My Realm, from a tip, with a neighbour (Ctrl+Shift+number twice), with Alt+X twice or with Alt+S (game).

- **Page Up and Page Down**: Summary, Statistics, Modifiers, Baronies, Selected holding and Districts.
- **Left and Right**: previous and next barony.
- **Enter on "De jure…"**: opens the title's view.
- **Enter on the Summary buttons**: go to the county capital, go back, next holding, customise title.
- **Districts**: Enter opens a district or chooses a new one in an empty slot; Ctrl+Enter cancels a construction.
- **Inside construction**: Page Up and Page Down move between the district, the chosen building and the lists of what can be built; Enter chooses; **Ctrl+Enter builds, upgrades or queues the construction**; Enter on "Close construction" goes back to the view.

## Title view

- **Page Up and Page Down**: Summary, Vassals, Succession and Actions.
- **Enter on a person**: their sheet. **On a title**: opens it.
- **Enter on "N claimants"**: the list of claimants (Shift+V compares their strength; Escape goes back to the title).
- **Ctrl+Enter on an action**: create, usurp, destroy, make primary…, with the game's confirmation.

## Military (F3)

- **Enter on a regiment**: opens its view.
- **Ctrl+Enter on "Raise armies"**: raises them.
- **Enter on "Automated armies"**: turns them on or off. **Enter on "Settings"**: opens the settings; Ctrl+Enter changes each option and "Apply" saves them.
- **Enter on a mercenary company**: its detail; Ctrl+Enter hires, raises or extends.

**Stationing** (in the view of a men-at-arms regiment):

- **Ctrl+Shift+S**: enters stationing mode.
- **Up and Down**: baronies of your domain with what the regiment would gain in each.
- **Enter**: stations it there. The companion makes the map click and says whether it worked.
- **Escape**: cancels.

**Selected army and battle** (from the outliner; read only):

- **B and N (game)**: previous and next army.
- **G, F, Alt+F, Alt+R and H (game)**: merge, split in half, create a new army, split for siege and stop.
- **J (disband) does not work** while the mod is reading the army, so you cannot disband it by accident.

## War

**Declare war** (from the interaction menu):

- **Enter**: chooses the casus belli and the target; on the allies, opens their list.
- **Ctrl+1, Ctrl+2, Ctrl+3 (game)**: effects of surrender, white peace and enforcing demands.
- **Ctrl+Enter**: declares the war.

**War overview** (Alt+W, the war list or the F1 sheet): Enter on "Allies" expands each side; Shift+V gives the tooltip of each item; Ctrl+Enter sends the peace terms.

**War list** (Ctrl+Shift+W): Enter opens the chosen war.

**Call to war and intervene in a war**: Enter chooses the war (Shift+V says why it is not available); Ctrl+1 to Ctrl+3 (game), effects; Ctrl+Enter sends.

**Battle summary** (Enter on a battle in Diplomacy, inside Tab): Enter on a commander opens their sheet; in Details, Ctrl+1 and Ctrl+2 switch tabs; Escape hides it.

## Council, court, intrigue, factions and decisions

**Council (F4)**: Enter on a position expands it (sheet, appoint or replace councillor and their tasks); Enter chooses a task. In the candidate list, Enter opens the sheet and **Ctrl+Enter assigns**. Tasks the game asks you to pick on the map apply to the Alt+X county. Ctrl+2 (game) is your liege's council.

**Court (F6)**: Enter on a position expands it (appoint or replace, automation and tasks). When appointing, Enter chooses the candidate and **Ctrl+Enter appoints**. In "Your courtiers", the first rows are Invite Champions and Invite Claimants (Enter opens their detail); Page Down leads to sort and filter, and X resets the filters.

**Intrigue (F7)**: schemes, hooks and secrets; Enter on a person opens their sheet.

**Factions (F8)**: Enter expands a faction; Enter on Join or Leave; **Ctrl+Enter** presses demands or creates a faction.

**Decisions (F9)**: Enter collapses a group or opens a decision's detail. In the detail, **Ctrl+Enter takes the decision** from any row. In decisions with options, Enter chooses the option, Ctrl+Enter moves on to "Choose an action" and another Ctrl+Enter takes it; Back (Enter) returns to the options. Enter checks or unchecks "Notify when available".

**Arrange marriage**:

- Each candidate takes three lines. **Enter** chooses them and **Alt+V** opens their sheet from any line (Escape goes back).
- **Page Down** from the candidates: "Sort and filter". Enter expands a filter and chooses an option; Home and End; **X** resets the filters.
- **Ctrl+Enter**: sends the proposal.

**Title elections**: Ctrl+1 and Ctrl+2 (game) show candidates and electors; Ctrl+Enter nominates.

**Vassal contract**: Enter chooses a level or toggles a right; Ctrl+Enter modifies the contract.

## Royal court (Shift+F2)

- **Enter on a tab**: activates it. So do **Ctrl+1 to Ctrl+3 (game)** and **Ctrl+4 (mod, Visuals)**. Only the Throne Room is read; Grandeur, Artifacts and Visuals say «Lectura pendiente» (reading pending).
- **Enter on "Hold court" or "Request audience"**: opens the decision's detail.

## Faith, culture and beliefs

**Faith** (Alt+R or Enter on Faith in F1) and **culture** (Alt+T or Enter on Culture): Page Up and Page Down switch category; Enter on a person opens their sheet; in culture, Enter selects an era and Ctrl+Enter chooses an innovation as fascination (if you are the culture head).

- **Enter on "Modify faith", "Reform faith" or "Create faith"** (the faith's Actions category): opens faith creation.
- **Enter on "Diverge culture"**: opens that window.
- **Enter on "Spiritual fulfilment"**: opens personal beliefs.

**Creating or reforming a faith**: Page Up and Page Down move between Core tenets, Sins and virtues, Doctrines and Summary; Enter on a slot or a doctrine opens its list; in the Summary, **Ctrl+Enter creates, modifies or reforms the faith**.

**Diverge culture**: Enter chooses a pillar or the tradition being replaced; in the Summary, **Ctrl+Enter diverges**.

**Personal beliefs** (Ctrl+Alt+R):

- Page Up and Page Down switch category.
- Enter on "Adopt" or "Change personal dogma" opens the list of dogmas; **Ctrl+Enter** chooses one. Enter on "Deselect", or Escape while changing, cancels.
- **Ctrl+Enter on "Reject personal dogma"**: rejects it.
- **Ctrl+1 and Ctrl+2 (game)**: Dogmas and Doctrines tabs. Enter collapses the groups.

## House, dynasty and domicile

It opens with Enter on House or Dynasty in the F1 sheet.

- Page Up and Page Down switch category; Enter on a person opens their sheet; Enter on "living members" opens their list; Enter on another house of the dynasty switches to it.
- **Legacies**: Enter on an unlockable one unlocks it, after the game's confirmation.
- **House aspiration**: Enter chooses the aspiration and the level; Ctrl+Enter changes or upgrades it.
- **Domicile**: Enter opens the estate. Enter on a building opens its panel; **Ctrl+Enter builds or upgrades**; Escape or Backspace go back one level.

## Activities (Shift+F9)

- **Enter**: collapses a group or opens an activity's detail.
- **Shift+V**: what you are missing to host it and what you gain.
- **Ctrl+Enter on "Plan"**: opens the planner.
- **Invitations**: Ctrl+Enter on "Join" or "Decline invitation".
- **Shift+F9 again**: closes the window.

**Planner**: the first row is always "Stop planning the activity" (Enter leaves). Enter chooses the type, the location (without a mouse) and each option; Shift+V reads its description; **Ctrl+Enter presses Confirm or Start**.

## Epidemics and situations

**Epidemics** (P, or Ctrl+3 in Situations): Enter on a section collapses or expands it; Enter on an epidemic opens its detail and moves the camera; Backspace or B go back to Epidemics; Enter on a barony opens its view; Shift+V reads the infection levels.

**Situations** (0): Enter on a situation opens its window, with its phase, regions and participants.

## Tutorial lessons and messages

- When a lesson opens you are notified. **Ctrl+Shift+T** reads it. Enter presses its buttons; **Ctrl+Enter skips the lesson**; Escape gives the focus back to the campaign. You can keep playing with the lesson open.
- **M (game)** opens the message settings and **Ctrl+2 (game)** the Message Log, with the last 75 notices. Shift+V reads each one's tooltip.

## Pause menu (Escape)

- **Up and Down**: browse the menu; blocked items say «no disponible» (not available) and Shift+V says why.
- **Enter**: opens Save, Load, Quit or Settings.
- **1, 2, 3 and 0 (game)**: Save, Load, Change character and Settings; the mod says what they do.
- **Escape**: back to the campaign.

**Save**: Enter on the name starts typing it (each letter is announced; Enter or Escape finish). Shift+V on an existing save gives its data. **Ctrl+Enter saves.**

**Load**: Enter chooses a save or toggles "Show invalid saves"; Shift+V reads the save's data; **Ctrl+Enter loads**.

**Quit** (also with Alt+F4): Enter checks or unchecks saving before quitting; **Ctrl+Enter** on "Exit to main menu" or "Exit to desktop"; Enter or Escape cancel.

**Settings**:

- **Up and Down**: browse the settings. **Page Up and Page Down**: jump between categories. **Home and End**: first and last setting.
- **Left and Right**: change an option list or move a slider one step (press once per step).
- **Ctrl+Space**: checks a box or presses "Reset reactive advice".
- **1, 2 and 3 (game)**: Game, Graphics and Audio pages.
- **Alt+V** repeats and **Shift+V** reads the setting's help.
- **Ctrl+Enter or Escape**: save and close; you hear «Configuración guardada» (settings saved).

## Keys the mod protects or gives way to

To avoid accidental actions, the mod changes some game keys:

- **Escape** does not close an unanswered proposal (it would decline it).
- **Delete** does nothing in the Diplomacy category of Tips (it would decline the offer).
- **J** does not disband an army while the mod is reading it.
- **Enter** does not start a new campaign; you start it with Ctrl+Enter. **Alt+C** does not either.
- In the main menu, **Enter** acts on the option the mod has announced, not always on Continue as in the game.
- **Ctrl+Shift+S** and **Ctrl+Shift+T**, which in 1.21 are game map modes, give way to stationing and to the tutorial lesson when those are open.
- During an event, the campaign keys are blocked. **Print Screen** still works.
