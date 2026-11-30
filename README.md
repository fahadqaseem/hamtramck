# Hamtramck Sanborn map 1949-1951: building map

A map viewer and draft data for the whole 1949-1951 Sanborn fire-insurance map of Hamtramck, Michigan: 12,272 buildings, each with an outline, a centre point, a street, a material guess and, for 5,038 of them, a house number.

## The map

![The whole map: 12,272 buildings. Green number = fits its street, orange = check, purple = no number yet](images/overview_map.jpg)

![Close-up of part of Goodson Avenue: purple outline, red centre point, house number](images/closeup_w1.jpg)

## Open the map
**Live map:** https://fahadqaseem.github.io/hamtramck/

1. Download this repository (green **Code** button, then **Download ZIP**), unzip it, and double-click `index.html` (Chrome or Edge). No internet and no server are needed.
2. If the repository has a web page switched on (Settings, Pages), the same map opens from its web address.

## What is in the folders
- `index.html`, `data.js`, `tiles/`, `tiles20/` - the map viewer and its map pictures (sharper pictures appear as you zoom in).
- `data/draft_buildings_all.csv` - one row per building: position, address number, street, trust class, flags.
- `data/draft_points_all.geojson` - the same table as centre points.
- `data/draft_buildings_polygons_with_attributes.geojson` - the outlines with the same columns (ready for ArcGIS: Content, New item, upload the file and publish as a hosted layer).
- `deck/` - the results presentation (PDF and PowerPoint).

## How to read the draft
- Every row is a first draft. `number_class`: **confident** (follows its street and two sources agree), **likely** (follows its street), **check** (everything else), **none** (no number read).
- Accuracy, measured on the hand-made buildings in three test windows: about 76 in 100 hand-made buildings have an outline within 5 m; a house number, when given, is right about 65 in 100 times; confident numbers are right 47 of 49 times.
- **Edit mode** in the map lets a reader correct a building, add a missing one and download the corrections as a CSV.

## Credits
Map tiles and hand-made buildings: Michigan Tech Hamtramck Historic Spatial Archaeology Project. Street lines: OpenStreetMap contributors (ODbL).
