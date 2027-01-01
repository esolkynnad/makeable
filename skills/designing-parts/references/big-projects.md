# Big projects: a van conversion, a workshop, a kitchen, a machine

Nobody designs a van conversion. Somebody designs a bed, a kitchen block, a cupboard, a floor and a table that share one space, one mass budget and one way in through the door. So the whole gets a plan, and each job in it gets the full process.

## 1. The whole first, as a study

Folder of the project, `checklist.py start --goal study --process open ...`. It ends with a plan and builds nothing. What it has to settle:

1. **The wish and a day in use.** Play one whole day through, from waking up to packing away. It shows what is needed at the same time, and what may share its place.
2. **The space as it really is.** Measure it or scan it (`measuring.md`): widths at several heights, curves, slopes, fixing points, what must stay reachable. Existing buildings and vehicles are never square. Model it as a body that is never changed.
3. **Budgets that all jobs share:** mass and where it sits, room, money, time, power, water. Give each job its share, as a target in its own `targets.json`. Keep a reserve of 10 to 20 % back (house rule).
4. **Two or three layouts** with simple boxes, with a person standing, sitting and reaching. Then tape or cardboard in real size on the real floor. ASK: the person walks through it.
5. **Rules and trades.** List everything that needs approval, a certificate or a professional, such as gas, mains voltage, pressure, seats and belts, load on a roof or wall, escape and ventilation. Look up the rule for this country and this use, name the source and the date. makeable plans the space for it and stops there.

## 2. Cut it into jobs

- A job is something that can be used or tested alone: the bed, not the left bed panel. Each says what it is for, its envelope, its share of the budgets, its process or processes, and what it touches.
- **Fix the contacts in numbers before the first job starts:** position, holes, which side gives way if the space is not straight. `contract.json` of `makeable:building-in-teams` does that.
- **Each job chooses its own process.** Wood for the cupboard, bent sheet for the bracket, a print for the cable clip, sewing for the cushion, and bought parts wherever they are good enough. Share stock, screws, edge radius, colours and handles, so that it looks like one thing.
- Buy before you make: hinges, slides, locks, tanks and pumps are bought. Order them before the job that holds them, and measure the real ones.

## 3. Order

1. First what everything else stands on or what disappears behind it: insulation, cables, pipes, floor.
2. Then the job with the largest doubt, not the easiest one. It may change the layout.
3. Each finished thing passes through the door and can come out again for repair. Check with `makeable:checking-assembly`.
4. After each job: measure the space again, correct the contract, then the next one.

Every job gets its own folder and its own `checklist.py start`, with its own level and difficulty. A shelf in a van is simple, the bed that carries two people at a bend in the road is not. `README.md` of the project keeps one table: job, state, share of the budgets, used so far.

## In something that moves

Everything not fixed becomes a projectile. Design the fixing for braking and impact in all directions, not for the weight alone, with the value from the rule that applies. Doors and drawers need a lock that works by itself. No joint holds by friction only, vibration loosens it. A person who is qualified for it has to check the fixing.
