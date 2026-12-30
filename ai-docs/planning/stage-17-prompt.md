# Stage 17 - The Fog Update

The brief for the whole stage. One AI, Google's Gemini in Antigravity on the owner's Windows
PC, builds all of it, starting with no context. Written on 2026-12-28; it replaces the
smaller Stage 17 brief of the same day (the Online menu), whose work is all in here. Lines
marked "(confirmed 2026-12-28)" are the owner's own picks or lines they approved.

**How to read this file:** read everything down to "The steps" now. Then read each step's own
section when you start that step, and the last two sections at the end. After your context
has been compacted, or in a new conversation, read `ai-docs/planning/stage-17-progress.md`
and this opening again before you go on.

---

## What Hexplore is, and what this stage does

Hexplore is a hex-map maker for worldbuilding, tabletop role-playing hex crawls and board
games. You paint hexes with swatches, stamp icons, draw routes, tag hexes and write notes.

- **The engine** is the Python package `hexmap/`: it holds the map and does all the work.
- **The screen** is `hexmap/screen/`: HTML, CSS and JavaScript files the engine serves to an
  app window on the same PC. There is no build step.
- **Stage 16** began online play. In Hexplore itself: the player view window, Players'
  View..., tokens, the player layer and Hold. In the **online module**
  (`online/hexplore_online/`, which people install with Help > Install Online Play...):
  hosting, joining with the game master's Allow, the players' screens, player-made characters
  the game master approves, chat, pings and autosave while hosting.

**This stage adds fog of war.** The players share one party token. They see what is near it,
remember what they have seen, and everything else is dark. The game master (the **GM**) decides who
moves the token, and has three brushes, Clear, Dim and Dark, to change the fog by hand.

**Around that, it:** says GM instead of DM everywhere; gathers everything for playing into one
menu, **Online**; adds a **bell** for the GM's waiting requests; gives the GM's chat a section
of its own, **Communication**, under Hex details; improves the players' screen; removes the
floating Levels and Scales bar; brings the online module to version 2; and gives a fresh
install the owner's **Starter Map**. Last come small extras: fixes for known issues the owner had
parked, and placeholder names from several tag categories.

