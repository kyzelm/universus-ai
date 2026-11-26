"""Diagrams and charts for the documentation, drawn with reportlab.graphics."""
import math
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, PolyLine
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.widgets.markers import makeMarker

W = 482  # usable width in points
ACCENT = colors.HexColor('#1f3a5f')
BLUE = colors.HexColor('#dce7f5')
GREEN = colors.HexColor('#dff3e4')
AMBER = colors.HexColor('#fdf0d5')
RED = colors.HexColor('#fadede')
GREY = colors.HexColor('#eef0f3')
INK = colors.HexColor('#222222')
S1 = colors.HexColor('#2f6db5')
S2 = colors.HexColor('#e07b39')
S3 = colors.HexColor('#3a9a5b')


def text(d, x, y, s, size=7.5, font='Sans', anchor='middle', color=INK):
    for i, line in enumerate(s.split('\n')):
        d.add(String(x, y - i * (size + 1.5), line, fontName=font, fontSize=size, textAnchor=anchor, fillColor=color))


def box(d, x, y, w, h, s, fill=BLUE, size=7.5, font='Sans', stroke=ACCENT, color=INK):
    """Box with its bottom-left at (x, y) and centred text."""
    d.add(Rect(x, y, w, h, fillColor=fill, strokeColor=stroke, strokeWidth=0.8, rx=3, ry=3))
    n = s.count('\n') + 1
    top = y + h / 2 + (n - 1) * (size + 1.5) / 2 - size / 3
    text(d, x + w / 2, top, s, size, font, color=color)
    return (x, y, w, h)


