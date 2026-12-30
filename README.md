# makeable

A Claude Code plugin that gives Claude a design process for physical parts. Coding agents have process skills such as
[Superpowers](https://github.com/obra/superpowers). makeable does the same job for things you print, screw together and pick up.

> **Draft, version 0.1. Not a substitute for a qualified engineer.** Do not use the results unchecked where a failure can injure someone.

## Why

Claude can already draw a gearbox. In a 2026 benchmark with 20 machine design tasks, 91 % of the designs by Claude Opus 5.5 passed the strength checks, but only 37 % could be
assembled, and 4 of 100 passed every check. A checklist of design rules raised the pass rate for design rules from 42 % to 73 %
([paper](https://arxiv.org/html/2612.26367)). What is missing is a process and a measurement, not more formulas.

## Skills

| Skill | Does |
|---|---|
| `designing-parts` | Requirements, two or three principles, rough model, concept card. Stops until you agree. Then builds the real part from nothing |
| `checking-assembly` | Finds an order in which every part goes in. Reports trapped parts, screws without tool access, overlaps and parts nothing holds |
| `designing-for-fdm` | Walls, gaps, snap-fits, screws, strength and material for filament printing |
| `verifying-designs` | Mesh, overhang, tipping, uneven walls, kinks and slivers, measured before you see the part |
| `building-in-teams` | For assemblies with several modules: one contract with fixed interfaces, one builder per module, a different agent as checker |

The plugin also brings two agents. `module-builder` builds one module to the contract. `module-checker` measures work that somebody else built and changes nothing.

## Install

```
/plugin marketplace add esolkynnad/makeable
/plugin install makeable@makeable
```

The check scripts run with [uv](https://docs.astral.sh/uv/), which fetches the Python packages on first use. For modelling, the
[text-to-cad](https://github.com/earthtojake/text-to-cad) plugin fits well, but plain build123d or CadQuery works too.

## The assembly check

```
uv run skills/checking-assembly/scripts/assembly_check.py base.step lid.step screw.step --plan plan.json
```

A part that moves in a straight line hits another part exactly if, on some line parallel to the path, the other part ends behind the start of the moving one. Two depth maps
per direction answer that for the whole path, so thin walls are never stepped over. Taking parts out never blocks others, so removing them one by one finds an order if one exists.

It covers straight insertion along 26 directions plus your own. It does not cover turning or two-step insertion, parts located twice, room for the hand, or strength.

## Where the numbers come from

Every table names its origin: source, textbook or house value. House values come from a small number of prints on few machines. Your own measurement wins.

## Tests

```
uv run tests/test_assembly_check.py
uv run tests/test_contract_check.py
claude plugin eval . --allow-tools Bash Write Edit --scaffold
```

The eval suite needs a sandbox for shell tools, so it runs on Linux and macOS, not on Windows.

## License

MIT
