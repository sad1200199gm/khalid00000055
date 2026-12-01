# -*- coding: utf-8 -*-
"""فرق الصورتين — خادم اللعبة: فريق ح × فريق ج، صور حقيقية، القائد يتحكم بكل جولة."""
import io, json, os, secrets, threading, time
from flask import Flask, Response, jsonify, redirect, request, send_file, send_from_directory

try:
    import qrcode
except ImportError:
    qrcode = None

app = Flask(__name__)
PASSWORD = os.environ.get('GAME_ADMIN_KEY', '')
PUBLIC = os.environ.get('GAME_PUBLIC_URL', '').strip().rstrip('/')
COOKIE = 'farq_admin'
SESSION = secrets.token_urlsafe(32)
LOCK = threading.Lock()
TEAMS = ('h', 'j')
TEAM_AR = {'h': 'فريق ح', 'j': 'فريق ج'}
STORE_PATH = os.environ.get('GAME_STATE_PATH', '')
BANK_VERSION = 'clean-v12'
PAIRS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pairs-' + BANK_VERSION)

DATA = dict(room=None, players={}, score={'h': 0, 'j': 0}, wins={'h': 0, 'j': 0},
            round=0, rounds=[], rnd=None, paused=False, used=[], history=[], banned=[], finished=None)
EVENTS = []          # أحداث لحظية لأصوات وتأثيرات كل الأجهزة (لا تُحفظ)
EVSEQ = [0]

def push_ev(t, **kw):
    EVSEQ[0] += 1
    EVENTS.append(dict(id=EVSEQ[0], t=t, **kw))
    del EVENTS[:-30]

def events_since(eid):
    eid = eid or 0
    return [e for e in EVENTS if e['id'] > eid][-8:]

def persist():
    if not STORE_PATH:
        return
    try:
        tmp = STORE_PATH + '.tmp'
        with open(tmp, 'w', encoding='utf8') as f:
            json.dump(DATA, f, ensure_ascii=False)
        os.replace(tmp, STORE_PATH)
    except OSError:
        pass

def restore():
    if not STORE_PATH or not os.path.exists(STORE_PATH):
        return
    try:
        with open(STORE_PATH, encoding='utf8') as f:
            d = json.load(f)
        for k in ('room', 'players', 'score', 'wins', 'round', 'rounds', 'rnd', 'paused', 'used', 'history', 'banned', 'finished'):
            if d.get(k) is not None:
                DATA[k] = d[k]
    except (OSError, ValueError):
        pass

restore()
if DATA['rnd'] and DATA['rnd'].get('bankVersion') != BANK_VERSION:
    # Old coordinates must not be applied to replacement images.
    DATA['rnd'] = None
    DATA['paused'] = False
    persist()
# فك حزمة الصور تلقائيًا عند أول تشغيل (لا يحتاج فك يدوي)
import zipfile as _zip
if not os.path.exists(os.path.join(PAIRS_DIR, 'index.json')):
    _pack = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pairs_pack.zip')
    if os.path.exists(_pack):
        for part in ('pairs_pack.zip',):
            with _zip.ZipFile(os.path.join(os.path.dirname(_pack), part)) as z:
                z.extractall(PAIRS_DIR)
PAIRS = json.load(open(os.path.join(PAIRS_DIR, 'index.json'), encoding='utf8'))
BY_LEVEL = {}
for p in PAIRS:
    BY_LEVEL.setdefault(p['level'], []).append(p)
LEVEL_ORDER = ('easy', 'easy', 'medium', 'medium', 'medium', 'hard')

