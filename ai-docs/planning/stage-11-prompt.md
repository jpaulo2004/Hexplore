# Developer Brief: Hexplore (the Hex Map app), Stage 11

## Your role and goal

You are a senior Python desktop developer continuing **Hexplore** (internally the Hex Map app, package `hexmap`), a tkinter map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design. Stages 1 to 10 are built and handed off. Since the Stage 10 brief the user has asked for more changes, recorded word for word with their answers in `claude/stage-11-future-list.md`. This stage builds all of it, sections 1 to 11:
- "ocean" becomes "water" everywhere the user reads it, and the warm ocean and cold ocean tags go (section 2);
- the Overlays section's "Default move cost" box is hidden until a later update (section 8), and the upper ledge swatch leaves the Underground palettes (section 10);
- routes that meet are drawn as one line or as a confluence, without blobs or kinks (section 9);
- routes and portals of other Levels show on the working Level, faded like their Level, with two checkboxes in Layers (section 3);
- the hover window lists the hex's routes and portals in folds of their own, with View switches for which routes it lists (section 4);
- a new hex field can go on other hexes too, all of them or those with chosen tags, now and later (section 5);
- image layers can be cropped and uncropped, the way Google Slides crops pictures (section 6);
- Elevation Shading becomes drop shadows where the ground drops, with its own menu and a light picker (section 1);
- every terrain and underground swatch's tag carries a pattern icon (mountains, trees, waves...), drawn in a shade worked out from the hex's paint, with an Erase option that keeps or removes such inherited icons (sections 7 and 11).

**Your session may end at any moment.** So the stage is cut into 17 small steps, 11.01 to 11.17. Each step ends with a working, tested app saved to the project, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints.** Run straight through all 17 steps and hand back at the end, without stopping to wait for the user.

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-11-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the Stage 10 code.** The user gives you only this brief. Follow section 2 of `claude/standing-rules.md`:
   1. If `hexmap-stage10.zip` is attached, use it.
   2. Otherwise ask the user for **read access to one folder**, `C:\Users\Paulo\Downloads\hexmap-stage10` (their unzipped Stage 10, on their PC "p3"), and copy it into your workspace. Don't change anything there. Its `user_data/` holds the user's own tag library, rules, palettes, route palettes, themes and settings: copy it too, and keep it in the zip you hand back, as Stage 10 did.
   3. If that isn't possible but this chat can attach GitHub repositories (an `add_repo` tool), the user's private repo `jpaulo2004/Hexplore` holds Stage 10 (branch `main`, commit "Hexplore Stage 10"; clone `https://github.com/jpaulo2004/hexplore`, lowercase). Use it only if its tests match Stage 10's below.
   4. Only as a last resort, rebuild it from `claude/hexmap-stage10/` with its `how-to-unpack.md` (it applies Stage 10's edits to the Stage 9 folder). Project reads return the packed parts as chat text, which may not be savable as files. The icon PNGs are made again from their SVGs with `dev-tools/build_ui_icons.py`.
   - Then apply the patch of each finished step from `claude/hexmap-stage11/`, in order, with `git apply`.
3. **Run the tests.** The count must match the last one in the progress note. If you are just starting, it must match Stage 10's results: **554 passed with Pillow; 553 run with 17 skipped without** (the Pillow-only tests, and the ones that read the built launcher with `pefile`), on Python 3.9 and 3.12.
4. **Use git locally.** Run `git init` and commit, so that each step is one diff. Keep `__pycache__/`, `*.pyc`, screenshots and the built exe out of commits (`.git/info/exclude`), as Stage 10 did.

### Each step

1. **Build only that step.** Don't start the next step's work.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save the patch.** When everything passes, commit locally. Then save the step's diff as `claude/hexmap-stage11/step-11.NN.patch`.
   - Use `git diff --binary -U1` from the previous step: saving a file to the project needs it read whole first, and one read stops near 55 KB.
   - Split a patch bigger than about 50 KB into `step-11.NN.part-1.patch`, `part-2.patch`, ..., each starting with a header line that says which part it is. Check a split patch by applying its parts to the commit before it and comparing with the step's commit.
   - PNG files are binary: keep them out of the step patches, make them again from their sources with `dev-tools/build_ui_icons.py`, and say so in the progress note.
4. **Update the progress note.** Only after the patch is saved, add the step to the note. The note must never list a step whose patch isn't saved.
5. **If you can't finish,** don't save a half-done patch. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (11.05a, 11.05b) with its own patch and note line, then carry on.

### The progress note: `claude/stage-11-progress.md`

Keep it short, using this template:

```
# Stage 11 progress
Base: Stage 10 (tests: N passed)

## Done
- 11.01 "Ocean" becomes "water". Patch: step-11.01.patch. Tests: N passed.
  Choices: S11-1 ..., S11-2 ...  Changes: S7-10 (what changed)

## Next
- 11.02 Default move cost hidden

## Notes for the next chat
- anything half-known: a bug you saw, a file to look at
```

- **Choices:** every choice you make that this brief doesn't settle gets a one-line `S11-n` entry under its step.
- **Changes:** list the ids of earlier decisions that a step changes.

These lines become the decisions log at the end.

### Only at the very end, after 11.17's launcher

Write the README, the hand-off and the decisions log. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **The standing rules:** `claude/standing-rules.md`. All four sections apply: the launcher (11.17), where your starting code comes from, the rules every brief repeats (keyboard layouts and tool-scoped shortcuts, words, **no new taglines**, muted twins, same pickers everywhere, floating panels, side panels, themes, speed) and handing back one file.
- **The previous hand-off:** `claude/stage-10-handoff.md`, especially "For the next stage" (route palettes and `doc.path_style`, `path_tool.route_at` and `Renderer.light_route`, `ui/tag_checklist.TagPicker`, themes and `ui/theme.py`, the recolored icons, `ui/fit.py`, the hover window's `app.hex_parts`, `app.hover_content`, `app.hover_folds` and the floating card's `_set`, `_at` and `_show`, the one-time updates), its shortcut tables and its known issues.
- **The Stage 10 progress note:** `claude/stage-10-progress.md`. Its "Notes for the next chat" has practical tips (Pythons, the four test runs under Xvfb, `resvg_py` for the icon script, screenshots, keys Xvfb can't send, modal dialogs in GUI tests).
- **The decisions log:** `claude/decisions-to-review.md`.
- **The user's list, in their own words:** `claude/stage-11-future-list.md`, sections 1 to 11. This brief turns it into requirements; each step names the sections it comes from. Where the list and this brief differ, the brief wins. The list records several rounds of decisions; where a later round changes an earlier one, the later one counts (section 1's "Light from" became 1b's picker, laid out as 1c; section 4's "where it runs" and "trailhead" were dropped by its later rounds; section 5's explanatory lines were removed; section 7's patterns went through several rounds, and the final set is the one in `claude/swatch-patterns/`).
- **The pattern icons:** `claude/swatch-patterns/overworld.json` and `underground.json` (each under 35 KB, so one project read takes it whole): every pattern's marks as SVG path data and its side (darker or lighter). `claude/swatch-patterns/render.py` shows how they are drawn and colored (it builds the user's preview files).
- **The icon inventory:** `claude/system-icons.md`, with Stage 9's and 10's new ids in their hand-offs ("For the icon redesign").

