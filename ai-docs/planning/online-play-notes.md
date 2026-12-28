# Online play notes

From a networking adviser chat on 2026-12-01, started from `claude/networking-engineer-prompt.md` (the user asked for that prompt: "create a prompt for a 'networking engineer' bot, i want to discuss online play with fresh context"). **Nothing here is built.** This doc stands on its own: the director chat plans and writes briefs from it.

How to read it: the user's answers are quoted exactly, including the option labels they clicked. "(Recommended)" inside a label means the adviser recommended that option. Section 16 lists every question as it was asked, with all the options offered. Names like "Host session", "Hold", "Reveal hexes" and "player layer" are working names (the last is the user's own); none is a decided UI wording.

## In short

- **Who and how:** a home group (the DM and 2 to 6 players), playing live, free only. The user's main goal: "my main goal with everything we do is qol".
- **Path C:** Hexplore splits into an **engine** (today's plain-Python model, kept with its tests) and a **screen** rebuilt with web tools (HTML, CSS, JavaScript). The DM's screen runs in an app window on the DM's computer, and the DM still starts Hexplore with `Click here to start.exe`. Players open the same screen in a browser tab and install nothing. One drawing program for everyone.
- **The engine has the final say** (it is "authoritative") and **never sends a player anything that player may not see.**
- **Ways in:** a free Cloudflare Quick Tunnel (the default, new link each session) and same house (the local network).
- **Joining:** one link for everyone; players pick their name from the DM's list, and the DM clicks Allow.
- **In a session:** players move tokens they own (the DM can move anything); a move shows at once and slides back if refused. The DM's edits show live, with a Hold switch. The DM's Ctrl+Z undoes only the DM's own changes. Pings, the DM bringing everyone's view to a spot, and text chat with whispers between anyone.
- **Saving:** autosave into the map file while hosting (an exception to the no-autosave rule), with everything from play kept on a removable **player layer** inside the map file.
- **Fog of war online:** explored hexes show as last seen; shared or separate sight is a per-map setting.
- **Permissions by tag:** rules made of users, permissions and tags, switched on and off, with per-hex reveals.
- **Build order:** 1 the screen rebuilt, 2 the player view window, 3 hosting and joining, 4 play, 5 permissions by tag, 6 fog of war.
- **Left to the director:** when Stage 12 is built relative to the rebuild.

## 1. Goals

| Question | The user's answer |
|---|---|
| Who plays, and how many at once | "Home group, DM + 2 to 6 (Recommended)" (friends who know each other; the DM invites them) |
| Everyone online at once, or on their own schedule | "Live sessions (Recommended)" (everyone connected at once; a change shows up for others within a second or so) |
| What it may cost each month | "Free only (Recommended)" (nothing to pay; the DM's computer does the hosting, helped by free services where needed) |
| Phones and tablets | "lets not worry about phone or tablet view for now" (from the round 2 answer quoted in section 2) |

The user's main goal, in the same answer: "my main goal with everything we do is qol".

## 2. Path C: a browser screen for everyone, the Python engine kept

### How the user got there, in their words

- Round 1, asked how players get onto the shared map: "talk to me about the pros and cons between everyone installing hexplore vs players using a web browser (while the dm is the only one that installs hexplore, and tell me why you recommend this)"
- Round 2, after the adviser compared "everyone installs" with "a browser viewer for players only": "how differently would things really be rendered if we went along with the browser viewer? my main goal with everything we do is qol... lets not worry about phone or tablet view for now, but i still want to fully discuss the browser view. what would be the cost in rewriting everything we've done so far so that the browser view is the dm's 'natural' view?"
- Round 3, the decision: "C: browser screen for all (Recommended)"

### What path C is

Hexplore stays a program on the DM's computer that the DM double-clicks, split into two parts:

- **The engine:** everything that isn't drawing: the map, tags, rules, undo, saving, names, movement. It is already plain Python with no tkinter (checked, section 15), so it stays, with its tests.
- **The screen:** everything the user sees and clicks, rebuilt with web tools and shown in an app window. Windows 11 has a browser engine built in (Edge's WebView2), so `Click here to start.exe` still starts it. macOS has WebKit built in; Linux usually needs a WebKitGTK package. How exactly the window is opened is a developer's choice.

Players open the same screen in a browser tab, connected to the DM's engine. The DM's screen and a player's screen are one program with different permissions. The engine sends each screen only what that person may see. The "player view window" (section 7) is the player screen opened on the DM's computer.

### How it would look

The design stays the same (colors, hex shapes, icons, routes, shadows, themes, panels). The drawing improves, because many of today's rough edges are tkinter limits:

- **Smooth edges everywhere.** On Windows, tkinter draws shapes without smoothing: the "pixely and ugly" look `claude/smoothing-plan.md` was written about. Browsers smooth every shape and line, so that plan comes free, including the smooth map edges parked as too slow in tkinter.
- **Real transparency.** Tkinter has none; `render.py` fakes it by mixing colors ("Tk has no alpha"). Levels' opacity, other Levels' faded routes and the Move ghost (still a checkerboard) become truly see-through.
- **Sharp at any display scale,** including two monitors with different Windows scaling.
- **Icons drawn straight from their SVGs** at any size, instead of PNGs made ahead of time.
- **Themes reach everything,** including menus and separate windows (today menus follow the theme only on Linux, and separate windows keep old colors until reopened).
- **Speed:** browsers draw with the graphics card; 10,000 hexes is comfortable, and zooming can glide instead of jumping and redrawing. The standing speed targets still apply and must be measured again.
- **The parked 3d Update becomes realistic.** Tkinter can't draw 3D; browsers can (WebGL).
- **Small differences:** the browser draws text, so fonts look a little different, and the Open and Save windows change.

### What it costs

Counted on GitHub `main` (section 15):

| Part | App code | Tests | In the move |
|---|---|---|---|
| Engine (`hexmap/*.py`, no tkinter) | about 14,300 lines | about 10,600 lines | Kept |
| Screen (`hexmap/ui/`, plus `render.py`'s drawing) | about 23,700 lines | about 10,900 lines | Rebuilt |

- **Rebuilt:** about 60% of the app: every panel, tool and window, the hover window, floating panels, shortcuts, themes and the map drawing, with their tests. Web tools do much of what the tkinter code does by hand (floating panels, themes, tooltips, smooth icons, display scaling), so the new screen would likely be smaller.
- **Kept:** the engine and its tests, every `.hexmap` file (same format; maps open unchanged), palettes, icons and themes, the launcher, and all of the user's decisions (the decisions log and future lists become the rebuild's checklist).
- **Time:** Stages 9, 10 and 11 were built two days apart (2026-11-24, 26, 28). The adviser's rough guess: 3 to 5 stages of rebuilding before the app is back where Stage 12 leaves it, with no new features in between. A guess, not a measurement.
- **The user's time:** a full re-review; every panel and tool is new underneath, even where it looks the same.
- **Keys:** a normal browser tab keeps some keys for itself (Ctrl+W closes the tab, F5 reloads), so the DM's screen must be an app window, where Hexplore gets every key (the Orthodox and Southpaw layouts included). Players in a tab need only a few keys.
- **Testing:** the Claude workspace used on 2026-12-01 has Google Chrome and Node 22 installed, so the new screen can be tested automatically without a visible window, as tkinter is tested under Xvfb today.
- **Python:** only the DM needs it. Players need only a browser. Cost: free.

### The three paths compared (as shown to the user)

| | A. Everyone on today's app | B. Today's app for the DM, a browser viewer for players | C. Browser screen for everyone, Python engine kept |
|---|---|---|---|
| Drawing programs to keep in step | 1 | 2 | 1 |
| Look | Today's (jagged on Windows until the smoothing plan) | DM jagged, players smooth | Smooth for everyone |
| Player setup | Python and Hexplore, once | A link | A link |
| One-time cost | Networking | Networking and a player viewer | Rebuilding the screen; part of the networking comes with it |
| Later stages | Built once | Drawing built twice | Built once |
| The 3d Update | Very hard | Very hard for the DM | Realistic |

"Part of the networking comes with it": in C the DM's own screen already talks to the engine the way a player's screen would.

### Why C was recommended (the adviser's reasoning, which the user accepted)

The adviser first recommended "everyone installs" when the alternative was a players-only browser viewer, because two drawing programs would drift apart and every later stage would draw things twice. Path C has one drawing program again, fixes the jagged look at its root, makes joining a link, and builds the engine-talks-to-screens plumbing that online play needs anyway. With QoL as the user's main goal, the adviser changed the recommendation to C. The price: a pause of a few stages and a full re-review.

## 3. Stage 12's timing

Asked: if Hexplore moves to a browser screen, when should the Stage 12 brief (written for tkinter, not built yet) be built? The user: **"Leave it to the director"**.

The adviser had recommended "Stage 12 first, then rebuild": the brief is ready, the user gets its features and reviews them now, and the rebuild copies a finished, reviewed app. The other offered option was "Fold it into the rebuild" (saves building those features twice, but the user waits weeks longer to use them). Several Stage 12 items fix tkinter drawing (12.01 icons missing after a pan, 12.02 shadow ends, 12.03 border order); a rebuild would redo those anyway.

## 4. Getting through home routers

**The problem:** a home router gives every device in the house one shared internet address and turns away connections from outside that nobody inside asked for (**NAT**). A player's browser can't reach the DM's computer unless something opens a way in.

The engine listens in one place on the DM's computer; each "way in" is a separate piece in front of it.

**The user picked:** "Free tunnel, new link each time (Recommended),Same house (Recommended)"

| Way in | DM's setup | The link | Behind any router? | Notes |
|---|---|---|---|---|
| **Free tunnel** (Cloudflare Quick Tunnel; the default) | Cloudflare's small tunnel program (`cloudflared`) on the DM's computer, no account | Secure (https), on `trycloudflare.com`, new each session | Yes: the DM's computer connects out, so the router never lets anything in | Cloudflare calls Quick Tunnels a testing and development tool with no uptime promise, and could change them |
| **Same house** (local network) | None | The DM's local address | Only for players in the same house | Browsers say "Not secure" (harmless at home); Windows may ask once whether Hexplore may accept connections |

Consequences:
- With the free tunnel, the DM posts a new link each session, and if the DM's Hexplore restarts, a new link again.
- Browsers keep what a site saved per address, so "remember me" can't carry over from week to week on the free tunnel (see section 5).

Offered but not picked: "Fixed link via Tailscale" (same secure link every week; the DM needs a free Tailscale account) and "Open a door on the router" (port forwarding, which Hexplore could try automatically; fails where the internet provider shares one address between many homes, common with 5G home internet and satellite; browsers say "Not secure"; players see the DM's home address). Set aside before the question: section 13.

## 5. Joining

**The user picked:** "Pick a name, DM approves (Recommended)" (one link for everyone; players pick their name from the DM's list, and the DM clicks Allow).

- The names list is also the **Users** list for permissions by tag (section 10): one list does both jobs.
- Within a session, a dropped player's tab reconnects by itself and is recognized, with no second Allow.
- With the free tunnel's new link each session, the DM approves each player once per session.

Offered but not picked: "Own link per player" (the DM sends each player a private link; new links whenever the address changes) and "Shared password".

## 6. How the engine and screens talk

Explained to the user, not asked as choices (they follow from "Never sent to players" and path C):

- **Authoritative engine.** Anyone who has the link can open it, so the engine treats every screen as a guest. Every request ("move this token", "show me this area") is checked against that person's permissions before anything happens. The engine handles requests one at a time, in arrival order, and that order settles clashes.
- **Joining:** the engine sends the screen a snapshot of only what that person may see (hexes, tags, pictures).
- **After that, every change is sent as it happens.** The unit is today's **Edit** (before and after copies of the hexes, tags and map values it touched). For each player the engine turns an Edit into "here's what these hexes look like to you now", leaving out what they may not see, or "this is gone from your view" when something becomes hidden. Changes are numbered, so a screen knows if it missed one and asks to catch up (or gets a fresh snapshot). Brush strokes show on other screens hex by hex, not only when the stroke ends.
- **Dropped connections:** a player's tab reconnects by itself and gets what it missed. If the DM's Hexplore closes, players see that the DM's map is offline.
- **Versions:** path C mostly removes the problem. Players' screens come from the DM's Hexplore each time they join, so everyone runs the DM's version. A tab left open while the DM updates reloads itself.
- **Rebuild, don't just delete.** Some of what a hex shows is worked out from its tags (placeholder names, tag looks and icons, auto-tag rules, inherited values from bigger Scales, field rules). The engine must build each player's version of a hex from only what they may see, not just remove the hidden tag. See open questions 1 and 2.

## 7. During a session

### The player view window (round 2)

"Should Hexplore get a "player view" window the DM can put on a second screen or share on Discord, showing only what players may see?" The user: **"Yes, as the first step (Recommended)"**. In path C this is the player screen opened on the DM's computer, and it is step 2 of the build order (section 11), right after the rebuilt screen.

### What players can do (round 2)

The parked question "Will players control their guys?": the user: **"Move tokens they own (Recommended)"** (each token has owners: a character belongs to one player, a party token to everyone; the DM can move anything).

### How hidden things are kept (round 2)

The user: **"Never sent to players (Recommended)"** (a player's app only ever receives what that player may see, so there is nothing to dig out). Not picked: "Sent but hidden".

### The DM's edits (round 5)

The user: **"Live, plus a Hold switch"** (live by default; Hold gathers the DM's changes during a break, and one click sends them all). While Hold is on, players keep seeing the last released version of held hexes; players' token moves keep going live. The adviser had recommended plain live; "Held until released" was not picked.

### Undo (round 5)

The user: **"The DM's own changes (Recommended)"**: the DM's Ctrl+Z undoes only the DM's own changes; players' token moves stay put; if someone changed that hex since, Hexplore says so and leaves it. Not picked: "The last change by anyone".

### Token moves (round 5)

The user: **"Moves at once (Recommended)"**: a dragged token moves on the player's screen immediately; if the engine refuses the move or it clashes, the token slides back to where the engine says it is. Not picked: "Waits for the engine" (a short delay, never slides back).

### Saving (rounds 5 and 6)

Round 5, the user: **"autosave while hosting..."** (an exception to Hexplore's no-autosave rule, only during sessions). The adviser had recommended asking to save when the session ends.

Round 6, where to save. The user, word for word: **"1 Into the map file itself (Recommended) Saved a few seconds after changes stop; a new, never-saved map gets a name before hosting starts.  make sure to have everything that happens on the 'player layer' as a different thing that can easily be removed"**

So: while hosting, Hexplore saves into the open map file a few seconds after changes stop; a never-saved map gets a name before hosting starts. Held changes are part of the DM's map, so they are saved too. Not picked: "A session copy beside the map".

**The standing rules say "No autosave, backups or recent files"**: this is the one exception, only while hosting.

### The player layer (round 7)

The user's own idea (round 6 answer above). As the adviser read it: everything that comes from playing, kept apart from the map the DM made, so it can be cleared in one go (to start a campaign over, or run the same map for a new group) without touching the map itself. The DM's own edits during a session, held ones included, are map edits and stay. Pings are momentary and never saved.

- **What's on it:** "Token positions (Recommended),What each player explored (Recommended),Chat history (Recommended),The tokens themselves". So the tokens themselves (names, pictures, owners) are on the player layer too: removing the layer removes the tokens, not only their positions.
- **Where it's kept:** "Inside the map file (Recommended)": its own part of the `.hexmap`, travelling with the map; one command removes it, and Export can leave it out. Not picked: "Its own file beside the map".

## 8. Pointing and chat

- **Pointing (round 6):** "Ping a hex (Recommended),DM brings everyone's view to a spot,Text chat in Hexplore". So: a short pulse on a hex that everyone who can see it notices; the DM can move all players' screens to look where the DM is looking; and a small chat panel. Not picked: "None for now".
- **Chat (round 9):** **"Everyone, plus any whispers"**: one shared chat, and anyone can send a private line to anyone (players to each other too). The adviser had recommended "Everyone, plus DM whispers". Chat history is on the player layer (section 7).

## 9. Fog of war online

The user (2026-11-23, still in force): "dont worry about actually implementing fog of war just yet". These choices only shape what the engine sends; fog is the last build step. The sight equations are in GitHub's `ai-docs/planning/stage-9-future-list.md`, sections 5 to 10 (latest in 10b).

- **Memory (round 6):** **"As they last saw it (Recommended)"**: the engine remembers what each player saw; the DM's later changes there stay unseen until they look again (if the DM burns the village down, players find out when they go back). What each player explored is on the player layer. Not picked: "As it is now", "Hidden again".
- **Sight (round 6):** **"DM decides per map"**: a map setting, either shared by the party (everyone sees what any party token sees) or each player's own tokens.
- **How it meets permissions:** the engine works out sight on the true map (terrain blocks sight whether or not players know it's there), then permission rules hide things inside sight or show things beyond it (section 10).

## 10. Visibility and permissions by tag

The parked idea, in the user's words (2026-11-28): "i want to be able to have certain things invisible to certain users/players... i'm thinking about having it be tag based (i.e. checklist of users, checklist of permissions, and checklist of tags all working together) so everything attatched to a tag is operated on (i.e. players cannot see dungeons until activated by other user)". Round 7, discuss it now or keep it parked: **"Sketch it now (Recommended)"**.

**A rule is:**
- **Who:** ticked users (the same names players pick when joining).
- **What:** ticked permissions.
- **Which:** ticked tags. A rule covers every hex carrying the tag, the tag's children too (ticking "dungeon" covers "dungeon > crypt"), and every icon, route and portal carrying it.
- **On or off:** the DM's switch.

The adviser showed a rough sketch (not a decided layout): a list of rules on the left, each with an on dot; the selected rule's name and an On box; three checklists side by side (Users, Permissions, Tags as a tree); and "Revealed: 2 hexes" with a "Reveal hexes" button underneath.

**Decided in round 8:**
- **What hiding removes:** "The tag and what it brings (Recommended)": the tag, its icons, look and fields, and anything carrying it; the rest of the hex (its terrain, say) shows normally. Not picked: "The whole hex", "DM picks per rule".
- **Permissions a rule can tick:** "See (Recommended),See notes and fields (Recommended),Always visible (Recommended),Move through". So: See (whether the tagged things show at all); See notes and fields (see the thing but not the DM's notes and field values); Always visible (shows even past the fog of war: the parked "fog of war exceptions (beacons)", such as a lighthouse); Move through (whether their tokens may enter or pass tagged hexes; ties in with the parked transportation method).
- **Who a rule can name:** "Characters (tokens),All players at once (Recommended),Each player by name (Recommended),Groups the DM makes". So: each player by name, all players at once, characters (a rule for the elf's token, whoever owns it), and named groups of players the DM makes (such as "the elves").
- **Revealing during play:** "Switch a rule, or reveal chosen hexes (Recommended)": turn a whole rule off, or reveal just the one dungeon the party found. Not picked: "Switch a whole rule only".

**The adviser's assumption, not asked:** everything is visible within sight unless a rule hides it, so a map with no rules just works.

## 11. Build order

Round 9: **"Yes, that order (Recommended)"**. Each step leaves a working app:

1. **The screen rebuilt** with web tools, matching the app as it stands (single DM, no networking yet).
2. **The player view window:** the player screen on the DM's second monitor, with the engine already sending it only what players may see.
3. **Hosting and joining:** the free tunnel, same house, picking a name and the DM's Allow, reconnecting, autosave while hosting.
4. **Play:** tokens and their owners (on the player layer), moves, pings, the DM bringing everyone's view, chat with whispers, the Hold switch.
5. **Permissions by tag:** the rules window and revealing hexes.
6. **Fog of war:** sight, memory as last seen, shared or separate sight per map, beacons.

Fog is last because the earlier steps work without it, and the user said not to worry about it yet. Not picked: "Fog before going online", "Leave it to the director". Where Stage 12 fits is the director's call (section 3).

## 12. How today's design helps, and where it changes

**Helps:**
- **Edits** (`hexmap/history.py`) are a natural unit to send: each holds before and after copies of the hexes, tags and map values it touched, and strokes merge into one step.
- The **engine is plain Python** with no tkinter anywhere outside `hexmap/ui/`, so it can run behind a web screen unchanged.
- The Document already **checks each edit's kind** before anything changes (`allows(kind)`, raising `EditBlocked` when the current mode forbids it): a ready starting point for per-player permissions.
- **Change notices** (`model.Change`) already say exactly what needs redrawing (hexes, routes, images, Levels, tags, names and so on), which maps onto what to send.
- The **`.hexmap` zip** keeps unknown keys, so a player layer can be added as its own part without breaking older builds.
- The **tag tree** (parents implied, children inherit) is what rules tick.

**Changes:**
- The Document holds **"the Level and Scale on screen"** (`doc.sheet`) and the selection, so today there is one view per map. With several screens, each needs its own view (Level, Scale, pan, zoom, selection).
- **Undo** is one history for the whole map (300 steps). It must know whose change is whose (the DM's Ctrl+Z undoes only the DM's own).
- **Tkinter's one-thread rule** goes away with path C, but the engine still handles requests one at a time, in order.
- **Derived values** (placeholder names, tag looks, inherited icons and values from bigger Scales, auto-tag rules, field rules) must be worked out per player from what that player may see.
- **The standing rules** have tkinter-specific parts (only the main thread touches tkinter; GUI tests under Xvfb; the launcher finds a pythonw) and the no-autosave rule; they need updating for path C and hosting.

## 13. Options set aside

| Option | Why |
|---|---|
| A: everyone runs today's tkinter app | Each player installs Python 3.9+ and Hexplore and clicks past Windows' "protected your PC" warning; the jagged look stays |
| B: tkinter for the DM, a browser viewer for players | Two drawing programs that drift apart; every drawing change made twice; players would see a smoother map than the DM |
| Everything rewritten in JavaScript as a website | Rewrites the tested engine too; saving files from a website is clumsy; nothing in it helps a home group |
| The DM only streams a player screen (round 1 option) | Not picked as the way to play online; it lives on as the player view window, build step 2 |
| Phones and tablets | "lets not worry about phone or tablet view for now" |
| Strangers, a bigger group, a club with several DMs | Not the user's group |
| Play on their own schedule (play-by-post) | The user picked live sessions |
| Paying a few dollars a month | The user picked free only |
| Tailscale Funnel (fixed link) | Offered, not picked; needs an account (free Personal plan, non-commercial use) |
| Opening a door on the router (port forwarding, automatic or by hand) | Offered, not picked; fails behind shared provider addresses (common with 5G home internet and satellite); "Not secure"; players see the DM's home address |
| Our own relay server | Costs money |
| Every player installing a private-network app (such as Tailscale) | Players should need only a browser |
| Browsers connecting straight to each other (WebRTC) | Still needs a meeting-point server and a fallback relay: more parts than a tunnel |
| ngrok | The free plan caps outgoing data at 1 GB a month and shows visitors a warning page first |
| A co-DM, spectators | "Nobody else (Recommended)" |
| Own link per player; a shared password | The user picked "Pick a name, DM approves" |
| Sent but hidden | Players' apps would hold hidden things a curious player could find |
| Watch only; tokens and some editing | The user picked tokens they own |

## 14. Open questions

1. **Auto-tag rules and other worked-out values that could point at hidden things.** A rule like "hexes next to a dungeon get 'danger'" reveals where the dungeon is. The same goes for placeholder names built from tags, field rules that copy a tag's fields onto other hexes (Stage 11's "fields on other hexes"), and small hexes inheriting from their big hex. Decide whether rule tags are judged on their own or worked out from what each player may see.
2. **A swatch that carries a hidden tag.** A hex "has that swatch's tags while the link lasts". If a hidden tag comes from the hex's swatch, does the swatch's color still show (it's paint, not the tag's look)?
3. **Rules that name characters, with shared or separate sight.** How a character rule combines with the per-map sight setting, and what a player with several characters sees.
4. **Moves while Hold is on.** The engine should check players' moves against what they can see (the released version), not the DM's unreleased changes, or a move could be refused for a reason the player can't see. Also: a player's token on a hex the DM changes while held.
5. **Tokens in detail:** the party token, character tokens, owners, players with several characters, who makes tokens, how they look. Since the tokens themselves are on the player layer, removing the layer removes them; a DM starting over with a new group makes them again.
6. **The transportation method and the default move cost** (both parked) with the Move through permission.
7. **Getting `cloudflared` onto the DM's computer:** the DM installs it, or Hexplore downloads it with the DM's OK. And a fallback if Cloudflare changes or ends Quick Tunnels (Tailscale Funnel and the router door are the set-aside options to revisit).
8. **Whispers in the saved map.** Chat history is saved in the DM's map file, so the DM could read players' whispers to each other. Is that fine, or are whispers between players left out of the saved history?
9. **Pictures for players:** photo fills and image layers must be cut to what each player may see; big pictures over the tunnel may make the first join slow.
10. **What players' screens include:** which panels and windows players get (the hover window, a read-only Hex details, their own theme, switching Levels and Scales, keys).
11. **Groups the DM makes:** where they're defined (with the users list) and how they're edited.
12. **The default of visible unless hidden** (section 10): the adviser's assumption, not asked.
13. **The app window on each system** (Windows WebView2 or Edge, macOS WebKit, Linux WebKitGTK) and the standing speed targets for the new screen: for the developer, measured against today's.
14. **Stage 12's timing:** the director's call (section 3).

## 15. Facts checked

### The code (GitHub `jpaulo2004/Hexplore`, `main` at `8fc55e9`, which is "Hexplore Stage 11" plus the planning archive)

- `hexmap/*.py` (outside `ui/`): 15,716 lines, of which `render.py` is 1,442; `model.py` is 5,726. `hexmap/ui/`: 22,297 lines (`app.py` 3,822, `details.py` 1,417, `dialogs.py` 1,239). Tests: `tests/test_gui_*.py` 10,937 lines; the other test files 10,609 lines.
- **No module outside `hexmap/ui/` imports tkinter.** `render.py` (its docstring: "Drawing the map on a tkinter canvas") and `pattern_draw.py` draw on a canvas passed in to them; `render.py` has 25 canvas `create_*` calls.
- `render.py` fakes transparency: "Simulate opacity by mixing with the color underneath (Tk has no alpha)".
- `hexmap/history.py`: "Every undoable step is an Edit holding before/after snapshots of whatever it touched: hexes, tag definitions, and map-level values". An `Edit` has `cells` ((layer key, hex) to [before, after]), `tags`, `state`, `view` (the sheet on screen when made), `kind` and `merge_key`; `absorb` folds a later edit into an earlier one. `History` keeps undo and redo stacks, limit 300.
- `model.Document`: `begin(label, merge_key, kind)` starts a step and raises `EditBlocked` if the mode doesn't allow that kind ("raised before anything changes"); `commit()` records the after copies, pushes the step and emits a `Change`. `Change` lists what to refresh: hexes of the Level on screen, routes, route palettes, images, sheet, stack, Levels, rules, names, palettes, icon palettes, tags, priority, library, grid, reset, history.
- The Document holds the on-screen sheet (`self.sheet`, starting at the Surface Level, Scale 0) and there is a `Selection` class (selected hexes and the anchor).
- Closing with unsaved changes offers Save / Don't Save / Cancel (`app.py`, the method around line 3354).
- `Tag`: a node in the tag tree with a parent; its advanced features (look: photo or color, and icon; movement; elevation; Obstructed View?) count only while its "advanced" switch is on, and are inherited from the nearest ancestor that has one switched on; unknown keys ride along in `extra`.
- `Cell`: paint (beats tag looks), swatch (the hex has that swatch's tags while the link lasts), tags (parents implied), name, notes, fields, local fields, icons (layers), keep and block (rule tags), links (portals, stored on both hexes), own (for small hexes below the top Scale), rule fields, hidden icons. Small hexes take what they lack from their big hex (`Document._inherited`).
- `requirements.txt`: only Pillow, optional.
- The Claude workspace used on 2026-12-01 (Ubuntu 24.04) has `google-chrome` and Node 22.

### The web (checked 2026-12-01)

- **Cloudflare Quick Tunnels:** no Cloudflare account needed; a random `trycloudflare.com` address that changes each time; "intended for testing and development only"; no uptime guarantee; up to 200 requests in flight; no Server-Sent Events. Cloudflare Tunnel supports WebSockets. Sources: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/ and https://developers.cloudflare.com/cloudflare-one/faq/tunnel/
- **Tailscale Funnel:** a public https address on the machine's `ts.net` name; visitors don't need Tailscale; the free Personal plan is for non-commercial use, up to 6 users. Sources: https://tailscale.com/docs/use-cases/application-testing/share-local-dev-server-with-internet.md and https://tailscale.com/plans/
- **ngrok free plan:** 1 GB outgoing data a month, one dev domain. Source: https://ngrok.com/docs/guides/other-guides/licensing/

## 16. Every question, as asked, with the options offered

Labels as shown, descriptions in brackets, then the user's answer word for word.

**Round 1**
1. "Who would play Hexplore maps together online, and about how many people at once?" Home group, DM + 2 to 6 (Recommended) [Friends who know each other; the DM invites them.] · Bigger group, DM + 7 to 12 [One table, but a large one.] · Strangers, public games [People who don't know each other could find and join a game.] · A club with several DMs [Several tables, maybe sharing one world map.] **Answer:** "Home group, DM + 2 to 6 (Recommended)"
2. "During play, is everyone online at the same time, or do people make moves on their own schedule?" Live sessions (Recommended) [Everyone connected at once; a change shows up for others within a second or so.] · On their own schedule [Play-by-post style: players move when they can, and the map catches up when others open it.] · Both [Live sessions, plus moves or edits between sessions.] **Answer:** "Live sessions (Recommended)"
3. "How should players get onto the shared map?" Everyone installs Hexplore (Recommended) [Players run the same app as the DM, in a player mode.] · Players use a web browser [Players open a link; only the DM installs Hexplore.] · DM streams a player screen [No networking: a second window shows only what players may see, and the DM shares it on Discord or similar.] **Answer:** "talk to me about the pros and cons between everyone installing hexplore vs players using a web browser (while the dm is the only one that installs hexplore, and tell me why you recommend this)"
4. "What may online play cost to run each month?" Free only (Recommended) [Nothing to pay; the DM's computer does the hosting, helped by free services where needed.] · A few dollars a month is fine [Pays for a small always-on server or relay (a go-between computer on the internet that passes messages along).] · Whatever works best [Cost isn't the deciding factor.] **Answer:** "Free only (Recommended)"

**Round 2** (after a comparison of installing against a players-only browser viewer)
1. "How should players join a session: everyone installs Hexplore, or players use a web browser while only the DM installs it?" Install now, browser later (Recommended) [Everyone installs Hexplore; the messages are designed so a browser viewer could be added later.] · Everyone installs, that's it [No plans for a browser viewer.] · Players use a browser [Only the DM installs Hexplore; a separate map viewer is built for browsers.] **Answer:** "how differently would things really be rendered if we went along with the browser viewer? my main goal with everything we do is qol... lets not worry about phone or tablet view for now, but i still want to fully discuss the browser view. what would be the cost in rewriting everything we've done so far so that the browser view is the dm's 'natural' view?"
2. "In a live session, what should players be able to do on the shared map?" Move tokens they own (Recommended) [Each token has owners: a character belongs to one player, a party token to everyone. The DM can move anything.] · Watch only [Players look, pan and zoom; only the DM changes the map.] · Tokens and some editing [Players move their tokens and can also add notes, icons or paint where the DM allows.] **Answer:** "Move tokens they own (Recommended)"
3. "When the DM hides things from players (fog of war, dungeons not yet revealed), how hidden should they be?" Never sent to players (Recommended) [A player's app only ever receives what that player may see, so there is nothing to dig out.] · Sent but hidden [Players' apps get the whole map and hide parts of it. Simpler, but a curious player could find the hidden parts.] **Answer:** "Never sent to players (Recommended)"
4. "Should Hexplore get a "player view" window the DM can put on a second screen or share on Discord, showing only what players may see?" Yes, as the first step (Recommended) [Useful at an in-person table and as a backup if the network fails; online players' screens build on the same view.] · Yes, but after networking [Build online play first, add the window later.] · No [Online players only.] **Answer:** "Yes, as the first step (Recommended)"

**Round 3** (after the rendering, cost and path comparison in section 2)
1. "Which way should Hexplore go to make online play possible?" C: browser screen for all (Recommended) [Keep the Python engine and rebuild the screen with web tools; the DM uses an app window, players join with a link.] · A: today's app for everyone [Keep tkinter; every player installs Python and Hexplore.] · B: browser viewer for players [Keep tkinter for the DM and build a second, browser-only viewer for players.] **Answer:** "C: browser screen for all (Recommended)"
2. "If Hexplore moves to a browser screen, when should the Stage 12 brief (written for tkinter, not built yet) be built?" Stage 12 first, then rebuild (Recommended) [Build it as written; the rebuild then copies a finished, reviewed app.] · Fold it into the rebuild [Skip building it in tkinter; its features arrive with the new screen.] · Leave it to the director [The director chat decides the timing when it plans the rebuild.] **Answer:** "Leave it to the director"

**Round 4** (after the explanation of NAT and the ways in)
1. "Which ways for players to reach the DM's computer should Hexplore's Host session window offer? (Pick all that apply.)" Free tunnel, new link each time (Recommended) [Cloudflare Quick Tunnel: no account, works behind any router, secure link; the default.] · Same house (Recommended) [Players on the DM's home network join directly, for in-person nights.] · Fixed link via Tailscale [Same secure link every week; the DM needs a free Tailscale account.] · Open a door on the router [Direct connection; fails with some internet providers, and browsers say "Not secure".] **Answer:** "Free tunnel, new link each time (Recommended),Same house (Recommended)"
2. "When someone opens the session link, how should Hexplore know they're invited and which player they are?" Pick a name, DM approves (Recommended) [One link for everyone; players pick their name from the DM's list, and the DM clicks Allow.] · Own link per player [The DM sends each player a private link; no approving, but new links to send whenever the address changes.] · Shared password [Everyone types the session password, then picks their name.] **Answer:** "Pick a name, DM approves (Recommended)"

**Round 5** (after how changes travel)
1. "While players are connected, should they see the DM's map edits as they happen?" Live, as they happen (Recommended) [Anything players may see updates right away; to prepare something in secret, the DM hides it first (fog or a hidden tag).] · Live, plus a Hold switch [Live by default; Hold gathers the DM's changes during a break, and one click sends them all.] · Held until released [Players see nothing new until the DM sends the changes.] **Answer:** "Live, plus a Hold switch"
2. "During an online session, what should the DM's Ctrl+Z undo?" The DM's own changes (Recommended) [Players' token moves stay put; if someone changed that hex since, Hexplore says so and leaves it.] · The last change by anyone [Including a player's token move.] **Answer:** "The DM's own changes (Recommended)"
3. "When a player drags their token, what should they see before the DM's engine has checked the move?" Moves at once (Recommended) [Feels instant; if the move is refused or clashes, the token slides back to where the engine says it is.] · Waits for the engine [A short delay over the internet (a fraction of a second), but never slides back.] **Answer:** "Moves at once (Recommended)"
4. "Hexplore has no autosave (your rule), and closing already offers Save / Don't Save / Cancel. Players' token moves change the map too. How should saving work during online sessions?" Ask when the session ends (Recommended) [Ending a session with unsaved changes offers Save / Don't Save / Cancel; no autosave.] · Autosave while hosting [An exception to the no-autosave rule, only during sessions.] · Nothing new [Save as you do today.] **Answer:** "autosave while hosting..."

**Round 6**
1. "Hosting will autosave (an exception to Hexplore's no-autosave rule). Where should it save?" Into the map file itself (Recommended) [Saved a few seconds after changes stop; a new, never-saved map gets a name before hosting starts.] · A session copy beside the map [The real file changes only when you save; the copy is for recovering after a crash.] **Answer:** "1 Into the map file itself (Recommended) Saved a few seconds after changes stop; a new, never-saved map gets a name before hosting starts.  make sure to have everything that happens on the 'player layer' as a different thing that can easily be removed"
2. "With fog of war online, when a character leaves a hex they explored, what should the player's screen show there?" As they last saw it (Recommended) [The engine remembers what each player saw; the DM's later changes there stay unseen until they look again.] · As it is now [Explored hexes keep updating, even out of sight.] · Hidden again [Only what's in sight right now shows.] **Answer:** "As they last saw it (Recommended)"
3. "Online, should each player see what all the party's tokens see, or only what their own tokens see?" Shared by the party (Recommended) [Everyone in the party sees what any party token sees.] · Each player's own tokens [A scout who wanders off sees things the others don't.] · DM decides per map [A setting on the map: shared or separate.] **Answer:** "DM decides per map"
4. "Besides moving tokens, which quick ways should players and the DM have to point things out on the map? (Pick all that apply.)" Ping a hex (Recommended) [A short pulse on a hex that everyone who can see it notices.] · DM brings everyone's view to a spot [The DM moves all players' screens to look where the DM is looking.] · Text chat in Hexplore [A small chat panel, for groups not on Discord or similar.] · None for now [Voice chat elsewhere covers it.] **Answer:** "Ping a hex (Recommended),DM brings everyone's view to a spot,Text chat in Hexplore"

**Round 7**
1. "Which of these belong on the player layer (kept apart from the DM's map, removable in one go)? Pick all that apply." Token positions (Recommended) [Where each token is now, and the path it took.] · What each player explored (Recommended) [The fog memory: which hexes each player has seen, and how they looked.] · Chat history (Recommended) [The session's text chat.] · The tokens themselves [Their names, pictures and owners; otherwise the DM's map keeps them and only their positions are cleared.] **Answer:** "Token positions (Recommended),What each player explored (Recommended),Chat history (Recommended),The tokens themselves"
2. "Where should the player layer be kept?" Inside the map file (Recommended) [Its own part of the .hexmap, so it travels with the map; one command removes it, and Export can leave it out.] · Its own file beside the map [The map file never holds play; one map could have a player layer per group.] **Answer:** "Inside the map file (Recommended)"
3. "Besides the DM and the players, who else might join a session? Pick all that apply." Nobody else (Recommended) [One DM, 2 to 6 players.] · A co-DM [A second person who sees everything and can edit the map.] · Spectators [People who watch the players' view but can't move anything.] **Answer:** "Nobody else (Recommended)"
4. "Your parked idea, visibility and permissions by tag (checklists of users, permissions and tags working together), is where the engine's "who may see what" rules would come from. Discuss it now or keep it parked?" Sketch it now (Recommended) [Only what the engine needs: who the users are, what a rule can allow, and how tags pick what it covers.] · Keep it parked [Leave it as an open question in the notes.] **Answer:** "Sketch it now (Recommended)"

**Round 8** (after the rule sketch in section 10)
1. "When a permissions-by-tag rule hides a tag (say "dungeon") from a player, what should disappear from that player's screen?" The tag and what it brings (Recommended) [The tag, its icons, look, fields, and anything carrying it; the rest of the hex (its terrain, say) shows normally.] · The whole hex [Hexes carrying the tag show as unexplored.] · DM picks per rule [Each rule says which of the two it does.] **Answer:** "The tag and what it brings (Recommended)"
2. "Which permissions should a permissions-by-tag rule be able to tick? (Pick all that apply.)" See (Recommended) [Whether the tagged things show at all.] · See notes and fields (Recommended) [See the thing, but not the DM's notes and field values.] · Always visible (Recommended) [Shows even past the fog of war: beacons like a lighthouse.] · Move through [Whether their tokens may enter or pass tagged hexes.] **Answer:** "See (Recommended),See notes and fields (Recommended),Always visible (Recommended),Move through"
3. "Who can a permissions-by-tag rule name in its Users checklist? (Pick all that apply.)" Each player by name (Recommended) [The same names players pick when joining.] · All players at once (Recommended) [One tick for everyone but the DM.] · Characters (tokens) [A rule for the elf's token, whoever owns it.] · Groups the DM makes [Named sets of players, such as "the elves".] **Answer:** "Characters (tokens),All players at once (Recommended),Each player by name (Recommended),Groups the DM makes"
4. "During play, how should the DM reveal things a permissions-by-tag rule hides?" Switch a rule, or reveal chosen hexes (Recommended) [Turn a whole rule off, or reveal just this one dungeon the party found.] · Switch a whole rule only [All dungeons appear at once.] **Answer:** "Switch a rule, or reveal chosen hexes (Recommended)"

**Round 9**
1. "Does this build order work for the online play work: 1 screen rebuilt, 2 player view window, 3 hosting and joining, 4 play (tokens, pings, chat, Hold), 5 permissions by tag, 6 fog of war?" Yes, that order (Recommended) [Each step leaves a working app; fog comes last.] · Fog before going online [Build fog of war in the player view window first, then hosting.] · Leave it to the director [The director chat decides the order.] **Answer:** "Yes, that order (Recommended)"
2. "In Hexplore's text chat, who should be able to message whom?" Everyone, plus DM whispers (Recommended) [A shared chat, and the DM can send a private line to one player.] · Everyone, plus any whispers [Players can also message each other privately.] · Everyone only [One shared chat, nothing private.] **Answer:** "Everyone, plus any whispers"
3. "What next: write everything up for the director chat in claude/online-play-notes.md, or keep going?" Write the notes now (Recommended) · Keep going: tokens · Keep going: the open questions. **Answer:** "Write the notes now (Recommended)"

## For the director

- Path C is an app-wide change, not only a multiplayer feature: it needs its own plan, the standing rules updated (tkinter-specific parts, the no-autosave exception while hosting), and the user's full re-review.
- The parked "Multiplayer update" in `claude/parked-tasks.md` (and the checklist's Parked list) is now partly answered here: "Will players control their guys?", user roles (player vs DM), internet connectivity, online hosting and visibility and permissions by tag. This chat changed neither; update them only with the user's OK.
- Stage 12's timing is yours to decide (section 3).
