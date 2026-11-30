"""build_deck_v6.py - modern, light-text deck (15 slides, 1280 x 720). One layout description per slide is drawn twice: as HTML (-> PDF) and as an editable PowerPoint, so both look the same.
Writes deck_v6/hamtramck_deck_v6.html, .pdf (via the browser), .pptx and deck_v6/img. New files only. Numbers come from the score files and tables named in the sources slide.
"""
import json, os, html, base64
from PIL import Image
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
H = 'D:/Pycharm Projects/anthropology/hamtramck'; DP = H + '/work/draft_pc'; SRCIMG = H + '/deck_v5/img'; OUT = H + '/deck_v6'; IMG = OUT + '/img'; os.makedirs(IMG, exist_ok=True)
sc = lambda n: json.load(open(f'{DP}/score_w1_{n}.json'))['all']
sheets, l20, l21, v4 = sc('N8_d20_c80_r0'), sc('T6_w1L20'), sc('T5_w1L21'), sc('V4_V3_then_C6')
o18 = sc('sam_S2_15_3000_k2'); o21 = sc('sam_L21w1_15_3000_k2'); ww = json.load(open(f'{DP}/score_w1_whole_ALLV2s_classes.json'))['all']
NC = json.load(open(H + '/deck/number_class_table_whole.json')); SF = json.load(open(H + '/deck/street_fit_table_whole_v2.json')); SUM = json.load(open(H + '/deck/whole_map_summary.json'))
HC = json.load(open(H + '/deck_v5/handcheck.json')); nreal, nmerged, nbad, nnot = (len(HC[k]) for k in ('real_one_building', 'merged_attached', 'poor_shape_on_real_building', 'not_a_building'))
pc = lambda x: f'{100 * x:.0f}%'
# pictures: copies of the v5 pictures plus the three levels cut apart
for f in ('closeup_w1.jpg', 'overview_map.jpg', 'contact12.jpg'): Image.open(f'{SRCIMG}/{f}').save(f'{IMG}/{f}', quality=92)
lv = Image.open(f'{SRCIMG}/levels_compare.jpg')
for i in range(3): lv.crop((10 + i * 428, 54, 10 + i * 428 + 420, 54 + 300)).save(f'{IMG}/level_{i}.jpg', quality=92)
NAVY, GOLD, TEXT, GREY, BG, GREEN, ORANGE, OLIVE, PURPLE, WHITE = '14213D', 'C9A227', '33405E', '6B6F80', 'F7F5F0', '2E7D32', 'EF6C00', '9A9A1F', '7A1FA2', 'FFFFFF'
SL = []   # each slide: dict(bg, items, notes); items are primitives
def R(x, y, w, h, fill, r=0, border=None, shadow=False, alpha=1.0): return ('rect', x, y, w, h, fill, r, border, shadow, alpha)
def T(x, y, w, h, txt, size=28, bold=False, color=TEXT, align='l', anchor='t', lh=1.25): return ('text', x, y, w, h, txt, size, bold, color, align, anchor, lh)
def I(f, x, y, w, h, r=0): return ('img', f, x, y, w, h, r)
def L(x, y, w, h, txt, href, size=28, color='1F5FBF', align='l'): return ('link', x, y, w, h, txt, href, size, color, align)
def head(kicker, title, n=None):
    n = len(SL) + 1
    return [T(72, 40, 800, 24, kicker.upper(), 16, True, GOLD), T(72, 66, 1136, 70, title, 44, True, NAVY, lh=1.1), T(1150, 686, 58, 20, str(n), 13, False, GREY, 'r')]
