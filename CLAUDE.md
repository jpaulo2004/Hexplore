# CLAUDE.md: for Claude Code sessions on Hexplore

Hexplore is a hex-map maker: a Python engine (`hexmap/`) and a browser screen
(`hexmap/screen/`) it serves. The old tkinter screen (`hexmap/legacy_ui/`) was removed
after Stage 15: its code is at the git tag `old-screen`, and its words and pictures are
in `docs/planning/legacy-inventory/`. "As today" from now on means what the new screen on
`main` does. A `legacy_ui/...` path in a comment means the old screen at the tag
`old-screen`.

- **Your prompt names your job and the file to read.** Read that file first, then
  `docs/planning/standing-rules.md`, sections 0, 2, 3 and 5.
- **`AGENTS.md`** has the tests, the word test and the house rules pieces trip on. It is
  written for outside AIs: where it differs from your prompt, your prompt wins.
- **Only Claude puts work on `main`,** after the whole suite passes. Commit as
  `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`. No force-push. Branches are
  deleted by the director, not by you.
- **Stage 16** is being built by Gemini on `gemini-stage-16`
  (`docs/planning/stage-16-prompt.md`). Don't touch that branch unless your prompt says so.
  Stage 15 is built and checked (`HANDOFF_STAGE15.md`; `docs/planning/stage-15-check-reply.md`).
- No em dashes, and never the words "genuine" or "genuinely", in replies, docs, comments and
  new app text. No lines of explanation under controls.
