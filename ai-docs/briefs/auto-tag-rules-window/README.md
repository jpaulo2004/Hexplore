# Hexplore’s Auto-tag Rules window: a brief for building one like it

Written 2026-12-25 from Hexplore's code on `main`.

## What it is

Auto-tag rules give hexes tags automatically: WHEN a hex matches some conditions, THEN it gets a tag. Hexplore is a hex-map maker in which every hex carries tags (forest, water, town) arranged in a tree (`settlement > town`). A rule like “Coast” tags every land hex that sits next to water.

Rules are worked out live and never saved on the hexes: when the map changes, every hex the change could affect is checked again. A rule’s tag then behaves like any other tag, in looks, search, names and movement.

**Edit > Auto-tag Rules...** is the window where rules are made. It offers two ways to write the same rule: a **builder** made of dropdowns, and **Advanced mode**, a text box where the rule is typed in a small language. Switching between them converts the rule both ways without losing anything.

The code is public: [jpaulo2004/Hexplore on GitHub](https://github.com/jpaulo2004/Hexplore). The files that matter are listed at the end.

## Screenshots

Taken from Hexplore on 2026-12-25, in the default dark theme, on a 108-hex sample map with three rules. All three show the same rule, Harbor town: a settlement next to water that is a town or a city gets the tag `harbor`.

**Figure 1. The builder.** The rule list and the library on the left; the selected rule’s conditions on the right, with one group (“any of”) inside the top level.

![The Auto-tag Rules window in the builder: the rule list and library on the left, the Harbor town rule's conditions and one any-of group on the right](https://raw.githubusercontent.com/jpaulo2004/Hexplore/main/ai-docs/briefs/auto-tag-rules-window/1-builder.png)

**Figure 2. Advanced mode.** The same rule as text. The name box is gone (the `RULE` line names the rule) and a Syntax help button appears.

![The same window in Advanced mode: the Harbor town rule typed as text in a monospace box, with a Syntax help button](https://raw.githubusercontent.com/jpaulo2004/Hexplore/main/ai-docs/briefs/auto-tag-rules-window/2-advanced.png)

**Figure 3. An error.** Line 3 names a tag that doesn’t exist. The error is listed by line under the box, while the map keeps the last version of the rule that worked.

![Advanced mode with a typo on line 3 and the error listed under the box: Line 3: No tag is called watr](https://raw.githubusercontent.com/jpaulo2004/Hexplore/main/ai-docs/briefs/auto-tag-rules-window/3-advanced-error.png)

## The window’s layout

The window floats inside the app’s own window (not a separate system window), titled “Auto-tag rules”, with a grip to drag it and a × to close it. At an app size of 1,280 × 820 it is about 960 × 420 pixels. It opens only in Paint mode. Words in quotes below are exactly as shown.

| Part | Where | What it holds |
| --- | --- | --- |
| “THIS MAP’S RULES” | Left, top | A table with columns “Rule”, “On” and “Adds” (the tag it adds, as a path, cut with an ellipsis when long). Click a row to edit it; click its “On” cell to switch it on or off. A rule in a loop shows “(loop)” after its name. |
| List buttons | Under the table | “New”, “Duplicate”, “Delete”, “Up”, “Down” |
| “RULE LIBRARY (ALL MAPS)” | Left, bottom | Rules shared by every map, by name (it starts with “Coast” and “Open sea”) |
| Library buttons | Under the library | “Add to map”, “Save rule to library”, “Remove” |
| Top row | Right, top | “Rule” with a name box, an “On” checkbox, and “Advanced mode?” (a checkbox) at the far right |
| “WHEN” | Right, middle | “Match \[all of\] these conditions”, then one row per condition and group, then “+ Condition” and “+ Group”. Scrolls when long. |
| “THEN add tag” | Right, under WHEN | A tag picker: the tag the rule adds |
| Status line | Under THEN | “Adds “harbor” to 1 hex now. All rules checked 108 hexes in 1 ms.” Warnings appear here in the warning color. |
| Window buttons | Bottom right | “Apply”, “Close” |

**In Advanced mode** the top row keeps only “On” and “Advanced mode?”; WHEN and THEN give way to one monospace text box, with a “Syntax help” button under it and the rule’s errors under that. The left side doesn’t change.

**With no rule selected** the right side shows “Choose a rule on the left, or make a New one.”

## The builder

A rule is a tree: a top group of conditions and groups, then one tag to add. The builder shows the top group and one level of groups inside it.

**Match.** “Match \[ \] these conditions” sets how the top group combines its items:

| Choice | Means |
| --- | --- |
| all of | every item holds (AND) |
| any of | at least one item holds (OR) |
| none of | no item holds (NOT OR) |
| not all of | at least one item fails (NOT AND) |

**A condition row** starts with a type dropdown; the rest of the row follows the type, and × at the end removes it.

| Type | The row reads | Choices |
| --- | --- | --- |
| This hex | This hex \[has\] \[tag\] | has, doesn’t have |
| Neighbors | Neighbors \[any\] \[have\] \[tag\] | any, all, at least (then a number box, 1 to 6); have, don’t have |
| Field | Field \[field\] \[op\] \[value\] | ops by the field’s type: a number takes equals, doesn’t equal, is less than, is more than, is set; text takes equals, doesn’t equal, contains, is set; a choice takes equals, doesn’t equal, is set; yes or no takes equals, is set. The value box matches the type. |
| Elevation | Elevation \[is at least\] \[number\] | is, is not, is at least, is at most, is set; a whole number, negatives allowed |

**Tags** are picked from the map’s tag tree. A name two tags share shows with its parents (`settlement > city`). A child tag counts as its parent: a hex tagged `settlement > town` has `settlement`.

**Groups.** “+ Group” adds a box headed “Group: \[any of\] × Remove group”, with its own condition rows and its own “+ Condition”. Its Match has the same four choices. The builder offers groups one level deep; the rules themselves can nest deeper, and such a rule is edited in Advanced mode only.

**THEN add tag** picks the one tag the rule adds. The name box and the “On” checkbox in the top row name the rule and switch it on or off.

## Advanced mode: the rule language

Ticking “Advanced mode?” turns the selected rule into text that reads like the builder. The text and the builder are two views of one rule: converting either way loses nothing, and the text can say more (groups inside groups).

```text
RULE Harbor town
WHEN this hex has settlement
AND any neighbor has water
AND ANY OF:
    this hex has town
    this hex has "settlement > city"
THEN add tag harbor
```

**The shape of a rule:**

1. `RULE <name>` names it.
2. `WHEN` and the lines after it are the conditions, joined by `AND` (all must hold) or by `OR` (any may), never both in one list.
3. A group is a header line, `ALL OF:`, `ANY OF:`, `NONE OF:` or `NOT ALL OF:`, with its items on the lines below, indented further, one per line. Groups can hold groups. When the whole WHEN is one group, the header goes on the WHEN line: `WHEN ANY OF:`.
4. `THEN add tag <tag>` names the tag.
5. Keywords take any capitals; lines starting with `#` are notes and are skipped.

**Conditions:**

```text
this hex has forest             this hex doesn't have forest
any neighbor has water          any neighbor doesn't have water
all neighbors have water        all neighbors don't have water
at least 3 neighbors have hills
field population is more than 500
field ruler equals "Queen Mab"
field population is set
field "Obstructed View?" equals yes
elevation is at least 1         elevation is at most 0
elevation is 2                  elevation is not 2
elevation is set
```

- Field tests: equals, doesn’t equal, is less than, is more than, contains, is set. The reader also takes `does not equal`, `is greater than`, `=`, `!=`, `<` and `>`, and “neighbour” spelled either way.
- Values: numbers as they are, text in quotes, `yes` or `no` for a yes-or-no field.
- `NOT` in front of a tag or neighbor test turns “has” into “doesn’t have”; in front of `elevation is` it makes “is not”.

**Names.** Tag and field names with spaces go in quotes (`this hex has "deep water"`). A name two tags share is written with its parents (`"settlement > city"`). A tag missing from the map shows as its id after `@` (`@t_coast`), and a choice not made yet as `?`. The rule is stored with ids, so renaming a tag never breaks it.

**Errors.** The text is checked 250 ms after typing stops. Errors are listed by line under the box, in plain words (“Line 3: No tag is called “watr”.”; ““city” is the name of more than one tag: write it with its parents, like “settlement > city”.”). Until the text is fixed, the map keeps the last version of the rule that worked.

**Going back to the builder.** Unticking “Advanced mode?” returns to the builder only when the text has no errors and fits it. Otherwise the box stays ticked, with a note: “Fix the errors below first; then the builder can show the rule.” or “This rule has groups inside groups, which the builder can’t show: keep editing it here.”

**Syntax help** opens Help > Auto-tag Rule Syntax, a window with the rules above and these examples.

## How the window behaves

**Live preview, then commit.** Every change shows on the map about 250 ms after you stop, and the status line counts the hexes the rule tags now. Nothing is kept until it is committed:

- **Apply** commits every change so far as one undo step and keeps the window open.
- **Close**, and also switching to another mode, New Map, Open Map... and Quit, ask “Commit these changes?” with “Yes keeps them (one undo step). No puts the rules, the map and the rule library back as they were when this window opened.” (or “when you last pressed Apply.”). The buttons are Yes, No and Cancel.
- While changes wait, the app’s Undo and Redo wait too.

**Warnings,** under the status line:

- Rules that depend on each other in a loop: “Rules “A” and “B” depend on each other in a loop. That’s fine while they only add tags; they spread until nothing changes.” When the loop passes through “doesn’t have” or NOT: “...: they can keep undoing each other, so checking stops after a few passes.” A rule that tests its own tag gets “Rule “A” depends on its own tag”.
- “N hexes never settled (rules kept changing them); they were left as the last pass had them.”
- “Rule “X” uses a tag that no longer exists: “name”.”

**The list.** New makes “New rule”; Duplicate copies the selected one; Delete removes it; Up and Down reorder the list. The order is for reading only: every rule is checked until nothing changes.

**The library** is a file shared by every map (`user_data/rules.json`). It starts with “Coast” and “Open sea”, switched off. **Add to map** copies the picked library rule into this map; **Save rule to library** copies the selected map rule into the library; **Remove** deletes the picked library rule. A map keeps its own copies, so it opens the same anywhere.

**Rule tags elsewhere in the app.** In Hex details a rule’s tag carries an “auto” badge, with the rule’s name in its tooltip. Right-clicking it offers **Keep** (it stays even if the rule stops matching) and **Block** (the rule never adds it to that hex). Adding the same tag by hand wins over the rule.

## How rules are worked out

The engine keeps one table, hex → the tags rules add there, and never saves it: it is worked out again when a map opens. One evaluator serves the window’s preview and the map alike.

**What each test sees:**

- **A hex’s tags** are its own tags, the tags rules have added to it, and every ancestor of those (a child tag counts as its parent). So rules chain: one rule’s tag can satisfy another rule.
- **Neighbors** are the up to 6 hexes touching it in the grid (fewer at the map’s edge). “all” means every neighbor present; “at least N” takes 1 to 6.
- **Fields** come from the hex’s tags, or the hex’s own value where it has one. Elevation and “Obstructed View?” are standard fields of every hex.
- **Elevation** is the highest elevation among the hex’s tags, or its own when set; a hex with none has no elevation.

**After an edit:**

1. The hexes that changed, and their neighbors, are checked against every rule that is on.
2. Any hex whose rule tags changed sends its neighbors to be checked too.
3. This repeats until nothing changes. A hex checked more than 12 times in one update counts as unstable: it is left as the last pass had it and reported.

**Loops** are found from the rules alone: rule A depends on rule B when one of A’s conditions names B’s tag or one of its ancestors (or tests elevation or a standard field that B’s tag gives a value for). A loop that passes through “doesn’t have” or NOT can flip forever, which is why the visit limit exists.

**Per-hex overrides:** a hex can Keep a rule tag or Block it, and a tag added by hand wins over a rule.

**Speed:** the sample map’s 108 hexes are all checked in about 1 ms; tag sets, fields and neighbors are cached per hex and dropped only for hexes that change.

## How a rule is stored

A map saves its rules as a list in its JSON under `"rules"`; the library file is `{"format": "hexmap-rule-library", "version": 1, "rules": [...]}`. Tags are stored by id, so a rule survives tag renames. Harbor town, as saved:

```json
{
  "id": "r_e04b7ae2ff4a",
  "name": "Harbor town",
  "enabled": true,
  "when": {
    "type": "group", "op": "and", "negate": false,
    "items": [
      {"type": "tag", "tag": "t_settlement", "negate": false},
      {"type": "neighbors", "tag": "t_ocean", "negate": false, "quant": "any"},
      {"type": "group", "op": "or", "negate": false,
       "items": [
         {"type": "tag", "tag": "t_town", "negate": false},
         {"type": "tag", "tag": "t_city", "negate": false}
       ]}
    ]
  },
  "add": "t_landmark_harbor"
}
```

The other condition types, from the rule Highland frontier:

```json
{"type": "neighbors", "tag": "t_hills", "negate": false, "quant": "atleast", "count": 3}
{"type": "elevation", "op": "ge", "value": 2}
{"type": "tag", "tag": "t_city", "negate": true}
```

| Key | Values |
| --- | --- |
| group `op`, `negate` | `and` or `or`; with `negate` true they are “not all of” and “none of” |
| condition `type` | `tag`, `neighbors`, `field`, `elevation` |
| `quant` (neighbors) | `any`, `all`, `atleast` (with `count`, 1 to 6) |
| `op` (field) | `eq`, `ne`, `lt`, `gt`, `contains`, `set` (with `field`, a field id, and `value`) |
| `op` (elevation) | `eq`, `ne`, `ge`, `le`, `set` (with `value`, a whole number) |
| `source` (rule) | the library rule it was copied from, if any |
| `tag_names` (rule) | tag id → name, so a copy opened where a tag is missing can still name it |

Unknown keys on a rule or condition are kept, so files from newer versions survive an older app.

## Building one like it in another project

**What carries over as it is:**

- **One rule tree, two views.** Store a rule as data (the JSON above). The builder and the text are both views of it, with a writer and a reader that round-trip it exactly. The text is the bigger view, so anything the builder can’t show stays editable as text.
- **Ids in storage, names on screen.** Show names, write ambiguous ones as paths, mark missing ones with `@id`, and store only ids.
- **Worked out, never stored.** One evaluator, run after every edit on what changed and what it touches, repeating until nothing changes, with a visit limit and a loop check.
- **Preview live, commit on purpose.** Show the result as the person edits, commit as one undo step, and ask Yes, No or Cancel before anything that would leave changes hanging.
- **Errors by line, in plain words,** while the last working version stays in force.

**What to adapt:**

- **The subject.** Here a rule tests a hex; in another project it tests whatever its items are (records, cells, tasks).
- **Neighbors.** Hexes have up to 6 grid neighbors. Swap in the project’s own idea of “next to” (linked records, adjacent cells, parent and children), or drop that condition type.
- **Condition types.** Tag, Neighbors, Field and Elevation suit a map. Keep the pattern (a type dropdown, then a row that follows the type) and choose the project’s own types.
- **The action.** Here THEN can only add one tag. Another project may want other actions; give each one the same treatment in the builder and in the text.

**Hexplore’s own files** (public, Python 3.9 and plain JavaScript):

| File | What it does |
| --- | --- |
| [hexmap/rules.py](https://github.com/jpaulo2004/Hexplore/blob/main/hexmap/rules.py) | The rule model (Rule, Group, Condition), the evaluator and the loop check |
| [hexmap/rule\_text.py](https://github.com/jpaulo2004/Hexplore/blob/main/hexmap/rule_text.py) | The text language: writer, reader, error messages and the syntax help |
| [hexmap/door\_rules.py](https://github.com/jpaulo2004/Hexplore/blob/main/hexmap/door_rules.py) | The window’s requests to the engine: the edit session, status, warnings, library, commit |
| [hexmap/screen/rules.js](https://github.com/jpaulo2004/Hexplore/blob/main/hexmap/screen/rules.js) | The window itself: list, builder rows, Advanced mode, the commit question |