def slide(items, notes='', bg=BG): SL.append({'bg': bg, 'items': items, 'notes': notes})
def tile(x, y, w, h, big, label, col=NAVY, bsize=72, lsize=24): return [R(x, y, w, h, WHITE, 16, 'E4DFD0', True), T(x + 26, y + 22, w - 52, bsize * 1.3, big, bsize, True, col, lh=1.05), T(x + 26, y + 22 + bsize * 1.3, w - 52, h - bsize * 1.3 - 36, label, lsize, False, TEXT)]
# 1 title
slide([I('closeup_w1.jpg', 0, 0, 1280, 720), R(0, 0, 1280, 720, NAVY, 0, None, False, 0.92), T(72, 210, 1136, 110, 'Hamtramck 1949–1951', 84, True, WHITE), T(72, 322, 1136, 70, 'A draft layer for every building', 46, False, 'E9C95A'), R(72, 420, 96, 6, GOLD),
       T(72, 448, 1000, 40, 'Centre point  ·  address  ·  outline', 28, False, 'CFD3E6'), T(72, 640, 1136, 30, 'Michigan Tech Hamtramck Historic Spatial Archaeology Project', 20, False, 'CFD3E6')], 'Title.', NAVY)
# 2 hero
slide([I('closeup_w1.jpg', 0, 0, 1280, 720), R(56, 440, 580, 200, WHITE, 18, None, False, 0.95), T(88, 464, 500, 24, 'THE AIM', 16, True, GOLD), T(88, 492, 520, 90, 'Every building gets a point, an address and an outline', 34, True, NAVY, lh=1.15), T(88, 592, 520, 36, 'A first draft of the whole map.', 22, False, TEXT)],
      'Window 1, part of Goodson Avenue: red dot = centre point, purple line = outline, number = house number read from the map. Green numbers follow their street, orange need a check.')
# 3 levels
slide(head('Sharper pictures', 'Redone on much sharper pictures', 3) + [x for i, (a, b) in enumerate([('Level 18', '0.6 m per pixel'), ('Level 20', '0.15 m per pixel'), ('Level 21', '0.075 m per pixel')]) for x in (I(f'level_{i}.jpg', 72 + i * 388, 170, 360, 257, 14), T(72 + i * 388, 442, 360, 40, a, 30, True, NAVY), T(72 + i * 388, 482, 360, 30, b, 22, False, GREY))] + [T(72, 565, 1136, 90, 'Level 21 is the sharpest real level the map service holds. Levels 22 and 23 are only enlargements.', 28, False, TEXT)],
      'Same spot in window 1, cut from the map tiles at three levels.')
# 4 held
tw = 262
slide(head('What is held', 'Everything the map service gives out', 4) + [x for i, (b, l) in enumerate([('39,200', 'sharpest map tiles (level 21)'), ('3', 'windows at level 20'), ('50', 'map sheets'), ('650', 'tiles of the 1951 aerial photo')]) for x in tile(72 + i * (tw + 29.3), 180, tw, 230, b, l, NAVY, 60, 23)] + [T(72, 470, 1136, 130, '224 of the planned level-21 tiles do not exist on the server (39,200 of 39,424 saved).\n51 clipped sheets exist only inside the merged tiles.', 26, False, TEXT, lh=1.5)],
      'Counts of saved files: level-21 tile folder and its failure list (224 not found, 0 outstanding), map sheet folder, aerial tile folder.')
