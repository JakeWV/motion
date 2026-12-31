# Project Motion

A library of BVH moves on one 21-joint skeleton, plus an offline C3D converter. Retargeting and motion direction by Jake Vallens.

![Four frames of pair 07 from the BVHs. The striker in green lifts a foot, kicks toward the raised guard and recovers.](karate.png)

**Try the kick above.** Load [the striker](clips/pair-07_a.bvh) and [the partner](clips/pair-07_b.bvh) at the same origin. Start both at frame zero. Play at 250 frames per second. The marked strike is frame 180, 0.72 seconds in.

| Browse | What you get |
|---|---|
| [78 pairs](PAIRS.md) | Two synchronized files per exchange. A strikes, B responds. |
| [20 pad kicks](PAIRS.md#pad-kicks) | A kick and a CSV tracking the pad center. Only the kicker wore body markers in these files. |
| [8 solo kicks](PAIRS.md#solo-kicks) | Two examples from each kick family. |
| [10 more walks](clips/walk-zombie.bvh) | Long strides, tiptoe, a limp, waving and six more styles. These travel once. |
| [15 ACCAD moves](clips/fight-jab-left.bvh) | Six punches, four kicks, three blocks and two dodges. |
| [12 push recoveries](clips/recover-h-90-2.bvh) | Five push angles, light and strong. One or two steps estimated from ankle motion. |
| [3 overarm throws](clips/throw-02.bvh) | The event marks peak hand speed. Ball release is unknown. |
| [Walk](clips/walk.bvh) · [Cross](clips/cross.bvh) · [Push](clips/push.bvh) | A traveling loop, a punch and a rough recovery study. |

**Import** in meters with Y up and +Z forward. Preserve the frame rate and root travel. The [catalog](catalog.csv) gives timing, grades and credits. [Motion notes](motion-notes.json) include descriptions, estimated events, floor contacts and similar clips. Review the hands and feet before using a hit. The [exam](EXAM.md) explains what the checks can establish.

**Convert** with Python 3.10+ and NumPy. Use a fresh output folder. [Converter guide](CONVERSION.md)

```sh
python -I c3d2bvh.py input.c3d raw/example
python -I check.py
```

**Licenses** · The [MIT license](LICENSE) covers the tool and its documentation. Each motion keeps its own terms. Kyokushin recordings, pad tracks and Overarm Throwing Practice are CC0. ACCAD is CC BY 3.0. The 100STYLE walks, Jake Vallens cross and DeCIMo pushes are CC BY 4.0. Keep the credit and change details from each clip’s companion text file.

### Browse and search offline

Run `python -I make.py` with NumPy installed, then open `site/index.html` directly. The build checks all 227 clips and replaces the generated `site/` after validation. Keep local edits outside that folder. The site includes 218 BVH files in 144 moves. It excludes rough studies. Drag the player to turn, or focus it and use the arrow keys. Space pauses playback. The timeline buttons jump to frames. The downloads retain the source frame rate.

```sh
python -I find.py "someone blocks a kick to the head"
python -I make.py
```

The [starter list](starter.txt) makes `site/packs/starter.zip` with 30 clips, their credits and the [import guide](web/guide.html). Each move has matching HTML and JSON pages. See `site/ai.html` for Claude and Codex setup. The full [JSON catalog](catalog.json) includes rough studies. The site catalog contains only downloadable clips.

The finder uses only the Python standard library. To connect an MCP client, launch `python -I /absolute/path/to/mcp_server.py` over standard input and output. Use `search_motions` with a string `query` and optional integer `limit`, then `get_motion` or `get_credit` with the returned `id`. The server reads local data and opens no network port.

The site builder needs NumPy. Build in a clean output folder when removing clips. The default sitemap uses relative locations for local review. A public sitemap needs absolute locations. The builder accepts a base URL as its first argument for that purpose and never uploads anything.
