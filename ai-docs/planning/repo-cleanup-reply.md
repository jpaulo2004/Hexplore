# Claude Code: the repo cleanup

Done on 2026-12-28.

## 1. The commits

The branch `repo-cleanup` and `main` are at the same commit, the one that adds this file
("Repo cleanup: the reply"). Under it: `fcff3b5` "Repo cleanup: the new paths" and `1262a6f`
"Repo cleanup: move everything for AIs into ai-docs/", on top of `9d4baab`. The branch
`repo-cleanup` is left for the director to delete. `director-stage-17` was not touched.

## 2. What moved, what was removed

- **Moved, 365 files:** the hand-offs of Stages 1 to 16 and the two director hand-offs to
  `ai-docs/handoffs/`, the rest of `docs/planning/` to `ai-docs/planning/`, the screenshots to
  `ai-docs/screenshots/stage-N/`, the mockups and the brief to `ai-docs/mockups/` and
  `ai-docs/briefs/`, and `legacy-inventory/` (101 files) to `tests/legacy-inventory/`.
- **Removed, 9 files, all named in the prompt:** `docs/planning/stage-5-handoff.md` to
  `stage-11-handoff.md` (`cmp` said each was the same, byte for byte, as its
  `HANDOFF_STAGEN.md`), `HANDOFF_STAGE12.md` (the older copy) and `docs/planning/README.md`.
- **New:** `ai-docs/README.md`, with the table of old paths to new.
- **Found that the table didn't name:** nothing. Stage 11 has no screenshots folder in the
  repo and never had one; the docs that name it now say `ai-docs/screenshots/stage-11/`.

## 3. The code and test files whose paths changed

- Tests: `stage12_helpers.py`, `test_stage14.py` (paths the tests read); `test_screen_find.py`,
  `test_screen_images.py`, `test_screen_stage12.py` to `test_screen_stage15.py` (comments).
- Dev tools: `shot13.py`, `shot14.py`, `shot15.py` (the default screenshot folders, and the
  mockup `shot13.py` opens).
- App: `hexmap/screen/main.js`, two comments. Nothing in the app behaves differently.
- Docs outside `ai-docs/`: `README.md`, `CLAUDE.md`, `AGENTS.md`, `launcher/build.md`.

## 4. The test runs (Linux, headless Chrome, side by side)

- **3.12 with Pillow:** "Ran 1154 tests in 945.433s", "FAILED (failures=2)".
- **3.9 without Pillow:** "Ran 1154 tests in 999.730s", "FAILED (failures=3, skipped=5)".

| Failure | Run | Why |
|---|---|---|
| `Step1202RealKeysTest.test_browser_keys_in_an_app_window` (Ctrl+Tab) | both | Known on Linux, named in the prompt |
| `Step1202KeysTest.test_every_default_key_reaches_hexplore` (Shift+Tab) | 3.12 | Known on Linux, named in the prompt |
| `Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` ("5 != 2") | 3.9 | Not from this job: an old now-and-then failure (`stage-16-prompt.md` names it). Run again with 3.9, it failed 2 times in 5 on the old `main` and 3 in 5 on the branch |
| `Step1512IconPalettesScreenTest.test_icon_palettes_and_icon_tool_plus_and_context_menu` (a toast waited for in vain) | 3.9 | Not from this job, but not on any list before: run again with 3.9, it failed 2 times in 17 on the old `main` and 2 in 11 on the branch |

No test was changed beyond its paths, skipped or loosened.

## 5. What's left

- **Old paths still named:** only in `ai-docs/README.md` (its table), in
  `ai-docs/planning/repo-cleanup-prompt.md` (left as written, since new paths would make its
  own table meaningless) and here. None of the owner's quoted words named an old path.
- **The two now-and-then tests** (the last two in the table) are worth a fix at some point:
  they can make a good build look broken.
