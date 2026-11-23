# The user's Future list for Stage 8

The user asked on 2026-11-22 for a developer brief "based on everything in the future < hex map < app task logs", their checklist app's Future list. It is copied below word for word (spelling included), followed by the user's answers from the Q&A that same day. `claude/stage-8-prompt.md` turns both into requirements; where they differ, the brief wins.

---

QoL
- Include the hover window within the left panel with the standard left panel rules
  - by default, this should remain where it is, but when stuffed into the left menu it should be the very first item... even before 1st
- Change standard order of left panel sections (from top going down)
  - Find should be 1st but should be stashed by default
  - View should be 2nd
  - Overlays on selected hex should be 3rd but should be stashed by default
  - Layers should be 4th
  - Grid should be 5th
  - Icons should be 6th
  - Tags should be 7th
  - Tag priority should be 8th but should be stashed by default
- opening or closing a lefthand section submenu should not change the size of the window, although user should have an option to change it at will by click and dragging it
- Reorganize the menu with 'select' 'paint' 'erase' lah lah lah.... should be (From leftmost to rightmost)
  - Select {1st}
    - no changes
    - keep first
  - Paint (rename this to Paintbrush) {2nd}
    - make 'terrain / biomes' renamed to "Terrain & Biomes" and make it the new default... move the current default down a few selections, and then rename it to something else
    - at the far right hand side of each palette there should be a hexagon with a '+' symbol to represent a shortcut
      - the shortcut should just be a submenu of adding a new color to that palette and you should have the options of adding icons and tags
  - Fill
    - Delete this as a section menu, fill should instead just be shift + left click while in the 'paint' mode
  - Stamp (should be renamed 'Icon Stamp') {3rd}
    - Make this behave nearly identically to the paintbrush menu
      - at the far right, the '+' menu should also be there, except it's just for icons and you should be allowed to attatch tags to icons as well
    - move all the icons within the lefthand menu over here (they should no longer remain there)
    - the lefthand menu should still contain the ' stamp at hex center' option'
    - to the lefthand icon menu, add a 'link icon to tag' menu
    - have a few palettes like 'monochrome' and 'shapes' and 'arrows'
  - Tag Brush {if kept, this should be 4th}
    - pitch me some reasons as to why we need to keep this, otherwise this must be removed
  - Erase {5th}
    - have some feedback (this feedback could probably take the place of the palettes) the shows what you'll be deleting with alt, ctrl and/or shift
- Include 'are you sure?' message when clicking 'clear paint' at the top right
  - include 'dont ask again' popup
  - reactivate this popup somewhere in the help button
- make all popup windows appear in the center of the screen instead of the top left
- include a little explanation upon hover around the 'fields' section of the hex details (refer back to E3423444)
- Reorganize hex details
  - the window should be split down the middle, the entire right side should be the notes and the left should be everything else. you should be able to minimize everything
    - you should be able to click and drag to change how much each side takes up
    - scrolling on both sides should be seperate
  - Order from top to bottom should be (by default) (you should be able to click and drag everything to customize the order)
    - Coordinates 1st
    - Name 2nd
    - Links 3rd
    - Fields 4th
    - Icons 5th
    - Tags 6th

Features
- Add 'gaps between hexes' toggle to the view section from the left menu
- Links that survive moving hexes
  - Keep two linked hexes (across Levels, from Stage 6) linked even if one of them is moved.
- Include 'import image'
  - treat this like adding a layer of hexes, but without any hexes
  - you should be able to manipulate the image (resize, rotate, translate) within the hexmap
- Add a 'Click here to start' .exe to every zip
  - double-click to run the app, no console window; from Stage 8 on

---

## E3423444

The user's label for this text, defined in the director chat on 2026-11-22, word for word:

> A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, search and compare the same fact across hexes.
> Examples:
>
> * An "Explored" yes/no field on every biome hex lets a rule mark unexplored hexes so the party's progress shows on the map.
> * A "Controlled by" pick-from-a-list field holding your factions lets Find show every hex the Cult of Kurtulmak holds.

## The user's answers (Q&A, 2026-11-22)

- **Tag brush:** keep it, 4th, and add a strip of most-used tags like the palette strips (after the director's pitch: tags that aren't terrain, removing tags along a stroke, rules and fields hang off tags, Shift+W/A/S/D).
- **Hex details split:** automatic by width: side by side when wide enough, notes below when narrow.
- **Moving hexes:** a Move tool: drag a hex, or a selection, to a new spot; everything on it moves and its links follow. "should be 5th and move erase to 6th".
- **Link icon to tag:** icons carry tags (pick tags for an icon; stamping it adds them).
- **The old Default palette's new name:** Basic.
- **Dropping moved hexes onto hexes with content:** "depending on whether you're holding shift or ctrl or alt or whatever combination you should either duplicate, overrwite or swap shift... make it known what mode you're in as you're pressing the buttons, then clicking seals the deal..."
- **Imported images and Scales:** every Scale, lined up with the land, "but you can choose to turn it off in other scales in the view submenu".
- **Checkpoints:** none. The developer runs straight through.
