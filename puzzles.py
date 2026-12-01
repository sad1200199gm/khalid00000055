# -*- coding: utf-8 -*-
"""فرق الصورتين — مولّد ١٠٠٠ زوج صور واضحة (SVG حاد بحدود داكنة، ٣–٧ فروق لكل زوج)."""
import math, random

W, H = 800, 600
LINE = '#2b1a4d'
SW = 4
AR = '٠١٢٣٤٥٦٧٨٩'
PAL = ['#ff5d5d', '#ff9f43', '#ffd166', '#7ed957', '#2ec4b6', '#3ec6e0', '#4d96ff', '#9b5de5', '#ff7ac6', '#f9c74f']

def ar_num(n):
    return ''.join(AR[int(ch)] for ch in str(n))

def circ(x, y, r, c):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" stroke="{LINE}" stroke-width="{SW}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{max(1, r - SW * 0.6):.1f}" fill="{c}"/>')

def rc(x, y, w, h, c, rad=8):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rad}" fill="{c}" stroke="{LINE}" stroke-width="{SW}"/>'
            f'<rect x="{x + SW * 0.6:.1f}" y="{y + SW * 0.6:.1f}" width="{max(1, w - SW * 1.2):.1f}" height="{max(1, h - SW * 1.2):.1f}" rx="{max(2, rad - 3)}" fill="{c}"/>')

def poly(pts, c):
    p = ' '.join(f'{a:.1f},{b:.1f}' for a, b in pts)
    return f'<polygon points="{p}" fill="{c}" stroke="{LINE}" stroke-width="{SW}" stroke-linejoin="round"/>'

def line(x1, y1, x2, y2, c, w):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w:.1f}" stroke-linecap="round"/>'

def star_shape(x, y, r, c):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.46
        a = math.pi * i / 5 - math.pi / 2
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    return poly(pts, c)

def d_sun(o):
    x, y, s = o['x'], o['y'], o['s']
    rays = ''.join(line(x + math.cos(a) * s * 0.8, y + math.sin(a) * s * 0.8,
                        x + math.cos(a) * s * 1.1, y + math.sin(a) * s * 1.1, LINE, SW)
                   for a in [math.pi * i / 4 for i in range(8)])
    return rays + circ(x, y, s * 0.62, o['c'])

