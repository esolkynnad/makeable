---
name: building-in-teams
description: Use for assemblies with three or more modules that can be designed separately, such as gearboxes, machines, robots, vehicles, or devices with drive, housing and electronics, and whenever someone asks for several agents, builders and checkers, or parallel work on a design. Needs an approved concept.
---

# Building in teams

One lead fixes the interfaces. One builder makes each module. A different agent checks it. The lead puts everything together and checks the whole.

**Rule: whoever built a part does not approve it.** Builders see what they meant. Checkers see what is there.

Parallel work is only faster if modules meet at fixed numbers. Without a contract every builder guesses the other side, and all of them are right on their own.

## When not

One or two parts, or a concept that nobody approved yet: use `makeable:designing-parts` alone. A team costs several times the tokens.

## 1. Lead: split and write the contract

1. **Split by function, not by size**: housing, input shaft, output shaft, drive, electronics. A module has few contacts to others and can be checked alone.
   Two to six modules. Fasteners and bought parts belong to the module that holds them.
2. **One coordinate system** for the whole assembly. Every module is modelled in its final position.
3. **Give each module an envelope**, a box it must not leave. Leave air between moving modules.
4. **Fix every contact between two modules with numbers**: position, axis, both diameters, which side has the tolerance. Decide gaps here, with `fit.py`.
   For gears: module, tooth counts, centre distance, face width, profile shift, who gives how much backlash, and on which side a tooth stands.
5. **Fix the assembly order** and tool directions, because they decide which side of the housing is open. Check the order with the envelopes of the whole modules: does the widest place
   of one module get past the one that is already there? Otherwise a module goes in piece by piece, and the order has to say so.
6. **Follow each force out of the assembly.** What holds the whole thing while it runs? A reducer has to be held against input plus output torque. What connects to each open
   shaft end? No builder owns these points, so they go missing.
7. Write this to `contract.json`:

```json
{
  "modules": {
    "housing": {"files": ["housing/*.step"], "envelope": [0, 80, 0, 70, 0, 54]},
    "input":   {"files": ["input/*.step"],   "envelope": [2, 96, 10, 34, 14, 38]}
  },
  "interfaces": [
    {"name": "input bearing left", "type": "round", "at": [4, 22, 26], "axis": [1, 0, 0],
     "hole": {"module": "housing", "d": 8.4}, "pin": {"module": "input", "d": 8.0}},
    {"name": "lid seat", "type": "plane", "at": [40, 35, 50], "normal": [0, 0, 1],
     "below": "housing", "above": "lid"}
  ]
}
```

`envelope` is x0, x1, y0, y1, z0, z1. `at` is a point on the axis inside the contact, or a point on the plane. `normal` points from `below` to `above`.
Only the lead changes the contract. Read it once more against the concept: a wrong number here is built several times.

## 2. Builders: one per module, in parallel

Start the agent `makeable:module-builder` once per module. Its brief is everything it knows, so give it:

- goal of the whole and of this module, loads, material, process
- path to `contract.json`, the name of its module, the assembly order
- its own folder. It writes nowhere else

**Limit parallel work by memory, not by the number of modules.** CAD kernels are heavy: two or three at once on an ordinary computer, one with less than 4 GB free.
Modules that depend on each other's result come in the next wave. If that happens often, the split is wrong.

## 3. Checkers: a new agent for every module

Start `makeable:module-checker` as soon as a builder is done. Give it the requirements, the contract and the folder. **Do not give it the builder's report or your opinion**, or it will confirm them.

Collect the questions of the builders and answer them in the requirements, not in one chat. A question about something outside every module is a gap in your split.

The checker returns findings with a measurement and a place, and changes nothing. Send them to the **same** builder, which still knows its model. Then a checker looks again.
After three rounds stop: the contract or the split is wrong, and that is the lead's work.

## 4. Lead: put it together

1. `uv run "${CLAUDE_SKILL_DIR}/scripts/contract_check.py" contract.json`: every module inside its envelope, every contact where the contract says.
2. `makeable:checking-assembly` on all parts of all modules, with one plan. Each module that goes in as a unit is a group.
3. Function of the whole: ratio, travel, load path from input to output, tipping, weight. Module checks cannot see this.
4. One checker for the whole, again without your opinion.
5. `makeable:verifying-designs`, then show the person one result, not one per agent.

Never claim a module is fine because its builder said so. Read the checker's measurements.

## Thoughts that mean stop

| Thought | What is true |
|---|---|
| "The builders can agree on the bore among themselves" | They cannot see each other. It belongs in the contract |
| "The builder already tested it" | With the same misunderstanding it built it with |
| "I will tell the checker what to look for" | Then it finds that and nothing else |
| "All modules pass, so the assembly passes" | Most faults sit between modules |
| "A small change to the contract, only one builder needs it" | Both sides of the contact need it, and both checks run again |
