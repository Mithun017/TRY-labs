# Connected experiment walkthrough
Open Workspace. Ask “Heat one mole of ideal gas in 10 L from 300 K to 450 K” and select Build canvas. Inspect the chemistry output in kPa and the piston input in Pa. The wire applies the factor of 1000. Drag the blocks or use arrow keys. Run at the defaults. A 10 L volume equals 0.010 m³. With R = 8.314462618 J/(mol K), initial and final pressures are about 249.434 and 374.151 kPa. Force on 0.01 m² rises from 2494.34 to 3741.51 N. The support balances the net load and the locked piston stays still.

Open the target reading. At 300 kPa the crossing is about 360.82 K. Double volume and repeat. Compare pressures and forces at common temperatures. Both halve and the target leaves the plotted range. Reopen the original in Library and change only the piston area. Force changes and pressure stays fixed. Export JSON and attach it in Workspace. Check the same case using an equation screenshot, reviewing its extracted text first.

For a calibration example, attach a CSV with headers time s,distance m and four rows of pairs (0,1), (1,4), (2,7), (3,9). The fit uses three rows. Its prediction for the fourth is 10 m. The withheld residual is −1 m.

## Original three-minute walkthrough
1. **0:00–0:45** Attach Atlas, Birch, Cedar and Delta from fixtures. Inspect recognized text under their source names. Say or type “What if I put 40 GB in each laptop?” Review, then run. Open Birch to inspect its firmware limit. Edit a copy and set Delta's module limit to 32 and approved layout to 8+32. Rerun and check that only Delta changes. If OCR is unavailable attach devices.csv instead.
2. **0:45–1:35** Enter “Three blocks on a ramp. Halve gravity.” Run, select 1 s, choose Remove friction then Fork run. At two seconds read the parent and branch distances. Open a distance metric for the formula. The desktop inspector can be expanded on mobile under the chart.
3. **1:35–2:25** Select Replica loss, review the rate and loss at 300 s. Run the search. Compare loss to one and two spare replicas on the same seeds. Examine p95 and the held-out trial. Scroll to check request accounting.
4. **2:25–3:00** Change a parameter of your choice, export CES, attach it from Workspace and run again. Compare with Library. Open evidence-pack/CODEX_EVIDENCE_PACK.md and CHR-003 in Git history. All core computations work offline after setup. No hosted inference required.
