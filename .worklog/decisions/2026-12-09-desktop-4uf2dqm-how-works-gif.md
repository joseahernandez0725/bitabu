---
type: decision
id: 2026-12-09-desktop-4uf2dqm-how-works-gif
status: confirmed
stage: STAGE_22
affects:
  - scripts/how_it_works_gif.py
  - docs/img/how-it-works.gif
  - README.md
supersedes: 
---
The README opens with a GIF of half a minute on the demo: a ticked task whose code changed later, bitabu demo, bitabu stale naming the task and the commit, context_for before an edit with the pitfall and who knows the file, and the view with two people and the stale task in red. scripts/how_it_works_gif.py makes it from the real outputs of those commands on the demo (sections left out are marked with an ellipsis) and from screenshots of the demo's view, with Pillow and ffmpeg, which are tools for the README and not BitaBu dependencies.
Why: A judge or a newcomer sees what BitaBu does before reading a line or watching the video; the frames are what the demo prints, so the GIF cannot drift from the product without the script showing it.
