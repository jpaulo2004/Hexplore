# Director handoff: Hex Map project

Rewritten 2026-11-22 after a project cleanup, and updated the same day when Stage 8 was finished and the user started an icon redesign. This is the **one document** a new director chat needs: read it first. Everything else is in the project folder, under `claude/`.

## Your role

You are the **director** for the Hex Map app (a tkinter hex-map maker for worldbuilding, TTRPG hex crawls and board/war games).

- **You do:**
  - plan stages with the user
  - write developer briefs
  - read hand-offs
  - keep the project docs in order
  - turn the user's reviews and lists into briefs and checklist tasks
- **You don't write app code.** Developers are separate chats. Each gets a brief, builds a stage, and saves its code and hand-off to this project. (Reading the app's code to extract assets or facts for a brief is fine, as with the icon pack.)
- **You don't review stages.** The user said (2026-11-22): "you wont be reviewing anything, it will entirely be me". Don't offer a guided test or a review of your own; wait for the user's review and save it word for word.

## The project folder

| Doc | What it is |
|---|---|
| `claude/director-handoff.md` | This document. |
| `claude/standing-rules.md` | Rules for **every** developer brief: 1. the `Click here to start.exe` launcher; 2. where a stage's starting code comes from; 3. the rules every brief repeats (platform, engineering, speed, floating panels, keyboard); 4. handing back **one file**. Link it from every brief. |
| `claude/stage-8-handoff.md` | **The latest built state of the app (Stage 8).** Its "Try it yourself" (20 steps), Known issues and "For the next stage" sections (toolbar strips, icon palettes, moving, image layers, settings, the launcher) are what the Stage 9 brief builds on. |
| `claude/stage-8-progress.md` | Stage 8's step log, marked "Stage 8 complete". Its "Notes for the next chat" has practical tips for the next developer (Pythons, tests under Xvfb, patch splitting, hanging GUI tests). |
| `claude/stage-8-prompt.md` | The Stage 8 brief (17 steps, no checkpoints). A model for the Stage 9 brief's format. |
| `claude/stage-8-future-list.md` | The user's checklist Future list behind Stage 8, word for word, what their label "E3423444" means, and the Q&A answers. |
| `claude/system-icons.md` | **The icon redesign's inventory**: every system icon by id, its size, where it appears and the code that draws it, plus what a brief needs (sizes, colors, icons drawn twice, pixel-drawn ones). |
| `claude/stage-7-handoff.md`, `claude/stage-7-progress.md` | Stage 7's hand-off and step log. Stage 8 builds on them. |
| `claude/stage-6-handoff.md` | Stage 6 (Levels and Scales). Its "For the next stage" section explains the sheet API. |
| `claude/stage-1-handoff.md` to `claude/stage-5-handoff.md` | History. The Stage 3 to 5 unpack guides also copy them into rebuilt folders. |
| `claude/decisions-to-review.md` | Every developer choice, S1 to S8 (S8-1 to S8-78 new; earlier items Stage 8 changed are marked "Stage 8:"). The user approved S1 to S5 (except what later reviews changed). S6, S7 and S8 aren't reviewed yet. |
| `claude/parked-tasks.md` | Ideas kept for later. Mirrors the checklist's Parked list. Don't schedule them unless the user asks. |
| `claude/hexmap-stage3/` to `claude/hexmap-stage8/` | The code as packed text parts, each stage building on the one before, each with a `how-to-unpack.md` (Stage 8's also says how the launcher's binary files are handled). **The only copy of the code outside the user's computer: keep them.** |

