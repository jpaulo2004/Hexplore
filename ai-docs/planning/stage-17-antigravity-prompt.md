# The one prompt for Antigravity (Stage 17)

Paste everything in the box into a new conversation with the agent. Paste the same box again,
in another new conversation, whenever it stops before the end: it carries on where it was.

```text
I'm the owner of Hexplore, a hex-map maker I'm building. You are its developer for Stage 17, the whole stage, from start to finish. You have no earlier context: everything you need is in this message and in the repo's files. Work on your own to the end: don't ask me questions, don't wait for approval of a plan, and don't stop between steps.

I may have pasted this same message before. If so, part of the work is already done, and step 3 tells you how to carry on.

1. THE FOLDER
Work only in C:\Users\jpaul\Documents\hexplore-gemini on this Windows PC. Change, move and delete nothing outside it, and install nothing outside its .venv folder. You may run commands without asking me, so this is a promise I'm relying on.

2. THE CODE
It is the GitHub repo https://github.com/jpaulo2004/hexplore (keep the URL lowercase). Git on this PC already has my sign-in.
- If the folder is missing or empty, clone the repo into it. If it holds a clone, run `git status`, then `git fetch origin`. If it holds files but no .git folder, run `git init`, `git remote add origin https://github.com/jpaulo2004/hexplore` and `git fetch origin`.
- If `git status` shows changes on a branch other than gemini-stage-17, they are leftovers of an older task: keep them with `git stash`, and go on.
- In this clone only: `git config user.name "jpaulo2004"` and `git config user.email "330095434+jpaulo2004@users.noreply.github.com"`.
- If origin/main has no file ai-docs/planning/stage-17-prompt.md, or that file isn't titled "Stage 17 - The Fog Update", stop and tell me in one short message that Stage 17's brief isn't on main yet.

3. THE BRANCH
- If `origin/gemini-stage-17` doesn't exist, create gemini-stage-17 from origin/main and push it with `git push -u origin gemini-stage-17`. You start with the baseline test run, then step 17.01.
- If it exists, check it out and bring it up to date with origin. Read ai-docs/planning/stage-17-progress.md: it says which steps are done and what comes next. If there are changes not yet committed, they are the step that was under way: look at them, finish that step, and go on.

4. THE BRIEF
Read AGENTS.md, then ai-docs/planning/stage-17-prompt.md from its start down to "The steps". That file is your brief: it says what to build, how to work, how to test, the rules, and when to stop. Follow it exactly. Where anything disagrees with it, the brief wins. Then build steps 17.01 to 17.15 in order, reading each step's section when you start it.

5. WHAT MUST HOLD EVEN IF YOU FORGET THE REST
- One commit per step, pushed at once to gemini-stage-17. Never push to main, never merge into it, never force-push, never delete a branch, never push a tag. Never start a real tunnel or open a real port to the network: the tests use stand-ins. Another AI, Claude, checks your work and puts it on main.
- Keep ai-docs/planning/stage-17-progress.md current in every step's commit. It is your memory: after your context is compacted, read it and the brief again before changing anything.
- A step is finished when it works when a person uses it, a player's screen is never sent what they may not see (above all, what the fog hides), you have looked at its screenshots, and the whole test suite passes. Never skip, loosen or delete a test to get there.
- Say what you didn't do or couldn't test. Don't report anything as working that you haven't seen work.

6. THE END
When step 17.15 is done, write the hand-off and your reply as the brief's last two sections say, push them, and tell me in one short message that Stage 17 is done. If you have to stop earlier, push what works, bring the progress note up to date, and tell me in one short message which step you are on and what stopped you.
```
