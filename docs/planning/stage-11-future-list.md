# Stage 11 future list

The user's requests after the Stage 10 brief, word for word, with the Q&A answers and what they mean for the Stage 11 brief. Started 2026-11-27 in a director chat. Stage 10's hand-off is `claude/stage-10-handoff.md` (saved 2026-11-26); Stage 11's starting code will be the user's unzipped `Downloads\hexmap-stage10`.

Words: as `claude/standing-rules.md` section 3 (Swatches, Icons, Move, Erase, Routes, Portals; routes and portals).

## 1. Elevation shading becomes drop shadows (2026-11-27)

**The user's words:**
- (After asking how to turn on Elevation Shading.) "let's rework that, can we just make the pseudo border of all hexes on a particular side shaded like a shadow?"
- "give me some mockups to judge"
- With a screenshot of the first mockup (light from top): two close-ups of hills next to meadow, an arrow from the first to the second, the shadows' corners circled in the first. "i like 'shadow where the ground drops' i think there should be a 'light from' option on all sides as options

  also fix the weird thing with the corners, they should connect on all edges. (this screenshot is taken from the 'light from top' view)

  give me mockups"
- "infer answers to your questions.

  for 'Should forests and other Obstructed View? hexes cast a shadow too, as if the trees were half a level tall (as the fog of war's sight lines count them)?' provide seperate mockups

  the app should remember whether it was left on or off, by default it should be on"

The director showed three interactive mockups on 2026-11-27: today's lightness against "shadow on every hex", "shadow where the ground drops" and both, with a choice of light direction; then the drop shadows on one map without and with tree shadows, with eight light directions; then three corner close-ups (tapered, square ends, joined across the hex border).

**Q&A, the user's answers word for word:**
- *Which shading should replace today's?* "i like 'shadow where the ground drops'" (above)
- *Trees: A (height only) or B (trees half a level)?* "B: trees half a level"
- *Do the corners look right (tapered)?* "Not yet"; then, from the three close-ups: "3. Joined across the border"
- Inferred by the director at the user's request: light from any of eight directions, top left to start; the setting on by default and remembered.

**Decided:**
- **View > Elevation Shading draws drop shadows**, replacing Stage 7's lighter-when-higher look (S7-102), which goes. Swatch colors stay true.
- **Where a shadow falls:** a hex gets a shadow band along an edge when the hex beside it on that edge stands **higher** and lies **toward the light** (the edge faces the light within about 78°: the cosine between the edge's outward direction and the direction to the light is over 0.2). Flat ground has none. Higher ground casts onto lower ground; a chasm gets the shadow of the ground around it.
- **Height** for shading: the hex's Elevation (`doc.elevation(h)`), **plus half a level when its Obstructed View? is Yes** (`doc.obstructed(h)`): forests, jungle, taiga, swamp and the obstructed underground swatches cast a thin shadow onto open ground beside them, and a hill casts a thinner one onto trees beside it (as the fog of war's sight lines count trees, `claude/stage-9-future-list.md` 10b). A hex with no elevation casts and takes none.
- **Darkness is binary** (the user, 2026-11-27: "keep the shadow the same strength all around no matter what, shadows should be binary"): every shadow is black at **one fixed opacity** (0.45 in the mockup), whatever the drop and however squarely the edge faces the light. An edge is in shadow or not. Where a hex's bands overlap at a corner they don't darken twice (draw each hex's bands as one shape).
- **Width, with a choice** (the user, asked whether width should vary too, after a mockup of both: "2 by default but have both as an option"): View > Elevation Shading gets a **Shadow width** choice, remembered:
  - **Grows with the drop** (the default): the band's width is the hex size times min(0.45, 0.10 x difference + 0.04), so 0.09 for half a level, 0.14 for one, 0.24 for two, 0.34 for three;
  - **Same everywhere**: every band is 0.16 of the hex size, whatever the drop.
  - These are the mockups' values; the developer may tune them and logs any change.
- **Confirmed later the same day:** the user sent a screenshot of the corner close-ups ("i dont know how to explain it but here's the updated version of the shading"; to the director it showed the same shading squeezed sideways, with slivers of hexes at the top and bottom, most likely the mockup redrawn at another size) and asked "also i dont know what the difference it beween tapered and joined across border". After a zoomed comparison (tapered: the shadow stays inside its hex; joined: it also darkens the border line on its side), the answer: "Joined (Recommended)".
- **Corners join:** a hex's bands on neighboring edges meet in a mitered corner (the inner corner where the two bands' inner lines cross); where a band stops, its end follows the same miter, narrowing into the corner. **The bands run over the hex border** (the gap between hexes, when Hex borders are on), so shadows on neighboring hexes join at the corners, as the third close-up showed. With Hex borders off they sit at the hex's edge.
- **Light from** (changed later the same day, below): the first plan was a submenu of eight directions with Top left to start; the user replaced it with the hexagon picker in the Elevation Shading menu, with **Top** to start.
- **On by default and remembered:** Elevation Shading starts **on** for new users and, once, for the user's own settings, and is remembered between sessions from then on (it was off at every start, S7-102).
- **Everywhere it shows today** (S7-102): every mode and Scale; with other Levels shown, the working Level's heights cast the shadows; Void takes none; photo hexes take the bands too; split shared hexes shade each piece.
- **Export:** the Export dialog's "Elevation shading" (S7-108) draws the same shadows with the same light; it starts as the View menu has it.
- **Speed:** only edges where the height changes are drawn; painting or retagging a hex redraws the shadows of it and its six neighbors only; panning and painting stay inside the targets (standing rules section 3) with shading on, which is now the default. Measure with the next perf script, shading on and off.