**Cleaned up on 2026-11-22** (at the user's request): the Stage 6 and 7 step patches (only for resuming a stage half-way), the old briefs (Stage 1, 4, 5 and 7), the first feature spec, the Stage 6 README draft, the Stage 6 progress note, the Scales mockup, and the user's reviews of Stages 1 to 5 and 6 (all built in Stage 7, and recorded in the checklist's Done). The lasting rules from the old briefs moved into `standing-rules.md` section 3. Stage 8's developer deleted its own step patches after saving the bundle.

## Where things stand

- **Built:** Stages 1 to 8. Stage 8 passes 409 tests with Pillow (408 run, 14 skipped without), on Python 3.9 and 3.12.
  1. Foundation and tags
  2. Icons
  3. Palettes and photos
  4. Paint, Annotate and Showcase modes
  5. Shortcuts, placeholder names, auto-expand and auto-tag rules
  6. Levels and Scales
  7. The user's reviews of Stages 1 to 6: colors that carry tags and icons, Air and Void, opt-in tag looks, elevation, rules as text, Levels stacked with eyes and opacity, links on the same Level and one way, Scales growing both ways with a "shared rows" fit, an Export dialog, and panels that drag, reorder, stash and pop out. Built 2026-11-12.
  8. The user's checklist Future list: the left panel's order and default stashes, side panels of fixed width with dividers, a dockable hover window, centred dialogs, Clear Paint asking first; Hex details in foldable, draggable sections with notes on their own side; the toolbar as Select, Paintbrush, Icon Stamp, Tag brush (with a tag strip), Move, Erase (with a live legend), Fill as Shift+click with the Paintbrush, and a second row for the tool's options; Terrain & Biomes as the default palette, Default renamed Basic, + hexagons on strips; icon palettes and icons that carry tags; the Move tool (Move, Shift Swap, Ctrl Duplicate, links follow); imported image layers placed with handles on every Scale; and `Click here to start.exe`. Built 2026-11-22.
- **Stage 8's known issues** (in its hand-off): the launcher was tested under Wine only, never on Windows; images mix only approximately under a part-transparent Level; icons always draw over images; resizing or turning an image shows a rough preview; Move moves only the Scale on screen; the first use of a tag is slower with an image shown; Stage 7's known issues are unchanged.
- **Starting code for Stage 9:** the user's unzipped `C:\Users\Paulo\Downloads\hexmap-stage8` (the user confirmed this folder on 2026-11-22; it was granted to the director chat that day), read through the device bridge, as Stage 8 started from `Downloads\hexmap-stage7`.
- **Icon redesign (started 2026-11-22):** the user circled the panel symbols, Air, Void and the + hexagon in a screenshot, said they are ugly and asked for "every single system icon so i can redesign it". They got `hexmap-system-icons-stage8.zip` (47 icons plus the app icon, as SVG at real size and PNG at 1:1 and 8x, an `index.html` sheet and a README), made with the app's own drawing code. They are redesigning them themselves. When the redesigns come back (named by id), turn them into a brief using `claude/system-icons.md`; ask how the new icons should be drawn (shapes in code, or image files) if the user hasn't said.
- **Next:** the user tests Stage 8 and reviews it themselves. Stage 9 comes from that review and, if the user wants, the icon redesign.
- **The user's checklist** (APP TASK LOGS > Hex Map), as of 2026-11-22:
  - **Philosphy:** leave known issues and design/QoL decisions for later; keep the app simple on start-up; every panel and tool can float like the hover window.
  - **Done:** everything up to Stage 7, which sits in one collapsed item, "Stage 7 (finished 2026-11-12)".
  - **Backlog:** the Stage 8 groups QoL and Features (with the Q&A decisions noted on them: Tag Brush kept with a tag strip; "Move {5th}"; "Erase {6th}"). **The user asked on 2026-11-22 to tick them and move them into Done as one item, "Stage 8 (finished 2026-11-22)".** Not done yet if this line is still here: the Task Manager folder couldn't be granted that day (see Practical notes).
  - **Future:** empty.
  - **Parked:** as `parked-tasks.md`, including the Stage 7 known issues the user parked.
  - Backups of every Claude edit are in `Actual To Do List v3 backups/`, named "... before Claude edit <date>".

## How the user likes to work

- **One file, never more:** "for each handoff, only give me 1 document and include everything else in the project folder. reference the folder in that handoff. i dont want to attatch multiple files ever." A developer hands back one zip; a director hands over this one doc. Never ask the user to attach more than one file, and prefer what needs no attaching at all (the project, and their folders through the device bridge). The user pastes only a brief into a developer chat, so everything it needs must be in the project or reachable through the device bridge. When the user asks for a set of files (as the icons), give one zip.
- **Reviews are the user's alone** (see Your role).
- **Visual redesigns:** the user marks what they dislike on screenshots (red circles) and wants the current assets to rework themselves.
- **Questions:** ask in clickable rounds (AskUserQuestion), up to 4 questions a round, each one self-contained. Use previews for layouts and syntax.
  - The user often types their own answer. Read it carefully: it can add requirements or rename things, or ask you to re-ask a question later in clearer words.
  - The user sometimes names a piece of text with a label (for example "E3423444", the explanation of fields) and refers to it later. Record such labels in the project.
  - "Mark and park" means: add it to `claude/parked-tasks.md` (and the checklist's Parked list, if they ask).
  - "Dealer's choice", "no preference" or "do what you gotta do" means you decide, then say what you chose.
  - For geometry or layout choices, the user asks for mockups to choose from. Draw them, and check that attached example images actually arrived.
  - When the user asks you to pitch something (as with the Tag brush), give the pitch, recommend, and let them decide.
- **Outlines:** when the user asks for an outline first, give the outline and wait.
- **Writing style:** no em dashes, and never the words "genuine" or "genuinely".
- **Confirm before acting outside the chat:**
  - For changes to the user's own files, say the exact path and what will change, then confirm.
  - Ask for access to the one folder you need. The user declined a broad folder request.
- **Briefs** (the format the user asked for):
  - Small steps, each ending in a working, tested app, so a chat that runs out of usage still leaves a working version. After each step, a patch saved to the project and a short progress note.
  - Checkpoints where the user tests, unless they say otherwise (Stage 8 had none). Ask each time.
  - README, hand-off and decisions written only at the end.
  - The developer doesn't ask questions; it logs choices as S9-n and so on.
  - The brief names exactly the files and project paths the next stage will expect.
  - **Every brief links `claude/standing-rules.md`**, and its hand-back list includes `Click here to start.exe` and the one-file rule.
- **The user's product rules:**
  - Keep the app simple on start-up.
  - Leave known issues and design/QoL decisions for later, unless they're asked for.
  - Keyboard philosophy: default shortcuts go under the left hand (Q W S Z X C E R T, 1 to 5, G D V B). Right-side keys only when the left runs out. (Stage 8 put Move on `V` and `5`, Erase on `E` and `6`, and freed `R`.)
  - **Floating panels:** every panel, bar and section in the main window can behave like the hover window. The user said this goes for "every other tool we design".
  - The user calls a hex of a larger Scale a "mega hex"; the app says "big hex".
- **App constraints:** Windows 11, run with `Click here to start.exe` or `py main.py`; must also work on macOS and Linux. Python 3.9+, tkinter, Pillow optional. Dark theme. Generic shapes only, never imitating existing artwork. No autosave, backups or recent files. Fog of war is parked, and will use elevation (Stage 8's hand-off notes image layers' per-tile masks as a way to draw it).

## Practical notes

- **Reading code:** don't read the packed code parts in a director chat. Project reads can return a part inline as chat text, which fills the chat and can't be turned back into a file. For real file contents, ask for read access to the user's unzipped folder (`C:\Users\Paulo\Downloads\hexmap-stage8`), or for the one file you need, and stage the files into the workspace.
- **Project size:** the project has a 2 MB limit; about 810 KB was used after Stage 8 and the icon inventory. Each stage's bundle adds a few hundred KB, which is why developers delete their step patches at the end.
- **Other chats edit project docs too** (developer chats update the decisions log and may update this hand-off). If a write is refused because a doc changed, merge their changes into yours rather than overwriting.
- **The device bridge** reaches the user's Windows PC "p3", whose home folder is **`C:\Users\Paulo`** (seen 2026-11-22; older notes said `C:\Users\jpaul`, perhaps another PC). It has list, stage and commit tools but no shell (no device_bash) as of 2026-11-22. Edit a file by staging it, changing the copy here, and committing it back with the staged mtime as `expectedMtimeMs`. The workspace here has no tkinter; to run the app's drawing code, stub tkinter (as the icon pack did).
- **The user's launcher precedent:** the checklist app's `Checklist.exe` (source in `checklist_launcher_source.zip` in the Task Manager folder: C, a `.rc` with icon, manifest and version info, and tests under Wine). `standing-rules.md` section 1 is modelled on it.
- **The user's checklist app file:** recorded as `...\OneDrive\Documents\Python Code\Task Manager\Actual To Do List v3.json`, reached by granting that one folder.
  - **On 2026-11-22 that grant was refused**, and `~\OneDrive\Documents` on "p3" lists no `Python Code` folder (nor does `~\Documents`). The folder may be on another PC, moved, or online-only. Ask the user to add it with "Add folder" in the desktop app's + menu, or to say where it is now, and update this path.
  - **Structure:** a dict with an `items` tree.
  - **Item keys, in order:** `id` (uuid hex), `text`, `checked`, `fill_color` `#141414`, `font_color` `#E6E6E6`, `expanded`, `tags` [], `category` "", `due` "", `work_days` 0, `due_set` "", `typeface` "Bahnschrift", `rebel` false, `created` (local time, UTC-5, as `2026-11-22T03:54`), `checkable` (true on tasks, false on section headings and groups), `image` "", `children` [].
  - **Writing it:** `json.dumps(indent=2, ensure_ascii=False)` with no trailing newline. Re-dumping the file unchanged reproduces it byte for byte.
  - **The Hex Map section:** APP TASK LOGS > Hex Map holds Philosphy (the user's spelling), Done, Backlog, Future and Parked.
  - **Before editing:** do a dry run and show the user the changes, copy the file into `Actual To Do List v3 backups/`, and check that the checklist app is closed (it saves often, and could save over your edit).
- **Project naming:** `claude/stage-N-prompt.md`, `claude/stage-N-handoff.md`, `claude/stage-N-progress.md`, `claude/hexmap-stageN/`, and `claude/stage-N-future-list.md` or `claude/review-stage-N.md` for the user's words behind a brief.

## Likely next steps

1. **Finish the checklist update** if the Backlog line above still says it isn't done: tick Stage 8's Backlog tasks and move them into Done under one collapsed item, "Stage 8 (finished 2026-11-22)", as was done for Stage 7 (dry run, backup, app closed).
2. **Wait for the user's Stage 8 review and icon redesigns.** They test, review and redesign themselves. Save their review exactly as `claude/review-stage-8.md` (or `claude/stage-9-future-list.md` if it comes as a checklist Future list), and their icon notes with it.
3. **Write the Stage 9 brief** from them, in the same step-by-step format, linking `claude/standing-rules.md` and, for icons, `claude/system-icons.md`, starting from `C:\Users\Paulo\Downloads\hexmap-stage8`. Ask about checkpoints again.
4. **Open items for later briefs:**
   - `parked-tasks.md` (it mirrors the checklist's Parked list, including the Stage 7 known issues the user parked).
   - Stage 8's known issues (above). Per the user's rule, leave them for later unless they ask.
   - The S6, S7 and S8 decisions to review.
   - Windows and macOS are still untested by any developer; the launcher has only run under Wine.
