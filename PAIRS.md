# Karate motion index

Load both BVHs in a pair at the same origin. A makes the marked strike and B responds. Times are in seconds. Each file keeps its capture rate. Some punches include a lead hand movement. Japanese keywords in the [catalog](catalog.csv) are broad movement labels.

[Motion notes](motion-notes.json) use zero-based frames and inclusive contact ranges. A foot counts as down within 1.5 cm of the floor for at least four frames. Brief gaps of three frames or fewer are bridged. Wind-up uses the rise in hand or foot speed. Guard return is the closest later match to the opening stance. A response starts when the hand nears its guard position, the foot rises or the body shifts. Frame zero can mean the pose was already present. All timings are estimates.

## Paired exchanges

The gap columns compare the distance from a marker to the nearest fitted body segment with the distance from the adult hand end or toe to the nearest adult segment. The closest segment can change. The fit targets this distance. It cannot establish skin contact.

[All 993 paired cuts](pair-cuts.csv) cover 323 paired recordings. Trial numbers follow the shuffled list in `exam.py`. Frame ranges in that table refer to source time. The 78 selections include ten reviewed examples and at most two per family, side, height and response group. Height refers to the adult endpoint at the marked frame. Low is below 81 cm and high starts at 123 cm. Ranking favors clear approaches, small gap changes, little floor slide, smooth turns and settled boundaries. Other cuts have no BVH here.

