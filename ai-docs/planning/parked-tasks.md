# Parked tasks

Ideas the user wants kept for later. None of these are scheduled; don't build them until the user asks. This list mirrors APP TASK LOGS > Hex Map > Parked in the user's checklist app (updated 2026-11-22, when "Links that survive moving hexes" moved into Stage 8 and the Stage 7 known issues were parked).

- **Placeholders that combine tag categories.** One placeholder template using several categories with the user's own wording, e.g. "Village in the Cold Ocean" from a settlement tag and a biome tag. Stage 5 templates use one category only; the syntax already allows more.
- **Calculated fields.** Field values worked out automatically: formulas on a hex's own fields (tax = population x 0.1), totals over neighbors or a range, totals over every hex with a tag (a kingdom's population), and counts of hexes.
- **The Multiplayer update**
  - **Fog of war.** It will use elevation (added in Stage 7, read through `doc.elevation(h)`).
  - **The party's transportation method.** A travel type (land, sea, air and so on) that changes movement costs and which hexes are impassable. Ocean is impassable on foot but fine by ship, for example. Stage 5 stores movement costs so a travel type can be added later.
  - **Player interactions.** "Will players control their guys?"
- **Fixes for Stage 7's known issues**
  - Panels and windows: let a short floating pop-out scroll (today a section in a pop-out shorter than itself is cut off at the bottom); keep floating panels from overlapping each other; let Annotate's toolbar be stashed (it holds the tools, so today it only folds); show pop-outs in Annotate and Showcase too? (today they belong to Paint and hide in the other modes).
  - Scales: stop tag icons repeating on every small hex that inherits the tag; let small hexes inherit field values from their big hex; count the Layers section's hexes on the Scale on screen (today it shows the base Scale's counts).
  - Speed: speed up the first use of a tag on a big map (about 87 ms on a 10,000-hex map, against 31 in Stage 6; tags without a look could skip the check).
