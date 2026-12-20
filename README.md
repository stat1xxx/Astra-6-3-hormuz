# ASTRA 6.3 counts the tankers waiting at the Strait of Hormuz

ASTRA 6.3 looks down at the Strait of Hormuz on a cloud-free Sentinel-2 pass and counts every vessel at anchor: inside the strait off Bandar Abbas, and outside it at the Fujairah anchorage. It then sorts the tanker-size hulls by length into classes and adds up their cargo capacity.

This run: **703 vessels at anchor, 379 tanker-size hulls, ≈ 244M barrels of tanker capacity**, about 12 days of normal Hormuz oil flow sitting still.

## The method: tankers from 10 m pixels

At 10 m per pixel a 330 m VLCC is a red streak about 33 × 6 pixels on dark water. That's enough to find it, measure it and classify it.

1. **Water mask.** Dark, smooth pixels are water. The mask is eroded away from the coast so piers, breakwaters and surf don't count.
2. **Bright-on-dark detection.** A white top-hat filter picks out anything brighter than the water around it. Connected blobs become candidates.
3. **Reject clouds and noise.** Blobs with bright surroundings (cloud puffs), round blobs and tiny specks are dropped.
4. **Measure the hull.** A minimum-area rectangle around each blob gives length, beam and heading. One pixel of blur is subtracted from both.
5. **Classify by length.**

   | Class | Length | Approx. cargo |
   |---|---|---|
   | VLCC | ≥ 300 m | 2.0M bbl |
   | Suezmax | 250–300 m | 1.0M bbl |
   | Aframax | 200–250 m | 0.7M bbl |
   | Product / small tanker | 120–200 m | 0.3M bbl |
   | Small craft | < 120 m | not counted |

6. **At anchor or under way.** Ships at anchor swing to the wind and current, so a whole anchorage points the same way with no wake. A ship under way leaves a bright wake.
7. **Add it up.** Count × class capacity, summed over both anchorages.

### Worked example: target #214

| | |
|---|---|
| Position | 25.1863°N 56.5567°E (Fujairah anchorage) |
| Length overall | 330 m |
| Beam | ≈ 60 m |
| Wake | none, at anchor |
| Class | VLCC |
| Cargo capacity | ≈ 2.0M bbl |

### Results

| Zone | Vessels | VLCC | Suezmax | Aframax | Product | Capacity |
|---|---|---|---|---|---|---|
| Inside the strait, off Bandar Abbas | 227 | 11 | 5 | 17 | 46 | 52.7M bbl |
| Outside, Fujairah anchorage | 476 | 29 | 31 | 75 | 165 | 191.0M bbl |
| **Total** | **703** | **40** | **36** | **92** | **211** | **243.7M bbl** |

At the usual ≈ 20M barrels a day through the strait, 244M barrels is about 12 days of flow.

### Where the method breaks

- Length is not cargo type. A 250 m bulk carrier or container ship lands in the same class as a Suezmax tanker. Hull colour (red bottoms on tankers) helps, but at 10 m it's a hint, not proof.
- Capacity is not cargo. A tanker riding high is empty. Draught can't be read reliably from 10 m optical imagery, so the total is what the hulls could carry if laden.
- One pass is one moment. Ships arrive and leave every hour. Commercial trackers fuse daily imagery with AIS transponder data.
- Clouds, sun glint and turbid water cause misses and false hits. This pass was chosen because it was cloud-free.

## Why it matters

- About a fifth of the world's oil consumption passes through the Strait of Hormuz.
- When ships stop moving through it, the queue at the anchorages on both sides is the first physical sign, often days before official flow statistics.
- Brent closed at $90.01 on Dec 18.

## What's in the video

- **Orbital zoom:** from the whole strait down to the anchorage off Bandar Abbas. Title: `STRAIT OF HORMUZ · one fifth of the world's oil passes through here`.
- **HUD:** `ASTRA 6.3 · ORBITAL ANALYSIS · LIVE`, live lat/lon, field of view, `SRC ESA SENTINEL-2 · DEC 13`, scale bar.
- **Inside the strait:** a scan line sweeps the anchorage and rings every vessel, coloured by class. Counter to 227.
- **Transit:** a pull-out along the Musandam peninsula and down to Fujairah.
- **Outside the strait:** a second scan of the Fujairah anchorage. Counter to 476.
- **Close-up:** target #214 with bracket, length and beam lines, `AT ANCHOR · no wake · 0 kn`, `CLASS VLCC ≈ 2.0M bbl`.
- **Classes:** the whole anchorage coloured by class with the counts and a capacity counter.
- **Finale:** `703` vessels waiting, `244M bbl` tanker capacity idle, Brent `$90.01`, `≈ 12 days of normal Hormuz flow, sitting still`.
- **Music:** the published cut uses a free trap type beat (not included), with the 808 drop on the start of the first scan (3.4 s).

Style: dark HUD, cyan `#00E5FF` accent, class colours red / orange / yellow / cyan, DejaVu Sans Mono and Inter, 1920×1080, 30 fps, 21 s.

## How it was made

1. **Imagery.** Sentinel-2 L2A true colour from Microsoft Planetary Computer, fetched with [`fetch_imagery.js`](fetch_imagery.js) in the browser console: the whole strait at 60 m, both sides at 20 m, the three anchorages at 10 m.
2. **Detection.** [`ships10.py`](ships10.py) on the 10 m anchorages, [`ships20.py`](ships20.py) as a wide-area check at 20 m.
3. **Classification.** [`classify.py`](classify.py): pixels → lon/lat, zone, class and capacity → `ships_all.json`.
4. **Render.** [`render.py`](render.py): every image is placed in one shared map frame and blended with feathered edges, so the camera can fly from 230 km wide down to a single tanker. The HUD is drawn with cairo, encoding is done with ffmpeg in two parallel processes.
5. **Clean.** [`clean_metadata.sh`](clean_metadata.sh) strips container tags and encoder strings.

Final detection list: [`data/ships_all.json`](data/ships_all.json) (lon, lat, zone, length, beam, class, capacity).

## Run it

```bash
pip install -r requirements.txt      # also needs ffmpeg, DejaVu Sans Mono and Inter fonts
./build.sh hormuz_pack.tar                 # video without music
./build.sh hormuz_pack.tar beat.m4a 55.24  # with your own track, drop at 3.4 s
```

Test stills: `python3 render.py stills 2.0 5.0 14.8 20.5` (written to `/tmp`).

## Prompts we used

1. **More ideas**
   > Got any more ideas?

2. **Pick the idea**
   > Let's take option 3: count the tankers stuck at Hormuz from satellite imagery.

3. **Publish**
   > Push everything to GitHub and give me the link.

## Imagery credits

- Contains modified Copernicus Sentinel data, processed by ESA.
- Accessed through Microsoft Planetary Computer.

---

<sub>For entertainment and illustration. The vessels, their positions and sizes come from a real Sentinel-2 image taken on Dec 13 and were counted by the code in this repo. Classes are inferred from hull length only and may include non-tankers. Capacity assumes every tanker-size hull is fully laden, which it is not. "ASTRA 6.3" is a staged presentation of this pipeline. Brent close ($90.01, Dec 18) is real. Not financial advice.</sub>