| Pair | Strike | Response | Starts | Hit | Recorded / adult gap (cm) |
|---|---|---|---:|---:|---|
| pair-01 [A](clips/pair-01_a.bvh) [B](clips/pair-01_b.bvh) | Right punch toward the belly with a left arm block | brings the left arm across to block | 0.708 | 0.744 | 3.25 / 3.25 |
| pair-02 [A](clips/pair-02_a.bvh) [B](clips/pair-02_b.bvh) | Right punch toward the belly with a step back | steps back as the strike comes in | 0.404 | 1.0 | 3.31 / 3.31 |
| pair-03 [A](clips/pair-03_a.bvh) [B](clips/pair-03_b.bvh) | Right front kick toward the belly with a right arm block | brings the right arm across to block | 0.652 | 0.72 | 11.89 / 11.89 |
| pair-04 [A](clips/pair-04_a.bvh) [B](clips/pair-04_b.bvh) | Right front kick toward the belly with a step back | steps back as the strike comes in | 0.396 | 0.776 | 4.13 / 4.13 |
| pair-05 [A](clips/pair-05_a.bvh) [B](clips/pair-05_b.bvh) | Right roundhouse kick toward the thigh with a left leg check | lifts the left shin to check the kick | 0.444 | 0.72 | 5.69 / 5.69 |
| pair-06 [A](clips/pair-06_a.bvh) [B](clips/pair-06_b.bvh) | Right roundhouse kick toward the belly with a left leg check | lifts the left shin to check the kick | 0.428 | 0.72 | 13.41 / 13.41 |
| pair-07 [A](clips/pair-07_a.bvh) [B](clips/pair-07_b.bvh) | High kick blocked by a raised arm | brings the left arm across to block | 0.648 | 0.72 | 5.72 / 5.73 |
| pair-08 [A](clips/pair-08_a.bvh) [B](clips/pair-08_b.bvh) | Right roundhouse kick toward the head with a right arm block | brings the right arm across to block | 0.740 | 0.796 | 5.78 / 5.78 |
| pair-09 [A](clips/pair-09_a.bvh) [B](clips/pair-09_b.bvh) | Right spinning back kick toward the chest with a right arm block | brings the right arm across to block | 0.544 | 0.936 | 14.47 / 14.47 |
| pair-10 [A](clips/pair-10_a.bvh) [B](clips/pair-10_b.bvh) | Right spinning back kick toward the head with a step back | steps back as the strike comes in | 0.480 | 1.104 | 15.07 / 16.41 |
| pair-11 [A](clips/pair-11_a.bvh) [B](clips/pair-11_b.bvh) | Right punch toward the chest with a left arm block | brings the left arm across to block | 0.904 | 1.096 | 5.48 / 5.48 |
| pair-12 [A](clips/pair-12_a.bvh) [B](clips/pair-12_b.bvh) | Left punch toward the chest with a right arm block | brings the right arm across to block | 0.824 | 0.992 | 4.61 / 4.61 |
| pair-13 [A](clips/pair-13_a.bvh) [B](clips/pair-13_b.bvh) | Right punch toward the chest with a right arm block | brings the right arm across to block | 0.780 | 0.848 | 9.82 / 9.82 |
| pair-14 [A](clips/pair-14_a.bvh) [B](clips/pair-14_b.bvh) | Right punch toward the belly with a steady stance | holds position as the strike comes in | 0.000 | 0.876 | 10.5 / 10.5 |
| pair-15 [A](clips/pair-15_a.bvh) [B](clips/pair-15_b.bvh) | Right arm block against a right punch toward the chest | brings the right arm across to block | 0.728 | 0.804 | 3.81 / 3.81 |
| pair-16 [A](clips/pair-16_a.bvh) [B](clips/pair-16_b.bvh) | Right arm block against a right spinning back kick toward the chest | brings the right arm across to block | 0.740 | 0.996 | 8.68 / 8.68 |
| pair-17 [A](clips/pair-17_a.bvh) [B](clips/pair-17_b.bvh) | Left roundhouse kick toward the chest with a right arm block | brings the right arm across to block | 0.944 | 1.0 | 4.09 / 4.09 |
| pair-18 [A](clips/pair-18_a.bvh) [B](clips/pair-18_b.bvh) | Left roundhouse kick toward the thigh with a right leg check | lifts the right shin to check the kick | 0.748 | 1.0 | 7.76 / 7.76 |
| pair-19 [A](clips/pair-19_a.bvh) [B](clips/pair-19_b.bvh) | Left punch toward the belly with a right arm block | brings the right arm across to block | 0.612 | 0.68 | 4.79 / 4.79 |
| pair-20 [A](clips/pair-20_a.bvh) [B](clips/pair-20_b.bvh) | Left punch toward the chest with a left arm block | brings the left arm across to block | 0.000 | 1.0 | 3.42 / 3.42 |
| pair-21 [A](clips/pair-21_a.bvh) [B](clips/pair-21_b.bvh) | Right front kick toward the belly with a steady stance | holds position as the strike comes in | 0.000 | 0.812 | 9.5 / 9.5 |
| pair-22 [A](clips/pair-22_a.bvh) [B](clips/pair-22_b.bvh) | Right spinning back kick toward the head with a left arm block | brings the left arm across to block | 0.900 | 1.0 | 10.15 / 10.15 |
| pair-23 [A](clips/pair-23_a.bvh) [B](clips/pair-23_b.bvh) | Left roundhouse kick toward the head with a left arm block | brings the left arm across to block | 0.716 | 0.74 | 5.88 / 5.88 |
| pair-24 [A](clips/pair-24_a.bvh) [B](clips/pair-24_b.bvh) | Right spinning back kick toward the chest with a left arm block | brings the left arm across to block | 0.984 | 1.08 | 13.86 / 13.86 |
| pair-25 [A](clips/pair-25_a.bvh) [B](clips/pair-25_b.bvh) | Left punch toward the belly with a left arm block | brings the left arm across to block | 0.640 | 0.716 | 3.65 / 3.65 |
| pair-26 [A](clips/pair-26_a.bvh) [B](clips/pair-26_b.bvh) | Right punch toward the chest with a steady stance | holds position as the strike comes in | 0.000 | 0.652 | 11.45 / 11.45 |
| pair-27 [A](clips/pair-27_a.bvh) [B](clips/pair-27_b.bvh) | Right leg check against a left roundhouse kick toward the thigh | lifts the right shin to check the kick | 0.584 | 0.848 | 19.51 / 19.51 |
| pair-28 [A](clips/pair-28_a.bvh) [B](clips/pair-28_b.bvh) | Right front kick toward the chest with a left arm block | brings the left arm across to block | 0.944 | 1.0 | 5.04 / 5.04 |
| pair-29 [A](clips/pair-29_a.bvh) [B](clips/pair-29_b.bvh) | Right front kick toward the chest with a right arm block | brings the right arm across to block | 0.836 | 0.88 | 7.84 / 7.84 |
| pair-30 [A](clips/pair-30_a.bvh) [B](clips/pair-30_b.bvh) | Right punch toward the chest with a step back | steps back as the strike comes in | 0.556 | 0.984 | 6.5 / 6.5 |
| pair-31 [A](clips/pair-31_a.bvh) [B](clips/pair-31_b.bvh) | Right front kick toward the chest with a steady stance | holds position as the strike comes in | 0.000 | 0.836 | 14.02 / 14.02 |
| pair-32 [A](clips/pair-32_a.bvh) [B](clips/pair-32_b.bvh) | Left arm block against a right front kick toward the chest | brings the left arm across to block | 0.776 | 0.812 | 8.02 / 8.02 |
| pair-33 [A](clips/pair-33_a.bvh) [B](clips/pair-33_b.bvh) | Right roundhouse kick toward the thigh with a steady stance | holds position as the strike comes in | 0.000 | 0.92 | 18.07 / 18.07 |
| pair-34 [A](clips/pair-34_a.bvh) [B](clips/pair-34_b.bvh) | Right front kick toward the chest with a step back | steps back as the strike comes in | 0.736 | 0.888 | 13.33 / 13.33 |
| pair-35 [A](clips/pair-35_a.bvh) [B](clips/pair-35_b.bvh) | Right spinning back kick toward the head with a lean back | leans away from the strike | 0.704 | 0.844 | 16.31 / 16.31 |
| pair-36 [A](clips/pair-36_a.bvh) [B](clips/pair-36_b.bvh) | Right spinning back kick toward the thigh with a steady stance | holds position as the strike comes in | 0.000 | 1.168 | 21.97 / 13.59 |
| pair-37 [A](clips/pair-37_a.bvh) [B](clips/pair-37_b.bvh) | Right roundhouse kick toward the head with a step back | steps back as the strike comes in | 0.628 | 0.736 | 10.59 / 11.68 |
| pair-38 [A](clips/pair-38_a.bvh) [B](clips/pair-38_b.bvh) | Left front kick toward the belly with a right arm block | brings the right arm across to block | 0.916 | 1.0 | 6.91 / 6.91 |
| pair-39 [A](clips/pair-39_a.bvh) [B](clips/pair-39_b.bvh) | Right spinning back kick toward the head with a step in | steps toward the strike | 0.652 | 1.0 | 22.32 / 23.08 |
| pair-40 [A](clips/pair-40_a.bvh) [B](clips/pair-40_b.bvh) | Right roundhouse kick toward the belly with a left arm block | brings the left arm across to block | 0.688 | 0.784 | 6.47 / 6.47 |
| pair-41 [A](clips/pair-41_a.bvh) [B](clips/pair-41_b.bvh) | Right roundhouse kick toward the chest with a left leg check | lifts the left shin to check the kick | 0.516 | 0.856 | 12.74 / 12.88 |
| pair-42 [A](clips/pair-42_a.bvh) [B](clips/pair-42_b.bvh) | Left punch toward the chest with a step back | steps back as the strike comes in | 0.656 | 0.792 | 8.47 / 8.47 |
| pair-43 [A](clips/pair-43_a.bvh) [B](clips/pair-43_b.bvh) | Left front kick toward the belly with a step in | steps toward the strike | 0.212 | 0.652 | 3.41 / 3.41 |
| pair-44 [A](clips/pair-44_a.bvh) [B](clips/pair-44_b.bvh) | Left punch toward the chest with a step in | steps toward the strike | 0.108 | 0.54 | 4.44 / 4.44 |
| pair-45 [A](clips/pair-45_a.bvh) [B](clips/pair-45_b.bvh) | Left punch toward the belly with a step back | steps back as the strike comes in | 0.368 | 0.576 | 6.7 / 6.7 |
| pair-46 [A](clips/pair-46_a.bvh) [B](clips/pair-46_b.bvh) | Step in against a left punch toward the chest | steps toward the strike | 0.116 | 0.54 | 3.26 / 3.26 |
| pair-47 [A](clips/pair-47_a.bvh) [B](clips/pair-47_b.bvh) | Right roundhouse kick toward the head with a lean back | leans away from the strike | 0.156 | 0.544 | 14.03 / 14.03 |
| pair-48 [A](clips/pair-48_a.bvh) [B](clips/pair-48_b.bvh) | Right spinning back kick toward the chest with a left leg check | lifts the left shin to check the kick | 0.908 | 1.0 | 10.77 / 10.77 |
| pair-49 [A](clips/pair-49_a.bvh) [B](clips/pair-49_b.bvh) | Left front kick toward the chest with a right arm block | brings the right arm across to block | 0.972 | 1.0 | 15.02 / 15.02 |
| pair-50 [A](clips/pair-50_a.bvh) [B](clips/pair-50_b.bvh) | Left arm block against a right punch toward the belly | brings the left arm across to block | 0.840 | 1.0 | 3.52 / 3.52 |
| pair-51 [A](clips/pair-51_a.bvh) [B](clips/pair-51_b.bvh) | Left arm block against a right punch toward the chest | brings the left arm across to block | 0.840 | 0.888 | 4.93 / 4.93 |
| pair-52 [A](clips/pair-52_a.bvh) [B](clips/pair-52_b.bvh) | Right arm block against a left punch toward the chest | brings the right arm across to block | 0.652 | 0.716 | 5.79 / 5.79 |
| pair-53 [A](clips/pair-53_a.bvh) [B](clips/pair-53_b.bvh) | Right arm block against a right front kick toward the belly | brings the right arm across to block | 0.812 | 0.904 | 1.36 / 1.36 |
| pair-54 [A](clips/pair-54_a.bvh) [B](clips/pair-54_b.bvh) | Quick right punch and right arm block | brings the right arm across to block | 0.932 | 1.0 | 13.47 / 13.47 |
| pair-55 [A](clips/pair-55_a.bvh) [B](clips/pair-55_b.bvh) | Steady stance against a right punch toward the belly | holds position as the strike comes in | 0.000 | 1.0 | 7.57 / 7.57 |
| pair-56 [A](clips/pair-56_a.bvh) [B](clips/pair-56_b.bvh) | Left leg check against a right roundhouse kick toward the belly | lifts the left shin to check the kick | 0.404 | 0.688 | 4.27 / 4.27 |
| pair-57 [A](clips/pair-57_a.bvh) [B](clips/pair-57_b.bvh) | Right punch toward the chest and recovery | brings the right arm across to block | 0.720 | 0.752 | 6.57 / 2.28 |
| pair-58 [A](clips/pair-58_a.bvh) [B](clips/pair-58_b.bvh) | Right spinning back kick toward the head with a right arm block | brings the right arm across to block | 0.720 | 1.0 | 11.07 / 11.07 |
| pair-59 [A](clips/pair-59_a.bvh) [B](clips/pair-59_b.bvh) | Left roundhouse kick toward the head with a right arm block | brings the right arm across to block | 0.900 | 0.952 | 6.76 / 6.76 |
| pair-60 [A](clips/pair-60_a.bvh) [B](clips/pair-60_b.bvh) | Left roundhouse kick toward the belly with a right leg check | lifts the right shin to check the kick | 0.684 | 1.0 | 5.21 / 5.21 |
| pair-61 [A](clips/pair-61_a.bvh) [B](clips/pair-61_b.bvh) | Right arm block against a left punch toward the belly | brings the right arm across to block | 0.620 | 0.68 | 4.89 / 4.89 |
| pair-62 [A](clips/pair-62_a.bvh) [B](clips/pair-62_b.bvh) | Step back against a right front kick toward the belly | steps back as the strike comes in | 0.524 | 0.996 | 2.7 / 2.7 |
| pair-63 [A](clips/pair-63_a.bvh) [B](clips/pair-63_b.bvh) | Right roundhouse kick toward the chest with a right arm block | brings the right arm across to block | 0.716 | 0.768 | 16.37 / 16.37 |
| pair-64 [A](clips/pair-64_a.bvh) [B](clips/pair-64_b.bvh) | Left arm block against a left punch toward the chest | brings the left arm across to block | 0.000 | 0.704 | 11.25 / 11.25 |
| pair-65 [A](clips/pair-65_a.bvh) [B](clips/pair-65_b.bvh) | Left leg check against a right roundhouse kick toward the thigh | lifts the left shin to check the kick | 0.484 | 0.712 | 4.11 / 4.11 |
| pair-66 [A](clips/pair-66_a.bvh) [B](clips/pair-66_b.bvh) | Step back against a right punch toward the belly | steps back as the strike comes in | 0.492 | 0.784 | 8.31 / 8.31 |
| pair-67 [A](clips/pair-67_a.bvh) [B](clips/pair-67_b.bvh) | Left arm block against a right roundhouse kick toward the head | brings the left arm across to block | 0.672 | 0.816 | 5.36 / 5.36 |
| pair-68 [A](clips/pair-68_a.bvh) [B](clips/pair-68_b.bvh) | Step back against a right spinning back kick toward the head | steps back as the strike comes in | 0.500 | 1.0 | 9.89 / 9.89 |
| pair-69 [A](clips/pair-69_a.bvh) [B](clips/pair-69_b.bvh) | Right spinning back kick toward the belly with a right arm block | brings the right arm across to block | 0.880 | 1.112 | 13.93 / 13.93 |
| pair-70 [A](clips/pair-70_a.bvh) [B](clips/pair-70_b.bvh) | Steady stance against a right front kick toward the belly | holds position as the strike comes in | 0.000 | 1.0 | 18.95 / 18.95 |
| pair-71 [A](clips/pair-71_a.bvh) [B](clips/pair-71_b.bvh) | Left arm block against a right spinning back kick toward the chest | brings the left arm across to block | 0.592 | 1.028 | 14.48 / 14.48 |
| pair-72 [A](clips/pair-72_a.bvh) [B](clips/pair-72_b.bvh) | Left arm block against a left roundhouse kick toward the head | brings the left arm across to block | 0.716 | 0.76 | 17.06 / 17.06 |
| pair-73 [A](clips/pair-73_a.bvh) [B](clips/pair-73_b.bvh) | Left arm block against a right spinning back kick toward the head | brings the left arm across to block | 1.096 | 1.124 | 20.84 / 10.34 |
| pair-74 [A](clips/pair-74_a.bvh) [B](clips/pair-74_b.bvh) | Left arm block against a left punch toward the belly | brings the left arm across to block | 0.468 | 0.612 | 10.01 / 10.01 |
| pair-75 [A](clips/pair-75_a.bvh) [B](clips/pair-75_b.bvh) | Measured right front kick and left arm block | brings the left arm across to block | 0.868 | 0.908 | 9.83 / 9.83 |
| pair-76 [A](clips/pair-76_a.bvh) [B](clips/pair-76_b.bvh) | Right arm block against a right front kick toward the chest | brings the right arm across to block | 0.940 | 1.0 | 8.66 / 8.66 |
| pair-77 [A](clips/pair-77_a.bvh) [B](clips/pair-77_b.bvh) | Step back against a right punch toward the chest | steps back as the strike comes in | 0.448 | 0.712 | 4.24 / 0.57 |
| pair-78 [A](clips/pair-78_a.bvh) [B](clips/pair-78_b.bvh) | Right front kick toward the belly with a left arm block | brings the left arm across to block | 0.928 | 1.0 | 10.64 / 10.64 |

