# results/hpimd-tgt-mpa-v4: NOT GRADABLE (benchmark only)

Job hpimd-tgt-mpa-v4 (amendment 0.4 rules; no checkpoint), Mg2IrH6, 16-bead PIMD at 80 K with
MACE-MPA-0 (mace-torch 0.3.17, float32 as in all PIMD runs), seed 20261123, on the Tango machine.
Started 2026-12-02 13:02Z, finished 2026-12-03 00:32Z. Pins: PIN_OK x3 at commit 8f76b824;
26/26 unit tests OK.

**Result: 310.0 fs of the planned 1000 fs, stop = budget, class NOT GRADABLE** (the frozen
minimum is 500 fs). This is the longest Mg2IrH6 path-integral trajectory in this repository so
far (previous: 53.5 fs).

What the 310 fs show (information only, no verdict): dimer = 0, wander = 0, host_out = 0 and
clusters = 1.000 in every frame; minimum H-H distance 2.01-2.27 A (no H2 formed); centroid H
displacement about 0.10 A; kinetic temperature in the second half 79.6 K; hydrogen ring-polymer
radius of gyration 0.218 A. The lattice stayed intact over this window.

Why it is short: the job runner paused the container for several hours on Tango because the
machine ran short of memory, and the in-container clock (the 40,500 s budget) kept running while
it was paused. 40,982 s of in-container time for 310 fs is 132 s/fs including pauses; between
100 and 200 fs, with fewer pauses, the run took 66 s/fs. This job had no checkpoint, so it
cannot be continued; amendment 0.5 chains (hpimd_ckpt.py) exist for exactly this reason.

Caveat added by amendment 0.6 (filed 2026-12-03): Gadallah and Ismail (arXiv 2611.39233) report
that three ML potentials put cubic Mg2IrH6 on their own hull, where their DFT reference hull
puts it 85.5 meV/atom above the Mg2IrH5 + Mg2IrH7 tie line. Control C3 now checks whether MACE-MPA-0 sees
that tie line and the lower-energy Amm2 phase. Until C3 is graded, an intact MACE-MPA-0
trajectory must not be read as evidence that Mg2IrH6 survives quantum nuclear motion.

Files: hpimd.json, pimd-Mg2IrH6-80K_frames.csv, run.txt, pin.txt, fetch.txt, compile.txt,
sha256.txt, tests.txt (the .npz centroid file is kept locally, not committed).
Made with AI agents working in MV2's name; not yet checked by a materials physicist.