**Earlier decisions.** The user approved S1 to S5 earlier. Stage 6's to 10's decisions (S6-1 to S6-41, S7-1 to S7-133, S8-1 to S8-78, S9-1 to S9-72, S10-1 to S10-78) haven't been reviewed: keep the ones this brief doesn't change. Several steps change earlier decisions on purpose (for example the starter ocean tags S7-10, the default move cost S5-43, other Levels showing only colors S7-61, the hover window's order S10's 10.10 items, image layers S8's 8.16 items, Elevation shading S7-102 and its export S7-108, how routes are drawn S9-41 and S10-25, the Underground palettes S9-34, which tag icons a hex shows (Stage 1 to 3's highest-priority rule), and Erase's icon keys 10.09). When a step changes any earlier decision, put its id in the progress note.

## Constraints

- Everything in section 3 of `claude/standing-rules.md`:
  - the platform: Windows 11 with `py main.py` and the launcher, also macOS and Linux; Python 3.9 or newer; tkinter; Pillow optional at startup;
  - dark themes only, and generic shapes only;
  - no autosave, backups or recent files;
  - fog of war is parked;
  - simple on start-up;
  - floating panels for anything new; side panels never hide anything.
- **No new taglines** (the user, 2026-11-27: "as a general rule, i do not like these weird redundant little taglines you add, check in with me before you add them."): add no explanatory lines, hint lines or captions under controls unless this brief gives their exact words. Every control still gets a **tooltip**, kept on screen (9.05, `ui/tips.py`). The status bar may say what happened, as today.
- **Keyboard:** the Orthodox layout with its Southpaw mirror, with Stage 10's tool keys (Select `1`, Swatches `2`, Icons `3`, Move `4`, Erase `Q`, Routes `W`, Portals `E`; `R` free). **Every shortcut you add gets an Orthodox key and its Southpaw mirror,** and **belongs to its tool or its place** (it works only there) unless it is useful everywhere: picking tools, modes, panning and zooming, view toggles, Levels and Scales, file and edit commands. The new view switches in this stage get no default key (Edit > Shortcuts can give them one).
- **Words:** on the toolbar the tools are Select, Swatches, Icons, Move, Erase, Routes, Portals; everywhere else the Swatch Tool, the Icon Tool, the Route Tool, the Portal Tool. Routes and portals everywhere the user reads them. From 11.01, **water**, never ocean, wherever the user reads it. Internal names (modules, map file keys, settings keys, tag ids, tool and shortcut ids) stay.
- **Same pickers everywhere:** any window that gives something a set of tags uses `TagPicker` (ticks only); any menu that lists icons by name shows their pictures.
- **Text boxes** you add take the typing at once (`widgets.take_typing`).
- **Themes:** any UI you add takes its colors from the current theme (`from . import theme`, read when drawing), never fixed colors. Things the user paints, and the map's own marks, keep their colors (S10-59).
- **Speed:** panning, zooming, hovering and painting stay inside the targets of standing rules section 3 (16 ms at 2,500 hexes, 33 ms at 10,000), and no slower than Stage 10 beyond the noise, with Elevation Shading **on** (it is on by default from 11.12) and with routes on other Levels. Measure with `dev-tools/perf11.py` (below).
- **Tk's canvas has no transparency.** Where this brief says faded, darkened or blended (other Levels' routes, drop shadows, joints), work out the colors (for example mixing a color with the color under it, as the Level stack mixes colors, S7-61), keep it working without Pillow, and log how.
- Only the main thread touches tkinter.
- Don't fix older known issues unless a step changes that code anyway. The user has parked them.
- Comment logic that isn't obvious. Leave no dead code: Stage 7's lightness shading goes (11.12).
- **Old maps** from Stages 1 to 10 must open without errors and keep all their data. The map file can stay version 2 with new keys; unknown keys must still ride along, and older builds must keep the new keys (crops, field rules) as unknown keys.
- **Levels and Scales:** everything per hex in this stage works on every Level and Scale, through the sheet API.
- **The user's settings** from Stage 10 must load without errors. Where a step changes something the user may have saved over, it says what happens.

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 11.01 to 11.02 | Water; the move cost box and upper ledge go |
| 11.03 to 11.05 | Routes: joints; routes and portals from other Levels |
| 11.06 to 11.07 | The hover window: routes and portals |
| 11.08 to 11.09 | A new hex field on other hexes |
| 11.10 to 11.11 | Cropping image layers |
| 11.12 to 11.13 | Drop shadows and the Elevation Shading menu |
| 11.14 to 11.16 | Pattern icons on the tags; inherited icons in Erase |
| 11.17 | The launcher, hand back, GitHub |