# منحنى الصعوبة التصاعدي: كل جولة أصعب (يُطبَّق فوق مستوى الزوج نفسه)
def diff_profile(round_no):
    """رافعات الصعوبة للجولة رقم round_no (١- indexed) — تتصاعد كل جولة حتى سقف."""
    t = min(round_no, 12)                     # يصل الذروة عند الجولة ١٢ ويثبت عندها
    step = t - 1
    return dict(
        stage=min(4, 1 + step // 3),          # مرحلة ١..٤ (تظهر بالشارة)
        radiusScale=max(0.45, 1.0 - 0.075 * step),   # دائرة القبول تتقلص حتى ٤٥٪
        timerScale=max(0.55, 1.0 - 0.05 * step),     # وقت أقصر حتى ٥٥٪
        penalty=min(3, step),                 # عقوبة نقاط للضغطة الخاطئة (تبدأ من الجولة ٢)
        pairBoost=min(3, step // 4),          # يفضّل أزواجًا أكثر فروقًا مع الصعود
    )

def err(msg, code):
    r = jsonify(error=msg)
    r.status_code = code
    return r

def admin():
    return bool(PASSWORD) and request.cookies.get(COOKIE) == SESSION

def bearer():
    h = request.headers.get('Authorization', '')
    return h[7:] if h.startswith('Bearer ') else ''

def online():
    return sum(1 for p in DATA['players'].values() if p['status'] == 'accepted' and time.time() - p.get('seen', 0) <= 20)

def log(msg):
    DATA['history'] = (DATA['history'] + [msg])[-60:]

def tick():
    now = time.time()
    # طلبات انضمام تجاوزت ٦٠ ثانية تُحذف تلقائيًا
    for k in [k for k, p in DATA['players'].items() if p['status'] == 'pending' and now - p.get('asked', 0) > 60]:
        log(f"انتهت مهلة طلب {DATA['players'][k]['name']} — حُذف تلقائيًا")
        del DATA['players'][k]
        persist()
    v = DATA['rnd']
    if not v or DATA['paused'] or v['phase'] not in ('count', 'play'):
        return
    if v['phase'] == 'count' and now >= v['countEnds']:
        v['phase'] = 'play'
        v['endsAt'] = now + v.get('effSeconds', v['seconds'])
        persist()
    elif v['phase'] == 'play' and now >= v['endsAt']:
        finish_round(None, 'انتهى الوقت')

def round_winner_and_close(reason):
    """يُغلق الجولة فورًا للجميع على الخادم — منع أي ضغطة لاحقة."""
    v = DATA['rnd']
    v['phase'] = 'over'
    by = {'h': 0, 'j': 0}
    for f in v['found']:
        for t in (f.get('teams') or [f['team']]):
            by[t] += 1
    if reason == 'اكتملت الفروق':
        last = v['found'][-1] if v['found'] else None
        wt = (None if last.get('tie') else last['team']) if last else None
    else:
        wt = 'h' if by['h'] > by['j'] else ('j' if by['j'] > by['h'] else None)  # تعادل الفروق = بلا فائز
    v['winnerTeam'] = wt
    v['byTeam'] = by
    v['waiting'] = True
    if wt:
        DATA['wins'][wt] += 1
    rec = dict(round=v['round'], pair=v['pair'], winner=TEAM_AR[wt] if wt else 'تعادل',
               winnerTeam=wt, h=by['h'], j=by['j'], level=v['level'],
               tiebreak=v.get('tiebreak', False), reason=reason)
    DATA['rounds'].append(rec)
    log(f"انتهت الجولة {v['round']} — الفائز: {rec['winner']} ({reason})")
    push_ev('roundEnd', winnerTeam=wt, round=v['round'])
    persist()
    return rec

def finish_round(completing_team, reason):
    """نهاية الجولة: أحد الفريقين وجد كل الفروق، أو انتهى الوقت."""
    v = DATA['rnd']
    if not v or v['phase'] != 'play':
        return
    if completing_team:
        # إغلاق فوري: أي ضغطة تالية للفريقين تُرفض من الخادم
        v['phase'] = 'locked'
        rec = round_winner_and_close('اكتملت الفروق')
    else:
        rec = round_winner_and_close(reason)
    return rec

def pick_pair():
    """زوج جديد غير مستخدم — الصعوبة تتصاعد: المراحل المتقدمة تفضّل أزواجًا أكثر فروقًا."""
    level = LEVEL_ORDER[DATA['round'] % len(LEVEL_ORDER)]
    dp = diff_profile(DATA['round'] + 1)
    pool = [p for p in BY_LEVEL.get(level, []) if p['i'] not in DATA['used']]
    if dp['pairBoost'] and len(pool) > 8:
        top = sorted(pool, key=lambda p: -p['n'])
        pool = top[:max(8, len(top) // (2 * dp['pairBoost']))]
    if not pool:
        pool = [p for p in BY_LEVEL.get(level, []) if p['i'] not in DATA['used'][-len(PAIRS) // 2:]]
    if not pool:
        DATA['used'] = []
        pool = list(BY_LEVEL.get(level, []))
    if not pool:
        pool = list(PAIRS)
    pick = secrets.choice(pool)
    DATA['used'].append(pick['i'])
    return pick

def new_round(seconds):
    p = pick_pair()
    DATA['round'] += 1
    tiebreak = bool(DATA['rounds']) and DATA['score']['h'] == DATA['score']['j']
    dp = diff_profile(DATA['round'])  # DATA['round'] زاد للتو = رقم الجولة الحالي
    eff_seconds = max(15, round(seconds * dp['timerScale']))
    DATA['rnd'] = dict(phase='count', round=DATA['round'], pair=p['i'], level=p['level'], bankVersion=BANK_VERSION,
                       total=p['n'], seconds=int(seconds), effSeconds=eff_seconds,
                       radiusScale=dp['radiusScale'], penalty=dp['penalty'], stage=dp['stage'],
                       countEnds=time.time() + 3, endsAt=0,
                       found=[], revealed=False, winnerTeam=None, byTeam=None, waiting=False,
                       tiebreak=tiebreak, startedAt=time.time())
    log(f"الجولة {DATA['round']} ({'حسم' if tiebreak else p['level']}) — مرحلة {dp['stage']} — {p['desc']} — {p['cat']}")
    push_ev('roundStart', round=DATA['round'])
    persist()

def view(images=False):
    v = DATA['rnd']
    if not v:
        return None
    spec = next(p for p in PAIRS if p['i'] == v['pair'])
    o = dict(phase=v['phase'], round=v['round'], pair=v['pair'], total=v['total'], foundN=len(v['found']),
             level=v['level'], stage=v.get('stage', 1), effSeconds=v.get('effSeconds', v.get('seconds', 90)),
             penalty=v.get('penalty', 0), radiusScale=v.get('radiusScale', 1.0),
             tiebreak=v.get('tiebreak', False),
             winnerTeam=v.get('winnerTeam'), byTeam=v.get('byTeam'), waiting=v.get('waiting', False))
    if v['phase'] == 'count':
        o['countLeft'] = max(0, round((v['countEnds'] - time.time()) * 1000))
        o['countEnds'] = v['countEnds']
        o['countTotal'] = 3
    if v['phase'] == 'play':
        o['leftMs'] = max(0, round((v['endsAt'] - time.time()) * 1000))
    o['now'] = time.time()
    if images and v['phase'] in ('count', 'play', 'locked', 'over'):
        o['imgA'] = f"/photo/{spec['a']}?v={BANK_VERSION}"
        o['imgB'] = f"/photo/{spec['b']}?v={BANK_VERSION}"
        o['sig'] = f"{v['pair']}:{v['phase']}:{v['round']}"
    if images:
        # دوائر بلون الفريق المجيب (ح=أزرق، ج=أحمر) + كشف القائد للباقي (بلا نقاط)
        found_by = {f['i']: f for f in v['found']}
        o['circles'] = []
        for n, d in enumerate(spec['diffs']):
            f = found_by.get(n)
            if not f:
                continue
            teams = f.get('teams') or [f['team']]
            if len(teams) == 2:  # تعادل — دائرتان متداخلتان بلون الفريقين
                o['circles'].append(dict(x=d['x'], y=d['y'], r=d['r'], team=teams[0]))
                o['circles'].append(dict(x=d['x'], y=d['y'], r=d['r'] * 0.72, team=teams[1]))
            else:
                o['circles'].append(dict(x=d['x'], y=d['y'], r=d['r'], team=teams[0]))
        if v.get('revealed'):
            o['reveal'] = [dict(x=d['x'], y=d['y'], r=d['r'])
                           for n, d in enumerate(spec['diffs']) if n not in found_by]
    return o

LOGIN_HTML = '''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>فرق الصورتين — دخول القائد</title><style>*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:linear-gradient(160deg,#14082e,#0b0518);color:#f3eefc;font:17px system-ui;padding:1rem}main{max-width:23rem;background:#1c1140;border:1px solid #4d3a8f;border-radius:1.1rem;padding:1.6rem;width:100%}h1{margin:0 0 .2em;font-size:1.35rem;color:#ff9f43}input,button{display:block;width:100%;padding:.7rem;margin:.5rem 0;font:inherit;border-radius:.6rem;border:1px solid #4d3a8f;background:#140a30;color:#fff}button{background:linear-gradient(90deg,#ff6b81,#ff9f43);color:#2a0d22;border:0;font-weight:800;cursor:pointer}p{color:#cfc4f5;margin:.2em 0 .8em}.note{color:#ff8fa8}</style><main><h1>فرق الصورتين</h1><p>دخول لوحة القائد</p>{note}<form method="post" action="/admin/login"><label>مفتاح القائد<input type="password" name="key" required autofocus></label><button>دخول</button></form></main></html>'''

@app.get('/health')
def health():
    return 'ok' if PASSWORD else ('missing GAME_ADMIN_KEY', 503)

@app.get('/')
def home():
    return Response(PLAYER_HTML, mimetype='text/html', headers={'Cache-Control': 'no-cache'})

@app.get('/join/<team>/<code>')
def join_page(team, code):
    if team not in TEAMS:
        return err('فريق غير معروف', 404)
    return Response(PLAYER_HTML, mimetype='text/html', headers={'Cache-Control': 'no-cache'})

@app.get('/photo/<path:name>')
def photo(name):
    if not name.endswith('.webp') or '/' in name or '..' in name:
        return err('غير متاح', 404)
    return send_from_directory(PAIRS_DIR, name, max_age=3600)

@app.post('/api/join')
def join():
    j = request.get_json(silent=True) or {}
    with LOCK:
        if not DATA['room']:
            return err('لم يجهّز القائد الغرفة بعد', 409)
        team, code, name = j.get('team'), j.get('code'), str(j.get('name', '')).strip()
        if team not in TEAMS:
            return err('فريق غير معروف', 400)
        real = DATA['room']['codes'].get(team, '')
        if not code or not secrets.compare_digest(str(code), real):
            return err('رمز الفريق غير صحيح — امسح باركود فريقك', 403)
        if not 1 <= len(name) <= 20:
            return err('الاسم من ١ إلى ٢٠ حرفًا', 400)
        if any(p['name'] == name and p['status'] == 'kicked' for p in DATA['players'].values()) or name in DATA['banned']:
            return err('طُردت من اللعبة — لا يمكنك العودة', 403)
        if any(p['name'] == name and p['status'] in ('pending', 'accepted') for p in DATA['players'].values()):
            return err('الاسم مستخدم — اختر اسمًا آخر', 409)
        tok = secrets.token_urlsafe(24)
        DATA['players'][tok] = dict(name=name, team=team, status='pending', asked=time.time(),
                                    seen=time.time(), sent=0.0, found=0)
        log(f'طلب انضمام: {name} إلى {TEAM_AR[team]}')
        persist()
        return jsonify(token=tok, team=team, name=name, status='pending', room=DATA['room']['name'])

@app.get('/api/state')
def state():
    with LOCK:
        tick()
        p = DATA['players'].get(bearer())
        if not p:
            return err('سجّل من رابط الفريق أولًا', 403)
        p['seen'] = time.time()
        o = dict(name=p['name'], team=p['team'], status=p['status'],
                 score=DATA['score'], wins=DATA['wins'],
                 rounds=DATA['rounds'][-12:], finished=DATA['finished'],
                 paused=DATA['paused'],
                 rnd=view(images=True) if p['status'] == 'accepted' else None)
        if DATA['room']:
            o['room'] = DATA['room']['name']
        o['events'] = events_since(request.args.get('ev', 0, type=int))
        return jsonify(**o)

@app.post('/api/tap')
def tap():
    j = request.get_json(silent=True) or {}
    with LOCK:
        tick()
        p = DATA['players'].get(bearer())
        if not p:
            return err('سجّل من رابط الفريق أولًا', 403)
        if p['status'] != 'accepted':
            return err('اللعب يتطلب موافقة القائد', 403)
        p['seen'] = time.time()
        v = DATA['rnd']
        if DATA['paused']:
            return err('المباراة موقوفة مؤقتًا من القائد', 409)
        if DATA['finished']:
            return err('انتهت المباراة — النتيجة النهائية معروضة', 409)
        if not v:
            return err('لا توجد جولة جارية — بانتظار القائد', 409)
        if v['phase'] in ('locked', 'over'):
            return err('انتهت الجولة — بانتظار قائد المسابقة', 409)
        if v['phase'] != 'play':
            return err('لا توجد جولة جارية — بانتظار القائد', 409)
        if time.time() >= v['endsAt']:
            finish_round(None, 'انتهى الوقت')
            return err('انتهى وقت الجولة', 409)
        t = time.monotonic()
        if t - p.get('sent', 0) < 0.3:
            return err('تمهّل لحظة ثم حاول', 429)
        p['sent'] = t
        try:
            x, y = float(j['x']), float(j['y'])
        except (KeyError, TypeError, ValueError):
            return err('إحداثيات غير صالحة', 400)
        if not (0 <= x <= 1000 and 0 <= y <= 750):
            return err('إحداثيات غير صالحة', 400)
        if j.get('img') not in ('a', 'b'):
            return err('حدد الصورة', 400)
        if j.get('round') != v['round']:
            return err('تغيّرت الجولة — اضغط على الصورة الحالية', 409)
        spec = next(pp for pp in PAIRS if pp['i'] == v['pair'])
        found_idx = [f['i'] for f in v['found']]
        got = None
        for n, d in enumerate(spec['diffs']):
            if n in found_idx:
                continue
            rs = v.get('radiusScale', 1.0)
            if (x - d['x'])**2 + (y - d['y'])**2 <= (d['r'] * rs)**2:
                got = n
                break
        if got is None:
            rs0 = v.get('radiusScale', 1.0)
            nprev = next((n for n, d2 in enumerate(spec['diffs'])
                          if n in found_idx and (x - d2['x'])**2 + (y - d2['y'])**2 <= (d2['r'] * rs0)**2), None)
            if nprev is not None:
                hit = next(f for f in v['found'] if f['i'] == nprev)
                nowms = time.time() * 1000
                # نافذة التعادل: ضغطتان من فريقين مختلفين على نفس الفرق خلال ثانية واحدة = تعادل (نقطة للفريقين)
                if (not hit.get('tie')) and hit['team'] != p['team'] and nowms - hit['tms'] <= 1000:
                    hit['tie'] = True
                    hit['teams'] = [hit['team'], p['team']]
                    DATA['score'][p['team']] += 10
                    push_ev('found', team='tie', name=hit['name'], name2=p['name'], x=hit['x'], y=hit['y'], r=hit['r'])
                    log(f"فرق {nprev + 1}: تعادل — {hit['name']} و{p['name']} في نفس الثانية +١٠ للفريقين")
                    persist()
                    return jsonify(correct=True, tie=True, rnd=view(images=True), score=DATA['score'], events=events_since(0))
                # فاتت نافذة الثانية — الأسرع (الضغطة الأولى) يحتسب فقط: بلا نقاط وبلا عقوبة
                return jsonify(correct=False, late=True)
            if v['phase'] == 'play' and v.get('penalty'):
                before = DATA['score'][p['team']]
                DATA['score'][p['team']] = max(0, before - v['penalty'])
                push_ev('penalty', team=p['team'], delta=before - DATA['score'][p['team']])
                log(f"خطأ: {p['name']} — {TEAM_AR[p['team']]} -{before - DATA['score'][p['team']]}")
            return jsonify(correct=False)
        d = spec['diffs'][got]
        v['found'].append(dict(i=got, x=d['x'], y=d['y'], r=d['r'], team=p['team'], name=p['name'],
                               tms=round(time.time() * 1000)))
        p['found'] += 1
        DATA['score'][p['team']] += 10
        push_ev('found', team=p['team'], name=p['name'], x=d['x'], y=d['y'], r=d['r'])
        log(f"فرق {got + 1}: {p['name']} — {TEAM_AR[p['team']]} +١٠")
        rec = None
        if len(v['found']) >= v['total']:
            # الفريق أول من وجد كل الفروق - نهاية فورية للجميع على الخادم
            rec = finish_round(p['team'], 'اكتملت الفروق')
        persist()
        resp = dict(correct=True, rnd=view(images=True), score=DATA['score'], events=events_since(0))
        if rec:
            resp['roundOver'] = True
            resp['round'] = rec
        return jsonify(**resp)

@app.after_request
def no_store(resp):
    if request.path.startswith('/api/') or request.path.startswith('/admin'):
        resp.headers['Cache-Control'] = 'no-store'
    return resp

@app.get('/admin')
def admin_page():
    if not PASSWORD:
        return LOGIN_HTML.replace('{note}', '<p class="note">اضبط GAME_ADMIN_KEY في إعدادات الاستضافة أولًا.</p>')
    if not admin():
        if secrets.compare_digest(request.args.get('key', ''), PASSWORD):
            resp = redirect('/admin')
            resp.set_cookie(COOKIE, SESSION, httponly=True, samesite='Strict', secure=request.is_secure)
            return resp
        return redirect('/admin/login')
    return Response(ADMIN_HTML, mimetype='text/html')

@app.get('/admin/login')
def login_page():
    return LOGIN_HTML.replace('{note}', '')

@app.post('/admin/login')
def login_post():
    if not PASSWORD:
        return LOGIN_HTML.replace('{note}', '<p class="note">اضبط GAME_ADMIN_KEY أولًا.</p>'), 503
    if request.form.get('key', '') != PASSWORD:
        return LOGIN_HTML.replace('{note}', '<p class="note">المفتاح غير صحيح.</p>'), 403
    resp = redirect('/admin')
    resp.set_cookie(COOKIE, SESSION, httponly=True, samesite='Strict', secure=request.is_secure)
    return resp

@app.get('/api/admin')
def admin_state():
    if not admin():
        return err('خاص بالقائد', 403)
    with LOCK:
        tick()
        base = PUBLIC or request.host_url.rstrip('/')
        urls = {t: (base + f"/join/{t}/{DATA['room']['codes'][t]}" if DATA['room'] else '') for t in TEAMS}
        now = time.time()
        players = sorted([dict(id=k[:8], name=v['name'], team=v['team'], status=v['status'],
                               found=v.get('found', 0), online=now - v.get('seen', 0) <= 20)
                          for k, v in DATA['players'].items() if v['status'] in ('pending', 'accepted')],
                         key=lambda x: -x['found'])
        return jsonify(room=DATA['room'] and DATA['room']['name'], score=DATA['score'], wins=DATA['wins'],
                       rnd=view(True), rounds=DATA['rounds'][-15:], paused=DATA['paused'],
                       finished=DATA['finished'], players=players, online=online(), urls=urls,
                       events=events_since(request.args.get('ev', 0, type=int)),
                       history=DATA['history'][-20:])

@app.post('/api/<action>')
def act(action):
    if not admin():
        return err('خاص بالقائد', 403)
    j = request.get_json(silent=True) or {}
    with LOCK:
        if action == 'room-set':
            name = str(j.get('room', '')).strip()[:40]
            if not name:
                return err('اكتب اسم الغرفة', 400)
            DATA['room'] = dict(name=name, codes={t: secrets.token_urlsafe(9) for t in TEAMS})
            log(f'غرفة جديدة: {name}')
            persist()
            return jsonify(ok=True)
        if action == 'round-start':
            if DATA['paused']:
                return err('استأنف المباراة أولًا (إيقاف مؤقت مفعّل)', 409)
            if DATA['finished']:
                return err('المباراة انتهت — ابدأ مباراة جديدة', 409)
            if not online():
                return err('لازم يكون فيه لاعب واحد على الأقل متصل', 409)
            # منع البدء المزدوج (حتى عبر شبكتين): جولة بعدّ جارٍ تعاد كما هي
            if DATA['rnd'] and DATA['rnd']['phase'] == 'count':
                return jsonify(ok=True, rnd=view(True), startAt=time.time(), resumed=True)
            if DATA['rnd'] and DATA['rnd']['phase'] in ('play', 'locked'):
                return err('الجولة جارية الآن', 409)
            try:
                sec = int(j.get('seconds') or 90)
            except (TypeError, ValueError):
                sec = 90
            if not 15 <= sec <= 300:
                return err('وقت الجولة من ١٥ إلى ٣٠٠ ثانية', 400)
            DATA['paused'] = False
            new_round(sec)
            # timestamp مشترك: كل الأجهزة تبدأ معًا بالضبط
            return jsonify(ok=True, rnd=view(True), startAt=time.time())
        if action == 'round-next':
            if DATA['paused']:
                return err('استأنف المباراة أولًا', 409)
            if DATA['finished']:
                return err('المباراة انتهت — ابدأ مباراة جديدة', 409)
            if not online():
                return err('ما فيه لاعبين متصلين', 409)
            if DATA['rnd'] and DATA['rnd']['phase'] == 'count':
                return jsonify(ok=True, rnd=view(True), startAt=time.time(), resumed=True)
            if DATA['rnd'] and DATA['rnd']['phase'] in ('play', 'locked'):
                return err('أنهِ الجولة الحالية أولًا', 409)
            sec = int(j.get('seconds') or (DATA['rnd'] or {}).get('seconds') or 90)
            DATA['paused'] = False
            new_round(sec)
            return jsonify(ok=True, rnd=view(True), startAt=time.time())
        if action == 'round-end':
            v = DATA['rnd']
            if v and v['phase'] in ('count', 'play', 'locked'):
                if v['phase'] in ('play', 'locked'):
                    finish_round(None, 'أنهى القائد الجولة')
                else:
                    v['phase'] = 'over'
                    v['waiting'] = True
                    persist()
            return jsonify(ok=True, rnd=view(True))
        if action == 'reveal':
            v = DATA['rnd']
            if not v:
                return err('لا توجد جولة', 409)
            if v['phase'] in ('count', 'play', 'locked'):
                v['revealed'] = True
                push_ev('reveal', round=v['round'])
                log('كشف القائد الفروق للجميع')
                persist()
            return jsonify(ok=True, rnd=view(True))
        if action == 'reveal-clear':
            v = DATA['rnd']
            if v and v.get('revealed'):
                v['revealed'] = False
                push_ev('revealClear', round=v['round'])
                persist()
            return jsonify(ok=True, rnd=view(True))
        if action == 'pause':
            tick()
            v = DATA['rnd']
            if v and not DATA['paused'] and v['phase'] in ('play', 'count'):
                DATA['paused'] = True
                if v['phase'] == 'play':
                    v['remainMs'] = max(0, round((v['endsAt'] - time.time()) * 1000))
                else:
                    v['remainCount'] = max(0, round((v['countEnds'] - time.time()) * 1000))
                log('أوقف القائد المباراة مؤقتًا')
                persist()
            return jsonify(ok=True, paused=DATA['paused'])
        if action == 'resume':
            v = DATA['rnd']
            if v and DATA['paused']:
                if v['phase'] == 'play':
                    v['endsAt'] = time.time() + v.get('remainMs', 0) / 1000
                elif v['phase'] == 'count':
                    v['countEnds'] = time.time() + v.get('remainCount', 0) / 1000
                log('استأنف القائد المباراة')
            DATA['paused'] = False
            persist()
            return jsonify(ok=True, paused=False)
        if action == 'match-finish':
            h, jj = DATA['score']['h'], DATA['score']['j']
            winner = 'فريق ح' if h > jj else ('فريق ج' if jj > h else 'تعادل')
            wteam = 'h' if h > jj else ('j' if jj > h else None)
            DATA['finished'] = dict(winner=winner, winnerTeam=wteam,
                                    score=dict(DATA['score']), wins=dict(DATA['wins']),
                                    rounds=len(DATA['rounds']), at=time.time())
            log(f'أنهى القائد المباراة — النتيجة: {winner}')
            push_ev('matchEnd', winnerTeam=wteam)
            persist()
            return jsonify(ok=True, finished=DATA['finished'])
        if action == 'match-reset':
            DATA.update(score={'h': 0, 'j': 0}, wins={'h': 0, 'j': 0}, round=0, rounds=[],
                        rnd=None, paused=False, used=[], history=[], finished=None,
                        banned=[], players={k: p for k, p in DATA['players'].items() if p['status'] == 'accepted'})
            for p in DATA['players'].values():
                p['found'] = 0
            log('مباراة جديدة — النقاط صفر')
            persist()
            return jsonify(ok=True)
        if action == 'kick':
            pid = str(j.get('id', ''))
            for k in list(DATA['players']):
                if k[:8] == pid and DATA['players'][k]['status'] in ('pending', 'accepted'):
                    p = DATA['players'][k]
                    p['status'] = 'kicked'
                    if p['name'] not in DATA['banned']:
                        DATA['banned'] = (DATA['banned'] + [p['name']])[-100:]
                    log(f"طُرد {p['name']} من اللعبة نهائيًا")
                    persist()
                    return jsonify(ok=True)
            return err('اللاعب غير موجود', 404)
        if action == 'decide':
            pid, dec = str(j.get('id', '')), j.get('decision')
            if dec not in ('approved', 'rejected'):
                return err('قرار غير معروف', 400)
            for k in list(DATA['players']):
                if k[:8] == pid and DATA['players'][k]['status'] == 'pending':
                    p = DATA['players'][k]
                    if dec == 'approved':
                        p['status'] = 'accepted'
                        log(f"وافق القائد على {p['name']} — {TEAM_AR[p['team']]}")
                    else:
                        del DATA['players'][k]
                        log(f"رفض القائد طلب {p['name']}")
                    persist()
                    return jsonify(ok=True)
            return err('الطلب انتهى أو تغيّر — حدّث القائمة', 409)
    return err('إجراء غير معروف', 400)

@app.get('/sfx.js')
def sfx_js():
    return Response(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sfx.js'), encoding='utf8').read(),
                    mimetype='application/javascript', headers={'Cache-Control': 'public, max-age=3600'})

@app.get('/qr/<name>')
def qr(name):
    team = name.rsplit('.', 1)[0]
    if team not in TEAMS or qrcode is None:
        return err('الباركود غير متاح', 404)
    with LOCK:
        if not DATA['room']:
            return err('أنشئ الغرفة أولًا', 409)
        url = (PUBLIC or request.host_url.rstrip('/')) + f"/join/{team}/{DATA['room']['codes'][team]}"
    img = qrcode.make(url, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png', max_age=0)

PLAYER_HTML = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'player.html'), encoding='utf8').read()
ADMIN_HTML = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'admin.html'), encoding='utf8').read()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '5000')))
