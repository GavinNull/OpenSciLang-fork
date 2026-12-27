# Eleven worked examples

[中文](cases.zh.md)

| Question | Visible difference | Object | Where accuracy comes from |
|---|---|---|---|
| Why do atoms form crystals | Third layer aligned or offset | Glass spheres in three colours | Close-packing coordinates computed directly |
| Undeciphered oracle-bone characters | One character in nine places | Bone fragments | Real rubbings from the repository as carving textures |
| The first piece of ice | Small clusters disordered, large ones ordered at the centre | Glass beads and thin rods | The repository's `.xyz` coordinates, with the topic's own criterion for the ice core |
| The foam that uses least material | One cell shape versus two | Soap film | Voronoi tessellation with checked face counts; films are not curved |
| Binaries under weak gravity | Bright primary, hidden companion | Starfield | Projected elliptical orbit; sizes and distances not to scale |
| Quantum spin liquid | Alternating, blurred, paired | Copper needles and fog | Left and right arrangements follow the definitions; the middle stays blurred |
| Upper limit of turbulence intensity | Streaks densest at the wall | Cut-open glass pipe | Schematic texture, not simulation data; the caption must say so |
| Rocks deep in the Earth | Bulges on both sides of the core | Stone and brass | Core radius ratio and real coastlines; bulge shapes are schematic |
| Several AIs making the same mistake | Inside and outside the light circle | Desk lamps and drafts | The eight-plus-one count |
| Paper review | The thread bends at the third sheet | Paper and red thread | Five sheets with one offset |
| When the series rule applies | Beads sparse and dense | Copper track and ceramic tubes | Spacing 1 : 1.5 : 3, tube length by resistance 12 : 18 : 36 |

## Pitfalls

- Key object hidden: the paper scene was first laid out face-on and the red thread was invisible. It worked only after a side view with wider spacing.
- Section cut in the wrong direction: render a low-resolution image to confirm the section is visible before tuning materials.
- Over-bright emission turns into a blur. To highlight one part, darken the rest rather than boosting emission.
- Mirrors and soap films reflect their surroundings. In an all-black environment the film is invisible; give reflected rays their own bright environment.
- Creating hundreds of thin rods one by one takes minutes; merging them into one curve object takes seconds.
- Downsample large mesh data before converting to floats, or memory runs out.
- When a data file has several versions, check the contents first. Among the ice attachments, only files with `-ice` contain an ice core.
- Schematics are the easiest to mistake for data. Name every part that does not use real data in the caption.