### 11.01 "Ocean" becomes "water"; warm and cold ocean go

From `claude/stage-11-future-list.md` section 2.

Today the starter tags are biome > **ocean** (`t_ocean`) with the children **warm ocean** (`t_warm_ocean`), **cold ocean** (`t_cold_ocean`), **deep ocean** (`t_deep_ocean`) and **shallow ocean** (S7-10). The deep water and shallow water swatches give deep ocean and shallow ocean; the starter rules **Coast** and **Open sea** test ocean (S5-37).

- **Renamed, everywhere the user reads them:** "ocean" becomes **"water"**, "deep ocean" **"deep water"**, "shallow ocean" **"shallow water"**. The ids stay (`t_ocean`, `t_deep_ocean`, `t_shallow_ocean`), so maps, swatch tags, rules and fields keep working. Every other "ocean" the user reads changes too: the starter rules' descriptions (Coast: land next to water; Open sea: water with water all round; the name "Open sea" stays), Help, the README and any examples. A unit test scans the visible strings for "ocean", as 10.02's scans for the old tool names.
- **Removed:** **warm ocean** and **cold ocean**, from the starter tags, the user's library, and every map, swatch, icon, route style and tag priority list that has them. Nothing takes their place (the user's choice): a hex that only had one of them is left with no water tag.
- **The user's library, once** (a one-time update with the usual backup, as 7.03 and 9.09 did; record that it ran): the renames happen if a tag still has its starter name (a tag the user renamed is left alone, and a rename that would clash with a same-named tag under the same parent is skipped and logged); warm and cold ocean are deleted, children included, as Delete does.
- **Maps** are updated when they are opened: their copies of these tags follow the library's names, and warm and cold ocean come off their hexes, swatches and lists. The map counts as changed (the title's `*`), so saving keeps the update; a map not opened, or closed without saving, keeps the old tags until then. Undo doesn't reach back past opening the map. Log how it is done.
- **Rules** that test warm or cold ocean (the user's own; the starter ones don't) show the problem the way a rule with a deleted tag does today, and the rules window says which. Log it.
- Placeholder names follow: "Deep Ocean" becomes "Deep Water".
- Tests that use `t_warm_ocean` or `t_cold_ocean` as stand-ins (Stage 9 changed some: test_stage7 ElevationTest, test_gui_stage7 7.23) need other stand-ins; list them.

### 11.02 The Default move cost box is hidden; upper ledge goes

From sections 8 and 10.

**The move cost box** (the user: "park this for the multiplayer update"):

- **The "Default move cost" box goes from the Overlays section** (S5-43). Nothing else changes: Range's **By movement** keeps working with each map's saved default cost (1 in new maps and in maps that never changed it). The value stays in the map file and is still read and written. It comes back with a later update; keep its code, unused by the panel, only if that is simpler than taking it out, and log which.
- Check the Overlays section at its minimum width afterwards (10.12's test).

**Upper ledge** (the user: "Remove the swatch"):
- The **upper ledge** swatch goes from **Underground** and **Muted Underground** (the muted twin mirrors it). The order of the rest stays (S9-34).
- Hexes already painted with it keep their color and their link (S7-14). Its starter tag (under "underground", S9-35) **stays** in the library and on those hexes, as 9.09 kept the tags of the swatches it removed. Maps that carry their own copy of the palette (S3-2) keep it.

### 11.03 Route joints that look right

From section 9 (the user: "i like all proposed changes").

Today each route is drawn on its own: its curve knows only its own points, every end gets a round cap, and the route drawn last lands on top. Where routes meet this gives a cap sticking out, a stream crossing over a river, or a kink.

- **A joint** is where a route's end lands on a point of another route on the same Level and Scale, of the same kind: Between routes end on corners, Through routes on hex centers.
- **End to end** (a river becoming a stream, or two pieces of one stream): the two are drawn as one line through the joint, the curve passing straight through with no kink and no caps there. Where the styles differ, width and color blend over about half a hex edge around the joint. Dashed styles keep their dashes; only the curve joins.
- **End on the middle of another route** (a stream joining a river): the joining route's last stretch bends to meet the other in its direction, like a real confluence (of the other route's two directions, the one that makes the smaller turn), and ends on its center line; it is drawn under the route it joins, so nothing sticks out.
- **Three or more ends at one point** (a fork): the two that continue most nearly straight are drawn as one line; the others join it as above.
- **Round caps only at free ends.** At joints the wider route is drawn on top.
- **Drawing only:** the routes stay separate in the map (names, styles, erasing, the hover window, route tags), and nothing changes in saved maps. Every mode, Scale and export draws them this way, and the lit route under the pointer (10.08, 10.09) still lights just that route.
- Keep the speed: joints are found when routes change, not on every redraw.

### 11.04 Routes and portals from other Levels: drawing

From section 3. Today other Levels in the stack show only their colors: no icons, portal markers or labels (S7-61, S7-69), and no routes.

