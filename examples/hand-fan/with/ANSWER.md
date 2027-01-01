# Hand-cranked fan "Two Circles"

The design is finished on the computer, but nothing has been printed yet. I chose the concept and the look myself, without your yes. A large circle blows and a small disc below it turns. Hold the handle in one hand and turn the knob facing you clockwise (arrow on the disc). Left-handers just swap hands.

- **Breeze:** about 2.2 m/s at your face, 30 cm away, at 100 turns a minute. That is a light wind you clearly feel. It is an estimate, ±25 %.
- **Effort:** about 6 N at the knob (like lifting 600 g), 3 W. At 80 turns it is 4 N and 1.8 m/s.
- **Fingers:** the widest guard opening is 5.0 mm; the test finger for children under 3 is 5.6 mm. Pressing 50 N on the front guard bends it 2.6 mm, and the blades are 5.5 mm away. The crank is a closed disc.
- **Size:** 405 x 172 x 115 mm, about 650 g. That is 50 g over my own target. I kept the walls at 1.6 mm because children will drop it.

**Print:** 11 PETG parts, no supports, 0.2 mm layers, about 560 g. Both shells lie on their outer face, turned 45° on the bed (249 x 249 mm, so no brim). Blades and disc go front down, handle upright. Use 4 walls for handle, gears and disc.

**Buy:** 6 bearings 695ZZ (5x13x4), 2 bearings 6802ZZ (15x24x5), 2 steel pins 5x20. Socket head screws: M5x60, M5x50, M5x40, 2 M4x16, 2 each M3x10, M3x16, M3x20, plus one countersunk M3x8. Nuts: 3 M5 lock nuts, 1 thin M5, 2 M4, 7 M3.

**Assemble** (`exploded.png`)
1. Front shell: nuts, large bearing, push the handle in from below, two M4 screws from inside.
2. Rear shell, lying on its back: nuts, large bearing, big gear with its M5 nut pressed in, pins, the two smaller gears with bearings, grease, gear plate, two M3x10.
3. Rotor with two bearings and the spacer tube: M5x50 from behind, lock nut in front. It must spin freely.
4. Push both halves together: four M3 screws from behind, M3x8 on top. Then the disc with its knob: M5x60.

**Clean and grease:** undo the M5x60, the four rear screws and the top one. The rotor is then open; its nut and two more screws lead to the gears.

**Please test first:** print the idler gear and check that a bearing presses in and the pin slides through. Then run it slowly and listen for rubbing. Not tested: noise, wear, a real drop, the slicer. Do not leave it in a hot car (PETG softens from about 70 °C).
If the crank ever jams, do not force it: the gear teeth give way first, at about 100 N. I assumed a 0.4 mm nozzle. The reasons are in `CONCEPTS.md` and `DECISIONS.md`.
