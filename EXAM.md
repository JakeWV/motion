# How close are the joints?

**With complete tracks, the typical joint was within 1.3 cm of the lab model.** All six pooled results met the targets of 2 cm at the median and 4 cm at the 95th percentile. Missing markers and individual trials can do much worse. Both models infer joint centers from the same markers. Neither measures the joint inside the body.

## Person fit, in centimeters

Each cell gives the median / 95th percentile / worst distance. The 60 original trials were used to check improvements after development. The 16 independent trials contain people absent from both original sets. Five medians got worse. Those trials also used a different frame rate.

|Joint|Original 60|Independent 16|
|---|---|---|
|Hip|0.68 / 1.56 / 6.60|1.29 / 2.23 / 2.44|
|Knee|0.55 / 2.17 / 7.23|0.77 / 2.15 / 10.18|
|Ankle|0.57 / 2.39 / 7.60|0.81 / 2.70 / 5.47|
|Shoulder|1.26 / 2.52 / 6.32|1.25 / 2.63 / 4.06|
|Elbow|0.70 / 2.11 / 5.55|0.99 / 2.48 / 4.13|
|Wrist|0.47 / 2.23 / 6.75|0.52 / 2.44 / 4.74|

## Where it fails

- With five entire tracks removed, knee error at the 95th percentile reached 6.17 cm. With the full set, the hip still reached 6.02 cm in the first movement family.
- Peak toe speed stayed within 2% for all 52 fast feet in the original test and all 13 independent fast feet. Across all feet, only 195/240 and 55/64 passed. Fast means at least 5 m/s. We compared equal windows of three frames at 250 Hz or two at 200 Hz. The solver follows fast toes directly.
- Automatic pairing kept the nearest-segment distance within 3 cm in 53/60 trials. The worst change was 22.57 cm. After review, four pairs exceeded 3 cm at closest approach and were graded rough (36, 57, 73 and 77). Pair 41 remains within tolerance, but contact is uncertain. Selection and reach adjustment favor close matches. The contact point can still be wrong.

## How to read the results

The solver saw only the 39 marker channels. The comparison pooled both sides, people and all available frames before retargeting. Longer trials count more. Missing lab data excluded 2,083 distances from the original set and 18 from the independent set. The marker-loss test removed the same randomly chosen tracks from both people per trial.

[Detailed results by movement and marker loss](exam-detail.csv) · [Original trial grades](exam-catalog.csv) · [Reproduce the checks](CONVERSION.md)
