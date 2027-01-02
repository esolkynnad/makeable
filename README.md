<div align="center">

# makeable

**Claude can draw almost anything. makeable gets it to design things you can build.**

A Claude Code plugin that takes an idea for a physical thing from "I want a..." to a checked design:<br>
targets first, then concepts, then your yes, then a model that is measured before you see it.

[Install](#install) · [Example](#same-task-with-and-without) · [How it works](#how-it-works) · [Limits](#what-it-cannot-do) · [Details](docs/how-it-works.md)

![A hand-cranked fan comes apart into its pieces](docs/hero.gif)

<sub>Designed by Claude with makeable. The request was one sentence: "I want a hand fan to crank for hot days, without a battery and without a motor."</sub>

</div>

## The problem

Ask an AI for a gearbox and you get a good-looking gearbox. Then you notice that nobody can get the shaft in.

In a 2026 benchmark with 20 machine design tasks, 91 % of the designs by Claude Opus 5.5 passed the strength checks. Only 37 % could be assembled, and 4 of 100 passed every check
([paper](https://arxiv.org/html/2612.26367)). What is missing is a process and a measurement, not more formulas.

Coding agents got their process from skills such as [Superpowers](https://github.com/obra/superpowers). makeable does the same for things you print, saw, bend, mill, mould, cast and screw together.

## Install

```
/plugin marketplace add esolkynnad/makeable
/plugin install makeable@makeable
```

Then say what you want, in your own words and your own language:

> I can't open jam jars any more. Design me something for that.

> A drawer for my camper that locks itself while driving. As light as possible, with slides I can buy.

> A wardrobe from plywood. I own a circular saw, a jigsaw and a drill.

> This bracket broke. Here is a photo. Make it better.

You need [Claude Code](https://claude.com/claude-code) and [uv](https://docs.astral.sh/uv/), which runs the checks. Everything else is [optional](#optional-tools).

## How it works

1. **Understand.** What is it for, how is it held, what does it have to beat? The answers become targets with numbers, and they are frozen before the first shape, like a test that is written before the code.
2. **Search.** What can you buy, and what do buyers hate about it? Several agents then look for ideas without seeing each other's.
3. **Choose.** Different principles, compared in numbers. You see them and decide. Nothing gets built before your yes.
4. **Design.** Two or three directions for the look, as pictures. Then the real part, built from nothing and not patched together from the rough one.
5. **Prove.** Does every part go in? Does every screw have room for the tool? Where does it break first? Can the process make it? Scripts measure it.
6. **Hand over.** Exploded view, parts list, assembly guide, workshop drawing, and an honest list of what is still open. Bigger projects also get an interactive 3D page.

The size of the job decides how much of this you get. A quick test piece has three points to tick off. Something other people will use has more than forty.

## Same task, with and without

> I want a hand fan to crank for hot days, without a battery and without a motor.

[![The same sentence, Claude alone and Claude with makeable](examples/hand-fan/fan.jpg)](examples/hand-fan/README.md)

Claude alone builds the fan everybody knows. With makeable, the same Claude asks what makes a good hand fan, compares four principles in numbers and then builds a different one:

| | Claude alone | With makeable |
|---|---|---|
| Mass in the hand | 390 g | **260 g** |
| Twist on the holding wrist, same breeze | 0.12 Nm | **0.04 Nm** |
| Room in the bag | 266 x 157 x 122 mm | **202 x 194 x 59 mm**, it folds |
| Width of the breeze | 14 cm | **16 cm** |
| Drive | four gears in a greased box | **one cord, no gears** |
| Holding it | closed fist around a handle | **open hand under a strap** |

![Front, back with the hand strap, folded](examples/hand-fan/three-views.jpg)

Nobody typed "make it fold", "no gears" or "make it look premium". The person answered a few short questions and picked a concept and a look. makeable did the rest, from the targets to the parts list and
an [interactive 3D page](docs/crankwind.html) (download it and open it in a browser).

Calculated with the same formulas for both fans, one run each, not built yet. [The whole comparison](examples/hand-fan/README.md)

## Any process, any size

Sheet metal, milling, turning, injection moulding, casting, composites, metal printing, filament printing, wood with a hand-held saw: 15 groups of processes have their own rules. For every other one,
makeable works through nine questions and plans a test piece. One project can mix several.

Something big, such as a van conversion, is first planned as a whole with shared budgets for mass, room and money. Then each job in it gets its own process.

## What is inside

| | |
|---|---|
| **11 skills** | From finding ideas and choosing concepts to materials, calculation, assembly, manufacturing and documents. Claude picks the right one by itself |
| **4 agents** | One looks for ideas, one judges work it did not design, one builds modules, one checks them |
| **Measured checks** | Assembly order, tool access, undercuts, draft, bend radii, overhangs, wall thickness, stress and tipping |
| **Simulations** | Bending, milling, demoulding, freezing and printing, step by step |
| **Two hooks** | They refuse a finished model while concept or design are open, and they stop Claude from ending with open points |

[All skills, commands and tests](docs/how-it-works.md)

## What it cannot do

This is version 0.1, and it is a draft.

- **It does not replace a qualified engineer.** Do not use results unchecked where a failure can injure someone.
- **The example has not been built.** The checks are geometry and estimates. A printer, a saw or a shop has the last word.
- **The simulations know shapes, not physics.** No spring-back, no flow, no forces on thin walls.
- **It takes its time.** In the example, Claude alone was done after 27 minutes. With makeable it took many hours, and Claude wrote more than eight times as much.
- **Electronics, approvals and complex joints** are not covered yet.

## Optional tools

Without these, makeable draws simpler pictures and everything else still works.

- [Sculta](https://github.com/wrong-nebula/sculta): studio pictures in about two seconds. A few MB, needs Node.js, GPL-3.0 in version 0.5.1, not part of this plugin.
  `npm install --ignore-scripts --prefix ~/.local/share/sculta sculta-3d@0.5.1`
- [Blender](https://www.blender.org): pictures with real light and printed layers.
- [text-to-cad](https://github.com/earthtojake/text-to-cad): a good partner for modelling. Plain build123d or CadQuery works too.

## Your data

makeable has no server and collects nothing. Your machines, materials and prices stay on your computer in `~/.makeable`. uv downloads Python packages on the first run, and Claude searches the web for products and sources.

## Join in

Did you build something with it? [Open an issue](https://github.com/esolkynnad/makeable/issues) with a photo, above all if it did not fit. Measured gaps and failed parts help more than praise.

## License

[MIT](LICENSE). The 3D page contains [three.js](https://threejs.org) (MIT) and the font [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) ([licence](skills/documenting-designs/assets/hanken-grotesk-LICENSE.txt)).