# 5 steps
steps = ['Find buildings by colour and wall lines', 'Place a point and trace the outline', 'Read the printed house numbers', 'Check numbers against the street', 'Flag each: fits its street, or check']
slide(head('How it is made', 'Five steps from picture to address', 5) + [R(120, 342, 1040, 4, 'D9D4C5')] + [x for i, t in enumerate(steps) for x in (R(72 + i * 232 + 62, 310, 72, 72, PURPLE, 36), T(72 + i * 232 + 62, 310, 72, 72, str(i + 1), 38, True, WHITE, 'c', 'm'), T(72 + i * 232, 410, 208, 200, t, 26, False, NAVY, 'c', 't', 1.3))], 'Method as applied to the whole map.')
# methods
mrows = [('Aligning the sheets', 'Feature matching (SIFT) with a RANSAC fit; thin-plate warp for stretched sheets', 'OpenCV, SciPy'), ('Finding buildings', 'Fill-colour and wall-line rules on the 0.6 m map picture', 'OpenCV, NumPy'), ('Outlines and centre points', 'Segment Anything (ViT-base) prompted at each point; a second pass on ground left uncovered', 'PyTorch, Transformers'), ('Reading house numbers', 'PaddleOCR (PP-OCRv5 detection and recognition) on 1300 x 900 px crops of the 0.075 m tiles', 'PaddlePaddle (GPU)'), ('Streets and checks', 'Nearest street line; number order along each street; trust classes', 'Shapely, NumPy')]
slide(head('Methods', 'Methods and software in detail') + [R(72, 150, 1136, 56, NAVY, 10), T(96, 150, 250, 56, 'Step', 22, True, WHITE, 'l', 'm'), T(350, 150, 560, 56, 'Method', 22, True, WHITE, 'l', 'm'), T(930, 150, 270, 56, 'Software', 22, True, WHITE, 'l', 'm')] + [x for i, (a, b, c) in enumerate(mrows) for x in (R(72, 214 + i * 92, 1136, 84, WHITE, 10, 'E4DFD0'), T(96, 214 + i * 92, 240, 84, a, 22, True, NAVY, 'l', 'm'), T(350, 214 + i * 92, 560, 84, b, 20, False, TEXT, 'l', 'm', 1.2), T(930, 214 + i * 92, 270, 84, c, 20, False, GREY, 'l', 'm', 1.2))] + [T(72, 676, 1136, 24, 'Scoring: a 5 m match against the hand-made buildings (213 in window 1, 275 in three windows). Python 3.13; PaddlePaddle 3.3.1, PaddleOCR 3.4.1, PyTorch 2.14.1 (CUDA 12.6).', 14, False, GREY)],
      'Software versions as installed: PaddlePaddle-GPU 3.3.1, PaddleOCR 3.4.1, PyTorch 2.14.1+cu126, Transformers 5.24.1, scikit-image 0.26, SciPy 1.18, Shapely 2.2, OpenCV (headless).')
