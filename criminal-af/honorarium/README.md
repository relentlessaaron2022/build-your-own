# The Honorarium

A living document to our fallen icons. Part of Relentless Aaron's Criminal AF, on the build-your-own site.

Live page: https://relentlessaaron2022.github.io/build-your-own/criminal-af/honorarium/

## How the page works

- **Hero panel (Newly Lost):** rotates the first four icons in the data file, newest loss first. Changes every 7 seconds, pauses on hover, dots let a reader jump.
- **Three-up stack (The Never Forgotten):** shows the three icons that follow the current hero icon.
- **The Record So Far:** every icon, newest first.
- **Micro-pages:** one page per icon at `honorarium/<slug>/`, with the life, the work they left us, and the sources the facts were checked against.
- **Portrait plates:** typographic plates with a monogram and a motif line drawing. No news photos are used anywhere on these pages.

## Adding an icon (the daily workflow)

1. Verify the facts against at least two reputable sources (family statement, AP, CNN, People, USA Today, Deadline, TMZ with family confirmation). Death date, age, place, and the key works all get checked before anything is written.
2. Open `icons.json` in this folder. Copy one entry in the `icons` list. Change every field. Put the new entry at the TOP of the list (newest first).
3. Run the generator from `~/workspace/portfolio-build/`:

   ```
   python3 build-honorarium.py
   ```

   It rebuilds the index and every micro-page.
4. Push the changed files to `relentlessaaron2022/build-your-own`, branch `live/batch1`, with `/opt/hatch/bin/github push-files` (NUL-delimited paths file).
5. Fetch the live page and the new micro-page to confirm they landed.

To add an older icon (someone who passed long ago), put the entry in the list at the position their death date belongs, so the record stays newest first. The hero always shows the top four, so older additions land in the archive without pushing the newly lost out of the hero.

## Copy rules

Relentless's voice: calm, measured, "you/your" where it fits. No em dashes. No banned words (yo, in a world where, ain't, "it's not just about," "In conclusion," delve, embark, tapestry, robust, seamless, transformative, moreover, furthermore, however). Facts stay factual. If a detail is not in the sources, it does not go on the page.