## Pad kicks

Each target CSV gives the mean of the recorded shield markers in the BVH coordinate system, in meters. One row per frame. The holder has no tracked skeleton. The center is inside the marker layout. It is not a measured surface contact. The last column measures how far retargeting moved the toe at the selected frame.

| Kick | Pad track | Hit | Toe change (cm) |
|---|---|---:|---:|
| [pad-01 · Right front kick at chest height on a training pad](clips/pad-01.bvh) | [Center](clips/pad-01-target.csv) | 1.0 | 3.52 |
| [pad-02 · Measured right front kick on a training pad at chest height](clips/pad-02.bvh) | [Center](clips/pad-02-target.csv) | 1.0 | 3.92 |
| [pad-03 · Chest-height right front kick on a training pad](clips/pad-03.bvh) | [Center](clips/pad-03-target.csv) | 1.0 | 3.03 |
| [pad-04 · Quick right front kick on a training pad at chest height](clips/pad-04.bvh) | [Center](clips/pad-04-target.csv) | 0.844 | 5.36 |
| [pad-05 · Left front kick at chest height on a training pad](clips/pad-05.bvh) | [Center](clips/pad-05-target.csv) | 0.815 | 8.23 |
| [pad-06 · Right roundhouse kick at thigh height on a training pad](clips/pad-06.bvh) | [Center](clips/pad-06-target.csv) | 0.88 | 6.2 |
| [pad-07 · Left roundhouse kick at thigh height on a training pad](clips/pad-07.bvh) | [Center](clips/pad-07-target.csv) | 0.92 | 7.07 |
| [pad-08 · Quick right roundhouse kick on a training pad at thigh height](clips/pad-08.bvh) | [Center](clips/pad-08-target.csv) | 0.904 | 5.5 |
| [pad-09 · Quick left roundhouse kick on a training pad at thigh height](clips/pad-09.bvh) | [Center](clips/pad-09-target.csv) | 0.855 | 7.65 |
| [pad-10 · Thigh-height right roundhouse kick on a training pad](clips/pad-10.bvh) | [Center](clips/pad-10-target.csv) | 0.928 | 6.14 |
| [pad-11 · Right roundhouse kick at head height on a training pad](clips/pad-11.bvh) | [Center](clips/pad-11-target.csv) | 1.0 | 5.0 |
| [pad-12 · Left roundhouse kick at head height on a training pad](clips/pad-12.bvh) | [Center](clips/pad-12-target.csv) | 1.0 | 4.29 |
| [pad-13 · Quick right roundhouse kick on a training pad at head height](clips/pad-13.bvh) | [Center](clips/pad-13-target.csv) | 1.0 | 5.09 |
| [pad-14 · Quick left roundhouse kick on a training pad at head height](clips/pad-14.bvh) | [Center](clips/pad-14-target.csv) | 0.916 | 4.12 |
| [pad-15 · Head-height right roundhouse kick on a training pad](clips/pad-15.bvh) | [Center](clips/pad-15-target.csv) | 1.0 | 7.54 |
| [pad-16 · Right spinning back kick at head height on a training pad](clips/pad-16.bvh) | [Center](clips/pad-16-target.csv) | 1.0 | 3.13 |
| [pad-17 · Quick right spinning back kick on a training pad at head height](clips/pad-17.bvh) | [Center](clips/pad-17-target.csv) | 1.0 | 4.07 |
| [pad-18 · Right front kick on a training pad with a chest-height finish](clips/pad-18.bvh) | [Center](clips/pad-18-target.csv) | 0.96 | 8.47 |
| [pad-19 · Right roundhouse kick on a training pad with a thigh-height finish](clips/pad-19.bvh) | [Center](clips/pad-19-target.csv) | 0.892 | 6.59 |
| [pad-20 · Right roundhouse kick on a training pad with a head-height finish](clips/pad-20.bvh) | [Center](clips/pad-20-target.csv) | 0.82 | 7.95 |

## Solo kicks

The hit field marks an extension in the air.

| Kick | Extension |
|---|---:|
| [solo-01 · Right front kick at head height in the air](clips/solo-01.bvh) | 0.856 |
| [solo-02 · Right front kick at thigh height in the air](clips/solo-02.bvh) | 0.928 |
| [solo-03 · Right roundhouse kick at belly height in the air](clips/solo-03.bvh) | 0.976 |
| [solo-04 · Left roundhouse kick at chest height in the air](clips/solo-04.bvh) | 1.0 |
| [solo-05 · Right roundhouse kick at head height in the air](clips/solo-05.bvh) | 0.944 |
| [solo-06 · Left roundhouse kick at head height in the air](clips/solo-06.bvh) | 1.0 |
| [solo-07 · Right spinning back kick at belly height in the air](clips/solo-07.bvh) | 1.0 |
| [solo-08 · Right spinning back kick at head height in the air](clips/solo-08.bvh) | 1.0 |

All recordings on this page are CC0. Kyokushin karate motion capture, DOI 10.6084/m9.figshare.c.4981073. Retargeted by Jake Vallens.
