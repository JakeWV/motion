# Open motion · two-clip trial

Try the files in `clips/`. Each one has a matching credit file. The two motions share 21 joints, one neutral adult body, metres, Y up, +Z forward and the performer’s left along +X. All coordinates use the same scale. Frame zero is the starting pose. Duration counts intervals between samples.

| Clip | Samples at 30 fps | Time | Horizontal travel | Use |
|---|---:|---:|---|---|
| [Forward walk](clips/walk.bvh) | 43 | 1.40 s | 1.195 m forward | Repeat frames 0–41, accumulating the displacement through frame 42 each cycle. |
| [Right cross](clips/cross.bvh) | 25 | 0.80 s | 0.28 m left and 0.24 m forward | Play once. The rear hand extends around frames 12–13. |

## Skeleton

The rest pose stands about 1.75 m tall. The only translation channels are XYZ on Hips. Every joint has local Z, Y and X rotations in degrees. Use the same hierarchy for locomotion, actions and background performers.

- Hips → Spine → Chest → Neck → Head
- Chest → LeftShoulder → LeftUpperArm → LeftLowerArm → LeftHand, mirrored on the right
- Hips → LeftUpperLeg → LeftLowerLeg → LeftFoot → LeftToes, mirrored on the right

The shoulder joint anchors the collar, the upper arm starts at the shoulder, and the hand starts at the wrist. Foot is the ankle. Toes is the ball of the foot. A virtual heel sits 10 cm below and 4.5 cm behind the ankle in foot coordinates. End sites extend the head, hands and toes.

A simplified town rig lacks independent toes, heels, collar and neck channels. Infer the sole from foot orientation and the floor, combine the collar and neck turns with the chest and head, and keep any existing hand anchors. A walking track with only hips, torso and ankle targets also needs solved knees and authored arms. The two trial files demonstrate the common skeleton. They do not include a town clip.

## How the examples were made

The walk uses frames 1168–1251 inclusive of 100STYLE Neutral_FW, counted from zero. The source thigh and shin span about 87 units, treated as centimetres. Its 83 original intervals are resampled to 42 intervals. The motion is aligned to +Z. The last few poses blend back into the starting pose at the end of the stride. Foot heading is interpolated through the steep part of swing, where the two markers nearly line up vertically. Contact and heel roll are inferred.

The cross uses the original hand animation. Its source has exaggerated proportions and a fast windup. Retiming from 0.50 to 0.80 seconds gives the neutral arm time to extend. The shoulders turn through a smaller angle. The rear heel rises around a planted toe as the lead foot steps. Fixed-length limbs preserve the overall action and final displacement. The timing and exact hand path differ from the source.

`source/cross.npz` holds 16 source samples at 30 Hz. The positions array lists the pelvis, chest and head, followed by the left and then right shoulder, elbow, wrist, hip, knee, ankle, ball and heel. Positions already contain root movement. The archive also contains time, root and fps arrays.

## Reproduce and check

Use Python 3.10 or later with NumPy. Run from this directory. The two output files already exist. Regenerating them requires a local copy of the [100STYLE archive](https://doi.org/10.5281/zenodo.8127870).

```sh
python3 check.py
python3 trial.py /path/to/100STYLE.zip
python3 check.py /path/to/100STYLE.zip
blender --factory-startup --offline-mode --background -t 2 --python-exit-code 1 --python check_blender.py
```

The reader reconstructs all world-space joint positions. The checks cover catalogue timing, common offsets, travel, floor contact, stationary planted markers, pose continuity at the seam and abrupt limb turns. With the original archive, they also compare both BVHs against the fitted positions before writing. [Numerical results](checks.json) measure interchange precision. They do not measure anatomical accuracy against the source performances.

Blender 4.2.14 imported both files directly at scale 1 with +Z forward and Y up. Maximum error against the reader was 0.000040 cm over 903 walk positions and 0.000023 cm over 525 cross positions. The hierarchy uses common humanoid names. Unity and Unreal import and automatic mapping remain unverified.

See [the catalogue](catalogue.csv), [walk credit](clips/walk.credits.txt) and [cross credit](clips/cross.credits.txt). This trial is for local review.
