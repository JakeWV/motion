# Local C3D conversion

Use Python 3 with NumPy. Choose a new output directory for each run. Keep recordings and conversions private until the rights and motion have been reviewed.

```sh
python -I c3d2bvh.py input.c3d raw/one
python -I c3d2bvh.py paired.c3d raw/cut --hit
python -I c3d2bvh.py folder raw/many
python -I c3d2bvh.py folder raw/mapped --map labels.txt
```

The folder command walks subfolders in sorted order. Trial numbers follow that order. The output catalog has a row for each fitted person and body type. Rows with a file error have no motion. File names and subject prefixes stay out of reports. For new sources, add the recording's license and credit before sharing anything.

The reader expects Z up and point units in the C3D parameters. It reads integer and floating-point records from Intel, DEC and MIPS encodings. It skips analog channels. Invalid residuals and non-finite coordinates count as missing. The cleaner also treats all-zero points as gaps. A label prefix before the last colon separates people. At least 80% of a known layout must match. The layouts are Plug-in Gait 39, DeCIMo push and Overarm Throwing Practice. A label map describes equivalent marker placements with two names per line, input first. Case does not matter.

```text
LeftWaistFront LASI
RightWaistFront RASI
```

See PARTS and groups in [c3d2bvh.py](c3d2bvh.py) for the names. Different anatomical placements need a new model.

## How to read a fit

Both BVHs use meters, Y up, the original sample rate and one shared rotation toward +Z based on the first person's initial left axis. The person skeleton estimates individual proportions. Its rest directions, shoulder bases and terminal offsets still use the adult template. The standard skeleton uses all 21 adult offsets.

- Gaps up to 60 ms use a neighboring marker on the same segment and interpolate the relative offset. Longer gaps stay missing. Anatomical guesses can drive the skeleton during missing samples. They never count as marker observations. The cleaner flags sudden jumps and close reciprocal exchanges. It drops isolated spikes and does not automatically relabel sustained swaps.
- Hip estimates use the Davis et al. (1991) regression with estimated reach and surface offsets calibrated on work trials for the gait layout. Knee and ankle chords use the thigh and shin markers. The arm plane and wrist markers give elbow and wrist axes. The push belt and paired markers use simpler center estimates. Overarm cluster centers are approximate and lack a lab exam.
- The fit estimates bone lengths and local marker offsets over the trial. A regularized least-squares step adjusts segment origins. The solver projects targets onto fixed lengths. It bounds target knee and elbow flexion and gives a small preference to slow feet near the floor. This is a single correction pass. Final joint limits, twist, foot contact and ground clearance are not guaranteed.
- Fast gait toes guide a three-link leg correction. Bone lengths stay fixed. During a knee gap the solver carries the last measured bend in a moving leg frame. If a track never appears it uses thigh and shin cues. A gait gap over 60 ms is rough.
- Paired gait uses the estimated rotations on adult offsets and solves leg reach toward measured foot pivots. One constant change of spacing along the line between the two roots preserves planted trajectories. A small reach correction fades around the estimated impact, excluding grounded striking feet. Existing foot slide can remain.
- Use `--hit` to cut around one fast approach. The striker is A. The partner is B. The catalog hit frame is zero-based within the cut. The approach description refers to the full input. Fit statistics cover the full person fit. Always review the approach before accepting a cut. See [pair notes](PAIRS.md).

## Grades

[The conversion catalog](conversion-catalog.csv) grades person fits. Trial numbers follow archive order for push and sorted readable files for overarm. The clip catalog separately lists the selected exports. The full library holds the batch results that passed: 1,152 pushes and 56 throws.

- **Checked** means complete observations with no detected events or repairs, marker p95 at most 3 cm and joint p95 at most 2 cm. This is an automatic check.
- **Usable** means a repair, warning or larger residual within the rough cutoffs.
- **Rough** means a failed solve, over 0.5% unresolved samples, a possible swap, more than three jumps, marker p95 above 6 cm or joint p95 above 5 cm. Keep these out of publication.

