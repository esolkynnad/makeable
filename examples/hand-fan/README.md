# Example: a hand-cranked fan, without and with makeable

![Both fans](fan.jpg)

Same [task](TASK.md), same model (Claude Opus 5.6, effort medium), same empty folder, no other skills. Nobody answered questions. One run without the plugin, one with it.
Both pictures use the same colours and the same light.

**In short:** with makeable the fan is about 220 g lighter, moves about three times as much air and its first gear pair carries about twice the load. Without makeable the air jet is faster, the crank
is a little easier to turn, and the run cost less than half. Nothing has been printed.

## Numbers

| | Without | With | Better |
|---|---|---|---|
| Air flow | 17 to 22 l/s | 52 to 69 l/s | with |
| Air speed at the face, mean over the jet | 2.5 to 3.3 m/s, 15 cm wide | 1.6 to 2.2 m/s, 25 cm wide | without |
| Air speed at the face, centre of the jet | 6.7 to 8.5 m/s | 2.6 to 3.4 m/s | without |
| Force at the knob | 3.9 to 5.1 N | 5.3 to 6.2 N | without |
| Mass in the hand | 890 g, its message says 600 g | 670 g, its message says 650 g | with |
| Bending stress in the first gear pair, 100 N at the knob | 60 MPa | 31 MPa | with |
| Parts, printed and bought | 12 + 42 | 11 + 35 | with |
| Height | 308 mm | 405 mm | without |
| Time | 35 min | 42 min | without |
| Tokens written, cost | 70,000, $2.41 | 130,000, $5.61 | without |

All at 100 turns a minute and 30 cm from the face. We calculated both fans afterwards with the same losses, the same jet law and the same mass model ([air.py](check/air.py), [mass.py](check/mass.py)).
The ranges hold 80 % of the results when the uncertain values vary. They are estimates, not measurements.

Both models have no overlaps, and the assembly check finds a way in for every part.

## Same six places

![Six places on both fans](details.jpg)

makeable is not clean either. Its grip is a solid block and counts on infill from the slicer, two screws cut into the chamfer, and the seat of the crank has sharp inner corners like the other one.

## What the process changed

- **Targets before the shape.** The run wrote down seven numbers first, among them at least 2.0 m/s at the face, 45 l/s, at most 10 N at the knob and 600 g. It met six by its own calculation and says that it missed
  the mass. In our calculation the air speed is at the limit, 1.6 to 2.2 m/s. The run without makeable gives air speeds in its message, but its log holds no calculation for them.
- **Three principles, one calculation.** [CONCEPTS.md](with/CONCEPTS.md) compares a rear crank, two circles and a side crank. Breeze and force are nearly the same for all three. Posture, drive and look decided.
- **How it is held.** The crank sits in front, below the air, so the forearm stays straight. A closed disc replaces the arm, so nothing can hit or trap a finger.
- **Reasons on paper.** [DECISIONS.md](with/DECISIONS.md) says what was chosen, what was given up and when to decide again.

![Exploded view, made by the run with makeable](exploded.png)

## Read this with care

- One run each. Another run gives another fan.
- It is the third run with makeable on this task. We improved the plugin after the earlier ones, with rules for every part and not for fans. The run without makeable is the first and only one.
- We chose the six places on the fan without makeable first, then looked at the same places on the other one.
- The air calculation uses the blade model that the run with makeable wrote ([rotor.py](check/rotor.py)), and a textbook formula for the blower.
- The task asked for a message of at most 25 lines, so the run skipped the overview of two or three pages.

## Files

`without/` and `with/` hold the source and the original message of each run. Each `design.py` writes the STEP files: `uv run --no-project --python 3.12 --with build123d python design.py`
