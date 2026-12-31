# Measuring what is already there

Most parts fit onto something: a table, a pipe, a broken part, a device. A wrong size here makes everything after it worthless. So **ask for real sizes before the clean build**, and use a guess only in the concept, marked as a guess.

## In this order

1. **Maker's drawing or 3D model** of the thing. Search first. Better than any photo.
2. **Caliper by the person.** Ask for at most five sizes at once, each with a picture or one sentence that shows where: "outer diameter of the tube, 2 cm above the end".
3. **Photo with a ruler** lying in the same plane as the measured edge, taken straight from the front from at least 1 m, zoomed in. Good for shapes and hole patterns, about 1 to 2 percent off (from practice, not measured). Without a scale a photo gives proportions only.
4. **Scan.** Good for free shapes. Holes, edges and flat faces are measured by hand anyway.

## Getting it right

- **Three times, at different places**, turned by 90 degrees on round things. Take the largest for "must go through", the smallest for "must hold".
- **Hole distance:** measure outer edge to outer edge and inner edge to inner edge, then take the mean. Not from centre to centre by eye.
- **Radius:** paper template or a printed set of arcs. **Angle:** three lengths of a triangle. **Thread:** outer diameter and distance over ten turns.
- Soft, worn or painted things change: ask how it looks where nothing has touched it.
- People tend to measure too small with a tape. A size that decides about drilling or a tight fit is confirmed a second time.
- **Round numbers are likely** for things made by people: 24.8 is probably 25 with wear or paint. Write down both.

## Check before you build

Print or cut a **thin gauge**: only the outline or the hole pattern, 1 to 2 mm thick, ten minutes. It costs less than one wrong part. For a gap, a comb with steps of 0.1 or 0.2 mm.

## A broken part as model

Why did it break? Copying it copies the fault. Look at the crack: where it starts, which way the load came. Then keep the interfaces, and design the rest anew.
A sketch or photo of an idea shows intent, not sizes: say back in one sentence what you read from it, and which sizes you assumed.

Origin: common workshop practice, [P]. Measured results go into `workshop.json`, see `scripts/workshop.py`.