def arrow(d, x1, y1, x2, y2, label=None, color=ACCENT, dash=None, size=6.5, lx=0, ly=3, width=0.9):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=width, strokeDashArray=dash))
    a = math.atan2(y2 - y1, x2 - x1)
    L, s = 6, 2.6
    p = [x2, y2,
         x2 - L * math.cos(a) + s * math.sin(a), y2 - L * math.sin(a) - s * math.cos(a),
         x2 - L * math.cos(a) - s * math.sin(a), y2 - L * math.sin(a) + s * math.cos(a)]
    d.add(Polygon(p, fillColor=color, strokeColor=color, strokeWidth=0.5))
    if label:
        text(d, (x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly, label, size)


def path(d, pts, label=None, color=ACCENT, dash=None, lpos=None):
    """Polyline with an arrowhead on the last segment."""
    if len(pts) > 2:
        flat = [c for p in pts[:-1] for c in p]
        d.add(PolyLine(flat, strokeColor=color, strokeWidth=0.9, strokeDashArray=dash))
    arrow(d, *pts[-2], *pts[-1], color=color, dash=dash)
    if label and lpos:
        text(d, lpos[0], lpos[1], label, 6.5)


# --- architecture ---------------------------------------------------------------------------------
def architecture():
    d = Drawing(W, 250)
    d.add(Rect(4, 98, 300, 148, fillColor=GREY, strokeColor=ACCENT, strokeWidth=0.8, rx=5, ry=5, strokeDashArray=[3, 2]))
    text(d, 154, 236, 'Przeglądarka (klient, TypeScript)', 8, 'Sans-Bold')
    box(d, 14, 186, 80, 36, 'React\nmenu, opcje,\nnakładki', BLUE)
    box(d, 112, 186, 84, 36, 'PixiJS\nrysowanie meczu\n(tylko odczyt)', BLUE)
    box(d, 214, 186, 82, 36, 'net/\nnetplay.ts,\npeer.ts, room.ts', BLUE)
    box(d, 60, 110, 236, 40, 'Symulacja Go skompilowana do WASM\n(sim/ + data/, GameState w pamięci liniowej)', GREEN, 8)
    arrow(d, 154, 152, 154, 184, 'RenderSnapshot (496 B)', lx=-2, ly=-2)
    arrow(d, 255, 184, 255, 152, 'wejścia, rewind', lx=0, ly=-2)
    arrow(d, 54, 184, 80, 152, 'start przebiegu', lx=-28, ly=0)
    # peer
    box(d, 330, 186, 146, 36, 'Drugi gracz\n(taki sam klient)', BLUE)
    arrow(d, 296, 210, 330, 210, '', S1)
    text(d, 313, 228, 'WebRTC', 6.5)
    text(d, 313, 220, 'P2P', 6.5)
    # server
    box(d, 330, 104, 146, 52, 'Serwer Go (server/)\npokoje, relay, kolejki, konta,\nwyniki, weryfikacja\n(ta sama sim natywnie)', AMBER)
    path(d, [(270, 186), (270, 170), (360, 170), (360, 156)], color=S2)
    text(d, 315, 175, 'WebSocket: sygnalizacja / relay', 6.5)
    path(d, [(403, 186), (403, 156)], color=S2, dash=[2, 2])
    text(d, 430, 172, 'relay', 6.5)
    box(d, 360, 20, 86, 40, 'PostgreSQL 16\n5 tabel,\n4 migracje', GREY)
    arrow(d, 403, 104, 403, 60, 'SQL (pgx)', lx=22)
    box(d, 60, 20, 236, 50, 'data/ (JSON postaci i balansu)\ngo:embed w obu binarkach\nVersion() = FNV-1a surowych bajtów', GREY)
    arrow(d, 178, 70, 178, 108, 'wbudowane', lx=24)
    path(d, [(296, 45), (340, 45), (340, 120), (330, 120)], color=ACCENT, dash=[2, 2])
    text(d, 318, 50, 'wbudowane', 6.5)
    return d


def frame_flow():
    d = Drawing(W, 150)
    y1, y2, h = 92, 14, 40
    xs = [2, 98, 196, 294, 392]
    top = [('Klawiatura / gamepad', GREY), ('game/input.ts\nprzypisania z opcji,\nSOCD → uint16', BLUE),
           ('net/netplay.ts\nopóźnienie 2 kl.,\nprzewidywanie, rollback', BLUE), ('sim.advance(p1, p2)\nWASM: 9 kroków,\nchecksum', GREEN),
           ('WriteSnapshot\n496 B w pamięci\nliniowej', GREEN)]
    for x, (s, f) in zip(xs, top):
        box(d, x, y1, 88, h, s, f, 7)
    for a, b in zip(xs, xs[1:]):
        arrow(d, a + 88, y1 + h / 2, b, y1 + h / 2)
    text(d, 342, 84, 'uint16 lokalny + zdalny', 6.3)
    box(d, 392, y2, 88, h, 'sim/wasm.ts\njeden DataView,\nodczyt pól', BLUE, 7)
    arrow(d, 436, y1, 436, y2 + h)
    bot = [(2, 'game/events.ts + sound.ts\nefekty tylko z\npotwierdzonych klatek', 120), (140, 'game/hud.ts\nżycie, meter,\nczas, rundy', 100),
           (258, 'game/draw.ts\nsprite\'y, boxy,\npociski, błysk supera', 100)]
    for x, s, w in bot:
        box(d, x, y2, w, h, s, BLUE, 7)
    # bus from wasm.ts to the three readers
    d.add(Line(392, y2 + h / 2, 372, y2 + h / 2, strokeColor=ACCENT, strokeWidth=0.9))
    d.add(Line(372, y2 + h / 2, 372, y2 + h + 14, strokeColor=ACCENT, strokeWidth=0.9))
    d.add(Line(372, y2 + h + 14, 62, y2 + h + 14, strokeColor=ACCENT, strokeWidth=0.9))
    for x, _, w in bot:
        arrow(d, x + w / 2, y2 + h + 14, x + w / 2, y2 + h)
    text(d, 240, 138, 'Jedna klatka (60 Hz, game/clock.ts): od klawisza do ekranu', 7.5, 'Sans-Bold')
    return d


def pipeline():
    d = Drawing(W, 312)
    steps = ['1. resolveInputs: SOCD → bufor → motion → wybór ruchu', '2. advanceState: zegar stanu, prędkość',
             '3. integrate: grawitacja, pozycja, lądowanie', '4. separate + clampToStage: pushboxy, ściany',
             '5. advanceProjectiles: lot, wygaśnięcie, nowe, zderzenia', '6. detectHits: P1 → P2, potem P2 → P1',
             '7. resolveHits: obrażenia, skalowanie, stun, meter', '8. updateTimers: zasoby, runda, start freeze',
             '9. Frame++ (checksum liczy Session po kroku)']
    fills = [BLUE, BLUE, BLUE, BLUE, AMBER, RED, RED, GREEN, GREY]
    x, w, h, gap = 150, 260, 22, 7
    y = 312 - 40
    box(d, x, y + 14, w, 20, 'Advance(in [2]uint16): clearEvents, wejście AI, zapis historii', GREY, 7)
    box(d, 2, y + 14, 120, 20, 'Hitstop > 0 lub Freeze > 0', AMBER, 7)
    arrow(d, x, y + 24, 122, y + 24)
    box(d, 2, y - 24, 120, 26, 'licznik-- i Frame++,\nkoniec klatki', AMBER, 7)
    arrow(d, 62, y + 14, 62, y + 2)
    box(d, 2, y - 70, 120, 34, 'Phase ≠ Fight:\nadvancePhase (intro,\nKO, koniec rundy)', AMBER, 7)
    y -= 12
    for i, (s, f) in enumerate(zip(steps, fills)):
        yy = y - i * (h + gap)
        box(d, x, yy - h, w, h, s, f, 7)
        if i:
            arrow(d, x + w / 2, yy + gap, x + w / 2, yy)
        else:
            arrow(d, x + w / 2, yy + 26, x + w / 2, yy)
    text(d, 420, 159, 'stała\nkolejność:\ntrade\nrozstrzyga się\ntak samo na\nobu maszynach', 6.5, anchor='start')
    return d


def state_machine():
    d = Drawing(W, 290)
    N = {}
    def node(k, x, y, s, f=BLUE, w=78, h=24):
        N[k] = (x, y, w, h)
        box(d, x, y, w, h, s, f, 7)
    def c(k, side, dx=0):
        x, y, w, h = N[k]
        return {'l': (x, y + h / 2), 'r': (x + w, y + h / 2), 't': (x + w / 2 + dx, y + h), 'b': (x + w / 2 + dx, y)}[side]
    node('idle', 196, 140, 'Idle (0)', GREEN, 90, 28)
    node('wf', 6, 240, 'WalkF (1)'); node('wb', 6, 208, 'WalkB (2)'); node('cr', 6, 176, 'Crouch (3)')
    node('da', 6, 112, 'Dash (4)'); node('bd', 6, 80, 'Backdash (5)')
    node('pj', 202, 250, 'PreJump (6)'); node('air', 330, 250, 'Air (7)')
    node('land', 398, 190, 'Landing (11)')
    node('atk', 398, 140, 'Attack (8)', AMBER)
    node('hs', 110, 40, 'Hitstun (9)', RED); node('bs', 202, 40, 'Blockstun (10)', RED)
    node('th', 294, 40, 'Thrown (12)', RED); node('kd', 394, 40, 'Knockdown (13)', RED, 84)
    for k in ['wf', 'wb', 'cr', 'da', 'bd']:
        arrow(d, *c('idle', 'l'), *c(k, 'r'), color=S1, width=0.6)
    text(d, 45, 160, 'kierunek,\ndwa stuknięcia', 6.3)
    arrow(d, *c('idle', 't'), *c('pj', 'b'), 'góra', lx=12)
    arrow(d, *c('pj', 'r'), *c('air', 'l'), 'preJumpFrames', ly=4)
    arrow(d, 370, 250, 412, 214)
    text(d, 362, 226, 'ląduje w\nruchu', 6.3)
    arrow(d, *c('air', 'r'), 470, 262, None)
    path(d, [(470, 262), (476, 262), (476, 176), (286, 160)], color=S3)
    text(d, 456, 240, 'ląduje', 6.3)
    arrow(d, *c('land', 'l'), 286, 162, None, S3)
    arrow(d, 286, 150, *c('atk', 'l'), 'przycisk (moveFor)', ly=4)
    path(d, [c('atk', 'b'), (437, 126), (300, 126), (276, 140)], color=S3)
    text(d, 368, 118, 'koniec ruchu', 6.3)
    arrow(d, 210, 140, *c('hs', 't'), 'trafienie', lx=-16)
    arrow(d, 232, 140, 232, 64, 'blok', lx=-10)
    arrow(d, 262, 64, 262, 140, None, S3)
    arrow(d, 272, 140, *c('th', 't'), 'rzut', lx=12)
    path(d, [c('hs', 'b'), (149, 26), (436, 26), c('kd', 'b')], color=colors.HexColor('#a33'))
    text(d, 300, 16, 'Down = 1 przy końcu stunu (sweep, rzut, ruch z knockdown)', 6.3)
    arrow(d, *c('th', 'r'), *c('kd', 'l'), None, colors.HexColor('#a33'))
    path(d, [c('kd', 't'), (436, 96), (290, 96), (282, 140)], color=S3)
    text(d, 370, 88, 'po knockdownFrames', 6.3)
    text(d, 2, 12, 'zielone: powrót do Idle, gdy Stun = 0', 6.3, anchor='start', color=S3)
    text(d, 2, 50, 'Actionable: Idle, WalkF,\nWalkB, Crouch. Okno cancel\npozwala wyjść z Attack\nw kolejny ruch.', 6.5, anchor='start')
    return d


def rounds():
    d = Drawing(W, 92)
    xs = [4, 100, 196, 292, 388]
    labels = [('PhaseIntro (3)\nintroFrames = 90', GREY), ('PhaseFight (0)\nzegar 99 s = 5940 kl.', GREEN),
              ('PhaseKO (1)\nkoFreeze = 60', RED), ('PhaseRoundEnd (2)\nroundEndHold = 120', AMBER),
              ('PhaseMatchEnd (4)\nkoniec meczu', GREY)]
    for x, (s, f) in zip(xs, labels):
        box(d, x, 40, 88, 30, s, f, 6.8)
    arrow(d, 92, 55, 100, 55); arrow(d, 188, 55, 196, 55)
    arrow(d, 284, 55, 292, 55); arrow(d, 380, 55, 388, 55)
    text(d, 192, 74, 'KO lub koniec czasu', 6.3)
    text(d, 384, 74, 'ktoś ma 2 wygrane', 6.3)
    path(d, [(336, 40), (336, 20), (48, 20), (48, 40)])
    text(d, 192, 10, 'następna runda (startRound resetuje postacie, maks. maxRounds = 5)', 6.5)
    text(d, 240, 84, 'Fazy rundy (round.go) — liczby z balance.json, czas w klatkach', 7.5, 'Sans-Bold')
    return d


def rollback_timeline():
    d = Drawing(W, 175)
    cw, x0 = 30, 52
    text(d, 240, 165, 'Rollback: wejście przeciwnika dla klatki 5 przychodzi w klatce 8', 7.5, 'Sans-Bold')
    text(d, 4, 138, 'klatka', 6.8, anchor='start')
    for f in range(13):
        text(d, x0 + f * cw + cw / 2, 138, str(f), 7)
    rows = [('lokalne', lambda f: GREEN if f <= 8 else GREY),
            ('zdalne', lambda f: GREEN if f <= 4 else (AMBER if f <= 8 else GREY))]
    for r, (name, col) in enumerate(rows):
        y = 112 - r * 26
        text(d, 4, y + 7, name, 6.8, anchor='start')
        for f in range(13):
            d.add(Rect(x0 + f * cw + 1, y, cw - 2, 20, fillColor=col(f), strokeColor=ACCENT, strokeWidth=0.4))
    for f in range(5, 9):
        text(d, x0 + f * cw + cw / 2, 92, 'P', 7, 'Sans-Bold')
    text(d, x0 + 13 * cw - 4, 120, '', 6.5)
    # arrival
    arrow(d, x0 + 8.5 * cw, 34, x0 + 8.5 * cw, 84, color=S2)
    text(d, x0 + 8.5 * cw + 6, 38, 'pakiet z wejściem kl. 5 dociera w kl. 8', 6.5, anchor='start')
    # rewind arc
    path(d, [(x0 + 8.5 * cw, 66), (x0 + 8.5 * cw, 62), (x0 + 5 * cw + 2, 62), (x0 + 5 * cw + 2, 84)], color=colors.HexColor('#a33'))
    text(d, x0 + 6.8 * cw, 52, 'Rewind(5): przywróć stan z pierścienia, przelicz 5–8 (głębokość 4)', 6.5)
    text(d, 4, 20, 'Zielone: wejście potwierdzone. Bursztynowe P: przewidziane (powtórzenie ostatniego). Szare: przyszłość.\n'
                   'Własne wejście trafia do kolejki z opóźnieniem 2 klatek, więc przy małym RTT przewidywanie rzadko jest potrzebne.', 6.5, anchor='start')
    return d


def connection():
    d = Drawing(W, 250)
    cols = {'A': 60, 'S': 240, 'B': 420}
    for k, s in [('A', 'Gracz A (gospodarz)'), ('S', 'Serwer Go /ws?room=KOD'), ('B', 'Gracz B')]:
        box(d, cols[k] - 58, 222, 116, 22, s, AMBER if k == 'S' else BLUE, 7)
        d.add(Line(cols[k], 222, cols[k], 8, strokeColor=colors.grey, strokeWidth=0.6, strokeDashArray=[2, 2]))
    msgs = [('A', 'S', 'WebSocket, token (1. ramka), kod pokoju', S2), ('B', 'S', 'ten sam kod pokoju', S2),
            ('S', 'A', 'para gotowa (serwer kopiuje bajty, nie parsuje)', S2),
            ('A', 'B', 'SDP offer + kandydaci ICE (przez serwer)', S2), ('B', 'A', 'SDP answer + kandydaci ICE', S2),
            ('A', 'B', 'DataChannel otwarty: ordered=false, maxRetransmits=0', S1),
            ('A', 'B', 'pakiety 1: wejścia (ostatnie ~8 klatek), 3: ping', S1),
            ('B', 'A', 'pakiety 2: checksum co 30 klatek', S1)]
    y = 206
    for a, b, s, col in msgs:
        arrow(d, cols[a], y, cols[b], y, s, col, ly=3)
        y -= 21
    d.add(Rect(4, 10, 474, 30, fillColor=RED, strokeColor=colors.HexColor('#a33'), strokeWidth=0.6, rx=3, ry=3))
    text(d, 240, 28, 'Brak DataChannel po 5 s (np. symetryczny NAT, ?ice=off): te same pakiety idą przez WebSocket (relay, D15).', 7)
    text(d, 240, 17, 'Serwer kopiuje je do drugiego gracza. Zastępuje to serwer TURN.', 7)
    return d


def match_flow():
    d = Drawing(W, 250)
    box(d, 4, 200, 100, 34, 'Klient A: POST\n/api/match/{id}/result', BLUE, 7)
    box(d, 4, 150, 100, 34, 'Klient B: POST\n/api/match/{id}/result', BLUE, 7)
    box(d, 134, 172, 100, 40, 'record(): zapis do\nmatch_submissions\n(log + checksumy)', GREY, 7)
    arrow(d, 104, 217, 134, 200); arrow(d, 104, 167, 134, 184)
    box(d, 264, 172, 96, 40, 'check 1: agree()\nczy oba logi\nsą identyczne?', AMBER, 7)
    arrow(d, 234, 192, 264, 192, 'drugi\nraport', ly=10)
    box(d, 386, 196, 92, 34, 'void(): mecz\nunieważniony,\noba konta flagowane', RED, 6.8)
    arrow(d, 360, 204, 386, 210, 'nie', ly=5)
    box(d, 386, 132, 92, 50, 'settle(): wynik,\nLP (applyLadder),\nranked: zadanie w\nverification_jobs', GREEN, 6.8)
    arrow(d, 360, 182, 386, 166, 'tak', ly=-8)
    box(d, 264, 90, 96, 44, 'worker (2 szt., co 3 s)\ncheck 2: resimulate()\nnatywną sim', AMBER, 7)
    path(d, [(432, 132), (432, 112), (360, 112)])
    text(d, 404, 118, 'tylko ranked (D19)', 6.3)
    box(d, 134, 90, 100, 44, 'niezgodny wynik lub\nchecksum: verified =\nmismatch, reverseLadder', RED, 6.8)
    arrow(d, 264, 112, 234, 112, 'źle', ly=4)
    box(d, 264, 20, 96, 44, 'check 3:\nplausibility\n(reakcje, regularność)', AMBER, 7)
    arrow(d, 312, 90, 312, 64, 'ok', lx=8)
    box(d, 386, 20, 92, 44, 'konto flagged =\ntrue do przeglądu\n(nigdy ban)', GREY, 6.8)
    arrow(d, 360, 42, 386, 42, 'anomalia', ly=4)
    box(d, 4, 20, 140, 54, 'Tylko jeden raport?\nsweepUnilateral co 10 s:\npo 30 s karencji mecz\nliczy się (D52), licznik\ndisconnects', GREY, 6.8)
    arrow(d, 74, 150, 74, 74, 'brak\ndrugiego', lx=-20)
    return d


def schema():
    d = Drawing(W, 230)
    def table(x, y, name, cols, w=118):
        h = 17 + 9.5 * len(cols)
        d.add(Rect(x, y - h, w, h, fillColor=colors.white, strokeColor=ACCENT, strokeWidth=0.8))
        d.add(Rect(x, y - 13, w, 13, fillColor=ACCENT, strokeColor=ACCENT))
        text(d, x + w / 2, y - 9.5, name, 7.5, 'Sans-Bold', color=colors.white)
        for i, c in enumerate(cols):
            text(d, x + 4, y - 22 - i * 9.5, c, 6.5, 'Mono', anchor='start')
        return (x, y - h, w, h)
    table(2, 224, 'users', ['id PK', 'email UNIQUE', 'password_hash', 'display_name UNIQUE', 'created_at', 'flagged'])
    table(2, 120, 'ratings', ['user_id PK → users', 'lp, tier', 'matches, wins', 'disconnects', 'unilateral_wins', 'updated_at'])
    table(176, 224, 'matches', ['id PK', 'mode ranked|casual', 'p1_id, p2_id → users', 'p1/p2_character', 'rng_seed (null)', 'winner, end_frame',
                                'transport p2p|relay', 'avg_rtt_ms, rollback_avg', 'verified pending|ok|…', 'p1/p2_lp_change', 'disconnected', 'started_at'], 136)
    table(350, 224, 'match_submissions', ['PK (match_id, user_id)', 'match_id → matches', 'user_id → users', 'input_log BYTEA', 'checksums BYTEA', 'result JSONB', 'received_at'], 130)
    table(350, 120, 'verification_jobs', ['match_id PK → matches', 'status queued|running|…', 'attempts', 'result JSONB', 'queued_at'], 130)
    arrow(d, 60, 120, 60, 156, '1:1', lx=10)
    arrow(d, 176, 200, 120, 200, 'p1_id, p2_id', ly=4)
    arrow(d, 350, 200, 312, 200, '', ly=4)
    arrow(d, 350, 100, 312, 120, '1:1', ly=4)
    text(d, 240, 20, 'Historia i powtórki (D129) to zapytania na matches + match_submissions; bez osobnej tabeli.', 7)
    return d


def ci():
    d = Drawing(W, 150)
    steps = [('go vet', GREY), ('zakaz\nfloatów', RED), ('sprite\'y\n= roster', GREY), ('go test\n./...', BLUE), ('bramka\ndeterminizmu', RED),
             ('bench.mjs\nwydajność', AMBER), ('pnpm\nlint', GREY), ('pnpm\nwasm', GREY), ('vitest\nbot-vs-bot', BLUE), ('pnpm\nbuild', GREY)]
    w, gap = 42, 6
    for i, (s, f) in enumerate(steps):
        x = 2 + i * (w + gap)
        box(d, x, 104, w, 32, s, f, 6.5)
        if i:
            arrow(d, x - gap, 120, x, 120)
    text(d, 240, 143, 'Workflow CI (każdy push i PR, Postgres 16 jako usługa)', 7.5, 'Sans-Bold')
    # determinism gate detail
    text(d, 240, 88, 'Bramka determinizmu (tools/determinism.sh) dla każdego logu w testdata/', 7.5, 'Sans-Bold')
    box(d, 2, 30, 80, 40, 'log wejść\n(testdata/*.inputs)', GREY, 7)
    box(d, 112, 48, 110, 26, 'go run ./tools/replay run\n(natywnie)', GREEN, 7)
    box(d, 112, 12, 110, 26, 'node tools/wasm-replay.mjs\n(WASM w Node)', GREEN, 7)
    arrow(d, 82, 56, 112, 61); arrow(d, 82, 44, 112, 25)
    box(d, 252, 30, 96, 40, 'diff checksumów\nklatka po klatce', AMBER, 7)
    arrow(d, 222, 61, 252, 56); arrow(d, 222, 25, 252, 44)
    box(d, 378, 46, 100, 26, 'zgodne: PASS', GREEN, 7)
    box(d, 378, 10, 100, 30, 'pierwsza różnica: FAIL,\nnumer klatki + replay dump', RED, 6.8)
    arrow(d, 348, 56, 378, 59); arrow(d, 348, 44, 378, 25)
    return d


def layout_bar(title, parts, total, unit='B'):
    """Proportional horizontal bar of a byte layout: parts = [(label, size, fill)]."""
    d = Drawing(W, 62)
    text(d, 2, 52, title, 7.5, 'Sans-Bold', anchor='start')
    x = 2
    scale = (W - 4) / total
    off = 0
    for label, size, fill in parts:
        w = size * scale
        d.add(Rect(x, 18, w, 24, fillColor=fill, strokeColor=ACCENT, strokeWidth=0.6))
        text(d, x + w / 2, 33, label, 6.8)
        text(d, x + w / 2, 23, f'{size} {unit}', 6.3)
        text(d, x + 1, 8, str(off), 6, anchor='start', color=colors.grey)
        x += w
        off += size
    text(d, W - 2, 8, str(total), 6, anchor='end', color=colors.grey)
    return d


# --- charts ---------------------------------------------------------------------------------------
def _axes(c):
    c.valueAxis.labels.fontName = c.categoryAxis.labels.fontName = 'Sans'
    c.valueAxis.labels.fontSize = c.categoryAxis.labels.fontSize = 6.5
    c.valueAxis.strokeColor = c.categoryAxis.strokeColor = colors.grey
    c.valueAxis.gridStrokeColor = colors.HexColor('#e3e6ea')
    c.valueAxis.visibleGrid = True


def bar_chart(title, cats, series, names, ymin=None, ymax=None, step=None, height=170, hline=None, hlabel='', fmt=None):
    d = Drawing(W, height)
    text(d, W / 2, height - 10, title, 7.5, 'Sans-Bold')
    c = VerticalBarChart()
    c.x, c.y, c.width, c.height = 36, 30, W - 50, height - 62
    c.data = series
    c.categoryAxis.categoryNames = cats
    c.categoryAxis.labels.angle = 0 if len(cats) < 12 else 30
    if len(cats) >= 12:
        c.categoryAxis.labels.boxAnchor = 'ne'
    _axes(c)
    c.categoryAxis.labelAxisMode = 'low'
    if ymin is not None:
        c.valueAxis.valueMin = ymin
    if ymax is not None:
        c.valueAxis.valueMax = ymax
    if step:
        c.valueAxis.valueStep = step
    for i, col in enumerate([S1, S2, S3][:len(series)]):
        c.bars[i].fillColor = col
        c.bars[i].strokeColor = None
    c.barSpacing = 1
    c.groupSpacing = 6
    if fmt:
        c.barLabelFormat = fmt
        c.barLabels.fontName = 'Sans'
        c.barLabels.fontSize = 5.8
        c.barLabels.nudge = 5
    d.add(c)
    if hline is not None:
        lo, hi = c.valueAxis.valueMin, c.valueAxis.valueMax
        y = c.y + (hline - lo) / (hi - lo) * c.height
        d.add(Line(c.x, y, c.x + c.width, y, strokeColor=colors.HexColor('#a33'), strokeWidth=0.8, strokeDashArray=[3, 2]))
        text(d, c.x + 4, y + 3, hlabel, 6.3, anchor='start', color=colors.HexColor('#a33'))
    if len(series) > 1:
        lg = Legend()
        lg.x, lg.y = 44, height - 22
        lg.fontName, lg.fontSize = 'Sans', 6.8
        lg.alignment = 'right'
        lg.columnMaximum = 1
        lg.dx = lg.dy = 6
        lg.deltax = 70
        lg.colorNamePairs = list(zip([S1, S2, S3], names))
        d.add(lg)
    return d


def line_chart(title, series, names, xlabel, ylabel, xmax, ymax, ystep, hline=None, hlabel='', w=W / 2 - 6, height=160):
    d = Drawing(w, height)
    text(d, w / 2, height - 10, title, 7.5, 'Sans-Bold')
    c = LinePlot()
    c.x, c.y, c.width, c.height = 32, 34, w - 44, height - 72
    c.data = series
    c.xValueAxis.valueMin, c.xValueAxis.valueMax, c.xValueAxis.valueStep = 0, xmax, 50
    c.yValueAxis.valueMin, c.yValueAxis.valueMax, c.yValueAxis.valueStep = 0, ymax, ystep
    for ax in (c.xValueAxis, c.yValueAxis):
        ax.labels.fontName, ax.labels.fontSize = 'Sans', 6.5
        ax.strokeColor = colors.grey
    c.yValueAxis.visibleGrid = True
    c.yValueAxis.gridStrokeColor = colors.HexColor('#e3e6ea')
    for i, col in enumerate([S1, S2, S3][:len(series)]):
        c.lines[i].strokeColor = col
        c.lines[i].strokeWidth = 1.2
        c.lines[i].symbol = makeMarker('FilledCircle', size=3.5, fillColor=col)
    d.add(c)
    text(d, c.x + c.width / 2, 12, xlabel, 6.5)
    text(d, 4, height - 24, ylabel, 6.5, anchor='start')
    if hline is not None:
        y = c.y + hline / ymax * c.height
        d.add(Line(c.x, y, c.x + c.width, y, strokeColor=colors.HexColor('#a33'), strokeWidth=0.8, strokeDashArray=[3, 2]))
        text(d, c.x + 4, y + 3, hlabel, 6.3, anchor='start', color=colors.HexColor('#a33'))
    if len(series) > 1:
        lg = Legend()
        lg.x, lg.y = c.x + c.width - 120, height - 22
        lg.fontName, lg.fontSize = 'Sans', 6.3
        lg.columnMaximum = 1
        lg.dx = lg.dy = 5
        lg.deltax = 60
        lg.alignment = 'right'
        lg.colorNamePairs = list(zip([S1, S2, S3], names))
        d.add(lg)
    return d


def side_by_side(a, b):
    d = Drawing(W, max(a.height, b.height))
    a.translate(0, 0)
    for s in a.contents:
        d.add(s)
    from reportlab.graphics.shapes import Group
    g = Group(*b.contents)
    g.translate(W / 2 + 6, 0)
    d.add(g)
    return d