### 1b. The Elevation Shading menu (2026-11-27)

**The user's words:** "lighting should be from 'top' by default, but when picking the lighting, instead just have a menu appear where you can select each side of the hexagon, give me a mockup of the gui. there should be an option for 'apply to obstructed view' or to set obstructed view seperately... the default should have meadows, hills, mountains and high peaks and forests, they should all be touching eachother if possible"

The director showed an interactive mockup of the menu (View > Elevation Shading...): a show/hide box, a hexagon picker for the light with a sun outside it, the Shadow width choice, an Obstructed View? group with "Same as elevation", and a live preview of a 19-hex cluster where meadow, forest, hills, mountain and high peaks each touch all four others.

**Q&A, the user's answers word for word:**
- *Sides and corners, or sides only?* "side and corners, allow the sun to be dragged around (not smoothly, but it should be able to dragged around, or 'use "a" or "d" to move counterclockwise or clockwise respectively')"
- *Which separate settings for Obstructed View? shadows?* "On/off, light and width (Recommended)"
- *Does the menu look right otherwise?* "Changes" (what to change is still to come)

**Decided so far:**
- **Light comes from the Top by default** (for new users and, once, for the user's settings).
- **The Elevation Shading menu** opens from View > Elevation Shading... (a small panel, centered like other dialogs, 8.04; or a pop-up from the menu; the developer picks and logs). Changes apply to the map at once; the panel holds:
  - **Show elevation shading** (on by default, remembered);
  - **Light from:** a hexagon drawn in the map's orientation; its **six sides and six corners** are the twelve choices (on pointy-top maps Top is a corner; on flat-top maps it is a side). The picked one is lit in the accent color, with a **sun** outside the hexagon on that side. **The sun can be dragged around the hexagon**, jumping from position to position (not smoothly). With the picker focused, **`A` moves it counterclockwise and `D` clockwise** (Southpaw `K` and `;`, as the W A S D directions mirror); these keys work only in this picker (standing rules: shortcuts belong to their place). Its name shows under it ("Top", "Upper right side"...);
  - **Shadow width:** Grows with the drop (default) / Same everywhere (section 1);
  - **Obstructed View? (forests):** **Same as elevation** (ticked to start: tree shadows follow the settings above). Unticked, tree shadows get their **own on/off, own light (its own picker and sun) and own width**. A tree shadow is one caused only by Obstructed View? (the caster isn't higher in Elevation, but its trees make it half a level taller); a drop in Elevation is always an elevation shadow;
  - **Preview:** a 19-hex cluster where **meadow, forest, hills, mountain and high peaks each touch all four others** (in axial q,r: peaks 0,0; mountain 1,-1 and 0,-1; hills 1,0, -1,0, 1,-2 and -2,0; forest -1,1, 0,-2, -1,-1, -1,2 and -2,2; meadow 0,1, 2,-2, 2,-1, 2,0, 1,1, 0,2 and -2,1), drawn with the current settings and theme.
- All of it is remembered in the settings.

### 1c. The menu in the user's own layout, and shadows on all sides (2026-11-27)

**The user's words:** "also you should be able to have the shadow on all sides. also here's my version of this menu, give me the mockup again for feel"

With a screenshot: three of the director's mockup states, each with an arrow to the user's redesign of it, titled "obstructed view, unique shading", "No obstructed view" and "Yes obstructed view, yes elevation shading".

**The user's layout (replaces 1b's arrangement), top to bottom in the left column, the preview on the right as before:**
1. **Show elevation shading** (checkbox).
2. **The light's name** in small muted text ("Top"), with no "Light from: click a side or a corner" label.
3. **The light picker** (hexagon and sun).
4. **Shadow width:** Grows with the drop / Same everywhere.
5. A divider, then **Obstructed View shading?** (one checkbox; it replaces 1b's "Obstructed View? (forests)" heading, "Same as elevation" box and "Cast shadows" box):
   - **unticked:** forests and other Obstructed View? hexes cast no shadows; nothing more shows;
   - **ticked:** two choices, **Same as elevation** (to start: tree shadows follow the settings above) or **Unique**;
   - **Unique** shows a second set under it: the light's name, its own picker and its own Shadow width.
- **Default:** Obstructed View shading? ticked, Same as elevation.

**Shadows on all sides** (the director's reading, shown in the mockup): a **thirteenth light position, the middle of the hexagon**, means light from straight above: a higher hex then shades every lower hex beside it, on whatever side. Its name is "All sides (from above)". The sun is dragged into the middle (or the middle clicked) to pick it; `A` or `D` from there goes back to Top and steps around. Both pickers have it.

The director rebuilt the interactive mockup in this layout on 2026-11-27 (the sun dragged between the twelve spots and the middle, `A` and `D` stepping, live preview); the user's verdict on its feel goes here.

**Later the same day,** with a screenshot of the mockup (the Unique picker sat further left than the first) and an arrow to the user's fix: "here is the change, the two sun hexes should be in line with eachother, give me another mockup. also add a thin purple border around the preview map". So:
- **Both light pickers line up** in one column (same size, same left edge), whether or not the Unique set shows.
- **The preview has a thin border in the theme's border color**, like the rest of the interface (the user, with a screenshot, after a first try in the accent color: "the border should be the same as the rest of the ui, one last mockup").
The director showed the mockup again with both changes, then a last one with the border in the theme's border color, on 2026-11-27. That last mockup is the menu as decided.

## 2. "Ocean" becomes "water"; warm and cold ocean go (2026-11-27)

**The user's words:**
- "rename shallow deep ocean to just shallow deep water"
- "all instances of ocean should be renamed to water, also remove warm and cold oceans as tags, is there anything else i should be concerned about/"

**What "ocean" is today:** the starter tags are biome > **ocean** (`t_ocean`) with the children **warm ocean** (`t_warm_ocean`), **cold ocean** (`t_cold_ocean`), **deep ocean** (`t_deep_ocean`) and **shallow ocean** (S7-10). The overworld swatches **deep water** and **shallow water** give deep ocean and shallow ocean. Ocean has elevation 0 (S7-100); the starter rules **Coast** (land next to ocean) and **Open sea** (ocean with ocean all round) test it (S5-37).

**Q&A:** *What happens to hexes that already have warm or cold ocean?* (Pitched: they become "water" (recommended); just remove them; leave old maps alone.) The user: "Just remove them".

**Decided:**
- **Renamed, everywhere the user reads them:** "ocean" becomes **"water"**, "deep ocean" **"deep water"**, "shallow ocean" **"shallow water"**. The ids stay (`t_ocean`, `t_deep_ocean`...), so maps, swatch tags, rules and fields keep working. Every other "ocean" the user reads changes too: the starter rules' descriptions (Coast: land next to water; Open sea: water with water all round; the name "Open sea" stays), Help, the README and any examples.
- **Removed:** **warm ocean** and **cold ocean**, from the starter tags, the user's library, and every map, swatch, icon, route style and tag priority list that has them. Nothing takes their place (the user's choice): a hex that only had one of them is left with no water tag.
- **The user's library, once** (a one-time update with the usual backup, as 7.03 and 9.09 did): the renames happen if a tag still has its starter name (a tag the user renamed is left alone, and a rename that would clash with a same-named tag under the same parent is skipped and logged); warm and cold ocean are deleted, children included, as Delete does.
- **Maps** are updated when they are opened: the names follow the library, and warm and cold ocean come off their hexes, swatches and lists. The map counts as changed (the title's `*`), so saving keeps the update; a map not opened, or closed without saving, keeps the old tags until then. Undo doesn't reach back past opening the map. The developer logs how it is done.
- **Rules** that test warm or cold ocean (the user's own; the starter ones don't) show the problem the way a rule with a deleted tag does today, and the rules window says which. Log it.

**What the director told the user to watch for** (2026-11-27, answering "is there anything else i should be concerned about"):
- Hexes painted with the deep water and shallow water swatches are fine: their swatches give deep water and shallow water, which only change name.
- Hexes that had warm or cold ocean **by hand**, or from a swatch, icon or route style of the user's own, lose it and with it everything it gave: their **Elevation** (0, from water) and so their shadows, their **tag look** if it was switched on (unpainted hexes go back to the plain color), their **placeholder name** (it falls through to `{swatch}` or "Hex"), and the **Coast** and **Open sea** rules stop treating them as water.
- **Placeholder names** change: "Deep Ocean" becomes "Deep Water"; "Warm Ocean" and "Cold Ocean" go.
- Old maps change only when opened and saved in Stage 11.


## 3. Routes and portals from other Levels show on the working Level (2026-11-27)

**The user's words:** "routes and portals of other layers should be visible from other layers, show me how this would look on my current working map" (with two screenshots of `Starter Map.hexmap`: one on the Surface, one on the Sky).

**What happens today:** other Levels in the stack show only their colors: no icons, portal markers or labels (S7-61, S7-69), and no routes (a route draws only on its own Level). In the user's map the Sky is Air everywhere but a three-hex island (mountain, mountain and high peaks, over hills, the lake and badlands), so it shows the Surface at Air's fade (72% toward an empty hex, S7-65) without any of its rivers, streams, roads or trails.

**The mockup (2026-11-27):** the Starter Map rebuilt from the two screenshots: the hex colors sampled, and every route traced edge by edge (two rivers, five streams, four roads, two trails, all Between hexes), with the cyan portal marker at offset (7, 16), axial (-1, 16), at the river fork. That portal's other end is on neither the Surface nor the Sky, so it is probably on the Underground, which the screenshots don't show. The mockup's switches:
- the working Level (Sky or Surface) and **Show routes and portals from other Levels**;
- **Look:** Faded (each route in its own style, faded) or Ghost lines (thin dashes in the route's color, markers as rings);
- **Strength:** Own (a setting, 50% to start) or Like their Level's colors (28% for the Surface seen through the Sky's Air; nothing for a hidden Level or one at 0%);
- **Over this Level's painted hexes:** Show through or Hide;
- **From:** All other Levels or Next Level only;
- an example tunnel on the Underground (not on the user's map), from the portal hex, to show a Level below the Surface and two below the Sky;
- a "Use these settings" button that sends the user's picks.

**The user's picks** (sent from the mockup's button, 2026-11-27, word for word): "For routes and portals from other Levels, use: look Faded; strength like their Level's colors; over this Level's painted hexes show through; from all other Levels."

**Decided:**
- **Routes and portal markers of every other Level show on the working Level**, above it and below it, in every mode and at every Scale (each Level's routes at the same Scale and place, as its colors are, S7-61).
- **Look: Faded.** Each route keeps its own style (color, width, line, curve, border) and is faded as a whole, so where its border and fill overlap it doesn't darken twice; portal markers are faded the same way.
- **Strength: like their Level's colors.** A Level's routes and markers are as strong as its colors are in the stack: a Level shown with its eye at 40% draws them at 40%; a Level seen only through Air draws them at Air's fade (28%, S7-65), as the Surface does from the user's Sky; a Level that is hidden, or at 0%, and not seen through Air draws none. Where a Level is both shown and seen through Air, the stronger one counts (the developer logs the details). The director pointed out before the pick that this means the user's Underground, at 0%, shows no routes from the Surface until its % is raised.
- **Over this Level's painted hexes: show through.** They draw over the working Level's own paint too (the sky island shows the stream beneath it), not only over Air and empty hexes.
- **Order:** over the mixed colors, under the working Level's own routes, portal markers and icons.

**Q&A, the user's answers word for word:**
- *An on/off switch?* "On by default, with a switch (Recommended) View menu and View section, remembered between sessions..... these should be square box clickers in the layers section". Asked which layout (two boxes under the Level list, one box, or a box on each Level's row): "Two boxes under the list".
- *Display only?* "Display only (Recommended)"
- *Should the hover window mention them?* "No, working Level only (Recommended)"
- *Showcase and exports?* "Showcase yes, export a choice (Recommended)"

**Decided as well:**
- **Two checkboxes in the Layers section, right under the Level list** (above Add above / Add below / Rename...): **Routes from other Levels** and **Portals from other Levels**, each on its own. Both **ticked by default** and **remembered between sessions** (in the settings, like other view switches). The View menu has the same two items, ticked or not with them; the View section doesn't get them. No default key (Edit > Shortcuts can give one; any key given gets its Southpaw mirror). With only one Level they do nothing and say so in their tooltip.
- **Display only:** other Levels' routes and portal markers can't be picked. Erase (Alt+click, Alt+drag, Ctrl+Shift+Alt), the Route Tool's right-click and extending, the click zone and the highlight under the pointer (10.08, 10.09) touch only the working Level's routes; the Portal Tool works as today.
- **The hover window** stays about the working Level: it doesn't name routes or portals from other Levels.
- **Showcase** draws them as on screen, following the two boxes.
- **Exports:** the Export dialog's Show list gets **Routes from other Levels** and **Portals from other Levels**, starting as the Layers boxes are; they apply with Levels "As shown" (7.24), and "This Level only" leaves them out. The developer logs how they sit with the existing Portal markers box (S7-108).

## 4. Routes in the hover window (2026-11-27)

**The user's words:** "have routes appear in the hover window, this should apply for both through and touching routes. provide a mockup"

**What it shows today:** the hover window (10.10) has the name, the notes and the portals, then the folds Coordinates, Tags & Fields and Icons. Routes show only as the tags their style gives ("[path: ...]" in Tags & Fields, S9-39); the built-in styles give none, so today a route on a hex isn't mentioned at all.

**The mockup (2026-11-27):** the user's Surface (as rebuilt in section 3), pointing at a hex fills a hover window drawn in the app's look, with a new **Routes** fold. Each route on the hex is one line: a short sample of its style (color, width, dashes, border), its name (the style's name when the route has none), and, muted, where it runs: "along the NE and E edges" for a route between hexes on one or more of the hex's edges, or "through", "starts here" or "ends here" for a route through hexes. Routes through the hex come first. The fold shows only when the hex has a route; folded, it shows its title only (as 10.10). Switches: where the fold sits (after Tags & Fields, so Icons stays last; or before Coordinates) and whether each line shows the name and where, or the name only. An example Sea route through hexes (not on the user's map) runs from the shallow water at offset (8, 4) to the coral reef at (1, 6), since the user's map has only routes between hexes. A "Use these settings" button sends the user's picks.

**Decided:**
- **The hover window lists the routes on the hex under the pointer**, in a Routes fold: routes **through** the hex, and routes **between hexes that run along any of its edges** (the same hexes that get a route's tags, S9-39). Trailheads were added later (below).
- **The working Level only** (section 3): routes from other Levels aren't listed.
- The fold is remembered folded or open like the others, docked and floating alike, and Showcase's card follows the hover window (the developer logs any difference).

**The user's picks, word for word:** "name only, before tags & fields and after coordinates. add portals there too. one more mockup, but please keep it as simple as possible, no full map"

**Decided as well:**
- **Name only:** each route is one line, a short sample of its style and its name (the style's name when the route has none), without where it runs.
- **The fold sits after Coordinates and before Tags & Fields:** name, notes, Coordinates, the routes and portals, Tags & Fields, then Icons last.
- **Portals move there too:** the portal lines (10.10 has them after the notes) go into the same place, after the routes, and keep working as today (in the marker's color; a click follows the portal; an incoming one is plain text, S7-71).

The director showed one last small mockup on 2026-11-27 (the hover window alone, for the farmland hex at the river fork with the River, a Stream and the user's portal, whose far end was guessed as the Underground): **one fold, "Routes & Portals"**, or **two folds, "Routes" then "Portals"**.

**The user's words:** "also include like 'trailheads' where a route ends up touching a hex only at a corner, not at a side or nothing else. use 2 folds, one last mockup"

**Decided as well:**
- **Two folds, "Routes" then "Portals"**, after Coordinates and before Tags & Fields. Each shows only when the hex has something for it.
- **Routes touching only a corner are listed too** (the user first called them "trailheads", a working name), after the other routes, by name only like every line. A route between hexes can touch a hex only at a corner where the route ends (a route passing a corner always runs along an edge of each hex there), so these are routes ending at one of the hex's corners without running along any of its sides. They give no route tags (S9-39 is unchanged).
- A route through hexes is listed on every hex it crosses, its first and last included, as a plain line.

The director showed the last mockup on 2026-11-27: two hover windows from the user's map, the farmland hex at offset (17, 7) (Routes: Stream; Road and Trail as trailheads, where they start) and the portal hex at offset (7, 16) (Routes: River, Stream; Portals: the cyan portal, its far end guessed). This is the design as decided, but for the "trailhead" label, dropped below.

**The user's words:** "dont call them trailheads, name only... in a 'view menu' be able to turn off/on what routes populate ('trailhead' (WIP name, offer suggestions for better names), throughs, and adjacents)"

**Q&A, the user's answers word for word:**
- *Which names should the View menu use?* (Pitched: Through the hex / Along its sides / Ending at a corner (recommended); Through / Alongside / Corner ends; Crossing / Bordering / Endpoints; Throughs / Adjacents / Corners.) "crossing, bordering, endpoints"
- *Which kinds are listed to start with?* "All three on (Recommended)"

**Decided as well:**
- **No "trailhead" label:** every line in the Routes fold is the route's style sample and name only, whatever kind it is.
- **View > Routes in the Hover Window** (a submenu) with three checkboxes, each switching one kind on or off in the hover window's Routes fold:
  - **Crossing:** routes through hexes that cross the hex (its first and last hex included);
  - **Bordering:** routes between hexes that run along any of its sides;
  - **Endpoints:** routes that touch it only at a corner, where they end.
- **All three on to start**, remembered between sessions (in the settings, like other view switches); no default keys (Edit > Shortcuts can give them one, with the Southpaw mirror). With all three off, the Routes fold doesn't show. Showcase's card follows the same switches.

## 5. A new hex field can go on other hexes too (2026-11-27)

**The user's words**, with a screenshot of the "New hex field" window (Name, Type, OK, Cancel) beside Hex details' Fields section (Standard fields: Elevation, Obstructed View?; "+ Field for this hex"): "when creating a new field for a hex, add a line that says 'apply to __ other hexes?" with 2 options below that says 'no' or 'all' or 'some' with 'some' opening up the tag checkbox menu where all swatched with that hex gain the field"

**The director's reading:** under Name and Type, a line **"Apply to other hexes?"** with three choices, **No** (to start), **All** and **Some**. Once All or Some is chosen the line names the count ("Apply to 703 other hexes?"), following the ticks live. **Some** opens Hex details' tag checklist (ticks only, standing rules: same pickers everywhere) in the window, and every hex carrying a ticked tag (a tag counts its children; from a swatch, an icon, a route, a rule or by hand) gains the field. OK adds the field to this hex and the others as one undo step.

**The mockup (2026-11-27):** the window in the app's look, opened from a meadow hex on the user's Surface, with a "Explored" yes/no field; the counts are the user's map's (704 hexes: 293 meadow, 107 water, 55 forest...). Two open questions sit beside it as switches, with a "Use these settings" button: whether hexes that qualify later (painted or tagged after OK) get the field too, and whether All and the ticked tags reach this Level or every Level.

**The user's words, after the mockup:** "'Only this hex gets the field.' 'Every hex on the Surface gets it, and hexes painted later too.' 'Tick the tags whose hexes get it.' when selecting 'all' or 'some' an additional circle checker with 'this level' or 'each level' appears below to clarify. should be each level by default. if a hex qualifies later, it gets the field. remove all these lines of text. as a general rule, i do not like these weird redundant little taglines you add, check in with me before you add them."

**Decided:**
- **The window:** Name, Type, then **"Apply to other hexes?"** with the choices **No** (to start), **All** and **Some**. With All or Some the line names the count ("Apply to 703 other hexes?"), following the choices and ticks live.
- **With All or Some, a second row of choices appears below it:** **This Level** or **Each Level**, with **Each Level** to start.
- **Some** opens Hex details' tag checklist in the window (ticks only); hexes carrying a ticked tag get the field (a tag counts its children, however the hex got it: swatch, icon, route, rule or by hand).
- **No explanatory lines** in the window: the mockup's muted lines ("Only this hex gets the field." and the others) go, and nothing replaces them (the user's general rule, now in `standing-rules.md` section 3).
- **Hexes that qualify later get the field:** a hex painted or tagged later so that it falls under All or a ticked tag gets the field too, on the Levels chosen. So the choice is kept with the map, not done once. The developer decides how (for example as a field on the ticked tags, or a map-wide field for All), what All covers (painted hexes; whether blank or Air hexes count), how it works across Scales, and logs it.
- OK is one undo step. A hex keeps its own value in the field like any other field.

The director showed the window again with these changes and no extra lines (2026-11-27). The user (2026-11-28): "perfect". That mockup is the window as decided.

## 6. Cropping image layers (2026-11-28)

**The user's words:** "you should be able to crop images added through the layer feature for performance, you should be able to reverse cropping. kind of have it work like google suite image editing"

**What image layers do today** (Stage 8, 8.15 and 8.16): File > Import Image... or Layers' Add image... adds an image layer with an eye and an opacity; selecting it in Layers shows handles on the map (move, resize from a corner with Shift keeping proportions, rotate with the round knob), number boxes for position, size and rotation, and a Lock box. The image is stored in the map file, at most the size Stage 8 chose to keep. There is no cropping.

**The mockup (2026-11-28), no explanatory text in it:** the user's Surface with a stand-in "Reference map" picture as an image layer, selected in a Layers section that has **Crop** and **Reset crop** buttons beside Lock. Working as Google Slides does:
- **Crop** (or a double-click on the image) starts cropping: the whole image shows, the part cut away dimmed, with Google-style black handles on the four corners and four sides of the crop frame. Dragging a handle moves that side or corner; dragging inside the frame slides the frame over the image.
- **Enter**, Crop again, or a click outside the image finishes; **Esc** puts back the crop it started with.
- Finished, only the cropped part draws, with the usual handles round it.
- **Reset crop** brings the whole image back. Cropping again shows the parts cut away, so they can be brought back by dragging.
- A locked image can't be cropped.

**The director's reading, for the user to confirm:**
- **Reversible:** the whole image stays in the map file; the crop is four numbers (how much is cut from each side). Each crop and Reset crop is one undo step, Paint only, like other image layer changes.
- **For speed:** only the cropped part is drawn and kept in the zoom cache (Stage 8 draws and caches image layers per zoom), so a cropped image draws as a smaller image would.
- A rotated image is cropped along its own sides, the frame turning with it.
- Exports draw the cropped image.

**The user's verdict** (2026-11-28): "perfect". The mockup and the reading above are decided.

## 7. A pattern for every swatch (2026-11-28)

**The user's words**, with two pictures: a meadow hex (the meadow color with short darker grass strokes, a yellow selection outline round it) and the same strokes alone on a blank background: "make icons for every single swatch and give it to me in a way that I can edit and another based on how it'll look like on a swatch. i've sent an example of what i mean for the meadows (please redo the meadows for me)"

**What the director made (2026-11-28):** `hexplore-swatch-patterns.zip`, sent to the user in the chat. A pattern for each of the 35 swatches of Terrain & Biomes (21) and Underground (14 more; chasm is shared), in the example's style: small marks in one shade of the swatch's own color, darker on light swatches and lighter on dark ones, water and crystals. Meadow is redone as small curved grass tufts.
- `editable/overworld/` and `editable/underground/`: one SVG per swatch, numbered in palette order, with only the marks (one "Marks" layer whose stroke color is set once on the group) and a hidden "Hex guide" layer, for Inkscape, Illustrator or Figma. The hex is 200 units tall (pointy top), centered on 0,0.
- `on-swatch/terrain-and-biomes/`, `muted-terrain/`, `underground/`, `muted-underground/`: SVG and PNG of each pattern on its swatch color, the muted ones with the marks recolored from the muted color.
- `contact-sheet.png` and `contact-sheet-muted.png`: every swatch at a glance.
- The first generator was `claude/swatch-patterns/gen.py`; it was replaced by the final set below (`overworld.json`, `underground.json` and `render.py`).

**Later the same day,** the user: "generally make them less dense, about 50%". The director spread every pattern out to about half as many marks (scattered marks twice as far apart in area, rows and gaps wider; the chasm's fissure and the mine track keep their shape with fewer side cracks and sleepers, and webbed tunnels has two webs) and sent the zip again under the same name.

**Then, with screenshots of the user's Surface and Underground:** "give me a mockup of what it would look like on my maps". The director rebuilt both maps from the screenshots (fills, routes and portal markers; the Underground holds solid rock, cavern, flooded passage, fungal grove, crystal grotto, old mine and salt cavern, an underground river, tunnels, collapsed passages and a mine track, and portals that match the Surface's: purple at the coral reef, cyan at the river fork, plus a red pair on the Underground) and sent one picture: each map at the user's zoom, beside a 4x close-up of a framed part of it. Each hex shows its swatch's pattern, mirrored on about half the hexes so neighbors don't repeat exactly; routes and markers draw over the patterns. At the user's zoom the marks read as a fine texture, about a pixel each.

**Later still,** the user: "for the proposed swatch icons, make all but the following less dense: beach, meadow, farmland, tundra, savanna, foul air, rubble". The director halved the marks again on every other swatch (`KEEP` in `gen.py` lists the seven left as they were) and sent the zip again under the same name.

**And again:** "make the icons a little less dense bigger in all except the following: beach, meadow, farmland, tundra, savanna, foul air, rubble. they should all occupy about as much space as the farmland icon (in my opinion, the perfect swatch)". Farmland's lines cover about 10% of its hex and the others 1 to 3%, so matching that coverage would have meant more marks; the director read it as the size of the marks instead: every swatch but those seven draws its marks twice as big (`BIG` in `gen.py`) with about 0.8 as many, the strokes as thin as farmland's, every mark kept inside the hex. The zip was sent again under the same name.

**The user's own edits, then a final pass (2026-11-28):** the user sent the contact sheet back with their own versions drawn over it: "here are the new swatch patterns that i have modified, note which ones are changes, i want you to polish these, make all line widths uniform (thicker is better)... make mockups of every single one of these first, one by one, then lets make the final zip". They had changed 26 (deep water, shallow water, coral reef, mudflats, savanna, forest, jungle, taiga, swamp, glacier, desert, badlands, blighted land, hills, mountain, high peaks, chasm, old mine, stalagmite forest, fungal grove, crystal grotto, ice cave, salt cavern, flooded passage, mineral pools; solid rock blanked) and wrote "remove ledge" over upper ledge; beach, meadow, farmland, tundra, cavern, rubble, foul air and webbed tunnels were unchanged.
- The director redrew each of their sketches as clean shapes in the same places (tracing the organic ones: desert, blighted land's tree, hills, chasm), with **one line width, 3.4** (the old was 1.8), and the unchanged ones' marks drawn bigger so the thicker line still reads. Every one was approved in clickable rounds of four ("lets run through all of these in claude quiz mode so i can just click a button and keep pushin").
- Changes asked on the way: beach with about half the dots; mudflats spaced more evenly; desert with about half the shading lines; nothing leaves the hex (every pattern is checked and drawn inside it); no savanna clumps touching; jungle: the user's canopy and two vine loops with one fern below, no ground mounds (after pitches of broad leaves, a vine curtain and ferns, "fuse a and d", then "drop the earth mound, just have one fern"); badlands, blighted land and hills keep the user's designs (three alternatives each were pitched).
- **Upper ledge:** "Remove the swatch": it leaves the Underground palettes (section 10); it has no pattern. **Solid rock** has no pattern.
- The final `hexplore-swatch-patterns.zip` was sent: `editable/` (one SVG per swatch with a pattern, Underground numbered without upper ledge), `on-swatch/` (the four palettes, SVG and PNG), and the two contact sheets. The designs are frozen in `claude/swatch-patterns/overworld.json` and `underground.json` (every pattern's marks as SVG paths, and its side), built by `claude/swatch-patterns/render.py`.

**Last edits (2026-11-28):** the user sent the final sheet back with two changes ("i made changes to the crystal grotto and the jungle"): jungle got two small branch stubs rising from its canopy and two ferns leaning apart from the bottom (the middle fern gone); crystal grotto's top cluster became three double-pointed crystals lying in a fan, its right cluster a narrower pair, and its crystals a facet line near one side. The director redrew both cleanly and sent the zip again.

**Final change (2026-11-28):** "final change for the grotto": its left cluster turned to fan out toward the right and its right pair turned a little; redrawn and the zip sent again.

**How the app draws them:** as icons that come with each swatch's tag, built in this stage (section 11).

## 8. "Default move cost" is hidden until the Multiplayer update (2026-11-28)

**The user's words**, with a screenshot of the Overlays on selected hex section (Neighbors, Line to cursor, Range 2, By movement) with "Default move cost 1" circled: "park this for the multiplayer update"

**Q&A:** *What should Stage 11 do with it?* (Pitched: hide the box (recommended); hide By movement too; leave it and just note it.) The user: "Hide the box (Recommended)"

**Decided:**
- **The Default move cost box goes from the Overlays section** (S5-43). Nothing else changes: Range's By movement keeps working, using each map's saved default cost (1 in new maps and in maps that never changed it). The value stays in the map file and is still read and written.
- It is parked in `claude/parked-tasks.md` under the Multiplayer update, to come back with movement and travel types.

## 9. Route joints that look right (2026-11-28)

**The user's words**, with three close-ups from their map (a river ending where a stream begins, its round end sticking out; a stream ending on a river, crossing over it; three streams meeting in a fork, with a kink where one route ends and the next begins): "what are we gonna do about these? they're... ugly."

**Why it happens:** each route is drawn on its own. Its curve only knows its own points, so at an end it points wherever its last stretch points; every end gets a round cap; and whichever route is drawn last lands on top.

**The mockup (2026-11-28):** the three cases as drawn today and as proposed, in the user's colors (river, stream; meadow, farmland, swamp, mountain, shallow water, badlands).

**The user's verdict** (2026-11-28): "i like all proposed changes". **Decided**, as proposed:
- **A joint** is where a route's end lands on a point of another route on the same Level and Scale (the same kind: Between ends on corners, Through ends on hex centers).
- **End to end** (a river becoming a stream, or two pieces of one stream): the two are drawn as one line through the joint, the curve passing straight through with no kink and no caps there. Where the styles differ, width and color blend over about half a hex edge around the joint. Dashed styles keep their dashes; only the curve joins.
- **End on the middle of another route** (a stream joining a river): the joining route's last stretch bends to meet the other in its direction, like a real confluence, and ends on its center line; it is drawn under the route it joins, so nothing sticks out.
- **Three or more ends at one point** (a fork): the two that continue most nearly straight are drawn as one line; the others join it as above.
- **Round caps only at free ends.** At joints the wider route is drawn on top.
- **Drawing only:** the routes stay separate in the map (names, styles, erasing, the hover window), and nothing is changed in saved maps. Every mode, Scale and export draws them this way.

## 10. Upper ledge leaves the Underground palettes (2026-11-28)

**The user's words:** on their edited sheet of swatch patterns, "remove ledge" over upper ledge; asked what it meant (no pattern, or remove the swatch): "Remove the swatch".

**Decided:** the **upper ledge** swatch goes from Underground and Muted Underground (the muted twin mirrors it, standing rules). Hexes already painted with it keep their color (as S7-14 did for removed swatches). Its starter tag (under "underground", S9-35) **stays in the library**, as 9.09 kept the tags of the swatches it removed (the director's choice when the user asked for the brief, 2026-11-28; the user can say otherwise). Maps that carry their own copy of the palette keep it. It has no pattern (section 11).

## 11. The swatch patterns are icons that come with the tags (2026-11-28)

The final pattern set (section 7) is in `claude/swatch-patterns/overworld.json` and `underground.json` (sent as `hexplore-swatch-patterns.zip` on 2026-11-28). The user first said "Not yet" to drawing them in Stage 11; then asked for everything discussed to be merged into Stage 11 (2026-11-28), so they are built in this stage.

**The user's question and answer (2026-11-28):** "just to be clear, in the program, all of these will appear as icons correct? so if i were to just delete all icons on a mountain swatch, the swatch will remain brown and lose the 4 peaks correct?" The director said they aren't in the app yet, and that as a swatch's own icons (S7-24 to S7-26) they'd belong to the swatch, so Erase's icon key (which takes a hex's own icons) wouldn't remove them. Asked what erasing should do, the user, word for word:

> create a new option called something along the lines of 'make inherited icons permanent?' and if it's on, then the pattern should remain, but if it's off, then the peaks should be removed. the patterns should behave like icons, because THEY ARE ICONS and should be treated as such in all ways, they are not to be treated as part of a color. systematically, when a swatch is placed, the system should recognize that a 'mountain' tag has been placed, so the "four peaks" are then placed. this should follow for every tag in all swatches and their 'patterns' WHICH ARE ICONS

**Decided so far:**
- **The patterns are icons**, treated as icons in every way, never as part of a color.
- **They come with the tags:** each swatch's tag (mountain, meadow, cavern...) carries its pattern as the tag's icon, so painting a swatch puts its tag on the hex and the tag brings the icon. This holds for every tag of every terrain and underground swatch.
- **A new option, "Make inherited icons permanent?"** (working name): icons a hex gets from its tags (inherited icons). **On:** erasing icons leaves them. **Off:** erasing icons on a hex removes them there too (the tag stays; the swatch stays its color).

**Q&A, the user's answers word for word:**
- *Where does the option live, and does it start on?* "Erase's options row, on"
- *How are the marks colored on the muted palettes?* "Follow the hex's paint (Recommended)... tell me how this would work systematically... would this be 'worked out'?"
- *Does "inherited" cover icons from swatches and route styles too?* "Every icon not placed by hand (Recommended)"

**Decided as well:**
- **"Make inherited icons permanent?"** is a checkbox in **Erase's options row**, **ticked to start** (inherited icons stay unless it's unticked), remembered in the settings.
- **Inherited icons** are every icon not placed on the hex by hand: from its tags, its swatch, or a route style. Unticked, Erase's icon keys remove them on that hex (the tag, swatch and route stay); repainting or retagging brings them back. The developer logs how a removed inherited icon is kept off one hex (as Block keeps a color tag off, S7-15).
- **The pattern's color is worked out from the hex's paint**, the way a theme's roles are worked out from its main colors (10.15). Each pattern icon stores which side it is, not a color: **darker** (most) or **lighter** (deep water, shallow water, jungle, taiga, high peaks, chasm, cavern, stalagmite forest, crystal grotto, flooded passage, mineral pools, webbed tunnels, blighted land, mudflats). The rule, from the pattern files: darker = the paint's brightness times 0.84 and its color strength times 1.22 plus 0.03; lighter = its brightness times 1.32 plus 0.06 (plus 0.28 instead on very dark paint) and its color strength times 0.82. So mountain gives #766250 on Terrain & Biomes' #8c7b6b and #786651 on Muted Terrain's #8f7f6c; deep water gives #587fc0 and #8ca3b0. A photo fill counts as its average color; a hex with no paint uses the empty hex's color. The icon editor offers "worked out" or a color of one's own for such icons, as the theme editor's Advanced does.

## Answered before the brief (2026-11-28)

The user, "ship em", then in one round: **no checkpoints** ("No checkpoints (Recommended)"); **push to GitHub at the end** ("Yes, push at the end (Recommended)"); the **swatch patterns not yet** ("Not yet"). Later the same day: "create the developer prompt for everything discussed. merge everything into 1 stage (stage 11), create a designer handoff prompt. upload all required files to the claude project folder, delete any files necessary if needed." So the brief, `claude/stage-11-prompt.md` (rewritten 2026-11-28), covers every section, 1 to 11, the patterns included, in 17 steps.