Marker error measures scatter around the median local attachment in the initial fixed-length pose. Joint error measures final displacement from initial joint estimates. Both are internal checks. Neither measures physical accuracy. The loss column is a percentage. Counts are marker samples, including both edges of an isolated jump in the jump count.

All 1,260 push trials were processed. Of 3,359 overarm archive entries, 323 readable C3Ds were available. Ten lacked enough waist observations to solve. The local archive reader reported unsupported filters. The remaining 3,036 entries are ungraded. All seven archives have RAR 3/4 headers with version field 29, normal compression method 0x33 and no solid flag. The headers do not identify the failing filter.

## Reproduce the tests

```sh
python -I test_c3d.py
python -I test_conversion.py
python -I validation.py archive.zip
python -I exam.py archive.zip 60
python -I exam.py archive.zip exam new-grades.csv
```

The exam uses four forked workers on macOS or Linux. Read the [exam tables and limitations](EXAM.md) before using the results.

## How the karate cuts were selected

`harvest.py` scans one recording condition from a local ZIP. Use a new working directory. The scan index and intermediate adult poses can take over a gigabyte. The scanner uses four forked workers.

```sh
python -I harvest.py archive.zip 03 raw/pairs
python -I harvest.py archive.zip 02 raw/pad
python -I harvest.py archive.zip 01 raw/solo
```

The paired scan looks for a hand or foot that moves quickly toward the other body. It separates peaks by at least 0.70 seconds and searches for quieter endpoints about one second away. A combination can remain in one cut. A feint can look like a hit. Pad scans use recorded shield markers. Solo scans use limb extension. The pad and solo scans cover the four kick families only.

The floor pass lifts low soles through knee flexion and bends the toe end upward. It leaves the root fixed. The first ten pairs were rechecked against their previous exports. The deepest point rose from 4.58 cm below the floor to zero within rounding. The hips and marked strikes stayed in place.

A paired candidate is rough for a rough person fit, a joint turn above 38 degrees in one frame, a grounded step above 2.8 cm, a floor violation over 5 mm, a gap change above 3 cm, a recorded gap above 24 cm or too little recovery. Selection also penalizes extended arms at the boundaries, incomplete stances and fast foot shifts. The [cut table](pair-cuts.csv) includes alternates and rejection reasons. The scanner produces candidates. The library includes reviewed timing choices and a ranked subset.

`motion-notes.json` describes the exported BVHs. Families and responses are motion labels. The height and reaction estimates are approximate. The Japanese terms are search keywords. A similar clip link points to the striker for a pair. Use the catalog partner column to find the other file.

## Jump checks

Every exported clip is checked at the joints and end sites. The limit is a 2.5 cm second difference at 250 Hz. At 200 Hz the same absolute limit applies. For the three slower examples the check converts the acceleration to its equivalent at 250 Hz. The floor solver relaxes isolated sharp changes after projecting the knee bend, ankle reach and toe pitch. It restores bone lengths and checks heel clearance.

The hit field is an estimate. Pairs 36, 41, 57, 73 and 77 now use the closest approach of the adult endpoint in a window of 30 frames either side of the previous mark. Distances to the nearest segment were measured again at those frames. Four now exceed the gap tolerance. They remain in the review catalog and are excluded from the site.

## Heads

Four small markers on a band give the head its direction, and a band that sits tipped back tips the whole head with it. Measured in upright moments, heads in the karate, push and throwing recordings pointed 12 to 20 degrees above level, for nearly every performer. People look ahead on average, so this is the band and not the person.

- The library's clips from those three sources turn the head down by a constant: karate 21 degrees, pushes 15, throws 18. In 100STYLE, recorded with an inertial suit, the head hung forward in 90 of 92 styles, and it is raised by 20. One constant for a whole source leaves an error for single performers. In three karate recordings we measured again, the tilt was between 11 and 26 degrees.
- The converter measures the tilt of each recording itself. When it is over 8 degrees backward, it levels the head and says by how much.
- Only the head joint turns. Everything else is untouched. Somebody who really looks up through a whole recording is levelled too.