**The background:** `ai-docs/handoffs/stage-16-handoff.md` (what Stage 16 built, its "Every
new word" and "Claude's check") and `ai-docs/planning/online-play-notes.md`. Where they and
this file differ, this file wins. The standing rules and the older notes say fog of war is
parked, and that it comes after permissions by tag: neither is true any more. Permissions by
tag is a later stage.

## What the owner decided: fog and the players' screen (confirmed 2026-12-28)

**The owner's words, in order:**

> just make sure that hovering over an 'unexplored' hex just says 'unexplored'

> for What does moving a token reveal? have this be a toggleable option. but by default,
> reveal the straight line they took should not be true. instead just the beginning and just
> the ending. i'd like the players to take control of their characters/the party token.

> call this update the fog update

> maybe have 3 seperate brushes for each level of obscurity? in sight, revealed but not seen,
> and dark? [...] for now all players share one token. make it easy for me to decide who
> controls it

> make it part of stage 17, decide what the best order is but i dont want to do more.
> yeah include them all

"Them all" are the six tasks in their picture, `ai-docs/mockups/stage-17/owner-tasks.png`:

> include space to hold the hover window feature on player view
>
> on player view: have 'add your character' next to the name dissapear/be minimized after the
> first time the process is done
>
> be able to minimize the right bar
>
> instead of 'who'se here' just say 'active players'
>
> this goes for all parts of the program, every instance of 'DM' referring to dungeon master
> should be swapped for 'GM' referring to game master
>
> include arrow key or wasd movement for the token

And, about the floating Levels and Scales bar and its stash button
(`ai-docs/mockups/stage-17/levels-and-scales-button.png`):

> delete this levels and scales thing... what does it do that shortcuts or the lefthand
> section does not do?

then "just delete it, shortcuts are capable on doing what is needed". And about the
short messages a shortcut shows, such as "Other Levels hidden (Surface). Press again to bring
them back." (`ai-docs/mockups/stage-17/shortcut-message.png`):

> i do like these though, these are beautiful feedback tips to know what a shortcut does if
> not immediately visible

And about pings:

> have hold right click be the ping shortcut
>
> and remove ping hex as an option

And about the GM's chat, which is in the Host Game window today:

> i want this 'communication' part to be a lot smoother, i hate the idea of having to go
> through file > host... i'd like it to be on its own section, maybe on the righthand section
> under hex details/

then, about the mockup in 17.07: "mockup is good. i like the window-ization and the stashing",
and about its name: "maybe instead of 'chat' call it communication though".

And about the lists they had parked, first Stage 7's and Stage 11's known issues, then the rest:

> throw in the fixes for the known issues that are in the parked section

> just look through the rest of the future and parked section to see what you can add without
> much discussion

Those known issues were about the old screen. Claude checked each one against today's app: the
ones that still hold are in 17.06 (the toolbar's room) and 17.16 to 17.18. The others are fixed
or gone, so there is nothing more to look for.

**What the owner agreed to:**
- **Three states of a hex, for players:**
  - **Clear:** in sight. Shown as it is now, and kept up to date.
  - **Dim:** seen before, not in sight now. Shown dimmed, as it looked when the players last
    saw it. If the GM burns a village down there, they find out when they go back.
  - **Dark:** unexplored. Solid, and hovering it says only "Unexplored".
- **The GM sees everything,** with a light tint over what players can't see.
- **Three brushes with those names,** one for each state.
  - Clear stays in sight, up to date, however far the party goes, until the GM brushes it
    again. This is how the GM makes a beacon.
  - Dark makes the players forget the hex. When the party later sees a Dark or Dim hex, it
    clears again, and goes Dim once they leave.
- **One party token,** shared by all players. The GM gives a player control of it with a token
  button beside their name in Active Players, takes it back the same way, may give it to
  several players at once, and can always move it. Until the GM picks someone, only the GM
  controls it.
- **Moving it reveals** what is seen from where it starts and from where it lands. Revealing
  what is seen along the straight line between is an option, off by default. Each step with
  the keys is a landing of its own.
- **Players' own characters stay off the map** for now, and show in Active Players as a name
  and a picture.
- **Parked, so not in this stage:** night, light sources, characters who see farther, and
  separate sight for each player.
- **From earlier rounds** (2026-11-23 and 2026-12-01): the GM sets how far the party sees, 2
  hexes to start; the sight equations in 17.11; and hidden things are never sent to players'
  screens.

## What the owner decided: the Online menu, the bell and a fresh install (confirmed 2026-12-28)

These were settled before fog joined the stage and still hold, except where "Changed since"
says so. The owner's words: "make a prompt to move all 'network based play' into one tab up
here maybe make an online section?", then "next to the 'hold' page over here add a little bell
icon that lets the dm view all 'notifications' either players joining and submitting their
tokens". Their picks:

- **What goes in the menu:** "Everything for playing (Recommended)": Host Game..., Players'
  View..., Player View Window, Lock Player View, Clear Player Layer... and Install/Remove
  Online Play....
- **Its name:** "Online (Recommended)".
- **The bell's list:** "Waiting, then earlier (Recommended)".
- **When the bell shows:** "When Online Play is installed": always there once the module is
  in, hosting or not.
- **Who builds it:** "Gemini, then Claude checks (Recommended)".
- **Getting version 2:** "Hexplore offers the update (Recommended)".
- **The readings,** "All fine as written (Recommended)":
  - **The Online menu** sits between Mode and Help. The moved items leave File, Edit, View and
    Help; anything that only works in Paint now still only works in Paint.
  - **The bell** sits just right of Hold (and of Release, when it shows). It shows a number
    while anything is waiting. Clicking it drops a list under it: waiting items first, newest
    on top, "<name> wants to join" with Allow and Deny, "<player> made a character: <name>"
    with its picture, Approve and Deny; then, under a line, this session's earlier ones,
    greyed, each with what the GM did. They clear when hosting stops and aren't saved in the
    map. When nothing's there, it says "Nothing waiting." The status bar notes stay as they
    are. The icon is a plain bell drawn like the other toolbar icons, to be swapped for the
    owner's when their icon set comes.
  - **The online module** becomes version 2. A Claude session makes the tag `online-v2` on
    GitHub after the check, and Hexplore's installer downloads that version. While version 1
    is still installed, its Host Game... shows in the Online menu too, but the bell waits for
    version 2.
- **A fresh install:** the owner's words: "have 'beginner map' (the one in the project context)
  be the map that automatically shows up with any install of the app.", "have this be the set
  up that appears at first on a fresh install" (their picture), and "(left panel should still
  be minimized on start up)". Agreed: the first time Hexplore starts in a new folder, it opens
  the owner's Starter Map as an untitled copy; every later start is as today; a Hexplore that
  has started before keeps its settings. This is an exception to "Simple on start-up"
  (standing rules section 3), for a fresh install's first start only.

**Changed since:** Approve used to place a character on the map, and a character could be
dragged onto a hex. Characters now stay off the map, so Approve puts the character in Active
Players and the dragging goes.

## Choices made for the owner

The owner asked for no more questions, so these were settled for them. **List each one in the
hand-off, under Choices you might notice.**

*Fog*
- **Fog is off** on every map until the GM turns it on with **Online > Fog of War**, a tick
  item under Lock Player View. It works without the online module too: the player view window
  shows it.
- **Turning it on** starts the map all Dark, except what the party token sees. Turning it off
  shows players the map as before Stage 17 and keeps what was explored for the next time.
- **Its settings** are a section **Fog of War** in Players' View...: "Sight range" (a number
  of hexes, 1 to 20, 2 to start) and the tick box "Reveal along the way" (off).
- **The three brushes are one tool, the Fog Tool:** "Fog" on the toolbar, shown only while fog
  is on, so the toolbar stays as it is for everyone else. Its key is `T` (Southpaw `Y`). Its
  options row has Clear, Dim and Dark. A click or drag brushes; Shift+click fills the
  connected hexes that are in the same state. The owner says "brush"; the app's own text
  doesn't use the word (AGENTS.md).
- **View > Fog Tint** (a tick, on) hides or shows the GM's tint. The tint shows in Paint and
  Annotate. Showcase stays without it, showing the whole map as today.
- **A brushed hex wins until the party token next lands.** Brushing Dark or Dim right beside
  the token works at once, and the next landing clears what the token sees.
- **Dim on a hex never seen** shows the players how it looks at that moment.
- **Each Level and each Scale has its own fog.** The party token sees on its own Level and
  Scale only; the GM can brush the others.
- **The party token can be taken to another Level or Scale:** with the Token Tool, right-click
  a hex there and pick "Move party token here". Players who were looking at the Level and
  Scale it left are taken along, where that Level and Scale are open to them.
- **Other tokens** show to players only on Clear hexes. The party token, and a token a player
  may move, always show to that player.
- **The map's outline isn't a secret:** players see how many hexes the map has and where, all
  Dark.
- **Changes that aren't to a hex** (a tag's look, the theme, the Players' View settings) show
  on Dim hexes too as far as they can without giving anything new away. Image layers on Dim
  hexes show as they are now.
- **A tag an Auto-tag Rule gives** stays right on a seen hex even when the rule looked at a
  Dark neighbor. Shadows from Dark neighbors are left out.
- **Undoing the GM's own move of the token** also takes back what that move revealed.
- **Clear Player Layer...** makes the whole map Dark again, as the explored hexes are on that
  layer. Its question says so.
- **Image layers need Pillow while fog is on,** to be cut to what the players have seen.
  Without Pillow they aren't sent to players while fog is on.
- **Hosting a map with fog needs Online Play version 2.**

*The party token*
- **Any token can be the party token,** one to a map: a tick box "Party token" in the token's
  window, ticked to start with when the map has none, and the same tick in the token's
  right-click menu. Its Owners start empty.
- **Who controls it** can also be picked from the token's right-click menu, "Controlled by",
  with the players' names, so the GM needs no window open.
- **The keys:** the arrow keys move it for the GM in Paint and Annotate, and `W A S D` too
  while the Token Tool is picked (Southpaw `O K L ;`), since W is the Route Tool's otherwise.
  On a player's page both the arrows and `W A S D` always move it.
- **Six directions from four keys:** two keys together go diagonally. A key with no hex
  straight that way goes to the nearer of the two hexes beside it, swinging back on the next
  step, so holding it keeps a straight course.
- **The map follows** the token when a key would walk it off the screen.

*The players' screen*
- **"Add your character..."** becomes a small round button with the character's picture once
  it is sent. Clicking it opens the same window, to send another. If the GM denies the first
  one, the full button comes back.
- **The right bar** folds with a small arrow button at its edge, and each browser remembers
  it. While it is folded, a dot on the arrow says there are new chat messages.
- **Space** also holds the hover window in the player view window on the GM's PC.
- **The Ping hex button is gone,** from everywhere: the GM pings by holding the right button.
- **Holding the right button** on a hex for half a second pings it, for the GM while hosting and
  for players. The ping comes while the button is still down. A short right-click keeps doing
  what it does today for the GM (menus), and does nothing any more on a player's page. Moving
  the pointer first still pans. Players keep Shift+click as a second way.

*The Communication section*
- **Only the GM's section has the new name:** "Communication" is its header, its window's title
  and its stash button. The players' own "Chat" heading stays.
- **It shows whenever Online Play version 2 is installed,** hosting or not, like the bell.
- **Look here is in it;** the links, Active Players and Stop Hosting stay in the Host Game
  window, which no longer has the chat.
- **Stashing or popping out Hex details leaves Communication** in the right panel with its
  whole height, and the other way round. The panel goes only when both are away.
- **The count of new messages** also shows on its stash button, and on the right panel's arrow
  while the panel is folded.
- **Reading older messages:** a new one no longer pulls the list to the bottom, for the GM and
  for players.

*The Levels and Scales bar*
- **It goes in all three modes,** with its stash button. Levels and Scales in the left panel,
  the keys (`Z`, `X`, `G`, `B`) and Alt+click stay. "Show Other Levels" stays in the View menu
  and on `G`; in Showcase, which has no menus, only `G`.
- **Nothing takes its place** in Annotate and Showcase, as the owner asked: no breadcrumb and no
  new button there. The messages shortcuts show stay as they are.
- **Players keep** their own Level and Scale buttons.

*The parked fixes and extras*
- **Floating panels move apart** when one is shown, dropped or sized: that one slides to the
  nearest free place. The others stay put, and a panel that only grows (the hover window)
  pushes nothing. When there is no free place it stays where it was dropped. Windows such as
  Palettes may still lie over anything.
- **Pop-outs also show in Annotate.** A popped-out Hex details takes the place of Annotate's
  own. In Showcase they stay hidden, except Communication: Showcase is for showing the map.
- **Annotate's toolbar can be stashed** as well as folded.
- **In a narrow window the tool's options get a line of their own** under the tools, instead of
  being cut off. It goes by the window's width alone, so the map never jumps when another tool
  is picked.
- **A tag's icon shows once in a big hex,** on the small hex at its center, not on every small
  hex. Terrain patterns still fill every small hex. Maps made before this look different there.
- **Small hexes show their big hex's field values,** in grey, until they get their own.
  Elevation and Obstructed View? too, so drop shadows and sight on small Scales follow a big
  hex set by hand; a small hex with paint of its own goes by its own tags instead. Fields added
  to one hex only aren't passed down.
- **The Layers section counts** the hexes that have something of their own at the Scale on
  screen.
- **An image layer above a Level covers that Level's terrain patterns.** Its other icons still
  draw over the image.
- **A placeholder template may mix tag categories.** The default template stays as it is.

*Online Play and the bell*
- **The Online menu's order:** Host Game... (once Online Play is installed); a line; Players'
  View..., Player View Window, Lock Player View, Fog of War; a line; Clear Player Layer...; a
  line; Install Online Play... or Update Online Play... and Remove Online Play....
- **Update Online Play...** shows only while the installed module is older than the one this
  Hexplore expects. The start-up question comes once for each new version; either answer is
  remembered. Update and Remove are greyed while hosting. A failed or refused update leaves
  the installed module exactly as it was.
- **The bell's list is a drop-down,** like a menu: it closes on Esc, a click outside or the
  bell; answering an item keeps it open. Its tooltip: "Players waiting to join and characters
  to approve". The number counts join requests plus characters. A join request whose player
  leaves before the GM answers drops off. Chat, pings and players leaving aren't in it.
- **The bell is the module's.** Without the module there is no bell and none of its code.

**Working names:** Online, Fog of War, Fog Tool, Fog Tint, Communication, Clear, Dim, Dark,
Sight range, Reveal along the way, Party token, Controlled by, Move party token here, Active
Players, Update Online Play..., and the start-up question: title "Update Online Play", text "A
newer Online Play is ready (version 2.0). Update it now?", buttons Update and Not now. Where
this file gives no words, pick short plain ones. List every new or moved menu item, window
title, button and message in the hand-off: the owner reviews them all. **No lines of
explanation, hints or captions under controls, anywhere.**

## How you work

**On your own, to the end.** Don't ask questions. Where something isn't covered, make the
sensible choice and write it down for the hand-off. Stop only for what "When to stop" lists.

**Where.** Everything happens in the clone you are in (`C:\Users\jpaul\Documents\hexplore-gemini`)
and on the branch `gemini-stage-17`. You run commands without asking, so this is a promise you
keep: change, move or delete nothing outside that folder, and install nothing outside its
`.venv`. Never start a real tunnel or open a real port to the network on this PC: tests use
stand-ins.

**Git.**
- One commit for each step, named "17.NN <the step's title>", pushed at once to
  `origin gemini-stage-17`.
- Never push to `main`, never merge into it, never force-push, never rewrite pushed commits,
  never delete a branch, never push a tag. A Claude session checks the stage and puts it on
  `main`.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` (set in the clone's
  own config).
- Keep out of commits: `.venv`, `addons/`, test output, browser profiles, `__pycache__`, any
  `cloudflared` program, and changes to `user_data/` (running the app from the clone writes
  there: `git checkout -- user_data` before you commit).

**Each step:**
1. Read its section, and the code it names.
2. Build the engine's half with its tests, then the screen's half with its tests.
3. Open what you built in the headless browser, take a screenshot, and **look at it**: nothing
   cut off, nothing overlapping, readable in a dark and a light theme.
4. Run the whole test suite (below). Fix what this step broke.
5. Add the step's line to `ai-docs/planning/stage-17-progress.md`, commit, push, go on.

**The progress note,** `ai-docs/planning/stage-17-progress.md`, is your memory. Keep it short:
- "Done": one line a step, with its tests' summary line. Leave commit hashes out.
- "Next": the step you are on, and what is half done.
- "For the hand-off": choices the owner would notice, every new word, and every older test
  you changed, as you go.
- "Notes": what you learned that the next steps need (helpers you made, traps).

**Tests.**
- Python: `.venv\Scripts\python -m unittest discover tests` from the top folder. It takes
  about 20 minutes. Send the output to a file outside git and read only the summary and the
  failures, so it doesn't fill your context.
- **Before 17.01,** run the whole suite once and write its summary line in the progress note:
  that is your baseline. On `main` there are 1,154 tests (Claude's check of Stage 16, on
  Linux). A test that already fails in your baseline isn't yours: note it and leave it.
  `Step1514PicturePersonTest` fails now and then on this PC: run it again alone and note it.
- While you build, run only your own test files. Every step ends with nothing failing that
  passed in your baseline.
- The screen's tests start Microsoft Edge or Chrome headless by themselves (`tests/chrome.py`).
- Name your files `tests/test_stage17.py` (the engine), `tests/test_screen_stage17.py` (the
  screen), `tests/test_online_stage17.py` and `tests/test_screen_online_stage17.py` (the
  module); a class per step. Write them like `tests/test_stage16.py`,
  `tests/test_screen_stage16.py` and Stage 16's module tests.
- **Older tests change only where this stage changes what they check:** the words DM and GM,
  a moved menu item's place, the Levels and Scales bar, Approve placing a token, "Who's here",
  and what 17.06 (the toolbar) and 17.16 to 17.19 change.
  Change only that, keep everything else they check, and list each one in the hand-off's
  "Tests changed". A test only about the removed bar goes with it.
- **Test what a person does,** not only that something shows: open the menu and pick each
  item, walk the party token with the keys on a player's page beside the GM's, brush the fog,
  Allow and Approve from the bell, stop hosting, save, restart Hexplore. **Test what a player
  must never get:** read the raw messages and fetch the pictures a player's page receives, and
  check that nothing of a Dark hex, nothing new of a Dim one, and no notification is there.
- Two key tests fail on Linux only (`Step1202RealKeysTest`, Ctrl+Tab, and `Step1202KeysTest`,
  Shift+Tab). They can't be tried on this PC: Claude's check sees to them. Leave them alone.
- A skipped test proves nothing. Never skip, loosen or delete a test to make it pass.

## When to stop

Stop only if: git asks for a sign-in you don't have; the branch `gemini-stage-17` on GitHub
has commits your progress note doesn't know; a step would need deleting or changing something
outside your folder, or a real tunnel or open port; or the same problem has beaten three
different tries and the next steps depend on it. Otherwise work around it, write it down, and
go on.

If you stop, or run out of room or quota, first push what works and bring the progress note up
to date. The owner pastes the same prompt into a new conversation, and it carries on from the
note.

## The rules

`AGENTS.md` (read it now) and `ai-docs/planning/standing-rules.md`, sections 3 and 5 (read
them now). Those sections were written for Claude's own chats: where they talk about pushing
to `main`, briefs or hand-offs, follow this file. The ones that matter most here:

- **The engine has the final say,** and what a person may see is decided in one place
  (`hexmap/visibility.py`'s `Sight`). Fog is part of it: a player's screen is never sent what
  is Dark and told to cover it. The notifications go to the GM's screen only.
- **The module stays apart.** Nothing in `hexmap/` imports `online/hexplore_online/`; Hexplore
  reaches it only through the hooks in `hexmap/addons.py`. Without the module, Hexplore has
  no hosting, no bell and none of the module's code.
- **Colors come from the theme** (the `--hx-...` variables in `hexmap/screen/screen.css`),
  never fixed, in dark and light themes.
- **Words:** no lines of explanation, hints or captions of your own, anywhere. No em dashes,
  and never the words "genuine" or "genuinely", in code comments, docs or new text.
- **Keys:** the only new ones are the Fog Tool's and the party token's (17.10, 17.14), each
  with its Southpaw mirror, both in Edit > Shortcuts.... The moved menu items keep their
  commands' ids, so nothing a user set there is lost.
- **A shortcut says what it did when that can't be seen at once,** in a short message like the
  ones Hexplore has ("Other Levels hidden (Surface). Press again to bring them back."). Each of
  this stage's new shortcuts that can do nothing visible gets one.
- **GM, not DM,** in every new word, comment and name.
- **The engine** uses the standard library only (Pillow optional) and runs on Python 3.9: no
  `match`, no `X | Y` types at run time. **The screen** has no build step. **The module**
  follows the same rules.
- **Speed:** panning, zooming and hovering stay smooth at 2,500 hexes and usable at 10,000
  (standing rules section 3), on the GM's screen with fog on and six players connected.
- **Clear names, comments where the logic isn't obvious, no dead code.**

## What you build on

- **What a person may see:** `hexmap/visibility.py`. `Sight` answers for one person;
  `VisibleDoc` is the active sheet rebuilt from what they may see; `allowed_pictures` says which
  pictures they may fetch. `Sight.hex` is asked in many places in `hexmap/door.py`, and today
  only means "this sheet is open".
- **What a screen is sent:** `Engine._snapshot`, `Engine._update`, `image_entries`, `others`,
  `route_strokes` and `picture` in `hexmap/door.py`; a hex's look in `hexmap/looks.py`; the
  hover window's content in `hexmap/describe.py`. `PLAYER_OPS` lists what a player may ask.
- **Tokens and the player layer:** `hexmap/player_layer.py` (`Token`; `PlayerLayer`, with
  `explored` and `characters` saved and loaded but not used yet), `hexmap/door_tokens.py`,
  `hexmap/screen/tokentool.js`, `hexmap/screen/tokens.js`. The Players' View settings:
  `player_view` in `hexmap/model.py`, `hexmap/door_playerview.py`,
  `hexmap/screen/playerview.js`.
- **The players' two screens:** the player view window (`hexmap/screen/player.js`) and the
  online page (`online/hexplore_online/screen/play.js`). Both use `map.js` and `PlayerHover`
  in `hover.js`. **A trap:** the online page may load only the files listed in
  `PLAYER_SCREEN_FILES` (`online/hexplore_online/players_door.py`). A new file that `map.js`,
  `hover.js` or another listed file imports breaks the page of version 1 of the module, whose
  list can't change: import new files only from `player.js` and version 2's `play.js`.
- **Hold and undo:** `Engine.released_doc` and `_hold_sig` in `hexmap/door.py`; `undo_for` and
  `_apply_player_layer_diff` in `hexmap/model.py`.
- **Holding the hover window:** `hexmap/screen/freeze.js` (`HoverFreeze`, the GM's).
- **Elevation and Obstructed View?:** `Document.elevation(h)` and `Document.obstructed(h)`;
  hex math in `hexmap/hexmath.py`.
- **The menus:** `hexmap/screen/main.js` builds File, Edit, View, Mode and Help with
  `frame.menubar.add(...)`. The items this stage moves are there: Clear Player Layer... in
  File (`file.clear_player_layer`), Players' View... in Edit (`edit.player_view`), Player
  View Window and Lock Player View in View, Install Online Play... and Remove Online Play...
  in Help (shown by `onlineInstalled`). `hexmap/screen/menus.js` has `insertItem`, which the
  add-on loader in `main.js` (`loadAddons`) uses for an add-on's menu items.
- **The module's hooks:** `hexmap/addons.py`: `AddonAPI` (`add_op`, `add_menu`,
  `add_static_dir`, `add_dm_script`), `install_online`, `install_from_bytes`, `remove_online`,
  `install_info`, and `ONLINE_URL`, `ONLINE_SHA256`, `ONLINE_SIZE`. The module's `register`
  is in `online/hexplore_online/__init__.py` (today `api.add_menu("File", "Host Game...",
  after="Clear Player Layer...")`, and `VERSION = "1.0"`).
- **Installing from the Help menu:** `hexmap/screen/help.js` (`installOnline`,
  `removeOnline`): the model for Update Online Play....
- **Hosting:** `online/hexplore_online/hosting.py` (`HostManager`: the waiting joins,
  `pending_chars`, `approve_character` and where it places a character, `dm_notices`, `stop`).
  **The Host Game window:** `online/hexplore_online/screen/host_ui.js` (its Players section
  with join requests and character requests, `syncState`, the notices to the status bar).
- **The toolbar:** `hexmap/screen/frame.js`: the right end is Undo, Redo, Clear paint, a
  divider, Hold and Release (`applyHold`).
- **Interface icons:** `assets/ui-icons/` (read its `README.md`): `svg/<id>.svg`,
  `icons.json`, and PNGs at six scales made by `dev-tools/build_ui_icons.py`;
  `uiIcon(id)` in `hexmap/screen/uiicons.js`.
- **Settings:** find how Stage 16 keeps a setting of its own (the player view's lock, say)
  and keep the start-up question's answer the same way.
- **The module's file:** `dev-tools/build_online.py` builds `dist/hexplore-online.zip`, the
  same bytes every time; its SHA-256 and size go in `hexmap/addons.py`. **The real version 1
  file** is `git show online-v1:dist/hexplore-online.zip` (SHA-256 `5bf37278...`, the value
  in `hexmap/addons.py` on `main` today).

---

## The steps

| Step | What it builds |
|---|---|
| 17.01 | GM, not DM |
| 17.02 | The Levels and Scales bar goes |
| 17.03 | The Online menu |
| 17.04 | Online Play's version, and updating it |
| 17.05 | The module, version 2: Host Game... in Online, the notifications, characters off the map |
| 17.06 | The bell |
| 17.07 | The GM's Communication section |
| 17.08 | The Starter Map and the fresh-install setup |
| 17.09 | The players' screen |
| 17.10 | The party token: who controls it, and moving it with the keys |
| 17.11 | Fog in the engine: sight, the three states, memory, saving |
| 17.12 | Players are sent only what the fog lets them see |
| 17.13 | Image layers under fog |
| 17.14 | Fog on the screen: the players' look, the GM's tint, the Fog Tool |
| 17.15 | A whole evening with fog: Hold, undo, hosting |
| 17.16 | Parked fixes: the floating panels |
| 17.17 | Parked fixes: what small hexes take from their big hex |
| 17.18 | Parked fixes: patterns under images, and a tag's first use |
| 17.19 | Placeholder names from several tag categories |
| 17.20 | Speed, the module's file, the README, the hand-off |

The order is chosen so that the words and menus everything else uses come first, and fog, the
largest part, gets steps of its own once the party token works. **Fog can't be turned on by a
person until 17.14,** so no step before it leaves a half-safe fog on the map.

**17.16 to 17.19 are extras.** The app is whole without them. If one of them beats three
different tries, take its changes out again, write it down for the hand-off, and go on to the
next; 17.20 is always done.

### 17.01 GM, not DM

- Every "DM" a person can read, meaning dungeon master, becomes "GM": both players' screens,
  Host Game, the chat's sender, "Whisper to", messages, tooltips, errors, and `README.md`. The
  module's own texts too.
- Code comments and docstrings in `hexmap/`, `online/` and `dev-tools/` say GM as well.
- **Names inside the code may stay** where changing them would break something: `THE_DM`, the
  role `"dm"`, the add-on hooks (`add_dm_script`, `dm_snapshot`, `dm_update`), which version 1
  of the module calls. New code is named for the GM.
- **Saved maps hold chat lines from "DM".** They show as "GM" on every screen, whispers
  included, and a map saved before this stage opens without a change to anything else.
- No player can be named "GM", "DM", "Everyone" or "all". A map that already has a player
  named "GM" must still open: decide what happens to that player, and say so in the hand-off.
- Leave history alone: old briefs, notes and hand-offs in `ai-docs/`.
- Tests: no "DM" as a word in any text the screens show (search the source's strings, and read
  the pages with the windows open); an old map's chat; the refused names.

### 17.02 The Levels and Scales bar goes

- Remove the floating **Levels and Scales** bar in Paint, Annotate and Showcase, its stash
  button, and its code, styles and saved settings (`levelFloat`, `refreshLevels`, `levelsRow`
  in `hexmap/screen/frame.js`; the keys `levels` in the settings' `floating` and `stashed`). A
  settings file that still has them opens without a trace of the bar, no empty stash button.
- The Levels and Scales sections in the left panel, the keys and Alt+click stay as they are.
- **Put nothing in its place:** the breadcrumb over the map (`refreshCrumbs`) stays Paint's only,
  and no new button or label comes.
- **The messages shortcuts show stay,** word for word, in every mode: "Other Levels hidden
  (Surface). Press again to bring them back." and the rest (`_note` in `hexmap/door.py`; the
  status bar in Paint, `showToast` in Annotate and Showcase). The owner likes them.
- **Show Other Levels** stays in the View menu and on `G`, in every mode it works in today.
- The players' own Level and Scale buttons (`renderSheetBar` in `play.js`) stay.
- Tests: no bar and no stash button in each mode, also with old settings that had it stashed
  or floating; Levels and Scales changed by the panel and the keys in each mode; `G`'s and
  the Level keys' messages in each mode, as before.

### 17.03 The Online menu

- A new top menu **Online**, between Mode and Help, built in Hexplore itself, in this order:
  Host Game... (the module's, when it is installed); a line; Players' View..., Player View
  Window, Lock Player View; a line; Clear Player Layer...; a line; Install Online Play... or
  Remove Online Play..., whichever applies. Update Online Play... joins in 17.04 and Fog of War
  in 17.14. Never two lines together, and no line at the top or bottom: without the module,
  Online starts with Players' View....
- These items leave File, Edit, View and Help, with nothing else changed: the same commands
  and ids, the same ticks, the same windows, and the same greying outside Paint as today.
- **Hexplore puts an add-on's Host Game... at the top of Online,** whatever menu the add-on
  names, so version 1 of the module, which asks for File, shows it there too.
- The menu bar is File, Edit, View, Mode, Online, Help in Paint and Annotate; Showcase has no
  menu bar, as today. Online opens and moves with the keys and the pointer as the other menus
  do.
- Tests: the menu bar's order; each item in Online and gone from its old menu; each one works
  from Online (opens its window, toggles its tick, clears the player layer after asking); the
  greying in Annotate; Online with no module, with version 1 installed (Host Game... at the
  top), and, from 17.05, with version 2.

### 17.04 Online Play's version, and updating it

- `hexmap/addons.py` says which version of the module this Hexplore expects
  (`ONLINE_VERSION = "2.0"`), beside `ONLINE_URL`, which now points to
  `https://raw.githubusercontent.com/jpaulo2004/Hexplore/online-v2/dist/hexplore-online.zip`,
  `ONLINE_SHA256` and `ONLINE_SIZE`. Hexplore knows which version is installed from the
  loaded module's `VERSION` (a module without one counts as "1.0").
- **Online > Update Online Play...** shows just above Remove Online Play... while the installed
  module is older than `ONLINE_VERSION`. It asks first (OK/Cancel, with the download's size),
  downloads from `ONLINE_URL` (or `HEXPLORE_ONLINE_FROM` in tests), checks the SHA-256 exactly
  as installing does, and only then replaces `addons/hexplore_online/`: unpack into a new
  folder beside it, then swap the two, so a failed download, a wrong file or a full disk
  leaves the installed module as it was and says why. Then it asks to restart Hexplore, as
  installing does.
- **Asked once at start-up:** when Hexplore starts with an older module installed, it asks
  "Update Online Play" / "A newer Online Play is ready (version 2.0). Update it now?" with
  Update and Not now, once for each expected version. Update does what the menu item does.
  Either answer is remembered in the settings, so it never asks again about that version.
- Update Online Play... and Remove Online Play... are greyed while hosting.
- Keep a copy of the real version 1 file for the tests (`tests/data/hexplore-online-v1.zip`,
  or beside the other test data if there is a place for it).
- Tests: with version 1 installed, Update shows and Install doesn't; updating from a version 2
  file (`HEXPLORE_ONLINE_FROM`) installs version 2, with nothing of version 1 left; a wrong
  file is refused and version 1 still loads; the start-up question is asked once, not again
  after a restart, and again when the expected version is newer; Update and Remove greyed
  while hosting; a fresh install gets version 2; version 1's players' page still loads and
  plays with this Hexplore (repeat this one in 17.20).

### 17.05 The module, version 2

- In `online/hexplore_online/`: `VERSION = "2.0"`, and Host Game... asks for the Online menu.
- **The notifications,** in `HostManager`: every join request and every character request
  of this hosting session, with when it came, who sent it, the character's name and picture,
  and what became of it: waiting, Allowed, Denied (a join), Approved, Denied (a character). A
  join request whose player leaves before the GM answers drops off the list.
- The GM's screen gets them, newest first, with the host state it already receives, so the
  Host Game window and the bell always agree: answering in one shows in the other at once.
- They clear when hosting stops, and are never saved: not in the map, not on the player layer.
- Players never receive any of it (check the raw messages of two players' pages).
- Allow, Deny, Approve and Deny still go through the requests the Host Game window uses today,
  with the same checks.
- **Characters stay off the map.** Approve no longer places a token: it keeps the character
  (name and picture) for that player in the player layer's `characters`, saved with the map,
  one to a player; approving another replaces it. Dragging a character onto a hex goes, with
  its code. Tokens already on a map from Stage 16 stay as they are. Renaming a player keeps
  their character; removing them removes it.
- Tests: a join waiting, then Allowed; one Denied; one whose player leaves; a character
  Approved (kept, saved and loaded, no token made) and one Denied; one approved over another;
  the order; cleared when hosting stops; the notifications not in a saved map and not in a
  player's messages.

### 17.06 The bell

- **The toolbar needs more room first** (`hexmap/screen/frame.js`), for the bell now and the Fog
  Tool later. Measured in Chrome on `main`: at 1,280 px the Route Tool shows two styles, the
  Swatch Tool four swatches, and Erase's "Make inherited icons permanent?" is cut off, as it
  still is at 1,600. Under a certain window width the tool's options (`frame.options`) go on a
  second line under the tools, for every tool alike, Select too, so picking another tool never
  moves the map. Choose the width by measuring with Undo, Redo, Clear paint, Hold, Release, the
  bell and a Fog button all there. Erase's box shows its whole name at every width from 1,100
  px; its keys line gives way first, as today. Annotate's toolbar isn't touched. Test 1,100,
  1,280, 1,366, 1,600 and 1,920 px: nothing cut off, and the map's place the same for every tool.
- **A hook in Hexplore:** an add-on's GM script can put one control on the toolbar just right
  of Hold and Release. Without an add-on that uses it, nothing is there and the toolbar looks
  as today. Every toolbar row still fits at 1,100 px wide (Stage 16's check had to fix this).
- **The bell,** put there by the module's GM script whenever version 2 is installed, hosting
  or not, wherever Hold shows. A new interface icon `bell` in `assets/ui-icons/`, drawn plain
  like the others (its SVG at its size, a second look under the pointer if the toolbar's
  other icon buttons have one, its PNGs made by `dev-tools/build_ui_icons.py`, its size in
  `icons.json`). Tooltip: "Players waiting to join and characters to approve".
- **The number:** how many items wait (join requests plus characters), on the bell's corner,
  in the theme's colors; no number at zero.
- **The list:** clicking the bell drops it open under the bell, kept inside the window.
  - Waiting items first, newest on top: "<name> wants to join", with Allow and Deny;
    "<player> made a character: <name>", with its picture as the Host Game window shows it,
    Approve and Deny, which do what Host Game's do.
  - Under a line, this session's earlier items, greyed, newest on top, each with what was
    done: Allowed, Denied, Approved.
  - With nothing at all: "Nothing waiting."
  - It closes on Esc, a click outside or the bell. Answering an item keeps it open, and the
    item moves down to the earlier ones.
  - A long name is cut short with an ellipsis, and its tooltip gives it whole.
- The status bar notes stay as they are.
- Tests: no bell without the module or with version 1; the bell with version 2, hosting or
  not; the number following joins and characters as they come and are answered; Allow from
  the bell lets a player's page in; Deny; Approve; the bell and the Host Game window agreeing
  both ways; the earlier items after answering, and gone after Stop Hosting; Esc and a click
  outside closing it; dark and light screenshots; nothing of it in a player's messages.

### 17.07 The GM's Communication section

- **The approved mockup:** `ai-docs/mockups/stage-17/chat-panel.png` (the whole window) and
  `chat-panel-states.png` (hosting, folded, not hosting, a light theme). Match it as standing
  rules section 3 says, with a difference image. **Differs from the mockup:** the section is
  called "COMMUNICATION", not "CHAT" (the owner's pick, after the picture); the Levels and
  Scales bar is gone; the Ping hex button is gone ("remove ping hex as an option"); and the
  menu bar has Online. The messages in it are made up.
- **Where:** a section "COMMUNICATION" at the bottom of the right panel, under Hex details, put
  there by the module through one hook in Hexplore (a section in the right panel). Without the
  module, or with version 1, the right panel is as today.
- **Hosting:** Look here, the messages, "Whisper to", the message box and Send, all doing what
  they do in the Host Game window today. They leave that window, with their code.
- **The Ping hex button goes,** with its code (`pingArmed` in `host_ui.js`). Holding the right
  button (17.09) is the GM's way to ping: build that hold here, for the GM, so that there is
  always one.
- **Not hosting:** only a **Host Game...** button, which opens the window. When hosting starts
  the section changes at once, showing the chat of earlier evenings saved in the map.
- **Its header** is like Hex details': a click folds it to one line at the panel's bottom; the
  pop-out button puts it in a window of its own, floating or separate, as Hex details' does
  (`popouts`), and the stash button stashes it. The owner likes both. All of it is remembered
  between sessions, and popped out, it also works in Annotate and Showcase. (The other
  pop-outs follow in Annotate in 17.16; Showcase hides them.)
- **New messages while it can't be read** (folded, stashed, or the right panel folded) are
  counted in a round badge, as in the mockup. Opening it clears the count. The GM's own lines
  don't count.
- **The line between Hex details and Communication can be dragged,** and its place is kept.
  Both keep a smallest height at which every control can be reached, and Hex details scrolls as
  today. To start with, the split is the mockup's.
- **Scrolling:** a new message scrolls to the bottom only when the list was already there, or
  when it is the reader's own. Players' chat gets the same. Typed text and the "Whisper to"
  choice survive every update: today the list is built again at each change.
- `rightShown`, `showRight` and `placeRight` in `hexmap/screen/frame.js`, and View > Right
  Panel, take the panel to be Hex details' alone: they now go by both.
- Tests: chat both ways with a player's page, whispers too; each state in the mockup; the count
  while folded, stashed and with the panel folded; popped out, closed and brought back;
  everything kept after a restart; Hex details stashed with Communication left, and the
  reverse; dragging the line at a small window height; scrolling with new messages coming; Look
  here; no Ping hex button anywhere, and the GM's hold pinging; no section without the module
  or with version 1; dark and light.

### 17.08 The Starter Map and the fresh-install setup

- **The map:** `maps/Starter Map.hexmap` is in the repo exactly as the owner made it. Don't
  change it, re-save it or tidy it. Fog is off in it.
- **The first start:** the first time Hexplore starts in a folder, it opens a copy of
  `maps/Starter Map.hexmap` as an untitled map: Save asks for a name, and the file in `maps/`
  never changes. Then it records in the settings that the first start has happened, so every
  later start is as today, a new empty map. A map file given at the first start (dropped on
  the launcher, or `py main.py <file>`) opens that file instead, as today, and counts as the
  first start.
- **What counts as a folder's first start:** the repo ships `user_data/settings.json`, so the
  file being there can't be the sign. A setting it doesn't have (`first_start_done`, say) is.
  A folder that has started before (an owner's own, with that setting missing because it
  predates this stage) must not get the Starter Map. The shipped file already holds a
  `window_size` from the old screen, so that key can't tell the two apart: find one that only a
  started Hexplore writes (`screen_window_size`, say; check it), and write the reason in a
  comment.
- **The panels on a fresh install, as the owner's picture**
  `ai-docs/mockups/stage-17/fresh-install-layout.png` (taken with the left panel opened; the
  owner: "(left panel should still be minimized on start up)"): the left panel starts
  minimized; opened, its sections are folded, in the picture's order, with the stashed
  sections' buttons along its top as in the picture; the hover window floats at the top left
  of the map, showing "Hover over a hex". Set this in what a fresh install starts with (the
  repo's `user_data/settings.json`, and the code's defaults where a key is missing). A folder
  that has started before keeps its own layout.
- **Check it against the picture** as standing rules section 3 ("Mockups and the user's
  pictures") says: your build at the picture's size with the left panel opened, a difference
  image, and every spot that still differs listed under Choices you might notice. The Levels
  and Scales button is gone on purpose.
- **The tests** that use the owner's map (`HEXPLORE_STARTER_MAP`) use `maps/Starter
  Map.hexmap` when the variable isn't set, so they run everywhere now.
- **The README:** getting started says the Starter Map opens the first time.
- Tests: a fresh folder (the repo's `user_data/` copied) opens the Starter Map untitled, with
  the left panel minimized and the panels as the picture; Save asks for a name and leaves
  `maps/` unchanged; the second start opens a new empty map; a file given at the first start
  opens that file; a settings file from a folder that has started before starts as it did.

### 17.09 The players' screen

- **"Who's here" says "Active Players".** So does the Host Game window's Players section. The
  GM is in the list as today. A player with an approved character shows its picture and name
  beside their own name, on every screen that has the list.
- **"Add your character..."** as Choices made for the owner says: once sent, a small round
  button with the character's picture, tooltip "Change your character". It opens the same
  window. After a page reload the approved character is still on the button. When the GM denies
  a first character, the full button comes back; when they deny a change, the approved one
  shows again.
- **The right bar folds** (Active Players and Chat): a small arrow button at its edge, beside
  the map, in the way the GM's side panels fold. Folded, the map takes its room, and nothing of
  the bar shows but the arrow. Kept in the browser's `localStorage` (a browser that refuses it
  just doesn't remember). A dot on the arrow when chat came in while it was folded.
- **Space holds the hover window,** on the online page and in the player view window: while it
  is held, the hover window and the hover outline stay on their hex, the folds in the window
  can be clicked, and letting go shows the hex under the pointer at once. Losing the window's
  focus lets go too. In the chat and any other text box Space types a space. A focused button
  isn't pressed by it. The GM's key for this can be changed; the players' is always Space.
- **Holding the right button pings** (the GM's half is there from 17.07). Today `map.js` starts
  a pan on a right press and calls `onRightClick` when it is let go within 4 px; `play.js`
  pings from that. Add a hold to `map.js` as one more optional callback: down for 500 ms with
  no more than 4 px of movement pings that hex once (`online.ping`), ends the pan, and letting
  go then does nothing. For the GM this works in every mode and with every tool, over tokens
  and routes too, only while hosting; not hosting, a long press is a right-click as today. On a
  player's page a short right-click no longer pings. The GM sees their own ping, as players see
  theirs.
- Tests, with real key and pointer events: a hold, a short right-click and a right-drag on both
  sides, the token's menu still opening on a short one; each of the others on `/play`, Space in
  the player view window too; the chat's space; the folded bar after a reload; the character
  button sent, approved, denied and after a reload; a narrow window (800 px) with nothing cut
  off.

### 17.10 The party token

- **The party token** is one token marked so (saved with the token; an older Hexplore keeps the
  mark). At most one to a map: marking another moves the mark. The mark is in the token's window
  as the tick box "Party token" (ticked to start with when the map has none) and in its
  right-click menu. Marking it empties "Everyone" and its Owners, so only the GM controls it
  until they pick someone. It is one undo step. Maps from Stage 16 open with no party token.
- **Who controls it** is its Owners, one thing in three places that always agree:
  - a **token button** beside each player's name in the GM's Active Players (Host Game
    window), lit when that player has control. Click to give it, click again to take it back.
    Greyed when the map has no party token. Tooltip: "Give <name> the party token" or "Take the
    party token back from <name>".
  - **Controlled by** in the party token's right-click menu, with a tick for each name on the
    Players' View list. It works without hosting.
  - the Owners in the token's window, as today.
  - Players see a small token mark beside the names of those in control. A player given control
    gets the note "You control the party token."
- **The keys** (Choices made for the owner has which keys, where). They move the party token one
  hex at a time through `token.move`, with its checks. For the GM they are commands in Edit >
  Shortcuts... in a group of their own, the letters scoped to the Token Tool
  (`shortcuts.TOOL_OF`).
  - **Directions:** with pointy tops, left and right are straight, and up and down go to one of
    the two hexes above or below; with flat tops, up and down are straight, and left and right
    go to one of two. Two keys pressed together (within about 60 ms) go diagonally.
  - **Held keys** repeat about five steps a second, never sending the next step before the
    engine answered the last. A step off the grid does nothing. Letting go stops at once.
  - Each step is one landing. The GM's steps from one hold of a key are one undo step.
  - Keys do nothing in a text box, a window that has the keyboard, or a list that uses the
    arrows; on a player's page nothing without control of the token.
  - Off the screen's edge, the map pans to follow. If the token is on another Level or Scale
    than the one shown, the first press shows that one, if it is open to them, and moves nothing.
  - A press that can't move anything says why: "This map has no party token.", or, to a player
    without control, "The GM hasn't given you the party token."
- **"Move party token here"**: with the Token Tool, right-click a hex without a token. It takes
  the party token there from wherever it is, another Level or Scale included, in one undo step,
  and takes along the players who were looking at the place it left. Players can't ask for it.
- Tests: the mark moving, saved and loaded; control given, shared and taken back from each
  place, agreeing in all three and on two players' pages; a player without control refused by
  the engine, not only by the page; each direction on both kinds of grid, straight courses, two
  keys together, holding, the edge of the grid; `W` still the Route Tool outside the Token Tool;
  typing `wasd` in the chat; the undo of one hold; moving to another Level.

### 17.11 Fog in the engine

A new module, `hexmap/fog.py`: plain Python, no screen. Nothing shows yet.

- **Settings on the map,** in `player_view`: fog on or off (off), the sight range (2; 1 to 20),
  reveal along the way (off). Changing them is an undo step, as the other Players' View
  settings.
- **Sight,** the equations the owner approved (`ai-docs/planning/stage-9-future-list.md`, 10b),
  worked out on the **true map**, whether or not the players know what is there:
  - `e(x)`: the hex's Elevation (0 when none). `c(x)`: 1 when its Obstructed View? is Yes, else
    0. `B`: the sight range.
  - `h(x) = e(x) + c(x)`, its height for the range. `s(x) = e(x) + c(x) / 2`, its height on a
    sight line.
  - `v`: the token's hex. `t`: the hex looked at, `n` hexes away. `m1 ... m(n-1)`: the hexes on
    the straight line between.
  - **Range:** `R = 1` when `c(v) = 1`. Otherwise `R = B + bonus`, where `bonus = e(v) - e(t)`
    when `e(t) < e(v)` and every `h(mi) < e(v)`, else 0.
  - **Blocked** when some `mi` has `s(mi) > e(v)` and `s(mi) > e(v) + (s(t) - e(v)) * i / n`.
  - **Seen** when `n <= R` and nothing blocks. The token's own hex and its neighbors are always
    seen. Where the line runs exactly between two hexes, check it on both sides: seen if either
    side is clear.
  - The table below is the test: a straight row, the token on the first hex, `B = 2`, meadow
    and cavern 0, forest 0 and Obstructed, hills 1, mountain 2, high peaks 3, chasm -1, solid
    rock 3 and Obstructed.

| The row | The five hexes ahead |
|---|---|
| Open meadow: meadow, meadow, meadow, meadow, meadow, meadow | seen, seen, out, out, out |
| Inside a forest: forest, forest, forest, forest, forest, forest | seen, out, out, out, out |
| Forest in the way: meadow, forest, meadow, meadow, meadow, meadow | seen, hidden, out, out, out |
| Whole forest ahead: meadow, forest, forest, forest, forest, forest | seen, hidden, out, out, out |
| Hill behind a forest: meadow, forest, hills, meadow, meadow, meadow | seen, seen, out, out, out |
| Forest behind a hill: meadow, hills, forest, meadow, meadow, meadow | seen, hidden, out, out, out |
| Hill in the way: meadow, hills, meadow, meadow, meadow, meadow | seen, hidden, out, out, out |
| Mountain behind a hill: meadow, hills, mountain, meadow, meadow, meadow | seen, seen, out, out, out |
| Mountain behind a forest: meadow, forest, mountain, meadow, meadow, meadow | seen, seen, out, out, out |
| Hill behind a hill: meadow, hills, hills, meadow, meadow, meadow | seen, hidden, out, out, out |
| On the hills, open land: hills, meadow, meadow, meadow, meadow, meadow | seen, seen, seen, out, out |
| On the hills, forest in front: hills, forest, meadow, meadow, meadow, meadow | seen, seen, out, out, out |
| In hill country: hills, hills, hills, hills, hills, hills | seen, seen, out, out, out |
| Mountain at the range's edge: mountain, meadow, meadow, meadow, meadow, meadow | seen, seen, seen, seen, out |
| Mountain, forest below: mountain, forest, forest, meadow, meadow, meadow | seen, seen, seen, seen, out |
| Middle of a mountain range: mountain, mountain, mountain, mountain, mountain, mountain | seen, seen, out, out, out |
| One hex in from the edge: mountain, mountain, meadow, meadow, meadow, meadow | seen, seen, out, out, out |
| High peaks over a range: high peaks, mountain, mountain, mountain, mountain, mountain | seen, seen, seen, out, out |
| Down in a chasm: chasm, meadow, meadow, meadow, meadow, meadow | seen, hidden, out, out, out |
| Solid rock in a cavern: cavern, cavern, solid rock, cavern, cavern, cavern | seen, seen, out, out, out |

  With `B = 3`: meadow, forest, hills, then meadows gives seen, seen, hidden, out, out; meadow,
  forest, meadow, hills, then meadows gives seen, hidden, hidden, out, out.
- **The state of each hex,** for each Level and Scale: **in sight** (worked out from the party
  token), **Clear by brush**, **Dim**, or **Dark** (nothing stored). Players see Clear when it
  is in sight or Clear by brush.
  - The token **lands** when it is placed, moved, marked, or when fog is turned on: sight is
    worked out from where it stands. What it no longer sees goes Dim. With **Reveal along the
    way**, everything seen from each hex of the straight line is explored too.
  - What it saw from the hex it left counts as explored, so both ends are revealed.
  - Sight is worked out again when the map under it changes (the GM raises a mountain), when
    the range changes, and when the token is edited; that isn't a landing.
  - **A brushed hex keeps its brush until the next landing** where the token sees it. After
    that landing a hex brushed Dark or Dim is in sight like any other. Clear by brush stays
    until brushed again.
  - A hidden party token still sees.
- **Memory: Dim shows what the players last saw.** While a hex is Clear for players, its memory
  is what they see now. When it stops being Clear, the memory stays. Keep what they would see
  after all hiding is done: the hex's look (paint, icons, pattern, portal markers, shadows, and
  what shows from Levels below), its hover content, every section of it, and which routes
  crossed it, as they ran. Later:
  - a kind the GM hides from players (Players' View...), or a hover section they turn off,
    goes from Dim hexes too;
  - the theme's own colors and turning shading off apply to Dim hexes;
  - when the hex itself is deleted, so is its memory. When the grid changes its orientation, or
    a Scale its shape, hexes keep their state and Dim ones remember the map as it is then.
- **Saved** on the player layer (`explored`), with the map. The map file stays version 2, and an
  older Hexplore keeps what it doesn't know. Many hexes look the same: store each distinct look
  once and refer to it. A fully explored 10,000-hex map shouldn't take much longer to save.
- **Undo:** a brush stroke is one step. The GM's move of the token and what it revealed are one
  step, and undoing it takes both back. A player's move is not the GM's to undo, as today.
  `PlayerLayer.copy()` copies everything today, at every token move: with `explored` full that
  is too slow, so keep changes, not whole copies.
- **Clear Player Layer...** empties `explored`, and its question says so.
- Tests: the table and both `B = 3` rows, in all six directions; a line between two hexes; the
  states through placing, moving, brushing and moving again; a beacon staying Clear; along the
  way on and off; memory unchanged after the GM paints, renames, stamps, erases, draws or
  deletes a route on a Dim hex, and renewed when it is seen again; saved, loaded, and each undo;
  a map from Stage 16 opening with fog off and nothing else changed.

### 17.12 Players are sent only what the fog lets them see

**The most important step.** The engine never sends a player's screen what is Dark, nor
anything new about what is Dim. Covering it on the screen isn't enough: a player can read
their page's messages. Decide it in `hexmap/visibility.py`, in one place, and build what is sent
from it.

- **Two questions, not one.** `Sight.hex` today means "a hex of a sheet they may open". Fog adds
  "what of it they may know": Clear, Dim or Dark. A Dark hex is still a hex they may move the
  token to, ping, or ask the hover of. Go through every place that asks `Sight.hex` and choose.
- **Every way out, checked one by one:**
  - the snapshot and every change message: looks, fills, icons, their tables;
  - **a change on a Dark hex sends nothing at all** to players, not even an empty message, and
    a change on a Dim one neither;
  - the hover window: "Unexplored" and nothing else for Dark; the memory for Dim;
  - routes: cut to the hexes seen, in the engine. No point of a stroke, no box and no id of a
    route that only runs through the Dark. A route on Dim hexes as remembered, also when the GM
    has moved or deleted it since;
  - routes and portals of other Levels (`others`), the air that looks down on them, and the
    hexes around the one dived into (`focus`);
  - portals: a portal on a hex seen shows, but the name of its far hex only when that hex is
    seen too, else "Unexplored". Going through still works as today;
  - shadows: worked out from the hexes seen;
  - tokens: other tokens on Clear hexes only, with their names and pictures; the party token and
    tokens the player may move always;
  - pictures: `allowed_pictures` from Clear hexes and Dim memories only;
  - the map's counts, titles and errors: nothing in them that tells what is Dark. A refused
    request about a Dark hex reads the same whatever is on it.
- **The GM's screen** gets everything, plus each hex's state, for the tint.
- **The player view window** shares the players' sight, so it gets the same.
- **With fog off** players get exactly what they got before this step, at the same speed.
- Tests: a map with something of every kind on Dark hexes, each with a name found nowhere else.
  Read every raw message and try every picture on a player's connection, through a walk across
  the map: none of those names, colors, ids or pictures appears before its hex is seen. The
  same for changes on Dim hexes. Then the two players' pages for real, side by side.

### 17.13 Image layers under fog

- An image layer is one picture under or over the whole map, so sending it would show a player
  everything. While fog is on, players get it **cut into pieces**: each piece covers a block of
  hexes, with every Dark hex in it transparent, made by the engine with Pillow, kept in a
  cache, and made again when a hex in its block opens. Choose the block's size by measuring.
- The whole picture's name isn't in `allowed_pictures` while fog is on, and a piece's address
  can't be guessed or asked for before it is allowed.
- Dim hexes show the image as it is now. The turning, crop, opacity and order of the layer stay
  right, on every Scale it shows on.
- Without Pillow, image layers aren't sent to players while fog is on. With fog off nothing
  changes.
- Tests: a picture of colored squares, one to a hex: a player's pieces show only the colors of
  the hexes seen, after a walk and after brushing Dark; the whole picture refused; a turned and
  cropped layer lines up with the GM's; without Pillow, nothing.

### 17.14 Fog on the screen

- **Players** (the player view window and the online page): **Dark** hexes are one solid,
  unbroken color with no borders, labels or icons, clearly different from an empty hex and from
  the outside of the map. **Dim** hexes are their remembered look, darker and paler, easy to
  tell from Clear at a glance and still readable. **Clear** hexes are as today. A hex that opens
  or closes changes at once, with no flash of what was under it. Routes, icons that reach over a
  hex's edge, and image layers never paint over a Dark hex.
- **The GM** sees the whole map with a light tint: one over Dim, a stronger one over Dark, in
  Paint and Annotate, while fog is on. Colors stay easy to tell apart under it. **View > Fog
  Tint** turns it off and on, kept in the settings.
- The fog's colors are theme variables (`--hx-fog-...`), right in every built-in theme.
- **Online > Fog of War,** a tick, under Lock Player View, with the same greying as Players'
  View.... Its settings in **Players' View...**, a section "Fog of War": "Sight range" and
  "Reveal along the way", greyed while fog is off.
- **Version 1 of the module can't show fog.** With version 1 installed, turning fog on while
  hosting, or hosting a map with fog on, is refused with "This map has fog. Update Online Play
  to host it."
- **The Fog Tool:** "Fog" on the toolbar after Tokens, only while fog is on; `T`, Southpaw `Y`;
  in Paint and Annotate, as the Token Tool. Its row: Clear, Dim, Dark, one picked, and
  remembered while Hexplore runs. Click or drag brushes, one undo step a stroke; Shift+click
  fills the connected hexes in the same state; right-drag pans; the hover outline shows the
  picked state. When fog is turned off with the tool picked, Select is picked. An icon like the
  other tools'. Every toolbar row still fits at 1,100 px with Fog, Hold, Release and the bell.
- The GM's hover window and Hex details say nothing about fog.
- Export Image... is the GM's: no fog and no tint in it, as today.
- Tests: each brush with a player's page beside the GM's; Shift+click; undo and redo; the tool
  coming and going with fog; keys in both layouts; the settings; version 1's refusal; dark and
  light screenshots of all three states on the players' page and the GM's screen, with routes,
  icons, an image layer and a Level below.

### 17.15 A whole evening with fog

- **Hold:** players keep seeing the released map. The GM's brush strokes and token moves wait
  for Release, as map changes do. A player's move during Hold shows at once, and its sight and
  memory come from the released map. At Release, what the players explored meanwhile stays
  explored, and sight is worked out again on the map as it is now.
- **Autosave while hosting** keeps what was explored. Stopping, saving, and opening the map the
  next evening brings back every state and memory.
- **A player who comes back,** or joins late, gets what the party has explored so far.
- **Several players at once:** two in control pressing keys together never leaves screens
  disagreeing.
- **"Look here"** and pings on Dark hexes work and tell nothing of what is there.
- **The test that matters most:** one long browser test, a GM and two players' pages, from
  turning fog on and giving control through walking by keys, a beacon, a village burned on a Dim
  hex and found again, Hold and Release, an undo, a second Level, stopping, saving, reopening
  and hosting again, reading the players' raw messages all the way. Then fix what it finds.
- **Build the module's file here too,** as 17.20 says, so that everything about playing works
  end to end before the extras. Build it again whenever a later step changes the module.

### 17.16 Parked fixes: the floating panels

- **Floating panels keep apart** (`Floater` in `hexmap/screen/floating.js`): pop-outs, the hover
  window, Annotate's toolbar and its Hex details, Showcase's card, Find, the Stashed tray. When
  one is shown, dropped or sized over another, it moves to the nearest place inside the map
  where it covers none, by the shortest way; without such a place it stays. Only that one moves.
  A panel whose content grows moves nothing. After the map's area changes size, panels that now
  overlap are placed apart again, but the places kept in the settings are the person's own, so a
  bigger window puts them back. Windows (`inApp`: Palettes, Rules and so on) take no part.
- **Annotate's toolbar can be stashed** (`hexmap/screen/annotate.js`, `onStash: false` today): a
  stash button beside its fold button, its own button in the Stashed tray, in Annotate only,
  remembered. While it is stashed the tools' keys still work.
- **Pop-outs show in Annotate** (`PopOut.shouldShow` in `hexmap/screen/popout.js` is Paint only
  today), floating or as a separate window, and work there; what Annotate doesn't allow is
  greyed or refused as it is elsewhere in Annotate. Going from Paint to Annotate and back
  neither closes nor moves a separate window. A popped-out Hex details takes the place of
  Annotate's own panel, and the toolbar's Details button shows and hides it. Showcase hides
  them, as today, except Communication (17.07).
- Tests, with real drags: a panel dropped on another ends beside it; one shown over another; no
  free place; a small window made big again; stashing Annotate's toolbar, across a restart; each
  kind of pop-out through Paint, Annotate, Showcase and back, Communication too.

### 17.17 Parked fixes: what small hexes take from their big hex

Below the top Scale, a hex with no tags or paint of its own shows its big hex's
(`Document._inherited` in `hexmap/model.py`). `VisibleDoc` in `hexmap/visibility.py` does the same
work for players: change both, and keep them the same.

- **A tag's icon shows once.** Today every small hex under a big hex tagged "village" shows the
  village icon. From now on a small hex picks its tag icon from the tags it has of its own (by
  hand, by its own swatch, an icon, a route or a rule); only the small hex at the big hex's
  center (`centre_of`) picks from the inherited ones as well. Scale inside Scale works the same
  way: one icon, at the center of the center. **Patterns** (`tag_pattern_info`) still show on
  every small hex. `inherited_icons` is the one place to decide it: the map, Hex details' Icons
  section, the hover window, the icon editor, Erase and export all read it.
- **Field values come down.** A field that applies to a small hex and has no value there shows
  the big hex's, or the nearest one's going up; a shared hex (7.21) only when all its big hexes
  have the same. Fields "This hex only" don't come down.
  - Hex details shows it grey in its box, as a value from the tags is; typing gives the small
    hex its own, and clearing that brings the big hex's back. The hover window, Find and Auto-tag
    Rules (`hexmap/rules.py`, `fields`) see it as the hex's value. The big hex is never changed
    from a small one.
  - **Elevation and Obstructed View?** (`elevation`, `obstructed`, `standard_fields`): the hex's
    own; else, when the hex has no paint of its own, its big hex's own; else its tags', as today.
    Fog's sight (17.11) reads them through these: work it out again when a big hex's value
    changes, and never send a player a value from a big hex for a hex that is Dark to them.
  - Nothing is written on the small hexes, in the map or its file. Changing a big hex's value
    brings everything on the Scales below up to date at once: shadows, rule tags, the hover
    window, the other screens.
- **The Layers section's counts** (`layers_of` in `hexmap/door_layers.py` reads Scale 0) count at
  the Scale on screen, and follow when it changes. The question Delete Level asks still counts
  what will be deleted.
- Tests: a map with three Scales; each fit; a small hex with its own tags, its own paint, and
  neither; the center hex having its own tag; undo; saving and opening gives the same file as
  before; a rule on an inherited value; a player's screen the same as the GM's; the counts on
  each Scale. Hovering and painting on a small Scale no slower than before.

### 17.18 Parked fixes: patterns under images, and a tag's first use

- **Patterns under images.** An image layer placed above the Level you work on is drawn over its
  paint but under its icons, so terrain patterns show through the picture. A pattern is now
  hidden where such an image covers it, as much as the image covers: its opacity, its see-through
  parts, its crop and turn, and the Levels over it. Everything else keeps its place in
  `LAYERS` (`hexmap/screen/map.js`): patterns over routes and hex borders, other icons over
  images. Images under the Level change nothing. Export Image... draws the same, and so do
  players' screens, whose images come in pieces while fog is on (17.13).
- **A tag's first use on a big map.** Putting a tag that the map hasn't used yet on one hex works
  the whole map out again: about 410 ms at 10,000 hexes here, against 1.3 ms the second time.
  `_ensure_in_map` in `hexmap/model.py` tells everyone that the tags and priorities changed, and
  `Engine._update` then builds every hex's look, and the drop shadows' heights with it. But no
  other hex can look different, since none has that tag. Send that news so that the tag lists,
  counts and priority list follow, and only the hexes tagged are built again. The same for a
  swatch, an icon or a route whose tags are new to the map. When a rule or a placeholder name does
  depend on the new tag, what depends on it still changes at once.
- Tests: a pattern, an image above and below its Level, half see-through, turned and cropped, on
  the screen and in the export, compared pixel by pixel; the first use of a tag with and without
  a look, by hand, by swatch, by icon and by route, with every screen's looks the same as a
  fresh snapshot's; undo and redo of it; a rule that looks for it. A new row in
  `dev-tools/perf12.py`, `firsttag`: under 33 ms at 10,000 hexes.

### 17.19 Placeholder names from several tag categories

- One template may use several categories: `{biome:3} {settlement:2} | {biome:2} | Hex`. The
  parser in `hexmap/naming.py` handles it already; `Template` refuses it unless `multi` is set. Take
  the refusal and `multi` out, with the message "Use one category per template for now...".
- Nothing else about templates changes: an alternative counts only when each of its placeholders
  has something to show, and the first such alternative wins. So "{settlement:2} in the {biome:3}"
  gives "Village in the Deep Water", and a hex without a settlement goes on to the next one.
  The default template and the templates people saved stay as they are.
- The Placeholder names window, its test hex, its preview and its list of what a template can hold
  work with several. Its text gets no new lines; change what says one category only.
- A player gets a name made only from tags they may see (`VisibleDoc.placeholder` in
  `hexmap/visibility.py`), and "Unexplored" for a Dark hex as before.
- Tests: two and three categories, one missing, an unknown one, `{swatch}` among them, escaped
  characters; saved for all maps and for this map only; Find by such a name; a player's screen
  with one of the tags hidden.

### 17.20 Speed, the module's file, the README, the hand-off

- **Speed:** `dev-tools/perf12.py` at 50 and 100, compared with the numbers in
  `ai-docs/handoffs/stage-16-handoff.md` ("Claude's check" where it has newer ones). New rows,
  all with six players and fog on: the party token's step, a fog stroke's hex, a paint stroke's
  hex, a player's hover, and the bell with six joining. The standing targets hold with fog on
  (per-hex strokes under 16 ms at 2,500 hexes and 33 ms at 10,000), and a step of the token
  keeps up with a held key (well under 200 ms) at 10,000 hexes. With fog off, no row is slower
  than before. Fix what is over.
- **The module's file:** run `dev-tools/build_online.py`, commit `dist/hexplore-online.zip`,
  and write its SHA-256 and size in `hexmap/addons.py`. Check with `HEXPLORE_ONLINE_FROM` that
  installing it fresh, and updating to it from the real version 1 file, work end to end. The
  tag `online-v2` doesn't exist yet: a Claude session publishes the module after its check, so
  a real download of version 2 fails until then.
- **The README:** fog of war (turning it on, the party token, giving control, the keys, the Fog
  Tool, Hold), the Online menu (and where its items were before), the bell, the Communication
  section, characters in Active Players, updating Online Play; and nothing left about the
  Levels and Scales bar.
- **The README** also gets what 17.16 to 17.19 change (floating panels, Annotate, Scales, image
  layers, placeholder names).
- **The new shortcuts** in the README's table and Help.
- The launcher's version says Stage 17, and `storage.APP_NAME` too; rebuild the launcher as
  earlier stages did.
- **Screenshots** in `ai-docs/screenshots/stage-17/`, looked at by you, dark and light: the
  same moment of a fogged map on the GM's screen, a player's page and the player view window;
  the Fog Tool's row; the Fog of War section; Active Players with token buttons, on both sides;
  the player's page with its right bar folded and the character button small; the token's
  right-click menu; Annotate and Showcase without the bar; the Online menu with no module, with
  version 1 and with version 2; the bell with its number, its list, and "Nothing waiting."; the
  toolbar at 1,280 px with each tool; a big hex's icon and values on the Scale below; a pattern
  under an image; the
  Communication section beside its mockup; the start-up question; a fresh install's first
  start, and the left panel opened beside the owner's picture with the difference image.
- Write the hand-off and your reply (below).

---

## The hand-off: `ai-docs/handoffs/stage-17-handoff.md`

In the folder with the earlier stages' hand-offs, like `ai-docs/handoffs/stage-16-handoff.md`:
what was built, step by step; the tests (the last summary line, and every skip by name);
**Choices you might notice** (every line of "Choices made for the owner" as it was built, then
your own); **Every new word** (menu items, where each moved from, window titles, buttons,
messages, in one list); **Tests changed** (each older test you changed or removed, and what it
expected before); **What a player is sent** (each way out in 17.12, and the test that proves
it); **For the icon redesign** (the new ids: `bell`, the Fog Tool's and the token button's);
speed against the previous numbers; known issues; and what you couldn't test on this PC (a real
download of version 2 before its tag exists, a real second computer, a phone).

## Your reply

Save it as `ai-docs/planning/stage-17-reply.md` in the stage's last commit ("Hexplore Stage
17"), pushed to `gemini-stage-17`. In it, in this order: where it is (the branch and its last
commit); the tests, your baseline and the last run's summary lines, and every failure, error
and skip by name; what you built that differs from this file, and why; what you didn't do or
couldn't test; the speed rows; and the SHA-256 of `dist/hexplore-online.zip`. Then tell the
owner in one short message that Stage 17 is done.