- **The routes and portal markers of every other Level show on the working Level**, above it and below it, in every mode and at every Scale (each Level's at the same Scale and place, as its colors are, S7-61).
- **Faded:** each route keeps its own style (color, width, line, curve, border, joints as 11.03) and is faded as a whole, so where its border and fill overlap it doesn't darken twice; portal markers are faded the same way.
- **As strong as their Level's colors:** a Level shown with its eye at 40% draws them at 40%; a Level seen only through Air draws them at Air's fade (28%, S7-65), as the user's Surface shows from their Sky; a Level that is hidden, or at 0%, and not seen through Air draws none. Where a Level is both shown and seen through Air, the stronger one counts. Log the details.
- **Over the working Level's painted hexes too,** not only over Air and empty hexes.
- **Order:** over the mixed colors, under the working Level's own routes, portal markers and icons.
- **Display only:** other Levels' routes and markers can't be picked. Erase (Alt+click, Alt+drag, Ctrl+Shift+Alt), the Route Tool's right-click and extending, the click zone and the light under the pointer (10.08, 10.09) touch only the working Level's routes; the Portal Tool works as today.
- Keep panning and hovering inside the targets with 300 routes on another Level (perf11).

### 11.05 Routes and portals from other Levels: the switches, Showcase and export

From section 3.

- **Two checkboxes in the Layers section, right under the Level list** (above Add above / Add below / Rename...): **Routes from other Levels** and **Portals from other Levels**, each on its own. Both **ticked to start** and **remembered between sessions** (in the settings, like other view switches; once for the user's settings too).
- **The View menu** has the same two items, ticked or not with the boxes. The View section doesn't get them. No default keys.
- With only one Level they do nothing; their tooltips say so.
- **Showcase** draws them as on screen, following the two boxes.
- **Export:** the Export dialog's Show list (S7-108) gets **Routes from other Levels** and **Portals from other Levels**, starting as the Layers boxes are; they apply with Levels "As shown" (7.24), and "This Level only" leaves them out. Log how the second sits with the existing Portal markers box.

### 11.06 The hover window: Routes and Portals folds

From section 4.

**The hover window's order, top to bottom:**
1. The name.
2. The hex's notes, then the attachment line.
3. **▸ Coordinates**
4. **▸ Routes** (new)
5. **▸ Portals** (the portal lines move here from under the notes)
6. **▸ Tags & Fields**
7. **▸ Icons**

**The Routes fold** lists the routes of the hex under the pointer, **on the working Level only** (not other Levels'):
- routes **through hexes** that cross the hex, its first and last hex included;
- routes **between hexes** that run along any of its sides (the hexes that get a route's tags, S9-39, `doc.paths_at`);
- routes that touch it **only at a corner**: a route between hexes can touch a hex only at a corner where the route ends (a route passing a corner always runs along an edge of each hex there), so these are routes ending at one of the hex's corners without running along any of its sides. They give the hex no tags (S9-39 is unchanged).
- In that order: crossing, then along a side, then at a corner. Each route is listed once.
- **Each line is a short sample of the route's style** (its color, width, dashes and border, on one short stroke) **and its name**: the route's own name, or its style's name when it has none. Nothing else: no "where it runs", no label for the corner ones.

**The Portals fold** holds the portal lines as 10.10 shows them today: in the marker's color, a click follows the portal, an incoming one is plain text (S7-71).

**Both folds:**
- show only when the hex has something for them; folded, they show their title only, as the others;
- fold on a click, are remembered (`hover_folds`), and look the same floating and docked;
- keep hovering light: the floating card sets only what changed (S10-76).
- The Showcase card lists routes and portals the same way; log any difference.

### 11.07 View > Routes in the Hover Window

From section 4.

- **View > Routes in the Hover Window**, a submenu with three checkboxes, each switching one kind on or off in the Routes fold:
  - **Crossing:** routes through hexes that cross the hex;
  - **Bordering:** routes between hexes that run along any of its sides;
  - **Endpoints:** routes that touch it only at a corner, where they end.
- **All three on to start**, remembered between sessions (in the settings); no default keys.
- With all three off, the Routes fold doesn't show. The Showcase card follows the same switches.

### 11.08 A new hex field on other hexes: the model

From section 5.

Hex details' Fields section has **+ Field for this hex**, which opens the **New hex field** window (Name, Type, OK, Cancel) and adds a field to that hex only. From 11.09 the window can also put the field on other hexes. This step builds what that needs.

- **Three reaches:** **No** (this hex only, as today), **All** (every hex), **Some** (every hex carrying at least one of a chosen set of tags; a tag counts its children, however the hex got it: swatch, icon, route, rule or by hand).
- **Two scopes:** **This Level** (the Level on screen) or **Each Level**.
- **Hexes that qualify later get the field too:** a hex painted or tagged later so that it falls under All or a chosen tag gets the field, on the Levels chosen. So the choice is kept with the map, not done once.
- **Choose how** (for example as a field given by the chosen tags, or a map-wide field rule for All), and log it. Decide and log:
  - what All covers (every painted hex; whether blank hexes and Air or Void count);
  - how it works across Scales;
  - what removing the field from one hex does (for example asking whether to remove it from every hex it was given to);
  - how it shows in Hex details and the tag editor, so the user can find and change it later.
- **Each hex keeps its own value**, as with any field; a new hex starts with the field's default.
- **The count** for 11.09's window: how many other hexes a choice reaches right now (this hex not counted), fast enough to follow every tick live on a 10,000-hex map.
- Adding the field is one undo step. Older builds keep what this step stores as unknown keys.

### 11.09 The New hex field window

From section 5. The user approved the last mockup ("perfect"): the window as below, with nothing else in it.

- **Name** and **Type** as today, then a line **"Apply to other hexes?"** with three round choices: **No** (to start), **All**, **Some**.
- With All or Some chosen, the line names the count: **"Apply to 703 other hexes?"**, following the choices and ticks live (11.08's count). With No it reads "Apply to other hexes?".
- With All or Some, **a second row of round choices appears under it: This Level / Each Level**, with **Each Level** to start.
- **Some** opens a `TagPicker` (ticks only) in the window; every tick updates the count.
- **No explanatory lines** anywhere in the window (the user removed the mockup's: "Only this hex gets the field.", "Tick the tags whose hexes get it." and the like).
- OK adds the field (11.08); Cancel leaves everything as it was. The window grows to fit the checklist and stays on screen; Name takes the typing at once.

### 11.10 Cropping image layers: the model and drawing

From section 6 (the user: "you should be able to crop images added through the layer feature for performance, you should be able to reverse cropping. kind of have it work like google suite image editing"; verdict on the mockup: "perfect").

Image layers today (8.15, 8.16): an image in the stack with an eye and an opacity; selected in Layers it shows handles on the map (move, resize, rotate), number boxes and a Lock box. There is no cropping.

- **A crop** is four numbers: how much is cut from each side of the image, as shares of its width and height, in the image's own frame (so a rotated image is cropped along its own sides). No crop to start.
- **Reversible:** the whole image stays in the map file; only the crop changes. Reset crop sets it back to none.
- **Drawing:** only the cropped part is drawn, and only that part is kept in the zoom cache (Stage 8 draws and caches image layers per zoom), so a cropped image draws as a smaller image would. Position, size and rotation apply to the cropped part as the user sees it; log how resizing and moving relate to the crop.
- **Exports** draw the cropped image. Without Pillow, the outline shows the cropped frame.
- Each crop and each Reset crop is one undo step, Paint only, like other image layer changes. Older builds keep the crop as an unknown key (and draw the whole image).

### 11.11 Cropping image layers: crop mode

From section 6, as the mockup showed it.

- **Crop** and **Reset crop** buttons in the Layers section, beside Lock, while an image layer is selected.
- **Crop, or a double-click on the image on the map** while its layer is selected, starts crop mode:
  - the whole image shows, the part cut away dimmed;
  - **Google-style handles:** short black bars with a light rim, on the four corners (L-shaped) and the four sides of the crop frame;
  - dragging a handle moves that side or corner; dragging inside the frame slides the frame over the image, staying inside it;
  - the Crop button shows pressed.
- **Enter, Crop again, or a click outside the image** finishes; **Esc** puts back the crop it started with. Finished, only the cropped part draws, with the usual handles round it.
- **Reset crop** brings the whole image back. Cropping again shows the parts cut away, so they can be dragged back in.
- **A locked image can't be cropped:** Crop and the double-click do nothing (Crop greyed, its tooltip saying why).
- The double-click on an image layer's image while it is selected no longer opens the hex's window; log it. Enter and Esc belong to crop mode while it is on.

### 11.12 Drop shadows: the model and drawing

From section 1. **View > Elevation Shading draws drop shadows**, replacing Stage 7's lighter-when-higher look (S7-102), which goes. Swatch colors stay true.

- **Where a shadow falls:** a hex gets a shadow band along an edge when the hex beside it on that edge stands **higher** and lies **toward the light**: the edge faces the light when the cosine between the edge's outward direction and the direction to the light is over 0.2 (within about 78°). Flat ground has none. Higher ground casts onto lower ground; a chasm gets the shadow of the ground around it. With light **from all sides (from above)**, every edge faces the light: a higher hex shades every lower hex beside it.
- **Height:** the hex's Elevation (`doc.elevation(h)`), **plus half a level when its Obstructed View? is Yes** (`doc.obstructed(h)`), while Obstructed View shading is on (11.13). A hex with no elevation casts and takes none. A band whose drop exists only because of that half level is a **tree shadow** (11.13's Unique settings apply to it); every other band is an **elevation shadow**, its width from the whole difference.
- **Darkness is binary** (the user: "keep the shadow the same strength all around no matter what, shadows should be binary"): every band is black at **one fixed opacity, 0.45** (the color under it mixed 45% toward black), whatever the drop and however squarely the edge faces the light. Where a hex's bands meet at a corner they don't darken twice: draw each hex's bands as one shape.
- **Width, a choice remembered in the settings:**
  - **Grows with the drop** (the default): the hex size times min(0.45, 0.10 × difference + 0.04): 0.09 for half a level, 0.14 for one, 0.24 for two, 0.34 for three;
  - **Same everywhere:** 0.16 of the hex size.
  - You may tune these values; log any change.
- **Corners join:** a hex's bands on neighboring edges meet in a mitered corner (the inner corner where the two bands' inner lines cross); where a band stops, its end follows the same miter, narrowing into the corner. **The bands run over the hex border** (the gap between hexes, when Hex borders are on), so shadows on neighboring hexes join at the corners. With Hex borders off they sit at the hex's edge.
- **Light:** comes from **Top** to start (11.13 picks others).
- **On by default and remembered:** Elevation Shading starts **on** for new users and, once, for the user's own settings (record that it ran), and is remembered between sessions from then on (it was off at every start, S7-102).
- **Everywhere it shows today** (S7-102): every mode and Scale; with other Levels shown, the working Level's heights cast the shadows; Void takes none; photo hexes take the bands too; split shared hexes shade each piece.
- **Export:** the Export dialog's "Elevation shading" (S7-108) draws the same shadows with the same light and settings; it starts as the View menu has it.
- **Speed:** only edges where the height changes are drawn; painting or retagging a hex redraws the shadows of it and its six neighbors only; panning and painting stay inside the targets with shading on. Measure with perf11, shading on and off.

### 11.13 The Elevation Shading menu

From sections 1b and 1c (the user's own layout; the last mockup is the menu as decided).

**View > Elevation Shading...** opens a small panel (centered like other windows, 8.04, or a pop-up from the menu; choose and log). Changes apply to the map at once; everything is remembered in the settings. Any existing on/off for shading (a View menu tick, a box in the View section, a key) stays as an on/off in step with the panel's first box; log what you keep.

**The left column, top to bottom** (the preview on the right):
1. **Show elevation shading** (a checkbox; on by default).
2. **The light's name** in small muted text ("Top"), with no label.
3. **The light picker:** a hexagon drawn in the map's orientation. Its **six sides and six corners** are twelve choices, and **the middle** is a thirteenth, **"All sides (from above)"**. On pointy-top maps Top is a corner; on flat-top maps it is a side. Choose the other names ("Upper right side"...) and log them. The picked one is lit in the accent color, with a **sun** outside the hexagon on that side (in the middle for All sides).
   - The sun **can be dragged** around the hexagon and into the middle, jumping from spot to spot (not smoothly); a click on a spot picks it too.
   - With the picker focused, **`A` moves it counterclockwise and `D` clockwise** (Southpaw `K` and `;`, as the W A S D directions mirror). From the middle, `A` or `D` goes back to Top and steps on. These keys work only in the picker.
4. **Shadow width:** Grows with the drop / Same everywhere (11.12).
5. A divider, then **Obstructed View shading?** (one checkbox; ticked to start):
   - **unticked:** Obstructed View? adds nothing to heights, so forests and other Obstructed View? hexes cast no shadows; nothing more shows;
   - **ticked:** two round choices, **Same as elevation** (to start: tree shadows follow the settings above) or **Unique**;
   - **Unique** shows a second set under it: the light's name, its own picker (with its own middle spot) and its own Shadow width.
   - **Both pickers line up** in one column: the same size and the same left edge, whether or not the Unique set shows.

**The preview** on the right: a 19-hex cluster where **meadow, forest, hills, mountain and high peaks each touch all four others**, in axial q,r: high peaks 0,0; mountain 1,-1 and 0,-1; hills 1,0, -1,0, 1,-2 and -2,0; forest -1,1, 0,-2, -1,-1, -1,2 and -2,2; meadow 0,1, 2,-2, 2,-1, 2,0, 1,1, 0,2 and -2,1. It is drawn with the current settings and theme (the Terrain & Biomes colors), redrawn as they change, with **a thin border in the theme's border color**.

No explanatory lines; every control has a tooltip.

### 11.14 Pattern icons: a new kind of icon

From sections 7 and 11. The user: "the patterns should behave like icons, because THEY ARE ICONS and should be treated as such in all ways, they are not to be treated as part of a color."

**The designs** are in `claude/swatch-patterns/overworld.json` and `underground.json` (read both whole; `render.py` beside them draws them for the user's previews):
- one pattern per swatch key (`deep-water`, `mountain`, `cavern`...), 33 with marks; **solid rock** has none, and **chasm** is one pattern shared by both palettes;
- each mark is SVG path data in a **pointy-top hex 200 units tall** (corners at radius 100), centered on 0,0: a string is a line, stroked with the file's `line_width` (3.4) and round caps and joins; `[path, 1]` is a filled dot;
- `side` says how the marks are colored: **darker** or **lighter** than the hex's paint (below).

**A pattern icon** is a new kind of map icon (beside Stage 2's shapes and text, `hexmap/icons.py`) that holds such marks:
- It fills the hex: at size 1 the pattern's hex is the map hex, on pointy-top and flat-top grids alike (on flat-top maps, turn it so the pattern's hex matches; log how). It **clips to the hex**.
- Like every icon it can be moved, sized, turned and mirrored in the icon editor, stacked in layers, saved to icon palettes, linked to tags (8.10) and erased; its line width scales with it (3.4 of 200 at size 1), never thinner than 1 pixel on screen.
- **Its color is worked out from the hex's paint**, as a theme's roles are worked out from its main colors (10.15). The icon stores its side, not a color. With the paint's color in HSV:
  - **darker:** brightness times 0.84; color strength times 1.22 plus 0.03 (at most 1);
  - **lighter:** brightness times 1.32 plus 0.06 (at most 1), or plus 0.28 instead when the brightness is under 0.3; color strength times 0.82.
  - For example mountain gives #766250 on Terrain & Biomes' #8c7b6b and #786651 on Muted Terrain's #8f7f6c; deep water (lighter) gives #587fc0 and #8ca3b0. A photo fill counts as its average color; a hex with no paint uses the empty hex's color (its fill as drawn, Air and Void included; log what you choose for them).
  - The icon editor's color choice for a pattern icon offers **Worked out (darker)**, **Worked out (lighter)** and a color of the user's own, as the theme editor's Advanced fold offers "worked out" or a chosen color.
- **Two new built-in icon palettes**, read-only like the others: **Terrain Patterns** (the 21 overworld patterns, in Terrain & Biomes' order) and **Underground Patterns** (the Underground ones with a pattern, in that palette's order, upper ledge gone). Each icon is named after its swatch. Their menu pictures (10.04) show each pattern on its swatch's color.
- **Speed:** a pattern can have up to about 50 marks, and 10,000 hexes may carry one. Panning, zooming, hovering and painting stay inside the targets with every hex patterned. Draw each pattern once per size, color, turn and mirror and reuse it (as photos are cached, S3-10), draw only hexes on screen, and choose what happens when hexes are very small (for example drawing nothing under a few pixels across); without Pillow it must still work. Measure it in perf11 and log it.
- Exports draw them (the Export dialog's Icons box, S7-108). Old builds keep pattern icons as an unknown icon kind (log what they show).

### 11.15 Patterns come with the tags

From section 11. The user: "when a swatch is placed, the system should recognize that a 'mountain' tag has been placed, so the 'four peaks' are then placed. this should follow for every tag in all swatches and their 'patterns' WHICH ARE ICONS".

- **Each terrain and underground swatch's starter tag gets its swatch's pattern as the tag's icon** (the tag look of Stage 1 to 3, opt-in through the tag editor's Advanced section since 7.02): mountain gets the four peaks, meadow the grass, cavern the pebbles, and so on for every swatch of Terrain & Biomes and Underground (chasm's one tag gets the chasm). Muted Terrain and Muted Underground give the same tags, so their hexes show the same icons, colored from their own paint. Solid rock's and upper ledge's tags get none.
- So painting a swatch puts its tag on the hex, and the tag brings the pattern. A tag put on by hand, by a rule or by a route style brings it too.
- **The starter tags** have these icons with their icon look switched on, for new libraries; **the user's library, once** (with the usual backup and record): a starter tag still without an icon of its own gets its pattern and its icon look switched on; a tag the user gave another icon keeps it; renamed tags are found by id.
- **Which icons a hex shows:** today a hex shows the icon of its highest-priority tag that has one. A pattern must not hide a settlement's icon, or the reverse: **pattern icons from tags draw at the bottom of the hex's icons, and the highest-priority tag icon that isn't a pattern draws above them** as today; a hex with several pattern-carrying tags shows the highest-priority one's. Order, bottom to top: tag patterns, the swatch's own icons (S7-24), the tag icon, the hex's own icons. Log it.
- Basic, Political and the user's own palettes are unchanged; a user's swatch whose tags include a terrain tag shows that tag's pattern, as tags do.

### 11.16 Inherited icons: "Make inherited icons permanent?"

From section 11 (the user: "create a new option called something along the lines of 'make inherited icons permanent?' and if it's on, then the pattern should remain, but if it's off, then the peaks should be removed"; then "Erase's options row, on" and "Every icon not placed by hand").

- **Inherited icons** are every icon a hex shows that wasn't placed on it by hand: from its tags (the patterns included), its swatch (S7-24), or a route style.
- **Erase's options row** gets a checkbox **"Make inherited icons permanent?"**, **ticked to start**, remembered in the settings.
  - **Ticked:** Erase's icon keys (Shift; Ctrl+Alt; Ctrl+Shift+Alt, 10.09) remove the hex's own icons, as today; inherited icons stay.
  - **Unticked:** they also remove the hex's inherited icons, **on that hex only**: the tag, the swatch and its color, and the route stay. Keep a removed inherited icon off that hex the way Block keeps a color tag off (S7-15), undoable, saved with the map; repainting the hex with a swatch, or putting the tag back on, brings it back (log exactly when).
- The hover outline and the legend (9.03, 10.09) follow it: with Shift held and the box unticked, the Icons chip's tooltip says inherited icons go too. No other new text.
- Hex details' icon list and the icon editor show inherited icons as today's color icons are shown ("from color", S7-26), with where they come from ("from tag mountain"), and let the user remove one on that hex (as Erase does with the box unticked) or bring a removed one back.

### 11.17 The launcher, hand back, and GitHub

**The launcher:** rebuild `Click here to start.exe` as section 1 of `claude/standing-rules.md` describes (with Stage 10's names: Hexplore, the log at `%TEMP%\Hexplore.log`, the seven-size icon), with version information that names **Stage 11**. Check it is a 64-bit Windows program with the GUI subsystem. If Wine is available, test it with a stand-in pythonw (`launcher/wine-test/`); if not, write "the launcher is untested on Windows" under known issues.

**Then hand back:** see below.

**Then push to GitHub**, after the zip is sent and the project is saved. The user's private repository is **`jpaulo2004/Hexplore`**.
- If this chat can attach GitHub repositories (an `add_repo` tool: owner `jpaulo2004`, repo `Hexplore`, push access), clone `https://github.com/jpaulo2004/hexplore`. Keep the remote URL **lowercase**: the mixed-case URL broke fetching. The branch is `main`.
- Replace everything except `ai-docs/planning/` with the Stage 11 folder (exactly what the zip holds, `user_data/` included).
- Commit with the author `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` and the message "Hexplore Stage 11", and push.
- **If you can't attach or push, say so in your last reply**: the director chat will push it. Never ask the user for a password or token.

---

## Parked (do not build)

These are in `claude/parked-tasks.md` and the user's checklist:
- **The Multiplayer update:** the fog of war and everything around it (the party token, sight, player and DM roles, lighting, beacons, online play, characters), the party's transportation method, player interactions, **visibility and permissions by tag**, and the **Default move cost** box's return.
- **Smooth map edges** (smoothing plan C1 and C2): they cost speed.
- Placeholders that combine several tag categories; calculated fields.
- Starter tags on built-in routes.
- Stage 7's to 10's known issues, unless a step changes that code anyway.

## Testing

- **Every step:** the whole suite passes, with new tests for the step: unit tests where possible, GUI tests where needed. Put them in `tests/test_stage11.py` (a class per step) and `tests/test_gui_stage11.py` (one GUI test per step, in order, then a restart test that checks what Stage 11 remembers).
- **Worth a unit test in particular:**
  - **the one-time updates:** the library's renames and removals (renamed tags left alone, a clash skipped, the backup made); a map updated on open and marked changed; shading on once; the Layers boxes on;
  - **"ocean":** no visible string says it; rules testing warm or cold ocean report it;
  - **joints:** end to end (same and different styles), end on a middle, a fork of three, caps only at free ends, the wider route on top, nothing stored;
  - **other Levels:** strength from the eye's %, through Air, hidden or 0% giving none, the stronger of two; display only (Erase and the click zone ignore them); the boxes, the View menu, Showcase and export;
  - **the hover window:** the order; crossing, bordering and corner routes on Between and Through routes (a route passing a corner is never a corner route); names and style names; the three switches; folds remembered; working Level only;
  - **the hex field:** No, All and Some on This Level and Each Level; hexes that qualify later get the field; the live count; one undo step; old maps;
  - **crops:** the numbers on a rotated image, Reset, undo, export, the cache holding only the cropped part, an older build's key kept;
  - **shadows:** which edges get bands for each of the 13 light positions (pointy-top and flat-top), half a level for trees, binary darkness, both widths, corners that don't darken twice, tree shadows with Unique settings, export;
  - **upper ledge:** gone from both Underground palettes, its hexes and tag kept;
  - **pattern icons:** both files load whole (33 patterns with marks), the worked-out colors (the examples in 11.14), clipping, pointy-top and flat-top, the icon editor's color choice, the two icon palettes, export;
  - **patterns on tags:** painting each terrain and underground swatch shows its pattern; muted twins color it from their own paint; a settlement icon still shows above; the library update once (an icon the user set kept);
  - **inherited icons:** the box ticked and unticked with each icon key, on tag, swatch and route icons, kept off after save and reopen, brought back by repainting, undo, Levels and Scales.
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of every new or changed screen in `ai-docs/screenshots/stage-11/` and list them in the hand-off. Include:
    - a river becoming a stream, a stream joining a river, and a fork, close up;
    - the Sky (Air over the Surface) showing the Surface's routes and portals, and the Layers section with its two boxes;
    - the hover window over a hex with crossing, bordering and corner routes and a portal, floating and docked, and View > Routes in the Hover Window;
    - the New hex field window with No, with All, and with Some and ticks;
    - an image layer in crop mode, cropped, and reset;
    - drop shadows from Top, from a side and from all sides, with both widths, and the Elevation Shading menu with Same as elevation and with Unique;
    - a map with every terrain and underground swatch showing its pattern, close up and zoomed out, on Terrain & Biomes and Muted Terrain;
    - the Terrain Patterns and Underground Patterns icon palettes, and a pattern icon in the icon editor;
    - Erase's options row with "Make inherited icons permanent?", and a mountain hex with its peaks erased.
  - **A performance check** with `dev-tools/perf10.py`, copied to `perf11.py` with rows added. Run it against Stage 10 on the same machine, at 2,500 and 10,000 hexes:
    - a pan step, and painting one hex, with Elevation Shading off and on;
    - a pan step and hovering with 300 routes on another Level shown through Air;
    - hovering with the hover window's Routes fold open over routes;
    - a pan step with a cropped image layer;
    - redrawing after a style change with many joints;
    - a pan step, zoomed in and fitted, and painting one hex, with every hex showing a pattern.
- **Tests of old behavior:** update the tests that check behavior this stage changes, and list each one in the hand-off. These include the ocean tags and their stand-ins, the Overlays section's move cost box, the Underground palettes' swatches, the hover window's order, Stage 7's lightness shading and its export, image layer double-clicks, which icons a hex shows, and Erase's icon keys.

## What to hand back (after 11.17's launcher)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, and everything else goes in the project.

1. **The one file for the user:** `hexmap-stage11.zip`. It holds the complete folder, with `Click here to start.exe` at the top next to `main.py`, and `README.md`, `ai-docs/handoffs/stage-11-handoff.md` and `DECISIONS_TO_REVIEW.md` inside. Keep the name `hexmap-stage11` for the zip and the project paths. Send nothing else as a file.
2. `ai-docs/handoffs/stage-11-handoff.md` (in the zip, and in the project as `claude/stage-11-handoff.md`), covering:
   - what each step built;
   - test results and the performance table, against Stage 10;
   - a plain-language checklist for trying everything, starting with double-clicking the launcher;
   - the final shortcut table, Orthodox and Southpaw, with the mouse gestures of every tool and of crop mode and the light picker;
   - conflicts with earlier decisions, by id;
   - the tests you changed;
   - **for the icon redesign:** any new or removed icon ids (the pattern icons are map icons, not interface icons);
   - known issues;
   - "For the next stage": how joints, other Levels' routes, the hover window's route lists, field rules, crops, shadows, pattern icons and inherited icons fit together;
   - "Where everything is": the project paths in item 5.
3. `DECISIONS_TO_REVIEW.md` (in the zip, and in the project as `claude/decisions-to-review.md`): add the S11 items from the progress note, and mark which earlier decisions Stage 11 changed.
4. `README.md` (in the zip), updated with:
   - getting started, as Stage 10's: double-click `Click here to start.exe`, with the "Windows protected your PC" note (More info, then Run anyway); `py main.py` and `python3 main.py` still work;
   - water in the starter tags;
   - routes and portals from other Levels, and the hover window's Routes and Portals;
   - fields on other hexes;
   - cropping image layers;
   - drop shadows and the Elevation Shading menu;
   - pattern icons on the terrain and underground tags, the two pattern icon palettes, and "Make inherited icons permanent?".
5. Save to the project:
   - `claude/stage-11-handoff.md`;
   - the updated `claude/decisions-to-review.md`;
   - a full Stage 11 bundle under `claude/hexmap-stage11/`: the edits to the Stage 10 folder, the new files as text and a manifest, with a `how-to-unpack.md` that says how the binary files are handled (the launcher, standing rules section 1, and the icon PNGs, made again from their SVGs with `dev-tools/build_ui_icons.py`).

   Once the bundle is saved and checked, **delete the Stage 11 step patches** (`claude/hexmap-stage11/step-11.*`), as standing rules section 4 says. Mark the progress note "Stage 11 complete".
6. Push to GitHub (11.17).
7. In your last reply, say in a few lines what the zip is, where the hand-off and decisions are in the project, and whether the GitHub push worked. Then stop.

## Questions

Don't ask any. The only thing you ask the user for is read access to the Stage 10 folder at the start. When something isn't covered, make the sensible choice, log it as an S11 item in the progress note, and carry on.
