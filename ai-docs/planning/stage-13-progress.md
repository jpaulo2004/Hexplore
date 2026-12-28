# Stage 13 progress
Base: GitHub main 941cabd (code: 692466a, Stage 12; tests: 859 passed, 1 skipped; here 860 run with the Starter Map set, all passed)
Work branch: stage-13-steps (each step also on main, from 2026-12-04)

**Stage 13 complete.** main = 174ef66 "Hexplore Stage 13" (checked after a fetch). Hand-off: `claude/stage-13-handoff.md`.

## Done
- 13.00 Drop shadow ends. Commit: 10b3a27. Tests: 872 passed (Starter Map set; 3.12 + Pillow); 129 in Chrome. On main since 2026-12-04 (put there by the director).
- 13.01 The Icon Tool. Commit: e4f90c2 (on stage-13-steps and main). Tests: 889 passed (Starter Map set; 3.12 + Pillow); 137 in Chrome.
- 13.02 Landmark icons. Commit: 24b8876 (on stage-13-steps and main). Tests: 905 passed (Starter Map set; 3.12 + Pillow); 141 in Chrome.
- 13.03 Move. Commit: b13280e (on stage-13-steps and main). Tests: 915 passed (Starter Map set; 3.12 + Pillow); 145 in Chrome.
- 13.04 The Route Tool, and the lit route. Commit: da4f3d7 (on stage-13-steps and main). Tests: 932 passed (Starter Map set; 3.12 + Pillow); 151 in Chrome.
- 13.05 Erase. Commit: f959d54 (on stage-13-steps and main). Tests: 946 passed (Starter Map set; 3.12 + Pillow); 158 in Chrome.
- 13.06 The Portal Tool. Commit: de66b20 (on stage-13-steps and main). Tests: 957 passed (Starter Map set; 3.12 + Pillow); 163 in Chrome.
- 13.07 The preview card: swatches. Commit: 4d4877b (on stage-13-steps and main). Tests: 964 passed (Starter Map set; 3.12 + Pillow); 167 in Chrome.
- 13.08 The preview card: icons and route styles. Commit: eedaf77 (on stage-13-steps and main). Tests: 969 passed (Starter Map set; 3.12 + Pillow); 169 in Chrome.
- 13.09 Hold Space to freeze every hover effect. Commit: 7081823 (on stage-13-steps and main). Tests: 979 passed (Starter Map set; 3.12 + Pillow); 176 in Chrome.
- 13.10 The launchers, hand back, and GitHub. Commit: 174ef66 "Hexplore Stage 13" (on stage-13-steps and main). Tests, all four configurations: 982 passed with Pillow (3.9 and 3.12, Starter Map set, none skipped); 981 run, 18 skipped without Pillow (3.9 and 3.12); 176 in Chrome. Launchers tested under Wine 9.0. Zip `hexmap-stage13.zip` sent to the user.

## Next
- Stage 14 (no brief yet). The work branch `stage-13-steps` is left on GitHub (this connection can't delete branches); it holds nothing main doesn't.

## Notes for the next chat
- Run the suite under `xvfb-run -a` with Xvfb's default screen (a 1600x1000 screen fails two Stage 7 GUI tests). Working notes: `ai-docs/planning/stage-13-dev-notes.md` (now on main).
- 2026-12-04, the director: the user asked that "the end of every step should be merged into main". From 13.01 on, each step went to `stage-13-steps` and then to `main` (`git -c push.negotiate=true push origin stage-13-steps:main`); 13.10's commit is "Hexplore Stage 13", with no squash.