def d_cloud(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    return (circ(x - s * 0.55, y + s * 0.1, s * 0.38, c)
            + circ(x + s * 0.55, y + s * 0.1, s * 0.38, c)
            + circ(x, y - s * 0.12, s * 0.52, c)
            + f'<ellipse cx="{x:.1f}" cy="{y + s * 0.22:.1f}" rx="{s * 0.85:.1f}" ry="{s * 0.28:.1f}" fill="{c}"/>')

def d_bird(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    return (f'<path d="M {x - s:.1f} {y:.1f} Q {x - s * 0.4:.1f} {y - s * 0.85:.1f} {x:.1f} {y:.1f} '
            f'Q {x + s * 0.4:.1f} {y - s * 0.85:.1f} {x + s:.1f} {y:.1f}" fill="none" stroke="{c}" '
            f'stroke-width="{max(5, s * 0.24):.1f}" stroke-linecap="round"/>')

def d_house(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    roof = poly([(x - s * 0.78, y - s * 0.05), (x + s * 0.78, y - s * 0.05), (x, y - s * 0.72)], '#e05263')
    body = rc(x - s * 0.62, y - s * 0.05, s * 1.24, s * 0.78, c)
    door = rc(x - s * 0.16, y + s * 0.34, s * 0.32, s * 0.39, '#8a5a33', 4)
    win = rc(x + s * 0.18, y + s * 0.08, s * 0.26, s * 0.26, '#ffe08a', 4)
    return body + roof + door + win

def d_tree(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    trunk = rc(x - s * 0.1, y + s * 0.3, s * 0.2, s * 0.58, '#8a5a33', 5)
    crown = (circ(x, y - s * 0.05, s * 0.55, c) + circ(x - s * 0.42, y + s * 0.18, s * 0.36, c)
             + circ(x + s * 0.42, y + s * 0.18, s * 0.36, c) + circ(x, y + s * 0.05, s * 0.4, c))
    return trunk + crown

def d_pine(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    t = rc(x - s * 0.09, y + s * 0.5, s * 0.18, s * 0.36, '#8a5a33', 4)
    return (t + poly([(x, y - s * 0.95), (x - s * 0.5, y - s * 0.1), (x + s * 0.5, y - s * 0.1)], c)
            + poly([(x, y - s * 0.55), (x - s * 0.66, y + s * 0.5), (x + s * 0.66, y + s * 0.5)], c))

def d_flower(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    petals = ''.join(circ(x + math.cos(a) * s * 0.42, y + math.sin(a) * s * 0.42, s * 0.3, c)
                     for a in [math.pi * 2 * i / 6 for i in range(6)])
    return petals + circ(x, y, s * 0.24, '#ffd166')

def d_butterfly(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    w1 = f'<ellipse cx="{x - s * 0.42:.1f}" cy="{y - s * 0.15:.1f}" rx="{s * 0.4:.1f}" ry="{s * 0.28:.1f}" fill="{c}" stroke="{LINE}" stroke-width="{SW}" transform="rotate(-25 {x - s * 0.42:.1f} {y - s * 0.15:.1f})"/>'
    w2 = f'<ellipse cx="{x + s * 0.42:.1f}" cy="{y - s * 0.15:.1f}" rx="{s * 0.4:.1f}" ry="{s * 0.28:.1f}" fill="{c}" stroke="{LINE}" stroke-width="{SW}" transform="rotate(25 {x + s * 0.42:.1f} {y - s * 0.15:.1f})"/>'
    return w1 + w2 + f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{s * 0.1:.1f}" ry="{s * 0.38:.1f}" fill="{LINE}"/>'

def d_balloon(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    knot = poly([(x - s * 0.12, y + s * 0.98), (x + s * 0.12, y + s * 0.98), (x, y + s * 0.8)], c)
    return knot + line(x, y + s * 1.05, x, y + s * 1.6, LINE, 3) + circ(x, y, s * 0.62, c)

def d_kite(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    tail = f'<path d="M {x:.1f} {y + s * 0.7:.1f} q {s * 0.3:.1f} {s * 0.4:.1f} {s * 0.05:.1f} {s * 0.8:.1f} q {-s * 0.25:.1f} {s * 0.4:.1f} {s * 0.1:.1f} {s * 0.7:.1f}" fill="none" stroke="{LINE}" stroke-width="3"/>'
    diamond = poly([(x, y - s * 0.7), (x + s * 0.5, y), (x, y + s * 0.7), (x - s * 0.5, y)], c)
    cross = line(x - s * 0.5, y, x + s * 0.5, y, LINE, 2.5) + line(x, y - s * 0.7, x, y + s * 0.7, LINE, 2.5)
    return tail + diamond + cross

def d_boat(o):
    x, y, s = o['x'], o['y'], o['s']
    mast = rc(x - s * 0.05, y - s * 0.95, s * 0.1, s * 0.95, LINE, 3)
    sail = poly([(x + s * 0.08, y - s * 0.9), (x + s * 0.08, y - s * 0.1), (x + s * 0.75, y - s * 0.1)], '#fdf6e3')
    sail2 = poly([(x - s * 0.08, y - s * 0.75), (x - s * 0.08, y - s * 0.12), (x - s * 0.6, y - s * 0.12)], '#ff8fa3')
    hull = poly([(x - s * 0.9, y), (x + s * 0.9, y), (x + s * 0.55, y + s * 0.42), (x - s * 0.55, y + s * 0.42)], '#8a5a33')
    return mast + sail + sail2 + hull

def d_fish(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    tail = poly([(x + s * 0.6, y), (x + s * 1.15, y - s * 0.4), (x + s * 1.15, y + s * 0.4)], c)
    body = f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{s * 0.75:.1f}" ry="{s * 0.45:.1f}" fill="{c}" stroke="{LINE}" stroke-width="{SW}"/>'
    eye = f'<circle cx="{x - s * 0.4:.1f}" cy="{y - s * 0.1:.1f}" r="{max(3, s * 0.09):.1f}" fill="#fff" stroke="{LINE}" stroke-width="2"/>'
    return tail + body + eye

def d_star(o):
    return star_shape(o['x'], o['y'], o['s'], o['c'])

def d_moon(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    mid = 'm' + o['uid']
    return (f'<mask id="{mid}"><rect width="{W}" height="{H}" fill="#fff"/>'
            f'<circle cx="{x + s * 0.45:.1f}" cy="{y - s * 0.3:.1f}" r="{s * 0.8:.1f}" fill="#000"/></mask>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * 0.75:.1f}" fill="{c}" stroke="{LINE}" stroke-width="{SW}" mask="url(#{mid})"/>')

def d_planet(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    ring = (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{s * 1.15:.1f}" ry="{s * 0.32:.1f}" fill="none" '
            f'stroke="#ffd166" stroke-width="7" transform="rotate(-18 {x:.1f} {y:.1f})"/>')
    return ring + circ(x, y, s * 0.6, c)

def d_rocket(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    flame = poly([(x - s * 0.2, y + s * 0.55), (x + s * 0.2, y + s * 0.55), (x, y + s * 1.05)], '#ff9f43')
    fin1 = poly([(x - s * 0.38, y + s * 0.1), (x - s * 0.72, y + s * 0.6), (x - s * 0.38, y + s * 0.55)], '#e05263')
    fin2 = poly([(x + s * 0.38, y + s * 0.1), (x + s * 0.72, y + s * 0.6), (x + s * 0.38, y + s * 0.55)], '#e05263')
    body = (f'<path d="M {x:.1f} {y - s * 0.95:.1f} Q {x + s * 0.5:.1f} {y - s * 0.2:.1f} {x + s * 0.38:.1f} {y + s * 0.55:.1f} '
            f'L {x - s * 0.38:.1f} {y + s * 0.55:.1f} Q {x - s * 0.5:.1f} {y - s * 0.2:.1f} {x:.1f} {y - s * 0.95:.1f} Z" '
            f'fill="{c}" stroke="{LINE}" stroke-width="{SW}"/>')
    return flame + fin1 + fin2 + body + circ(x, y - s * 0.15, s * 0.2, '#bfe8ff')

def d_cactus(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    a1 = rc(x - s * 0.66, y - s * 0.15, s * 0.52, s * 0.22, c, 10)
    a1v = rc(x - s * 0.66, y - s * 0.55, s * 0.22, s * 0.5, c, 10)
    a2 = rc(x + s * 0.14, y + s * 0.05, s * 0.52, s * 0.22, c, 10)
    a2v = rc(x + s * 0.44, y - s * 0.25, s * 0.22, s * 0.45, c, 10)
    body = rc(x - s * 0.16, y - s * 0.75, s * 0.32, s * 1.3, c, 14)
    pot = rc(x - s * 0.3, y + s * 0.55, s * 0.6, s * 0.35, '#c0682f', 6)
    return a1 + a1v + a2 + a2v + body + pot

def d_palm(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    trunk = (f'<path d="M {x - s * 0.05:.1f} {y + s * 0.85:.1f} Q {x + s * 0.15:.1f} {y + s * 0.2:.1f} '
             f'{x + s * 0.1:.1f} {y - s * 0.35:.1f}" fill="none" stroke="#8a5a33" '
             f'stroke-width="{s * 0.2:.1f}" stroke-linecap="round"/>')
    fr = ''.join(f'<path d="M {x + s * 0.1:.1f} {y - s * 0.35:.1f} q {dx:.1f} {dy:.1f} {dx * 1.8:.1f} {dy + s * 0.3:.1f}" '
                 f'fill="none" stroke="{c}" stroke-width="{max(6, s * 0.16):.1f}" stroke-linecap="round"/>'
                 for dx, dy in ((s * 0.35, -s * 0.25), (s * 0.45, s * 0.05), (s * 0.05, -s * 0.4),
                                (-s * 0.3, -s * 0.25), (-s * 0.42, s * 0.05)))
    return trunk + fr

def d_tent(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    tri = poly([(x, y - s * 0.65), (x - s * 0.75, y + s * 0.45), (x + s * 0.75, y + s * 0.45)], c)
    door = poly([(x, y - s * 0.15), (x - s * 0.22, y + s * 0.45), (x + s * 0.22, y + s * 0.45)], '#5b3a1e')
    return tri + door

def d_weed(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    return (f'<path d="M {x:.1f} {y:.1f} q {s * 0.25:.1f} {-s * 0.4:.1f} 0 {-s * 0.8:.1f} '
            f'q {-s * 0.25:.1f} {-s * 0.35:.1f} {s * 0.05:.1f} {-s * 0.7:.1f} '
            f'M {x + s * 0.15:.1f} {y:.1f} q {s * 0.3:.1f} {-s * 0.3:.1f} {s * 0.15:.1f} {-s * 0.65:.1f}" '
            f'fill="none" stroke="{c}" stroke-width="{max(5, s * 0.18):.1f}" stroke-linecap="round"/>')

def d_ball(o):
    x, y, s, c = o['x'], o['y'], o['s'], o['c']
    return circ(x, y, s * 0.45, c) + line(x - s * 0.42, y, x + s * 0.42, y, '#ffffffd0', 5)

DRAW = {'sun': d_sun, 'cloud': d_cloud, 'bird': d_bird, 'house': d_house, 'tree': d_tree,
        'pine': d_pine, 'flower': d_flower, 'butterfly': d_butterfly, 'balloon': d_balloon,
        'kite': d_kite, 'boat': d_boat, 'fish': d_fish, 'star': d_star, 'moon': d_moon,
        'planet': d_planet, 'rocket': d_rocket, 'cactus': d_cactus, 'palm': d_palm,
        'tent': d_tent, 'weed': d_weed, 'ball': d_ball}

def bg_day():
    return (f'<defs><linearGradient id="g{i_}" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#8fd3ff"/><stop offset="1" stop-color="#e3f6ff"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#g{i_})"/>'
            f'<rect y="{H - 105}" width="{W}" height="105" fill="#8fd07a"/>'
            f'<rect y="{H - 105}" width="{W}" height="12" fill="#6db35f"/>')

def bg_night():
    stars = ''.join(star_shape(40 + (n * 97) % 720, 30 + (n * 61) % 360, 4 + n % 3, '#ffe9a8') for n in range(14))
    return (f'<rect width="{W}" height="{H}" fill="#141640"/>'
            f'<rect y="{H - 95}" width="{W}" height="95" fill="#232a55"/>' + stars)

def bg_sea():
    return (f'<defs><linearGradient id="g{i_}" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#37a9e8"/><stop offset="1" stop-color="#0d5e9e"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#g{i_})"/>'
            f'<rect y="{H - 80}" width="{W}" height="80" fill="#e8d29a"/>')

def bg_desert():
    return (f'<rect width="{W}" height="{H}" fill="#ffe3b0"/>'
            f'<rect y="{H - 190}" width="{W}" height="190" fill="#eec27a"/>'
            f'<path d="M 0 {H - 190} Q 200 {H - 230} 400 {H - 190} T 800 {H - 190}" fill="#eec27a"/>'
            f'<path d="M 0 {H - 90} Q 260 {H - 130} 520 {H - 90} T 800 {H - 100} L 800 {H} L 0 {H} Z" fill="#e0b062"/>')

def bg_space():
    stars = ''.join(f'<circle cx="{(n * 131) % W}" cy="{(n * 89) % H}" r="{2 + n % 3}" fill="#cfd8ff" opacity="0.9"/>' for n in range(30))
    return f'<rect width="{W}" height="{H}" fill="#0c0a2a"/>' + stars

SCENES = [
    dict(bg=bg_day, pool=['sun', 'cloud', 'bird', 'house', 'tree', 'pine', 'flower', 'balloon', 'kite', 'butterfly'],
         slots=[(110, 95, 46), (260, 72, 40), (430, 85, 42), (610, 92, 38), (700, 70, 34),
                (150, 430, 58), (330, 430, 60), (520, 435, 56), (680, 450, 42),
                (420, 290, 36), (225, 265, 40), (565, 255, 34)]),
    dict(bg=bg_night, pool=['moon', 'star', 'house', 'pine', 'bird'],
         slots=[(120, 90, 34), (300, 72, 30), (520, 82, 30), (690, 100, 30),
                (210, 92, 50), (430, 420, 64), (640, 430, 56), (90, 432, 54), (520, 250, 38)]),
    dict(bg=bg_sea, pool=['fish', 'boat', 'weed', 'ball', 'star'],
         slots=[(130, 95, 50), (170, 210, 52), (390, 155, 46), (600, 225, 50), (270, 330, 44),
                (520, 370, 40), (200, 520, 48), (560, 518, 44), (700, 350, 40), (430, 440, 42)]),
    dict(bg=bg_desert, pool=['sun', 'cactus', 'palm', 'tent', 'bird', 'cloud'],
         slots=[(680, 95, 48), (150, 440, 56), (600, 445, 50), (340, 425, 62),
                (500, 450, 58), (250, 125, 36), (420, 165, 34), (180, 80, 40)]),
    dict(bg=bg_space, pool=['planet', 'rocket', 'moon', 'star', 'ball'],
         slots=[(160, 140, 56), (560, 115, 48), (400, 300, 58), (680, 230, 42),
                (280, 430, 30), (600, 430, 30), (90, 300, 34), (700, 480, 34)]),
]

def build_spec(i):
    rng = random.Random(f'farq-{i}')
    si = (i * 3 + 1) % len(SCENES)
    sc = SCENES[si]
    pool = list(sc['pool']); rng.shuffle(pool)
    slots = list(sc['slots']); rng.shuffle(slots)
    n = min(len(pool), len(slots), 9)
    objs = []
    for k in range(n):
        kind = pool[k]; sx, sy, ss = slots[k]
        objs.append(dict(kind=kind, x=sx, y=sy, s=ss, c=PAL[(i * 7 + k * 3) % len(PAL)], uid=f'{i}_{k}'))
    k = rng.randint(3, min(7, len(objs)))
    ids = rng.sample(range(len(objs)), k)
    used = {(o['x'], o['y']) for o in objs}
    free = [sl for sl in slots if (sl[0], sl[1]) not in used]
    diffs = []
    for n_, oi in enumerate(ids):
        o = objs[oi]
        t = rng.choices(['recolor', 'remove', 'move', 'size', 'add'], weights=[32, 20, 20, 14, 14])[0]
        if t == 'add' and not free:
            t = 'recolor'
        r = max(58, o['s'] * 1.15)
        if t == 'recolor':
            c2 = rng.choice([p for p in PAL if p != o['c']])
            diffs.append(dict(t=t, x=o['x'], y=o['y'], x2=o['x'], y2=o['y'], r=r, oi=oi, c2=c2))
        elif t == 'remove':
            diffs.append(dict(t=t, x=o['x'], y=o['y'], x2=o['x'], y2=o['y'], r=r, oi=oi))
        elif t == 'move':
            dx, dy = rng.choice([(-72, 0), (72, 0), (0, -64), (0, 64), (-58, -52), (58, 52)])
            nx, ny = max(45, min(W - 45, o['x'] + dx)), max(45, min(H - 45, o['y'] + dy))
            diffs.append(dict(t=t, x=o['x'], y=o['y'], x2=nx, y2=ny, r=r, oi=oi))
        elif t == 'size':
            diffs.append(dict(t=t, x=o['x'], y=o['y'], x2=o['x'], y2=o['y'], r=max(72, r * 1.25), oi=oi))
        else:
            sx, sy, ss = free.pop(rng.randrange(len(free)))
            kind = rng.choice(sc['pool'])
            diffs.append(dict(t=t, x=sx, y=sy, x2=sx, y2=sy, r=max(58, ss * 1.1), oi=-1,
                              kind=kind, c=PAL[(i * 11 + n_ * 5) % len(PAL)], s=ss, uid=f'{i}_a{n_}'))
    return dict(i=i, scene=si, objs=objs, diffs=diffs, n=len(diffs),
                desc=f'{ar_num(len(diffs))} فروق')

def render(spec, side):
    global i_
    i_ = spec['i']
    sc = SCENES[spec['scene']]
    parts = [sc['bg']()]
    for oi, o in enumerate(spec['objs']):
        d = next((dd for dd in spec['diffs'] if dd.get('oi') == oi), None)
        if d:
            if d['t'] == 'remove' or (d['t'] == 'add' and side == 'a'):
                continue
            if side == 'b':
                if d['t'] == 'recolor':
                    o = dict(o, c=d['c2'])
                elif d['t'] == 'move':
                    o = dict(o, x=d['x2'], y=d['y2'])
                elif d['t'] == 'size':
                    o = dict(o, s=o['s'] * 1.5)
        parts.append(DRAW[o['kind']](o))
    for d in spec['diffs']:
        if d['t'] == 'add' and side == 'b':
            parts.append(DRAW[d['kind']](dict(x=d['x2'], y=d['y2'], s=d['s'], c=d['c'], uid=d['uid'])))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" role="img">'
            + ''.join(parts) + '</svg>')

def check_tap(spec, side, x, y, found):
    for n_, d in enumerate(spec['diffs']):
        if n_ in found:
            continue
        pts = [(d['x'], d['y'])] if side == 'a' else [(d['x2'], d['y2'])] if d['t'] == 'move' else [(d['x'], d['y'])]
        for px, py in pts:
            if math.hypot(x - px, y - py) <= d['r']:
                return n_
    return None

SPECS = [build_spec(i) for i in range(1000)]
