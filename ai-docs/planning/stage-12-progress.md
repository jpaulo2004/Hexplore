# Stage 12 progress: Stage 12 complete
Base: GitHub main bf27809 (Stage 11 and docs; tests: 657 passed with Pillow; 656 run, 17 skipped without, pefile installed; Python 3.9 and 3.12)
Work branch: stage-12-steps (squashed into main; not deleted, see below)
Final: GitHub main 692466a "Hexplore Stage 12" (pushed and checked). Hand-off: claude/stage-12-handoff.md. Zip: hexmap-stage12.zip (sent in the chat).

## Done
- 12.01 The engine's door. Commit: 303daa2. Tests: 673 passed (672 run, 17 skipped without Pillow; 3.9 and 3.12).
- 12.02 The window. Commit: 59e8536. Tests: 684 passed (683 run, 17 skipped without Pillow; 3.9 and 3.12). Keys in a real window are tested from 12.03.
- 12.03 The test bench. Commit: 1000f2e. Tests: 695 passed (694 run, 17 skipped without Pillow; 3.9 and 3.12); 13 of them in Chrome (none skipped here).
- 12.04 The map: hexes and the view. Commit: 65d22a7. Tests: 717 passed (716 run, 17 skipped without Pillow); 35 in Chrome.
- 12.05 The map: icons. Commit: f82a38b. Tests: 731 passed (730 run, 17 skipped without Pillow); 45 in Chrome.
- 12.06 The map: drop shadows, with full-width ends. Commit: ce89b64. Tests: 742 passed (741 run, 17 skipped without Pillow); 51 in Chrome. Old test changed: test_stage11 band shapes' free end.
- 12.07 The map: routes, portals and image layers. Commit: 34f2478. Tests: 750 passed (749 run, 17 skipped without Pillow); 57 in Chrome.
- 12.08 The map: Levels and Scales. Commit: 755e2f3. Tests: 758 passed (757 run, 17 skipped without Pillow); 63 in Chrome.
- 12.09 The map: borders on top, and the pan test. Commit: e3961c4. Tests: 765 passed (764 run, 17 skipped without Pillow); 70 in Chrome.
- 12.10 The frame (menus, toolbar row, Level control, breadcrumb, left panel and divider, floating panel piece, stash, tooltips, interface icons from SVG, status bar). Commit: a974dc2. Tests: 783 passed (782 run, 17 skipped without Pillow); 86 in Chrome.
- 12.11 File and Edit (New, Open, Save, Save As, Quit with today's questions; Undo, Redo, Clear Paint, Clear Selection; Auto-expand Canvas; start map). Commit: 5f62f49. Tests: 802 passed, 1 skipped (the Starter Map test, which needs HEXPLORE_STARTER_MAP; run by hand: passed both ways, file unchanged); 800 run, 18 skipped without Pillow; 93 in Chrome.
- 12.12 Shortcuts (Orthodox and Southpaw, changed keys, unbuilt commands keep their keys, today's rule while typing, F10). Commit: 1982f38. Tests: 810 passed, 1 skipped (Starter Map); 809 run, 18 skipped without Pillow; 101 in Chrome.
- 12.13 Themes (eleven light themes, five dark ones named "(Dark)", View > Theme in Dark and Light sections, light grey empty hexes, contrast checked in all 23). Commit: 5fb5016. Tests: 823 run (822 without Pillow); old tests changed: test_stage10 NAMES, test_gui_stage10 theme editor copy name; 104 in Chrome.
- 12.14 The hover window (outline, floating or docked, folds, routes and portals, View menu items, status bar; the engine says the old screen's words, checked hex by hex). Commit: 83b0480. Tests: 834 passed, 1 skipped (Starter Map); 833 run, 18 skipped without Pillow; 112 in Chrome. perf12 hover at 10,000 hexes: 4.4 ms median, the map drawn 0 times.
- 12.15 Select (click, Ctrl+click, Ctrl+drag, Shift+drag box, drag pans, Esc; yellow selection; Overlays on selected hex: Neighbors and Line to cursor; each screen its own). Commit: 5311db4. Tests: 841 passed, 1 skipped (Starter Map); 840 run, 18 skipped without Pillow; 116 in Chrome.
- 12.16 Swatch Tool (palette picker, strip with chips showing each swatch's icons, strokes as one undo step, Shift+click fill, Shift+wheel, Air and Void, photo swatches; auto-expand in the engine). Commit: f82ef67. Tests: 851 passed, 1 skipped (Starter Map); 851 run, 18 skipped without Pillow; 121 in Chrome.
- 12.17 The launchers (both from one source, Stage 12, tested under Wine 9.0 with a stand-in pythonw), restart test, the swatch row hidden until its tool is picked, messages to a screen sent at once (TCP_NODELAY), perf12 with Auto-expand off; README, hand-off, screenshots, perf table. Step commits: 4c28472, f0100cd; squashed as main 692466a "Hexplore Stage 12". Tests: 859 passed, 1 skipped (Starter Map; run by hand: passed both ways, file unchanged); 859 run, 18 skipped without Pillow; 123 in Chrome; Python 3.9 and 3.12.

## Next
- Stage 13 (claude/rebuild-plan.md).

## Notes for the next chat
- The work branch stage-12-steps could not be deleted from this chat (git push --delete was cut off; the GitHub API answered "Write access to this GitHub API path is not permitted through this proxy"). Everything on it is in main 692466a: delete it on GitHub's Branches page or from the director chat. The hand-off in the zip and the commit says it was deleted; the project's copy says it wasn't.
- The user's Stage 11 user_data couldn't be reached (chat linked to PC p1; the folder is on p3): the zip and the commit carry the repo's user_data/.
- Not in the commit (as the brief says): ai-docs/planning/stage-12-dev-notes.md (it was only on the work branch, last at f0100cd's parent tree).
