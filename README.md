# Hamtramck Sanborn map 1949-1951: building map

A map viewer and draft data for the whole 1949-1951 Sanborn fire-insurance map of Hamtramck, Michigan: 15,081 outlines (buildings, including many garages and sheds), each with a centre point; most have a street and a material guess, and 8,717 have a house number.

## The map

![The whole map: 15,081 outlines. Green = house number read with confidence, orange = number to check, purple = no number yet](images/overview_map.jpg)

![Close-up of part of Goodson Avenue: purple outline, red centre point, house number](images/closeup_w1.jpg)

## Open the map
**Live map:** https://fahadqaseem.github.io/hamtramck/

**Earlier draft of 10 December, for comparison:** https://fahadqaseem.github.io/hamtramck/v3/

**First version of 30 November:** https://fahadqaseem.github.io/hamtramck/first/

**Newer versions, for comparison:**
- Version 5: outlines retrained: https://fahadqaseem.github.io/hamtramck/v5/
- Version 5b: sharper outlines: https://fahadqaseem.github.io/hamtramck/v5b/
- Version 6: hand-drawn buildings added, with estimated numbers: https://fahadqaseem.github.io/hamtramck/v6/
- Version 7: numbers checked against the street lists: https://fahadqaseem.github.io/hamtramck/v7/
- Version 8: whole rows matched to the street lists: https://fahadqaseem.github.io/hamtramck/v8/
- Version 9: 14,664 buildings, outlines refined and straightened: https://fahadqaseem.github.io/hamtramck/v9/
- Version 14: non-building shapes removed, 71 hand-drawn buildings added: https://fahadqaseem.github.io/hamtramck/v14/

1. Download this repository (green **Code** button, then **Download ZIP**), unzip it, and double-click `index.html` (Chrome or Edge). No internet and no server are needed.
2. If the repository has a web page switched on (Settings, Pages), the same map opens from its web address.

## What is in the folders
- `index.html`, `data.js`, `tiles/`, `tiles20/` - the map viewer and its map pictures (sharper pictures appear as you zoom in).
- `data/draft_buildings_all.csv` - one row per building: position, address number, street, trust class, flags.
- `data/draft_points_all.geojson` - the same table as centre points.
- `data/draft_buildings_polygons_with_attributes.geojson` - the outlines with the same columns (ready for ArcGIS: Content, New item, upload the file and publish as a hosted layer).
- `deck/` - the results presentation (PDF and PowerPoint); its figures describe the earlier draft.

## How to read the draft
- Every row is a first draft. `number_class`: **confident** (follows its street and two separate readings agree), **likely** (follows its street), **check** (everything else), **none** (no number read).
- Accuracy, checked against 495 hand-made buildings that were kept aside while the draft was made: 95 in 100 have an outline centred within 5 m; a house number is given for 408 of them and 293 of those are right (about 72 in 100); confident numbers are right 209 of 212 times, likely 30 of 49, check 54 of 147. The garages and sheds have only been spot-checked.
- Building ids differ from the earlier draft, so corrections saved in a browser for that draft are not carried over.
- **Edit mode** in the map lets a reader correct a building, add a missing one and download the corrections as a CSV.

## Credits
Map tiles and hand-made buildings: Michigan Tech Hamtramck Historic Spatial Archaeology Project. Street lines: OpenStreetMap contributors (ODbL).
