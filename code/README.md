# Code

The Python code used to make the building layer, one file per step. Each file starts with a short description and its usage line. Paths are set at the top of each file (a Windows folder); change them to your own folder before running.

**Main libraries:** NumPy, OpenCV, Pillow, SciPy, Shapely, PyTorch with Transformers (outlines, Segment Anything ViT-base), PaddlePaddle with PaddleOCR (reading house numbers), certifi (secure downloads).

**Order for the whole map:** download the map tiles, find the buildings by colour (`detect_rules_all.py`), trace outlines (`sam_outlines_all.py`, `select_sam.py`, `sam_second_pass_all.py`), read the numbers (`ocr_tiles_L21_strip.py`), attach them (`attach_numbers_tiles_all.py`, `attach_numbers_all.py`, `combine_numbers2.py`), add streets (`assign_streets_all.py`), check them (`street_check.py`, `classes_all.py`), write the tables (`make_addresses_all.py`) and the map (`build_viewer_all.py`).

The hand-made buildings are used only for scoring (`score_draft.py` and the diagnosis files), never to make the draft.

| File | What it does |
|---|---|
| `assign_streets.py` | street name for each draft building of one window, from the street labels printed on the sharp tiles. |
| `assign_streets_all.py` | street name for every building of a whole-map draft from the OpenStreetMap street lines (raw/osm_streets_hamtramck.json). |
| `assign_streets_osm.py` | street name for each draft building from the free OpenStreetMap street lines (raw/osm_streets_hamtramck.json), for one window. |
| `attach_numbers.py` | P3d: map the number readings from the sheets onto the mosaic, attach them to the SAM buildings, optionally repair with the street pattern. |
| `attach_numbers_all.py` | P3d: map the number readings from the sheets onto the mosaic, attach them to the SAM buildings, optionally repair with the street pattern. |
| `attach_numbers_tiles.py` | attach numbers read from the sharp level-20 tiles to the SAM buildings (same rules as attach_numbers.py). |
| `attach_numbers_tiles_all.py` | attach numbers read from the sharp level-20 tiles to the SAM buildings (same rules as attach_numbers.py). |
| `block_repair.py` | fix one-digit misreads using the order of house numbers along each side of a street. |
| `build_deck_v6.py` | modern, light-text deck (15 slides, 1280 x 720). One layout description per slide is drawn twice: as HTML (-> PDF) and as an editable PowerPoint, so both look the same. |
| `build_outputs.py` | P6: write the final PC draft layer, the review list with crop pictures and the window previews. |
| `build_tiles20_all.py` | add whole-map level-20-sized tiles (0.15 m per pixel) to the viewer, made from the level-21 tiles (two-by-two merged and shrunk). |
| `build_viewer.py` | make the offline map viewer: work/viewer/index.html + tiles + data.js |
| `build_viewer_all.py` | whole-map copy of the offline map viewer (new folder work/viewer_whole_v1; the existing viewers are not touched). |
| `check_aerial.py` | does the 1951 aerial photo (level 19, 0.30 m/px) support the draft outlines? |
| `classes_all.py` | trust classes for the whole-map numbers and how often each class is right on the hand-made buildings (scoring only). |
| `combine_numbers.py` | use the sheet-based number where there is one, otherwise the sharp-tile number (optionally only if read at least MINREAD times). |
| `combine_numbers2.py` | fill gaps: take PRIMARY number where it has one, else SECONDARY (optionally only if read at least MINREAD times). |
| `combine_outlines.py` | for window 1 use the sharp (level-21) outline where it agrees in size with the level-18 outline of the same building (area ratio 0.75-1.25), else keep the level-18 one. |
| `confidence_class.py` | put every draft number into a trust class and measure how often each class is right. |
| `detect_rules.py` | baseline building finder from Sanborn fill colours (no learned model). |
| `detect_rules_all.py` | baseline building finder from Sanborn fill colours (no learned model). |
| `eval_readings.py` | how many readings in an OCR json match a hand-made building's number (within 9 m of its centre)? Per angle. Scoring only; nothing is changed. |
| `fetch_tiles_L21.py` | download the sharpest real tiles (level 21, about 0.075 map units per pixel) of Hamtramck_Sanborns_1949_1951, read-only, one at a time. |
| `fetch_tiles_L21_par.py` | download the sharpest real tiles (level 21) of Hamtramck_Sanborns_1949_1951, read-only, 10 parallel downloads. |
| `fetch_tiles_windows.py` | download level-N tiles of the Hamtramck_Sanborns_1949_1951 map for the three windows w1-w3 (read-only, one at a time). |
| `finalize_addresses.py` | write the draft address layer: one point per building with house number, draft street and a combined draft address. |
| `iou_check.py` | outline shape check (scoring only): for each hand-made building in window 1 with a draft outline whose centre is within 5 m, overlap (IoU) of the two shapes. |
| `make_addresses_all.py` | whole-map draft table: one row per building (outline + centre from draft_sam_ALLP2_c, street from draft_streets_ALL, number from draft_numbers_ALLNs_c0.5 with street_fit). |
| `make_all_copies.py` | writes detect_rules_all.py and sam_outlines_all.py (whole-map copies of detect_rules.py and sam_outlines.py). The originals are not changed. |
| `make_deck_image.py` | draw a crop of window 1 with the draft outlines, centre points and numbers (green = fits its street, orange = check, grey = not in a row). |
| `make_deck_v5_images.py` | pictures for the new deck, written to hamtramck/deck_v5/img (new folder; nothing else is changed). |
| `make_deck_v7_images.py` | four detail pictures of the whole-map draft for the deck (deck_v6/img/detail_1..4.jpg): sharp-tile crops with outlines, centre points and numbers. |
| `material_from_colour.py` | P5 extra: building material from the Sanborn fill colour inside each SAM outline. |
| `material_from_colour_all.py` | material_from_colour_all.py (whole-map copy, no scoring part; writes material_draft_ALL.json) -- original text: material_from_colour.py - P5 extra: building material from the Sanborn fill colour insid |
| `numbers_diagnose.py` | why are draft numbers wrong or missing? (scoring/diagnosis only; the hand-made buildings are never used to make the draft) |
| `ocr_L21_multi.py` | read house numbers on a block of level-21 tiles at several angles, and split run-together strings. |
| `ocr_clipped_hi.py` | read house numbers on the three sharp single-sheet exports (raw/sheets_mtu_clipped_hi, 2x2 pieces, about 0.05 m/px, UTM 17N). |
| `ocr_rectified.py` | read house numbers on the straightened (piecewise-fitted) sheets in work/rectified_sheets; positions from each sheet's json. |
| `ocr_sheets.py` | P3c: read house numbers on the full-size map sheets with PaddleOCR on the graphics card. |
| `ocr_text_window.py` | read ALL text lines (not only numbers) on the stitched level-20 picture of one window, for the street-name step. |
| `ocr_tiles_L21_strip.py` | read house numbers from a block of level-21 tiles (rows ROW0..ROW1, columns COL0..COL1) with PaddleOCR on the graphics card. |
| `ocr_tiles_window.py` | stitch one window of level-20 tiles and read house numbers from it with PaddleOCR on the graphics card. |
| `osm_address_check.py` | can modern OpenStreetMap address points check or supply the house numbers we read? |
| `piecewise_rectify.py` | line up the sheets that are bent/stretched (a single rigid fit fails) with a smooth local fit and straighten them into the map frame. |
| `recall_diagnose.py` | why does the draft miss some hand-made buildings? (window 1, scoring/diagnosis only; the hand-made buildings are never used to make the draft) |
| `recall_overlap.py` | for window-1 hand-made buildings MISSED by the 5 m rule: does a draft outline still overlap them? (diagnosis only) |
| `register_sheets.py` | P3b: line each map sheet up with the mosaic (SIFT + RANSAC homography). |
| `register_sheets_L20.py` | try again to line up the sheets that failed against the soft level-18 map, this time against the SHARP level-20 pictures of windows 1-3. |
| `sam_outlines.py` | run SAM (facebook/sam-vit-base) on the graphics card, prompted by the colour-rule points (P2). |
| `sam_outlines_L21.py` | same as sam_outlines.py but SAM looks at the sharp level-21 tiles (0.075 m/px) instead of the level-18 picture (0.6 m/px). |
| `sam_outlines_all.py` | run SAM (facebook/sam-vit-base) on the graphics card, prompted by the colour-rule points (P2). |
| `sam_second_pass.py` | recall test: a second outline pass on ground the first pass left uncovered (window 1 only; PyTorch process; hand-made buildings are not used). |
| `sam_second_pass_all.py` | whole-map version of sam_second_pass.py (same rule, settings chosen on window 1; local-crop arithmetic so it runs on the whole mosaic). |
| `score_draft.py` | score a draft building layer against the hand-made 1949-1951 buildings. |
| `score_streets.py` | score the draft street names of one window against the street field of the hand-made buildings (for scoring only). |
| `select_sam.py` | step 2 of 2 for P2: pick one SAM mask per rule point, drop bad ones, merge duplicates, write the draft layer. |
| `street_check.py` | "does this number fit its street?" (a confidence flag, not a corrector; nothing is changed or invented) |
| `street_improve.py` | use the numbers along a street to (1) pick between candidate readings, (2) fill gaps, (3) flag outliers. |
| `street_improve_all.py` | use the numbers along a street to (1) pick between candidate readings, (2) fill gaps, (3) flag outliers. |
| `update_viewer_v3.py` | viewer_whole_v3 = viewer_whole_v2 with the improved numbers (draft_numbers_ALLV2s_classes), the notice banner removed and plain wording. v2 is not touched. |