# compute
ct = [('GTX 1660 SUPER', 'NVIDIA graphics card, 6 GB memory', 36), ('2.1 GB', 'peak graphics memory while tracing outlines', 56), ('15.8 GB', 'computer memory (RAM)', 56), ('12 threads', 'Intel Core i5-12400F, 6 cores', 44), ('85 min', 'outline tracing: 52 min first pass and 33 min second pass', 56), ('2.6 billion', 'map pixels read: 39,200 tiles at 0.075 m per pixel', 48)]
slide(head('Computing', 'What the run used') + [x for i, (b, l, sz) in enumerate(ct) for x in tile(72 + (i % 3) * 388, 160 + (i // 3) * 240, 360, 215, b, l, NAVY, sz, 22)] + [T(72, 648, 1136, 40, 'Outlines and number reading ran one after the other, in separate processes: PyTorch for outlines, PaddlePaddle for reading.', 20, False, GREY)],
      'Measured: peak graphics memory from the outline runs (2.09 GB window test, 2.13 GB whole map); outline runs 3,097 s and 1,995 s; memory and processor from the computer; tiles 39,200 x 256 x 256 pixels.')
# 6 result
slide(head('The result', 'A draft for the whole map', 6) + [I('overview_map.jpg', 72, 150, 433, 520, 12)] + [x for i, (b, l, c) in enumerate([(f'{SUM["buildings"]:,}', 'buildings with an outline and a centre point', NAVY), (f'{SUM["with_number"]:,}', 'with a house number', NAVY), (f'{SUM["with_street"]:,}', 'with a street', NAVY)]) for x in (R(560, 150 + i * 170, 648, 150, WHITE, 16, 'E4DFD0', True), T(584, 150 + i * 170, 280, 150, b, 62, True, c, 'l', 'm'), T(870, 150 + i * 170, 318, 150, l, 24, False, TEXT, 'l', 'm'))] + [T(560, 664, 648, 24, 'On the map: green number fits its street · orange check · purple no number yet', 16, False, GREY)],
      f'Whole-map table of {SUM["buildings"]:,} buildings (outline, centre point, number, street).')
# full map with link
slide(head('The map', 'The full map, live') + [I('overview_map.jpg', 72, 150, 486, 520, 12), T(610, 160, 598, 40, 'Open the map in a browser', 28, True, NAVY), L(610, 205, 598, 40, 'https://fahadqaseem.github.io/hamtramck/', 'https://fahadqaseem.github.io/hamtramck/', 26), T(610, 275, 598, 260, f'{SUM["buildings"]:,} outlines and centre points\n{SUM["with_number"]:,} house numbers with a trust colour\n{SUM["with_street"]:,} streets\nSharper pictures appear as you zoom in', 26, False, TEXT, 'l', 't', 1.5), T(610, 600, 598, 50, 'Green: number fits its street  ·  Orange: check  ·  Purple: no number yet', 18, False, GREY)],
      'Whole-map viewer: 12,272 buildings; map pictures at 0.6 m and, zoomed in, 0.15 m per pixel.')
# detail pictures
slide(head('The map', 'The full map in detail') + [I(f'detail_{k + 1}.jpg', 136 + (k % 2) * 528, 135 + (k // 2) * 290, 480, 269, 10) for k in range(4)], 'Four places on the map (north, west, centre, south) at the sharpest level: purple outline, red centre point, house number (green: fits its street, orange: check).')
# 7 real
slide(head('Are they real?', 'The drawn buildings are real buildings', 7) + [T(72, 160, 520, 130, f'{nreal + nmerged + nbad} of 100', 100, True, GREEN, lh=1.0), T(72, 296, 500, 110, f'random new outlines sit on a real building; {nreal} trace it well', 28, False, TEXT), T(72, 430, 500, 90, f'{nmerged} join two attached buildings\n{nnot} are not a building', 24, False, GREY, lh=1.4), I('contact12.jpg', 620, 156, 588, 440, 14), T(620, 608, 588, 30, '12 of the 100 pictures checked. Small sample.', 20, False, GREY)],
      'Eye check of 100 random outlines outside the three hand-made windows, each viewed on the sharp picture (deck_v5/handcheck.json).')
# 8 before / after
cols = [('Overlap with hand-made outlines', '84%  →  94%', 'level 18  ·  level 21'), ('Typical distance from hand-made centre', f'{o18["median_error_m"]}  →  {o21["median_error_m"]}', 'metres  ·  level 18, level 21'), ('Hand-made buildings found', f'{pc(o18["recall"])}  →  {pc(ww["recall"])}', 'first pass  ·  after a second look')]
slide(head('Accuracy', 'Closer to the hand-made outlines', 8) + [x for i, (a, b, c) in enumerate(cols) for x in (R(72 + i * 388, 170, 360, 330, WHITE, 16, 'E4DFD0', True), T(98 + i * 388, 194, 308, 80, a, 24, False, GREY), T(98 + i * 388, 290, 308, 90, b, 50, True, NAVY, lh=1.05), T(98 + i * 388, 420, 308, 60, c, 22, False, TEXT))] + [T(72, 540, 1136, 50, 'Window 1: 213 hand-made buildings (measured).', 24, False, GREY)],
      'Window 1, 213 hand-made buildings: overlap and distance from score files for the level-18 and level-21 outlines; found share before and after the second look.')
# 9 bars
bars = [('Map sheets', sheets['number_correct_of_all_hand_made'], NAVY), ('Map tiles, level 20', l20['number_correct_of_all_hand_made'], NAVY), ('Map tiles, level 21', l21['number_correct_of_all_hand_made'], NAVY), ('All sources together', v4['number_correct_of_all_hand_made'], PURPLE)]
slide(head('House numbers', 'Sharper pictures read more numbers', 9) + [x for i, (l, v, c) in enumerate(bars) for x in (T(72, 170 + i * 100 + 6, 380, 52, l, 30, False, NAVY, 'l', 'm'), R(470, 170 + i * 100, 620, 58, 'E7E3D6', 12), R(470, 170 + i * 100, int(620 * v), 58, c, 12), T(1100, 170 + i * 100, 108, 58, pc(v), 44, True, NAVY, 'r', 'm'))] + [T(72, 590, 1136, 80, f'Of all 213 hand-made buildings in window 1, the draft has the right number on 46%. When a number is given, it is right {pc(v4["number_accuracy_when_given"])} of the time.', 24, False, TEXT)],
      'Window 1, 213 hand-made buildings, measured: score files for sheets, level 20, level 21 and the combined draft.')
# 10 trust
defs = {'confident': 'Sheet and tile agree, and it follows its street', 'likely': 'Follows the order of numbers on its street', 'check': 'Everything else. Check these first.'}
slide(head('Trust', 'Which numbers to trust', 10) + [x for i, (k, c) in enumerate([('confident', GREEN), ('likely', OLIVE), ('check', ORANGE)]) for x in (R(72 + i * 388, 160, 360, 340, WHITE, 16, 'E4DFD0', True), T(98 + i * 388, 176, 308, 120, pc(NC[k]['right'] / NC[k]['scored']), 92, True, c, lh=1.0), T(98 + i * 388, 300, 308, 40, k.capitalize(), 32, True, NAVY), T(98 + i * 388, 344, 308, 36, f'{NC[k]["right"]} of {NC[k]["scored"]} right', 24, False, GREY), T(98 + i * 388, 392, 308, 90, defs[k], 22, False, TEXT))] + [T(72, 540, 1136, 70, f'Numbers that follow their street are right {SF["fits its street"]["right"]} of {SF["fits its street"]["scored"]} times; those that do not, {SF["check"]["right"]} of {SF["check"]["scored"]}.', 24, False, TEXT)],
      'Measured on the three hand-made windows, whole-map draft. Small samples.')
# 11 compare
rows = [('Hand-made buildings found', f'{ww["found_within_5m"]} of 213 ({pc(ww["recall"])})', '177 of 215 (82%)'), ('Number right, when given', pc(ww['number_accuracy_when_given']), '67%'), ('Right number, share of all hand-made', pc(ww['number_correct_of_all_hand_made']), '41%'), ('Buildings on the whole map', f'{SUM["buildings"]:,} outlines', '16,658 points')]
slide(head('Two drafts', 'Two drafts, scored the same way', 11) + [T(520, 150, 340, 40, 'This draft', 26, True, NAVY), T(880, 150, 328, 40, 'Second draft', 26, True, GREY)] + [x for i, (a, b, c) in enumerate(rows) for x in (R(72, 200 + i * 98, 1136, 2, 'DDD8C8'), T(72, 206 + i * 98, 430, 90, a, 24, False, TEXT, 'l', 'm'), T(520, 206 + i * 98, 350, 90, b, 36, True, NAVY, 'l', 'm'), T(880, 206 + i * 98, 328, 90, c, 36, True, GREY, 'l', 'm'))] + [T(72, 614, 1136, 60, 'Window 1, 213 hand-made buildings. Second-draft figures were supplied with that draft and not rechecked here.', 19, False, GREY)],
      'This draft: window-1 score of the whole-map draft (measured). Second draft: figures supplied with that draft, not rechecked.')
# 12 weak
weak = [(f'{SUM["buildings"] - SUM["with_number"]:,}', 'buildings without a house number'), ('24 in 100', 'hand-made buildings without an outline within 5 m'), (f'{nmerged} of 100', 'outlines join two attached buildings'), ('6 of 50', 'map sheets not lined up')]
slide(head('Still weak', 'What is still weak', 12) + [x for i, (b, l) in enumerate(weak) for x in tile(72 + i * (tw + 29.3), 180, tw, 200, b, l, ORANGE, 40, 22)] + [T(72, 430, 1136, 110, 'Brick is found 11 times out of 20.\nWhen a number is given, about 1 in 3 is wrong on the test windows.', 26, False, TEXT, lh=1.5)],
      'Counts from the whole-map table; found share from the three hand-made windows (210 of 275); eye check; material check against the hand-made buildings.')
# 13 needs
needs = [('The 51 clipped sheets', ''), ('How complete the hand-made layer is', ''), ('Any 1949–1950 address lists', ''), ('Portal fields and who imports', 'Match the portal field names: house_num, st_nam, bldg_type, bldg_mat1, function, num_stories, address')]
ys = [160, 232, 304, 376]
slide(head('Next', 'What is needed from the project team', 13) + [x for (a, b), y, i in zip(needs, ys, range(4)) for x in ([R(72, y + 2, 44, 44, NAVY, 22), T(72, y + 2, 44, 44, str(i + 1), 22, True, WHITE, 'c', 'm'), T(136, y, 640, 44, a, 28, False, NAVY, 'l', 'm')] + ([T(136, y + 46, 640, 60, b, 17, False, GREY, lh=1.35)] if b else []))] + [R(840, 150, 368, 290, WHITE, 18, 'E4DFD0', True), T(870, 172, 310, 40, 'Then', 30, True, GOLD), T(870, 224, 310, 200, 'Merge the two drafts: outlines from this one, extra buildings from the second\n\nRead numbers for the whole map', 24, False, NAVY, lh=1.3)], 'Requests as discussed with the project team.')
# 15 sources
src = ['Buildings, numbers and streets: whole-map table, 12,272 rows', 'Accuracy: the three hand-made windows (275 buildings); window 1 (213)', 'Level comparison: window-1 scoring of each source', 'Trust classes: three windows, 49, 39 and 56 numbers scored', 'Eye check: 100 random outlines outside the windows, on the sharp picture', 'Tiles: 39,200 saved; 224 planned tiles not on the server', 'Methods and computing: software versions and run times as measured on the machine used', 'Second draft: figures supplied with it, not rechecked']
slide(head('Appendix', 'Where the numbers come from', 14) + [T(72, 160, 1136, 460, '\n'.join(src), 24, False, TEXT, lh=1.8)], 'Sources list.')
# ---------- HTML / PDF
def hx(c): return '#' + c
def rgba(c, a): return f'rgba({int(c[0:2], 16)},{int(c[2:4], 16)},{int(c[4:6], 16)},{a})'
def to_html(p):
    k = p[0]
    if k == 'rect':
        _, x, y, w, h, fill, r, border, sh, a = p
        return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{rgba(fill, a)};border-radius:{r}px;{("border:1px solid " + hx(border) + ";") if border else ""}{"box-shadow:0 8px 28px rgba(20,33,61,.09);" if sh else ""}"></div>'
    if k == 'img':
        _, f, x, y, w, h, r = p
        return f'<img src="img/{f}" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;object-fit:cover;border-radius:{r}px;{"box-shadow:0 8px 28px rgba(20,33,61,.12);" if r else ""}">'
    if k == 'link':
        _, x, y, w, h, txt, href, size, color, al = p
        return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;display:flex;align-items:center"><a href="{href}" style="font-size:{size}px;font-weight:600;color:{hx(color)};text-decoration:underline">{html.escape(txt)}</a></div>'
    _, x, y, w, h, txt, size, bold, color, al, an, lh = p
    jc = {'t': 'flex-start', 'm': 'center'}[an]; ta = {'l': 'left', 'c': 'center', 'r': 'right'}[al]
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;display:flex;align-items:{jc}"><div style="width:100%;font-size:{size}px;font-weight:{700 if bold else 400};color:{hx(color)};text-align:{ta};line-height:{lh};white-space:pre-wrap;letter-spacing:{"3px" if size == 16 and bold else "0"}">{html.escape(txt)}</div></div>'
body = ''.join(f'<section class="slide" style="background:{hx(s["bg"])}">{"".join(to_html(p) for p in s["items"])}</section>' for s in SL)
CSS = '@page{size:1280px 720px;margin:0}*{box-sizing:border-box}body{margin:0;background:#cfcabb;font-family:"Segoe UI",Arial,sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}.slide{width:1280px;height:720px;position:relative;overflow:hidden;margin:0 auto 24px;page-break-after:always;break-after:page}'
open(OUT + '/hamtramck_deck_v6.html', 'w', encoding='utf-8').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Hamtramck 1949-1951</title><style>{CSS}</style></head><body>{body}</body></html>')
# ---------- PowerPoint
prs = Presentation(); prs.slide_width = Emu(1280 * 9525); prs.slide_height = Emu(720 * 9525)
px = lambda v: Emu(int(round(v * 9525))); pt = lambda v: Pt(v * 0.75); rgb = lambda c: RGBColor.from_string(c)
for s in SL:
    sl = prs.slides.add_slide(prs.slide_layouts[6]); bg = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, px(1280), px(720)); bg.fill.solid(); bg.fill.fore_color.rgb = rgb(s['bg']); bg.line.fill.background(); bg.shadow.inherit = False
    for p in s['items']:
        k = p[0]
        if k == 'rect':
            _, x, y, w, h, fill, r, border, sh, a = p; shp = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), px(h))
            if r: shp.adjustments[0] = min(0.5, r / min(w, h))
            shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill); shp.shadow.inherit = False
            if a < 1: sf = shp.fill._xPr.find(qn('a:solidFill')); clr = sf[0]; al = etree.SubElement(clr, qn('a:alpha')); al.set('val', str(int(a * 100000)))
            if border: shp.line.color.rgb = rgb(border); shp.line.width = Pt(0.75)
            else: shp.line.fill.background()
        elif k == 'img':
            _, f, x, y, w, h, r = p; im = Image.open(f'{IMG}/{f}'); iw, ih = im.size; pic = sl.shapes.add_picture(f'{IMG}/{f}', px(x), px(y), px(w), px(h))
            ar_box, ar_img = w / h, iw / ih
            if ar_img > ar_box: c = (1 - ar_box / ar_img) / 2; pic.crop_left = pic.crop_right = c
            else: c = (1 - ar_img / ar_box) / 2; pic.crop_top = pic.crop_bottom = c
        elif k == 'link':
            _, x, y, w, h, txt, href, size, color, al = p; tb = sl.shapes.add_textbox(px(x), px(y), px(w), px(h)); tf = tb.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            r_ = tf.paragraphs[0].add_run(); r_.text = txt; r_.font.size = pt(size); r_.font.bold = True; r_.font.name = 'Segoe UI'; r_.hyperlink.address = href
        else:
            _, x, y, w, h, txt, size, bold, color, al, an, lh = p; tb = sl.shapes.add_textbox(px(x), px(y), px(w), px(h)); tf = tb.text_frame; tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE if an == 'm' else MSO_ANCHOR.TOP; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            for i, line in enumerate(txt.split('\n')):
                para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); para.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[al]; para.line_spacing = lh * 0.92
                r_ = para.add_run(); r_.text = line; r_.font.size = pt(size); r_.font.bold = bold; r_.font.color.rgb = rgb(color); r_.font.name = 'Segoe UI'
    sl.notes_slide.notes_text_frame.text = s['notes']
prs.core_properties.title = 'Hamtramck 1949-1951'; prs.core_properties.author = ''
prs.save(OUT + '/hamtramck_deck_v6.pptx'); print('written', len(SL), 'slides')
