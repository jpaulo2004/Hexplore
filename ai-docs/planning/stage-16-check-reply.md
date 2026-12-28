Claude Code: the check of Stage 16

**1. Where it is**

- `gemini-stage-16`, last commit: `545263f6bcb903eaf13e7c4a2814d021ab7d5b76`
- `main` now: the same commit, plus one after it that only adds this reply
- **The tag `online-v1` is not pushed.** GitHub refused it from this session (error 403), four times over, so you need to make it. Until then, Help > Install Online Play... can't download anything.
- To make it on GitHub: Releases, Draft a new release, Choose a tag, type `online-v1`, Create new tag, Target `main`, Publish release. Or in a copy of the repository that is up to date:

```bash
git tag online-v1 545263f6bcb903eaf13e7c4a2814d021ab7d5b76
```

```bash
git push origin online-v1
```

- I couldn't check the tag's download, but the same file downloaded from GitHub at that commit has the SHA-256 in `hexmap/addons.py`: `5bf372781a1198d17b4af825ee03cb6b04f0acab9b295476698baaac79d75b71`. After the tag is made, installing is the check: Hexplore refuses a file whose sum is different.

**2. The test runs**

Before my fixes (Gemini's last commit, `d8db101`):

- Python 3.12 with Pillow: `Ran 1111 tests in 845.322s`, `FAILED (failures=7, errors=1)`
- Python 3.12 without Pillow: `Ran 1111 tests in 852.233s`, `FAILED (failures=7, errors=1, skipped=5)`
- Python 3.9 with Pillow: `Ran 1111 tests in 877.278s`, `FAILED (failures=7, errors=1)`
- Python 3.9 without Pillow: `Ran 1111 tests in 881.613s`, `FAILED (failures=6, errors=1, skipped=5)`

By name, in all four unless said:

- Error: `Step1607PlayersDoorTest.test_players_door_restrictions_host_origin_pictures_and_stop`
- Fail: `Step1202KeysTest.test_every_default_key_reaches_hexplore` (Shift+Tab; passed on 3.9 without Pillow)
- Fail: `Step1202RealKeysTest.test_browser_keys_in_an_app_window` (Ctrl+Tab)
- Fail: `Step1305EraseTest.test_the_row_on_one_line`
- Fail: `Step1511ToolbarWidthsTest.test_paint_and_annotate`, four times (Erase and Routes at 1,100 and 1,200 px)
- Skipped without Pillow: `ImageRequestsTest.test_import_with_pillow_adds_image_fitted_one_undo_step`, `PhotoRenderTest.test_import_photo`, `FlatImageHandlesTest.test_import_image_command`, `ImageHandlesTest.test_import_image_command`, `ImageLayersTest.test_import_sizes_and_formats`

After my fixes, with `main` merged in:

- Python 3.12 with Pillow: `Ran 1154 tests in 899.374s`, `FAILED (failures=2)`
- Python 3.12 without Pillow: `Ran 1154 tests in 903.808s`, `FAILED (failures=2, skipped=5)`
- Python 3.9 with Pillow: `Ran 1154 tests in 920.550s`, `FAILED (failures=1)`
- Python 3.9 without Pillow: `Ran 1154 tests in 926.647s`, `FAILED (failures=1, skipped=5)`

By name:

- Fail: `Step1202RealKeysTest.test_browser_keys_in_an_app_window` (all four)
- Fail: `Step1202KeysTest.test_every_default_key_reaches_hexplore` (3.12 only; it comes and goes)
- Skipped without Pillow: the same five

Of the three you named: the toolbar test passes now (Stage 16 had made it worse: on `main` only Erase at 1,100 px failed). `Step1514PicturePersonTest` passed in every run. `Step1202RealKeysTest` fails the same way on `main`. `Step1202KeysTest` wasn't on your list, but it fails the same way on `main` on this machine too, so I left both.

**3. What I fixed**

- cloudflared's sums and sizes, worked out from the real files and never run: both Mac sums were wrong, Windows and Linux were right (`tunnel.py`)
- A setting that ran any program in cloudflared's place without a check is gone (`tunnel.py`)
- A tunnel that dies later is said, and an error page is never taken for the link (`tunnel.py`)
- A player whose connection stalls no longer freezes the game for everyone (`players_door.py`)
- Limits per address and per kind of request, which no setting can turn off (`players_door.py`)
- Internet players' pages no longer name your home network address (`players_door.py`)
- Same house switched off and on keeps its link on Linux and Mac (`players_door.py`)
- A name you remove or rename in Players' View is out of the game at once (`hosting.py`)
- Asking to join without end: three requests per address, and ten minutes' wait after three Denys (`hosting.py`)
- Players are told when you stop hosting (`hosting.py`)
- New chat lines were dropped after a restart; not any more (`hosting.py`)
- Odd characters typed by a player could stop the map from saving (`hosting.py`)
- An autosave that fails is said, and the chat keeps its last 2,000 lines (`hosting.py`)
- Clear Player Layer empties the chat on every page, and the last game's chat shows in Host Game (`hosting.py`, `host_ui.js`)
- Players' pictures: only a plain PNG is kept, with no text or data hidden in it (`characters.py`)
- Players choosing a character no longer see the names and pictures of icons you have hidden (`characters.py`)
- Images of a Scale you haven't opened, far hexes' names through portals, and token names with Name off are no longer sent (`visibility.py`, `describe.py`, `door_tokens.py`)
- A returning player gets the map as it is now, not every message missed (`door.py`)
- Hold: tokens you place, show or change now wait for Release; before, players saw them at once (`door.py`)
- Hold: a player's move is no longer a step your Undo takes back (`door.py`)
- A player's move no longer clears your Redo (`history.py`)
- Nobody can be named "DM", "Everyone" or "all" (`model.py`)
- The installer refuses files that would fill the disk, and a damaged add-on no longer stops Hexplore from starting (`addons.py`)
- The module's file comes out the same on every machine, so its sum always matches (`build_online.py`)
- The toolbar fits again at 1,100 px and up with Tokens and Hold in it (`screen.css`)
- The em dash (`stage-16-progress.md`)

Test settings I kept, because none can make hosting less safe:

- `HEXPLORE_ONLINE_FROM` and `HEXPLORE_CLOUDFLARED_FROM`: a file in place of the download, with its SHA-256 still checked
- `HEXPLORE_ADDONS_DIR`: where the module goes
- `HEXPLORE_TUNNEL_TIMEOUT` and `HEXPLORE_TEST_AUTOSAVE_SEC`: waits
- `HEXPLORE_TEST_LOOPBACK`: listens on this PC only
- `HEXPLORE_TEST_LAN_IP`: works only together with the one above

**4. The safety tests** (`tests/test_stage16_check.py`), and what each found in Gemini's version

The players' door:
- Reaching for files outside the players' pages: held
- Wrong methods, hosts and sites: held
- The DM's secret and the DM's screen through the players' door: held
- What the page says about addresses: it told internet players your home address
- Connections that say nothing, and piling them up: never let go
- A player who stops reading: froze the game
- Test settings against the limits: one turned the limit off, one skipped the check

Joining:
- Anything of the game before Allow: held
- Wrong keys, other people's keys, a key after leaving: held
- A name taken off the list: kept getting the map
- Names that pass for someone else: "DM" and "Everyone" were allowed
- Asking without end: no limit per address
- Each player's own limits over the tunnel: there were none

What a player is sent, read raw:
- Hidden and unopened things: names of hidden icons, a far hex's name and an unopened Scale's image got through
- Each kind hidden in turn: hidden icons still got through in the icon list
- Hover sections that are off: some of what they hold was sent
- Other people's whispers and characters: whispers held; the list of icons gave hidden ones away
- Hold: new tokens showed at once
- Coming back after a drop: things hidden meanwhile were sent
- Token names with Name off: sent

What a player asks:
- The one list of what players may ask: held
- Every request with wrong, missing and huge values: some answers carried the program's own error words
- Other people's tokens and yours: held
- Disturbing your work: a player's move cleared your Redo
- Asking too fast, and opening page after page: no limit on pages
- Broken messages and deep nesting: one kind crashed that player's own connection, nothing else

Typed text:
- Text that can't be saved: it broke saving
- Chat after a restart: new lines were dropped
- Chat without end: the map grew without end
- A failed save: nothing said so
- Text put on a page as HTML: held

Pictures:
- Anything but a plain PNG: text and extra data inside were kept
- A picture opened by itself: it had no protection of its own

The installer:
- Bad files: one that fills the disk and one with countless files were accepted; the wrong sum and climbing names were refused
- The built file against its sum: a rebuild here gave other bytes
- A damaged add-on: Hexplore didn't start

The tunnel:
- A file that isn't the pinned one: refused when downloaded, but a setting went past the check
- Cloudflare's own address in an error: taken for the link
- A tunnel that dies: nothing said so
- The two switches: held
- Stopping: players weren't told

`tests/test_screen_stage16_check.py` plays the whole evening you described, with your page and two players' pages. It found the Undo fault during Hold and the last game's chat missing from Host Game.

**5. Is it safe to host a real game?**

Yes, with people you know, starting with Same house. Every attack I tried as a player is closed now, nobody gets anything of the map before you click Allow, and your own door stays on your PC only. Once the tag is made, start with one short evening on Same house, on a copy of your map. Then try Internet with one friend before the whole group, because the real tunnel has never been opened by anyone yet. Know three things first. Anyone with the link can see the map's file name and the players' names before you allow them, so don't put a spoiler in the file name. Names have no password: whoever you Allow as Ana is Ana, so check with her before you click. And Same house isn't encrypted, so use it only on a network you trust, not a café's.

**6. Speed** (this machine, 1,366 x 768, before and after my fixes)

- Every row is the same within its spread, with these to note:
- Stroke, six players, 10,000 hexes (fitted / zoomed): 6.2 / 6.6 ms before, 6.6 / 7.2 ms after. The 25 ms didn't show here.
- I did find a cause that grows with the map: every hex was looked at for hidden icons after each change. The engine's part of that stroke went from 4.3 to 3.4 ms.
- Painting with Hold on, 10,000 hexes, the engine's part: 13.9 ms a hex (up to 130) before, 0.6 after.
- A player's token move at 2,500 hexes: 83 ms before, 133 after in the tool's row, which waits for the player's page to go quiet. Until you see it move: 30 before, 31 after.

**7. Choices you would notice**

Mine:
- Opening Host Game... shares nothing; hosting begins with the first switch you turn on, so there is no Start Hosting.
- With Hold on, your new tokens wait for Release; moves still show at once, and hiding or removing a token is at once too.
- Approving a character shows it at once, Hold or not.
- Whispers between two players come back if their page is loaded again while you host; they are never saved and never shown to you.
- Players choosing a character get the built-in icons and yours that they can already see on the map.
- After three Denys, that address waits ten minutes.
- The page where a player picks a name has the map's name and your theme's colors.
- Under 1,440 px wide the toolbar's buttons sit a little closer together.

Gemini's that still hold:
- Portals to a Level or Scale you haven't opened don't show to players.
- At least one Level and one Scale always stay open.
- Hidden things show faded on your map.
- Tokens are off by default in Export Image....
- The Token Tool is `R` (`U` in Southpaw).
- A map never saved asks for a file name before hosting, and saves itself while you host.
- Your Undo skips players' moves, and says so when it leaves a token where a player put it.

**8. Still untried**

- A real tunnel: I checked the downloaded files' sums but, as you asked, never ran them.
- The tag `online-v1` and its download: the push was refused.
- A second computer, a phone, and the system's own Open and Save windows.
- Windows and Mac: this check ran on Linux.
- `Click here to start.exe` as Gemini rebuilt it. Its source changed only in the version number, so I didn't rebuild it.

**9. The zip**

https://github.com/jpaulo2004/Hexplore/archive/545263f6bcb903eaf13e7c4a2814d021ab7d5b76.zip
