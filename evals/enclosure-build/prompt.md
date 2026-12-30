---
max_turns: 120
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
tags: [build]
runs: 1
---
Build a 3D printable enclosure for a circuit board: 60 x 40 mm, 1.6 mm thick, parts up to 12 mm high on top, four 3.2 mm holes 3.5 mm from the edges, USB-C socket in the middle of one short side.
The lid is held by M3 screws. The board has to be exchangeable. The concept is approved: a flat box, board screwed to posts, lid on top. No questions possible, decide the rest yourself.

Deliver in out/: one STEP file per part in assembled position, screws and board included as simple bodies, and assembly.md with the assembly order and what you checked.
`uv` is available for running Python with packages, build123d works.
