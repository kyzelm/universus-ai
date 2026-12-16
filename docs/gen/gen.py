#!/usr/bin/env python3
"""Generates docs/universus-dokumentacja.pdf. Needs reportlab. Usage: python docs/gen/gen.py . docs/universus-dokumentacja.pdf"""
import json
import re
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, Preformatted, PageBreak, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents

LIB = '/usr/share/fonts/liberation/'
pdfmetrics.registerFont(TTFont('Sans', LIB + 'LiberationSans-Regular.ttf'))
pdfmetrics.registerFont(TTFont('Sans-Bold', LIB + 'LiberationSans-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Mono', '/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf'))
pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='Sans-Bold', italic='Sans', boldItalic='Sans-Bold')

import diagrams as D  # noqa: E402  (needs the fonts above)

REPO = Path(sys.argv[1])
ACCENT = D.ACCENT
body = ParagraphStyle('body', fontName='Sans', fontSize=9.5, leading=13.5, spaceAfter=5)
cell = ParagraphStyle('cell', parent=body, fontSize=8.3, leading=10.6, spaceAfter=0)
cellm = ParagraphStyle('cellm', parent=cell, fontName='Mono', fontSize=7.4)
cellh = ParagraphStyle('cellh', parent=cell, fontName='Sans-Bold', textColor=colors.white)
h1 = ParagraphStyle('h1', keepWithNext=1, fontName='Sans-Bold', fontSize=16, leading=20, textColor=ACCENT, spaceBefore=4, spaceAfter=8)
h2 = ParagraphStyle('h2', keepWithNext=1, fontName='Sans-Bold', fontSize=12, leading=16, textColor=ACCENT, spaceBefore=8, spaceAfter=5)
h3 = ParagraphStyle('h3', keepWithNext=1, fontName='Sans-Bold', fontSize=10, leading=13, textColor=ACCENT, spaceBefore=6, spaceAfter=3)
bullet = ParagraphStyle('bullet', parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)
code = ParagraphStyle('code', fontName='Mono', fontSize=7.8, leading=10.3, backColor=colors.HexColor('#f2f4f7'),
                      borderPadding=5, leftIndent=5, rightIndent=5, spaceBefore=3, spaceAfter=9)
caption = ParagraphStyle('caption', parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor('#555555'), alignment=1, spaceAfter=8)
note = ParagraphStyle('note', parent=body, backColor=colors.HexColor('#fdf6e3'), borderColor=colors.HexColor('#e0c97a'),
                      borderWidth=0.6, borderPadding=6, leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=10)
title = ParagraphStyle('title', fontName='Sans-Bold', fontSize=30, leading=36, alignment=1, textColor=ACCENT)
sub = ParagraphStyle('sub', fontName='Sans', fontSize=14, leading=20, alignment=1)
small = ParagraphStyle('small', parent=body, alignment=1, fontSize=10)

story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def H1(t):
    story.append(PageBreak())
    P(t, h1)


def H2(t):
    story.append(CondPageBreak(60 * mm))
    P(t, h2)


def H3(t):
    story.append(CondPageBreak(30 * mm))
    P(t, h3)


def B(*items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText='•'))


def C(t):
    story.append(Preformatted(t.strip('\n'), code))


def N(t):
    P(t, note)


def G(drawing, cap=None):
    """A figure: the drawing and its caption, kept together."""
    parts = [drawing]
    if isinstance(story[-1], Paragraph) and story[-1].style in (h2, h3):
        parts.insert(0, story.pop())  # heading moves with its figure
    if cap:
        parts.append(Paragraph(cap, caption))
    story.append(KeepTogether(parts))


def T(rows, widths, mono_cols=(), font=None):
    st = cell if font is None else ParagraphStyle('c', parent=cell, fontSize=font, leading=font + 2.3)
    def cl(i, c):
        return Paragraph(str(c), cellm if i in mono_cols else st)
    data = [[Paragraph(c, cellh) for c in rows[0]]] + [[cl(i, c) for i, c in enumerate(r)] for r in rows[1:]]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), ACCENT),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f7fa')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LINEBELOW', (0, 0), (-1, -1), 0.25, colors.HexColor('#d0d5dd')),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))


class Doc(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                         bottomMargin=18 * mm, title='Universus – dokumentacja techniczna', author='Universus')
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f')
        self.addPageTemplates([PageTemplate('p', [frame], onPage=self.footer)])

    def footer(self, c, d):
        if d.page == 1:
            return
        c.setFont('Sans', 8)
        c.setFillColor(colors.grey)
        c.drawString(20 * mm, 10 * mm, 'Universus – dokumentacja techniczna')
        c.drawRightString(A4[0] - 20 * mm, 10 * mm, str(d.page))

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ('h1', 'h2'):
            level = 0 if f.style.name == 'h1' else 1
            key = 'h%d' % id(f)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key, level=level, closed=level > 0)
            self.notify('TOCEntry', (level, f.getPlainText(), self.page, key))


# --- data read from the repo, so tables match the code -------------------------------------------
chars = [json.loads(p.read_text()) for p in sorted((REPO / 'data/characters').glob('*.json'))]
balance = json.loads((REPO / 'data/balance.json').read_text())


def adv(m, stun):
    return m.get(stun, 0) - (m.get('active', 0) - 1 + m.get('recovery', 0))


def signed(v):
    return f'+{v}' if v > 0 else str(v)


# ==================================================================================================
story += [Spacer(1, 62 * mm)]
P('Universus', title)
story.append(Spacer(1, 6 * mm))
P('Dokumentacja techniczna kodu', sub)
story.append(Spacer(1, 4 * mm))
P('Przeglądarkowa bijatyka 2D z deterministyczną symulacją i rollback netcode', small)
story.append(Spacer(1, 30 * mm))
P('Co robi każda część kodu, dlaczego istnieje, jak wygląda w bajtach, jak ją zmierzyć, przepisać i uruchomić.', small)
story.append(Spacer(1, 4 * mm))
P('Stan repozytorium: 16 grudnia 2026 (Decision Log do D225)', small)

story.append(PageBreak())
P('Spis treści', ParagraphStyle('toch', parent=h1))
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle('t0', fontName='Sans-Bold', fontSize=9, leading=11.5, leftIndent=0, spaceBefore=2),
                   ParagraphStyle('t1', fontName='Sans', fontSize=7.8, leading=9.2, leftIndent=14)]
toc.tableStyle = TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)])
story.append(toc)

# ==================================================================================================
H1('1. Czym jest Universus')
P('Universus to bijatyka 2D (gatunek Street Fightera) działająca w przeglądarce, napisana jako praca inżynierska. Dwóch '
  'graczy walczy na jednym ekranie: ciosy, bloki, rzuty, ataki specjalne, EX, super, combosy, rundy. Grać można lokalnie '
  'na jednej klawiaturze, przeciwko AI, w trybie treningowym albo przez sieć (ranked, casual albo kod pokoju). Mecze online '
  'można później obejrzeć z historii.')
P('Najważniejsza część projektu to nie sama gra, tylko to, co ją wspiera: deterministyczna symulacja (ten sam ciąg wejść '
  'zawsze daje bit w bit ten sam stan gry) i rollback netcode (gra przez sieć bez czekania na pakiety; błędne przewidywanie '
  'jest cofane i odgrywane ponownie). Praca mierzy, jak dobrze to działa: czas klatki, głębokość rollbacku, częstość błędnych '
  'przewidywań, opóźnienie od wciśnięcia do obrazu.')
N('<b>Zasada nadrzędna: praca dyplomowa jest ważniejsza niż artefakt.</b> Jeśli trzeba coś obciąć, obcina się zawartość '
  '(postacie, grafikę, funkcje backendu), nigdy testy, pomiary ani instrumentację. <b>Najgroźniejsze ryzyko to zbyt późny '
  'start pomiarów.</b>')
P('To repozytorium (universus-ai) jest implementacją referencyjną. Bronione jest drugie repozytorium (~/Dev/universus), '
  'przepisywane z tego ręcznie (rozdział 13), dlatego kod jest celowo możliwie prosty: każda linia tutaj to linia do '
  'przepisania tam.')
H2('1.1 Najważniejsze pojęcia')
T([['Pojęcie', 'Znaczenie'],
   ['Klatka (frame)', 'Jeden krok symulacji. Gra działa ze stałą częstotliwością 60 klatek na sekundę (16,67 ms). Numer klatki to jedyny zegar symulacji.'],
   ['Determinizm', 'Te same wejścia w tej samej kolejności zawsze dają identyczny stan, na każdym komputerze i w każdej kompilacji (natywnej i WASM).'],
   ['Rollback', 'Gra nie czeka na wejście przeciwnika: przewiduje je (powtarza ostatnie), a gdy prawdziwe wejście przychodzi i różni się, cofa stan i odgrywa klatki ponownie.'],
   ['Opóźnienie wejścia', 'Własne wejście jest stosowane 2 klatki później, niż zostało wciśnięte. Daje to pakietowi czas na dotarcie i zmniejsza liczbę rollbacków.'],
   ['Fixed-point 16.16', 'Liczby z przecinkiem zapisane jako int32: 16 bitów części całkowitej, 16 ułamkowej. 1.0 = 65536. Zastępują float, bo float może dawać różne wyniki na różnych platformach.'],
   ['GameState', 'Jedna płaska struktura z całym stanem gry: 720 bajtów. Zapis i odczyt stanu to zwykła kopia bajtów (saved := s).'],
   ['RenderSnapshot', 'Binarny obraz stanu dla widoku (564 bajty), zapisywany w pamięci WASM i czytany przez jeden DataView.'],
   ['Checksum', 'Skrót FNV-1a liczony z bajtów stanu. Dwie maszyny porównują checksumy co 30 klatek i tak wykrywają rozjazd (desync).'],
   ['Desync', 'Dwie maszyny mają inny stan dla tej samej klatki. Zawsze błąd: stan poza GameState, float, kolejność albo nierówne wejścia.'],
   ['Frame data', 'Liczby opisujące ruch: startup (klatki do trafienia), active (klatki z hitboxem), recovery (klatki powrotu), hitstun, blockstun.'],
   ['Frame advantage', 'Ile klatek wcześniej atakujący może działać niż obrońca po trafieniu (on hit) albo bloku (on block). Liczone, nie zapisywane w danych.'],
   ['Hitbox / hurtbox / pushbox', 'Prostokąty: hitbox zadaje trafienie, hurtbox je przyjmuje, pushbox nie pozwala postaciom na siebie wejść.'],
   ['Hitstop', 'Kilka klatek zamrożenia całego meczu po trafieniu, żeby uderzenie było czytelne.'],
   ['SOCD', 'Jednoczesne przeciwne kierunki (lewo+prawo, góra+dół). Lewo+prawo daje neutral, góra wygrywa z dołem. Rozwiązywane w kliencie przed spakowaniem.'],
   ['Cancel', 'Przerwanie ruchu, który trafił, innym ruchem (np. normal w special), zanim skończy się jego recovery.'],
   ['Motion', 'Sekwencja kierunków przed przyciskiem w notacji numpad: 236 (QCF) dla fireballa, 623 (DP) dla dragon puncha (dziś nikt w rosterze go nie ma), 214 (QCB), 63214 (HCB), 236236 dla supera.'],
   ['Super meter', 'Jedyny zasób postaci (D122): 3 paski po 1000 jednostek. EX kosztuje 1 pasek, super 3 (D139).'],
   ['EX', 'Mocniejsza wersja specjala: ten sam motion i dowolne dwa ciosy (PP) albo dwa kopnięcia (KK). Osobny ruch z własnymi frame data.'],
   ['Super freeze', 'Po starcie supera cały mecz staje na 40 klatek (superFreeze), licznik GameState.Freeze (D126).'],
   ['Juggle', 'Trafianie przeciwnika w powietrzu. Licznik Juggle i rosnąca grawitacja kończą takie combo.'],
   ['Okizeme', 'Gra przeciwko powalonemu przeciwnikowi, gdy wstaje (stan Knockdown).'],
   ], [36, 134])

# ==================================================================================================
H1('2. Architektura')
P('System ma trzy części, które dzielą jeden kod symulacji. Ten sam pakiet sim/ działa w przeglądarce (WASM), na serwerze '
  '(natywnie), w testach i w narzędziu replay.')
G(D.architecture(), 'Rys. 1. Architektura: kto z kim rozmawia i czym. Strzałki pomarańczowe idą przez serwer, niebieskie bezpośrednio między graczami.')
B('<b>Symulacja</b> (sim/) to czysty Go bez zależności. Kompiluje się do WebAssembly dla przeglądarki i natywnie dla serwera. '
  'Jeden kod oznacza, że serwer może odtworzyć mecz bit w bit i sprawdzić wynik.',
  '<b>Klient</b> (client/) w TypeScript: React tylko dla menu i nakładek (jeden ekran „arcade”), PixiJS tylko do rysowania meczu, '
  'własna warstwa sieciowa z rollbackiem. Widok tylko czyta stan i nigdy go nie zmienia.',
  '<b>Serwer</b> (server/) w Go: łączy graczy (pokoje i matchmaking), przekazuje pakiety, gdy P2P nie działa (relay), obsługuje '
  'konta, ranking, historię meczów i weryfikację meczów przez ponowną symulację.',
  '<b>Dane</b> (data/): postacie i balans w JSON, wbudowane w binarkę (go:embed), więc hash danych jest częścią tożsamości symulacji.')
H2('2.1 Droga jednej klatki')
G(D.frame_flow(), 'Rys. 2. Od wciśnięcia klawisza do obrazu. Górny rząd zapisuje (wejście → sim), dolny tylko czyta snapshot.')
P('Pętla w game/game.ts działa na requestAnimationFrame, ale symulacja posuwa się tylko o pełne kroki 1/60 s (akumulator w '
  'clock.ts), więc monitor 144 Hz nie przyspiesza gry. W trybie sieciowym zamiast bezpośredniego sim.advance krok wykonuje '
  'netplay.ts, który może najpierw cofnąć stan i przeliczyć kilka klatek, a dopiero potem wykonać bieżącą.')
H2('2.2 Stos technologiczny i powody wyboru')
T([['Element', 'Wybór', 'Dlaczego'],
   ['Symulacja', 'Go → WASM', 'Ten sam kod w przeglądarce i na serwerze. Serwer może weryfikować mecze ponowną symulacją bez osobnej implementacji (D6).'],
   ['Liczby', 'Fixed-point 16.16 w int32', 'Float daje różne wyniki zależnie od platformy i kompilatora, co psuje determinizm. Liczby całkowite są identyczne wszędzie.'],
   ['Widok', 'PixiJS 8 + TypeScript', 'Szybkie rysowanie 2D w WebGL. React 19 tylko do menu, bo logowanie, kody pokoi i przechwytywanie klawiszy to formularze (D127).'],
   ['Sieć', 'Rollback (parametry GGPO)', '2 klatki opóźnienia wejścia, maks. 8 klatek rollbacku, przewidywanie = powtórz ostatnie wejście.'],
   ['Transport', 'WebRTC DataChannel', 'P2P, kanał nieuporządkowany i bez retransmisji. Każdy pakiet niesie ostatnie ~8 klatek wejść, więc zgubiony pakiet nie wymaga ponownego wysłania.'],
   ['Fallback', 'Relay przez WebSocket', 'Gdy WebRTC nie połączy się w 5 s, mecz idzie przez serwer. Zastępuje serwer TURN (D15).'],
   ['Backend', 'Go net/http + Postgres', 'Jeden plik binarny, migracje SQL uruchamiane przy starcie. Tylko 4 zależności Go, bez frameworków (D93).'],
   ['Narzędzia klienta', 'Vite 8, pnpm 11, oxlint, vitest 4', 'Szybki dev server, lint i testy.'],
   ], [26, 40, 104])
P('Celowo nieobecne: Redis, broker wiadomości, mikroserwisy, Kubernetes, framework migracji, silnik fizyki, ORM, biblioteka do '
  'zarządzania stanem. Oczekiwana liczba jednoczesnych graczy to kilka osób. Przed zaproponowaniem alternatywy warto zajrzeć do '
  'Decision Log: TS w symulacji, fixed-point 32.32, JSON przez granicę WASM, TURN, Redis, mikroserwisy, animacja szkieletowa, tryb '
  'fabularny i AI oparte na ML zostały już rozważone i odrzucone z podanym powodem.')
H2('2.3 Niezmienniki (zasady, których nie wolno łamać)')
T([['Zasada', 'Co się dzieje, gdy ją złamać', 'Kto pilnuje'],
   ['Brak floatów w sim/', 'WASM i natywny kod mogą dać inny wynik, desync po kilku tysiącach klatek.', 'CI: grep float32|float64|"math"'],
   ['Cały stan w GameState (także kamera, RNG, historia wejść, AI, timery, freeze, rundy)', 'Stan poza strukturą nie cofa się przy rollbacku: desync przy pierwszym błędnym przewidywaniu.', 'Test poprawności rollbacku'],
   ['Widok nigdy nie zapisuje stanu', 'Obraz wpływa na grę; dwie maszyny z różnym odświeżaniem się rozjeżdżają.', 'API WASM nie ma zapisu stanu'],
   ['Żadnych wartości gameplay w kodzie', 'Zmiana balansu nie zmienia Version(), więc stare i nowe buildy grają razem i się rozjeżdżają.', 'Przegląd, Version()'],
   ['Sim jednowątkowa, bez zegara, bez I/O', 'Wynik zależy od czasu lub kolejności wątków.', 'Brak importów time/os w sim/'],
   ['Bez iteracji po mapach, porównań wskaźników, losowości bez ziarna, goroutines', 'Kolejność iteracji mapy w Go jest losowa.', 'Przegląd, bramka determinizmu'],
   ['Ustawienia gracza rozwiązywane przed bitfieldem', 'Ustawienie lokalne zmienia to, co widzi sim, a druga maszyna tego nie ma.', 'options.ts, input.ts (D127)'],
   ], [56, 70, 44])
H2('2.4 Formaty danych wspólne dla wszystkich części')
P('<b>Wejście:</b> jeden uint16 na gracza na klatkę.')
T([['Bit', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11–15'],
   ['Akcja', 'góra', 'dół', 'lewo', 'prawo', 'LP', 'MP', 'HP', '—', 'LK', 'MK', 'HK', '—'],
   ['Maska', '0x001', '0x002', '0x004', '0x008', '0x010', '0x020', '0x040', '', '0x100', '0x200', '0x400', '']],
  [14] + [12.5] * 11 + [18], font=7.5)
P('Te same bajty trafiają do symulacji, do sieci, do logu powtórki i na serwer. Rzut to makro LP+LK rozwijane w kliencie; '
  'sim widzi dwa bity.')
P('<b>Pakiet sieciowy</b> (szczegóły w rozdziale 5):')
C('[uint8 typ][uint32 startFrame][uint8 count][uint16 inputs[count]]   (~20 bajtów)\n'
  'typy: 1 wejścia, 2 checksum, 3 ping, 4 control')
P('Każdy pakiet z wejściami niesie ostatnie ~8 klatek. Ta redundancja zastępuje retransmisję: zgubiony pakiet jest pokryty przez następny.')
P('<b>Kolejność obrażeń</b>, wszystko na liczbach całkowitych, dzielenia po mnożeniach:')
C('base → ×starterScale/100 → ×comboScale[n]/100 → max(minDamage) → ×counterHit/100')

# ==================================================================================================
H1('3. Struktura repozytorium')
T([['Katalog', 'Zawartość'],
   ['sim/', 'Deterministyczny rdzeń gry, zero zależności. sim/wasm/ to punkt wejścia WASM, sim/replaylog/ to format logu wejść.'],
   ['data/', 'JSON postaci (data/characters/NN-nazwa.json) i balansu (balance.json) oraz loader (data.go).'],
   ['server/', 'Backend Go: pokoje, relay, matchmaking, konta, wyniki meczów, ranking, historia i powtórki, weryfikacja, migracje SQL.'],
   ['client/', 'Klient TypeScript: Vite, React (ekran arcade z menu), PixiJS (mecz), warstwa sieciowa, dźwięk, testy vitest.'],
   ['client/public/', 'Zasoby statyczne: sprite\'y (generowane), dźwięki .mp3, fonty, po buildzie main.wasm i wasm_exec.js.'],
   ['tools/', 'Narzędzia: replay (powtórki i checksumy), bramka determinizmu, benchmark, generator sprite\'ów, generator dźwięków, skrypt dev, zwiastun postaci.'],
   ['testdata/', 'Korpus logów wejść. Każdy znaleziony błąd desync trafia tu jako log regresyjny.'],
   ['art/', 'Ręcznie rysowane eksporty z Aseprite (art/&lt;postać&gt;/), tła scen (art/stages/&lt;nazwa&gt;.png) i nagrania dźwięków (art/sounds/). Katalog powstaje razem z pierwszą grafiką.'],
   ['docs/', 'Ta dokumentacja.'],
   ['.github/workflows/', 'Jeden workflow CI: lint, testy, bramka determinizmu, wydajność, build klienta.'],
   ['Dockerfile, compose.yaml', 'Obraz z serwerem i zbudowanym klientem; compose stawia go razem z Postgresem.'],
   ], [38, 132])
def tree(globs):
    """Source files under globs, tests left out, and their total lines."""
    files = sorted({f for g in globs for f in REPO.glob(g) if not f.name.endswith(('_test.go', '.test.ts', '.test.tsx'))})
    return files, sum(len(f.read_text().splitlines()) for f in files)


def biggest(files, k):
    size = {f: len(f.read_text().splitlines()) for f in files}
    return ', '.join(f'{f.name} {size[f]}' for f in sorted(files, key=lambda f: -size[f])[:k])


def thousands(n, step):
    return f'{round(n / step) * step:,}'.replace(',', ' ')


go_all = sum(len(f.read_text().splitlines()) for d in ('sim', 'server', 'data', 'tools') for f in (REPO / d).rglob('*.go'))
ts_all = [f for g in ('client/src/**/*.ts', 'client/src/**/*.tsx') for f in REPO.glob(g)]
P(f'To monorepo z jednym modułem Go (universus, Go 1.26). Kod Go to około {thousands(go_all, 100)} linii w sim/, server/, data/ i tools/ '
  f'(z testami). Klient to {len(ts_all)} plików TypeScript (z testami). Zależności Go: tylko cztery (sterownik Postgresa pgx, bcrypt, JWT, WebSocket).')
sim_f, sim_n = tree(('sim/**/*.go', 'data/*.go'))
srv_f, srv_n = tree(('server/*.go',))
cli_f, cli_n = tree(('client/src/**/*.ts', 'client/src/**/*.tsx'))
tool_f, tool_n = tree(('tools/*.*', 'tools/replay/*.go'))
T([['Część', 'Pliki źródłowe', 'Linie (bez testów)', 'Uwagi'],
   ['sim/ + data/', str(len(sim_f)), f'~{thousands(sim_n, 100)}', biggest(sim_f, 5)],
   ['server/', f"{len(srv_f)} + {len(list((REPO / 'server/migrations').glob('*.sql')))} migracje", f'~{thousands(srv_n, 100)}', biggest(srv_f, 4)],
   ['client/src/', str(len(cli_f)), f'~{thousands(cli_n, 100)}', biggest(cli_f, 5)],
   ['tools/', str(len(tool_f)), f'~{thousands(tool_n, 100)}', 'replay, determinism.sh, bench.mjs, sprites.py, sounds.py, trailer/'],
   ], [26, 30, 30, 84])

# ==================================================================================================
H1('4. Symulacja (sim/)')
P('Pakiet sim to cała logika gry. Nie wie nic o przeglądarce, sieci ani czasie. Dostaje dwa bitfieldy wejścia na klatkę '
  '(GameState.Advance) i zmienia stan. Dzięki temu da się go uruchomić w przeglądarce, na serwerze, w testach i w narzędziu do '
  'powtórek, zawsze z identycznym wynikiem. Pełna lista funkcji jest w Dodatku A.')
T([['Plik', 'Co robi', 'Dlaczego jest potrzebny'],
   ['fix.go', 'Typ Fix (16.16 w int32), mnożenie i dzielenie przez int64, parsowanie liczb z JSON bez floatów.', 'Zastępuje float. Bez tego wyniki różniłyby się między WASM a natywnym kodem.'],
   ['state.go', 'GameState i PlayerState, stałe bitów wejścia, Advance (9 kroków, każdy jedną funkcją), hitstop i super freeze, wykrywanie i rozstrzyganie trafień, ściany, kamera.', 'Serce symulacji. Płaska struktura bez wskaźników, więc zapis stanu to kopia.'],
   ['input.go', 'Kierunki w notacji numpad, historia wejść (pierścień 32 klatek w stanie), rozpoznawanie motion, bufor wciśnięć (6 klatek).', 'Zamienia surowe wejście na intencję gracza. DP ma priorytet nad QCF, a skan idzie wstecz.'],
   ['fighter.go', 'Maszyna stanów postaci (14 stanów), wybór ruchu, okna cancel, follow-upy, spóźniony drugi przycisk (rzut, EX), boxy w świecie, blok.', 'Decyduje, co postać robi w każdej klatce. Widok tylko to odczytuje.'],
   ['character.go', 'Struktury danych: Move, Keyframe, Box, ProjectileSpec, Character; limity tablic; frame advantage; globalny roster.', 'Dane niezmienne, ładowane raz. Dodanie postaci nie wymaga zmian w kodzie.'],
   ['damage.go', 'Skalowanie obrażeń: starter, numer trafienia w combo, minimum, counter hit i punish.', 'Bez skalowania zapętlone combo zabija. Kolejność działań jest częścią specyfikacji.'],
   ['knockback.go', 'Odrzut obrońcy, juggle, rosnąca grawitacja przy kolejnych trafieniach w powietrzu, korekta przy ścianie.', 'Combo w powietrzu samo się kończy, zamiast trwać w nieskończoność.'],
   ['projectile.go', 'Pociski w GameState (maks. 4): lot 2D z grawitacją, wytrzymałość, zderzenia pocisków, trafienia.', 'Fireball żyje dłużej niż ruch, który go wystrzelił, więc musi być stanem.'],
   ['throw.go', 'Rzuty i tech (ucieczka z rzutu: wciśnięcie w 10 klatkach do chwili trafienia rzutu, D154), trzymanie ofiary, uderzenia o ziemię w trakcie długiego rzutu (D213), odskok po rzucie (D216).', 'Bez rzutu blok wygrywa ze wszystkim.'],
   ['resource.go', 'Super meter (3000 jednostek, 3 paski), przyrost, tryb treningowy z pełnymi zasobami; struktura Balance.', 'Płaci za EX i super (D122). Wartości z balance.json.'],
   ['round.go', 'Rundy: do dwóch wygranych, 99 s, KO, czas, fazy przejściowe, zwycięzca meczu.', 'Przejścia rund to stan symulacji, więc też się cofają.'],
   ['events.go', '12 flag zdarzeń w stanie (bity 0–11 na gracza).', 'Bez tego dźwięk trafienia zagrałby 8 razy podczas rollbacku.'],
   ['rand.go', 'Generator xorshift32 ze stanem w GameState.', 'Losowość musi się cofać i powtarzać tak samo jak reszta stanu.'],
   ['checksum.go', 'FNV-1a nad bajtami stanu.', 'Wykrywanie desync.'],
   ['rollback.go', 'Session: pierścień 12 stanów, pierścień 64 zdarzeń, Rewind do 8 klatek wstecz.', 'Mechanizm rollbacku po stronie symulacji, alokowany raz.'],
   ['snapshot.go', 'RenderSnapshot: 564 bajty little-endian.', 'GameState nigdy nie przechodzi przez granicę WASM.'],
   ['ai.go', 'Jeden przeciwnik skryptowy (D124): reguły w kolejności priorytetu, plan co 4 klatki, opóźnienie reakcji 10 klatek, low blokowany w kucki, drugi etap własnego pocisku, ucieczka niewrażliwym EX-em na 214 (D168, D173) i chwyt komendowy na półkole zamiast zwykłego rzutu, jeśli postać go ma (Flap, D195).', 'AI generuje tylko bitfield wejścia, dokładnie jak gracz.'],
   ['dump.go', 'Wypisanie każdego pola stanu.', 'Diagnostyka: pokazuje, które pole się różni.'],
   ['replaylog/log.go', 'Format logu wejść: 16-bajtowy nagłówek UNIV, potem pary uint16.', 'Wspólny dla klienta, narzędzia replay, weryfikatora i powtórek.'],
   ['wasm/main.go', 'Punkt wejścia WASM: 17 funkcji dla JS, bufor snapshotu w pamięci liniowej.', 'Most między przeglądarką a symulacją.'],
   ], [26, 82, 62])

H2('4.1 Krok symulacji: Advance')
G(D.pipeline(), 'Rys. 3. GameState.Advance. Lewa kolumna to wczesne wyjścia; prawa to dziewięć kroków w stałej kolejności. '
  'Kolory: niebieski ruch, bursztynowy pociski, czerwony trafienia, zielony zasoby i rundy.')
P('Szczegóły, które łatwo przeoczyć przy przepisywaniu:')
B('Flagi zdarzeń są czyszczone <b>przed</b> sprawdzeniem hitstopu i freeze, więc zdarzenie trafienia odpala raz, a nie przez każdą '
  'klatkę hitstopu.',
  'Wejście AI zastępuje wejście z zewnątrz przed zapisem do historii, więc AI jest buforowane i rozpoznawane jak człowiek.',
  'Hitstop i Freeze to dwa osobne liczniki. Trafienie może wylądować w klatce startu supera; hitstop wybrzmiewa pierwszy, potem freeze.',
  'Freeze jest ustawiany w kroku 8 z flagi EventSuper, więc klatka startu supera wykonuje się w całości.',
  'Krok 6 sprawdza P1 → P2, potem P2 → P1, ale <b>oba trafienia są rozstrzygane w kroku 7</b>, więc wymiana ciosów (trade) jest symetryczna.',
  'Pociski rozstrzygają zderzenia na końcu kroku 5, zanim mogą kogokolwiek trafić w kroku 6.')

H2('4.2 GameState: cały stan w 720 bajtach')
G(D.layout_bar('GameState (720 B, wszystkie pola 4-bajtowe, bez paddingu)',
               [('nagłówek meczu', 64, D.GREY), ('Players[0]', 240, D.BLUE), ('Players[1]', 240, D.BLUE), ('Projectiles[4]', 176, D.AMBER)], 720))
P('Struktura nie ma wskaźników, slice\'ów ani map, więc zapis to saved := s, a checksum to hash zakresu bajtów. Test '
  'TestGameStateIsFlatAndFixedSize pilnuje limitu 2 KB, a TestGameStateHasNoImplicitPadding braku dziur. Kolejność pól to układ '
  'bajtów, więc przy przepisywaniu <b>struktury trzeba przepisać w całości od razu</b> (rozdział 13).')
T([['Offset', 'Pole', 'Typ', 'Znaczenie'],
   ['0', 'Frame', 'uint32', 'Numer klatki, jedyny zegar'],
   ['4', 'RNG', 'uint32', 'Stan generatora xorshift32'],
   ['8', 'Hitstop', 'int32', 'Klatki zamrożenia po trafieniu'],
   ['12', 'Freeze', 'int32', 'Klatki super freeze'],
   ['16', 'Phase, PhaseFrame', '2×int32', 'Faza rundy i klatka w fazie'],
   ['24', 'Timer', 'int32', 'Zegar rundy w klatkach (99 s = 5940)'],
   ['28', 'Training', 'int32', '1 w trybie treningowym'],
   ['32', 'Round, Wins[2]', '3×int32', 'Numer rundy (od 1), wygrane rundy'],
   ['44', 'RoundWinner, Winner', '2×int32', 'Zwycięzca rundy i meczu'],
   ['52', 'Dealt[2]', '2×int32', 'Łączne zadane obrażenia (statystyka)'],
   ['60', 'CamX', 'Fix', 'Środek kamery (kamera też jest stanem)'],
   ['64', 'Players[2]', '2×240 B', 'Dwie postacie, patrz niżej'],
   ['544', 'Projectiles[4]', '4×44 B', 'Active, Owner, Move, X, Y, VX, VY, Facing, Life, Hits, Wait'],
   ], [14, 38, 20, 98], mono_cols=(1,))
H3('PlayerState (240 B)')
T([['Offset', 'Pola', 'Znaczenie'],
   ['0', 'X, Y, VX, VY (Fix)', 'Pozycja i prędkość w 16.16'],
   ['16', 'Facing, Char, Health, Super', '+1/−1, indeks w rosterze, życie, meter w jednostkach'],
   ['32', 'Combo, ComboStarter, Counter', 'Liczba trafień w combo, mnożnik startera, klasa counter hit'],
   ['44', 'State, StateFrame, MoveIndex', 'Stan maszyny, klatka w stanie, aktywny ruch (−1 gdy brak)'],
   ['56', 'HasHit, Armor, Stun, Landing, Down, Crouched, ThrowSafe', 'Ostatni trafiony hitNum, pochłonięte trafienia, pozostały stun, dług lądowania, powalenie, stun przyjęty w kucki (D205), klatki ochrony przed rzutem (D224)'],
   ['84', 'Eaten, Events, Juggle', 'Ostatnia zużyta klatka wciśnięć, flagi zdarzeń, licznik juggle'],
   ['96', 'JumpVX, JumpHeld', 'Prędkość pozioma skoku, czy góra jest nadal trzymana'],
   ['104', 'AI, AIPlan', 'Czy AI steruje miejscem, plan z ostatniej decyzji'],
   ['112', 'Inputs[32] (uint32)', 'Pierścień historii wejść: Inputs[Frame % 32]'],
   ], [14, 60, 96], mono_cols=(1,))

H2('4.3 Maszyna stanów postaci')
G(D.state_machine(), 'Rys. 4. Stany PlayerState.State (wartość w nawiasie to liczba zapisana w stanie; nowe stany tylko dopisuje się na końcu).')
T([['Stan', 'Wejście', 'Wyjście', 'Actionable'],
   ['Idle, WalkF, WalkB, Crouch', 'Brak akcji / kierunek', 'Dowolna akcja', 'tak'],
   ['Dash, Backdash', 'Dwa stuknięcia w 10 klatek', 'Po dashFrames / backdashFrames; backdashu nie da się rzucić (D159)', 'nie'],
   ['PreJump', 'Góra', 'Air po preJumpFrames; ta klatka sprawia, że rzut bije skok', 'nie'],
   ['Air', 'Koniec PreJump, odrzut', 'Lądowanie (Idle) albo atak w powietrzu', 'atak'],
   ['Attack', 'moveFor wybrał ruch', 'Koniec ruchu (kucany kończy się w Crouch, D200), cancel, trafienie przeciwnika', 'tylko cancel'],
   ['Hitstun, Blockstun', 'Trafienie / blok', 'Stun = 0 → Idle, Crouch przy Crouched = 1 (D205), Knockdown przy Down = 1', 'nie'],
   ['Landing', 'Lądowanie w trakcie ruchu', 'Po Landing klatkach', 'nie'],
   ['Thrown', 'Rzut albo tech (obaj)', 'Knockdown albo Idle po techu', 'nie'],
   ['Knockdown', 'Sweep, rzut, ruch z knockdown', 'Po knockdownFrames (40)', 'nie'],
   ], [36, 42, 70, 22])

H2('4.4 Fazy rundy')
G(D.rounds(), 'Rys. 5. Fazy GameState.Phase. Poza PhaseFight symulacja tylko odlicza klatki fazy (advancePhase).')
P('Runda kończy się KO albo upływem czasu; przy czasie wygrywa ten, kto ma więcej życia (aheadOnHealth), a remis daje '
  'RoundNobody. Mecz wygrywa pierwszy z dwiema rundami (roundsToWin = 2), najwyżej po pięciu rundach (maxRounds). W treningu '
  'zegar stoi, a zasoby są uzupełniane, gdy nikt nie jest w stunie.')

H2('4.5 Wejście: historia, bufor, motion')
T([['Stała', 'Wartość', 'Gdzie', 'Znaczenie'],
   ['InputHistory', '32', 'input.go', 'Długość pierścienia historii wejść w stanie'],
   ['InputBuffer', '6', 'input.go', 'Ile klatek wstecz liczy się wciśnięcie (bufor)'],
   ['dashWindow', '10', 'fighter.go', 'Okno na dwa stuknięcia dla dasha'],
   ['pairFrames', str(balance['pairFrames']), 'balance.json', 'Ile klatek może się spóźnić drugi przycisk pary (rzut, EX) (D94)'],
   ['throwTechFrames', str(balance['throwTechFrames']), 'balance.json', 'Okno ucieczki z rzutu'],
   ['throwSafeFrames', str(balance['throwSafeFrames']), 'balance.json', 'Po stunie i powaleniu nie da się rzucić (D224)'],
   ], [30, 16, 26, 98])
P('Rozpoznawanie motion skanuje historię <b>wstecz</b> i zwraca motion o najwyższym priorytecie: <b>236236 (podwójne QCF) → '
  '63214 (HCB) → 623 (DP) → 236 (QCF) → 214 (QCB)</b>. DP musi wygrywać z QCF, bo ruch 6-2-3 zawiera w sobie 2-3, i bez tego '
  'każdy DP byłby fireballem (test TestDPBeatsQCF). Prostszy motion może być spełniony przez bardziej złożony (satisfies). '
  'Wejście w ćwierćkole z chodu (→ ↓ ↘ →) czyta się jako DP, ale jeśli na danym przycisku nie ma DP, wychodzi ruch z QCF (D169). '
  'Kierunki są względne do strony, w którą patrzy postać (notacja numpad: 6 = do przodu).')

H2('4.6 Jak działa wybór ruchu')
P('Co klatkę fighter.go sprawdza, czy gracz może działać. Jeśli tak, moveFor przegląda listę ruchów postaci i wybiera ten, '
  'którego przycisk wciśnięto najpóźniej. Przy remisie wygrywa wyższa kategoria: <b>super &gt; EX &gt; special &gt; rzut &gt; normal</b>. '
  'Ruch, na który nie stać gracza (pole meter), jest pomijany, więc dwa ciosy na 236236 z pełnym paskiem dają supera, a z pustym '
  'spadają do zwykłego specjala (D123). Wciśnięcie żyje w buforze przez 6 klatek, więc przycisk naciśnięty trochę za wcześnie '
  '(np. w czasie hitstopu) i tak zadziała w pierwszej możliwej klatce.')
P('Wciśnięcie ruchu to zbiór przycisków i liczba wymaganych (Button, Need): „P” to dowolny cios, „PP” dowolne dwa ciosy, „PPP” wszystkie trzy. '
  'Krawędź wciśnięcia to dowolny nowo wciśnięty przycisk zbioru, więc trzymany cios nie połyka supera. Ruch już opłacony nigdy '
  'nie jest cofany przez drugi przycisk spóźniony o klatkę. Eaten zapamiętuje ostatnią klatkę, której wciśnięcia zostały zużyte, '
  'żeby jedno wciśnięcie nie wywołało dwóch ruchów.')
P('Ruch, który trafił (albo został zablokowany), otwiera okno cancel od pierwszej aktywnej klatki. W tym oknie może wyjść tylko '
  'ruch z kategorii wymienionej w polu cancel (chain, special, super). Ruch, który chybił, nie daje cancela (D74). '
  'Ruch na dwa lub trzy przyciski bez motion, który nie jest rzutem (lariat Flapa, PP), loader oznacza jako special: '
  'wychodzi z cancela jak special, daje chip i bonus metera.')
H2('4.7 Combosy, ruchy wieloetapowe i wielokrotne trafienia')
B('Target combo (5LP &gt; 5MP i 5MP &gt; 5HP u Relu): kolejny cios to osobny ruch z polem "after". Wychodzi tylko w oknie '
  'cancel poprzednika, a poza nim ten sam przycisk daje zwykły normal (D119).',
  'Drugi etap specjala (u Relu 236P wypala iskrę przy pięści, a 6+P posyła ją przez ekran): ruch z "after", "dir" (wymagany kierunek), "needsHit": false '
  '(może wyjść po chybieniu) i opcjonalnym "window" (zakres klatek poprzednika) (D121).',
  'Przytrzymanie: follow-up z "hold" nie czeka na nowe naciśnięcie, tylko sprawdza, czy przycisk jest wciśnięty w klatkach okna. Okno jednej klatki '
  'rozdziela więc krótkie i długie naciśnięcie (D162). U Relu: 236LK puszczone to szybki cios, trzymane przechodzi w 236K, który przyciąga. '
  'U Flapa: 5HP trzymane do 8. klatki przechodzi w 5HP&gt;HP, który ma pancerz na jedno trafienie (D195).',
  'Wiele trafień w jednym ruchu (np. lariat PP Flapa, dwa trafienia w jednym obrocie; jeden hitbox na wysokości łokci, po obu stronach, jak w SF6; w EX lariacie hitbox idzie za rękami, D209; atak high, więc kucający przechodzi pod nim): keyframe z hitboxem ma "hitNum". Każdy numer trafia raz, a HasHit pamięta numer '
  'ostatniego trafienia (D120).')
H2('4.8 Super, EX i super freeze')
B('Jeden super meter z 3 pasków, 3000 jednostek (superMax, D139). Drive i Burnout zostały usunięte (D122).',
  'EX: motion i dwa ciosy albo dwa kopnięcia, koszt 1000, czyli 1 pasek. Każdy EX to osobny ruch z własnymi frame data i tagiem sprite\'a.',
  'Jeden super na postać, 236236 i dowolny przycisk swojego rodzaju: Relu 236236P, Flap 236236K (chwyt, D195), koszt 3000, czyli pełny meter (D123, D139).',
  'Start supera ustawia EventSuper; krok 8 ustawia Freeze = superFreeze (40). Widok błyska na tej samej fladze, tylko na potwierdzonych klatkach (D126).',
  'Chip (chipPercent = 12%) dotyczy zablokowanych specjali, ich follow-upów, EX i superów (Move.IsSpecial, D165) i może zabić, tak samo jak zmniejszone obrażenia przez pancerz (armorDamagePercent = 40%).')

H2('4.9 Obrażenia i meter')
cs = balance['comboScale']
G(D.bar_chart('comboScale: mnożnik n-tego trafienia w combo [%]', [str(i) for i in range(1, 11)], [cs], ['comboScale'], 0, 100, 20,
              hline=balance['minDamagePercent'], hlabel=f"minDamagePercent = {balance['minDamagePercent']}% (podłoga)", fmt='%d', height=160),
  'Rys. 6. Skalowanie combo z balance.json. Od 11. trafienia obowiązuje ostatnia wartość tabeli.')
P(f"Starter (ruch rozpoczynający combo) mnoży całe combo: lekki {balance['starterLight']}%, średni {balance['starterMedium']}%, "
  f"ciężki {balance['starterHeavy']}%. Counter hit to ×{balance['counterHitPercent']}% po podłodze i +{balance['counterHitstun']} klatki "
  f"hitstunu; punish daje +{balance['punishHitstun']} klatek hitstunu.")
P('<b>Przykład</b>: Relu, combo 5LP (300) → 5LP&gt;5MP (500) → 236MK (800), starter lekki (80%):')
ex = []
for n, base in enumerate([300, 500, 800], 1):
    v = base * balance['starterLight'] // 100
    v = v * cs[n - 1] // 100
    v = max(v, base * balance['minDamagePercent'] // 100)
    ex.append(v)
C(f"trafienie 1: 300 × 80/100 = 240 × 100/100 = {ex[0]}\n"
  f"trafienie 2: 500 × 80/100 = 400 × 100/100 = {ex[1]}\n"
  f"trafienie 3: 800 × 80/100 = 640 ×  80/100 = {ex[2]}      max(512, 800×15/100=120) = {ex[2]}\n"
  f"razem: {sum(ex)} z 10000 życia Relu")
P(f"Meter: atakujący dostaje damage × {balance['superDealtPercent']}/100, obrońca damage × {balance['superTakenPercent']}/100, a za "
  f"wykonanie specjala +{balance['superOnSpecial']}. Przykład: trafienie za 600 daje atakującemu 180 jednostek, obrońcy 90; EX "
  f"(1000) to więc pięć do sześciu średnich trafień. Super nie daje atakującemu żadnego meter (earnSuper, D166); obrońca dostaje swoją część.")
P('Odrzut przy bloku to knockbackBlock z balance.json, chyba że ruch ma własne blockPush. Wartość ujemna przyciąga obrońcę (D163).')
H2('4.10 Pociski')
B('Lot w dwóch wymiarach (D131): speed (do przodu), speedY (w górę przy wystrzale) i gravity (dodawana do prędkości pionowej co klatkę). '
  'Pocisk znika po czasie life albo przy podłodze. Kierunek właściciela zapisuje się w pocisku przy wystrzale.',
  'Zderzenia (D130): każdy pocisk ma Hits z pola durability. Każda nakładająca się para wrogich pocisków kosztuje oba jedno trafienie na '
  'klatkę; pocisk z zerem znika. Wszystkie pary są wyznaczane przed odjęciem, więc kolejność slotów nie wybiera zwycięzcy. U Relu '
  'Spark i Shoot mają po 1, EX 2, super 5. Zdarzenie EventClash daje sygnał dźwiękowy.',
  'Wiele trafień (D164): pocisk z rehit trafia przy kontakcie, a potem przy każdym kontakcie, byle rehit klatek po poprzednim trafieniu, aż skończy się '
  'durability. Odstęp odlicza pole Wait (D176). Te trafienia nie zwiększają licznika juggle.',
  'Pula 4 pocisków na cały mecz; spawn bierze pierwszy wolny slot. Snapshot pakuje żywe pociski od początku, nie po slotach.')
H2('4.11 Zdarzenia')
T([['Bit', 'Flaga', 'Na kim', 'Bit', 'Flaga', 'Na kim'],
   ['0', 'EventHit', 'trafiony', '6', 'EventFireball', 'właściciel pocisku'],
   ['1', 'EventBlock', 'blokujący', '7', 'EventJump', 'skaczący'],
   ['2', 'EventThrown', 'rzucany', '8', 'EventLand', 'lądujący'],
   ['3', 'EventKnockdown', 'powalony', '9', 'EventKO', 'pokonany'],
   ['4', 'EventSuper', 'używający supera', '10', 'EventFight', 'gracz 0 (start rundy)'],
   ['5', 'EventAttack', 'atakujący', '11', 'EventClash', 'właściciel pocisku'],
   ['12', 'EventSlam', 'rzucany (uderzenie o ziemię)', '', '', ''],
   ], [10, 30, 45, 10, 30, 45])
P('Session trzyma pierścień 64 klatek zdarzeń (EventsAt), spakowanych po 16 bitów na gracza. Klient odpala efekt dopiero wtedy, '
  'gdy klatka jest potwierdzona (oba wejścia znane), więc rollback nie powtarza dźwięku (test TestReplayingAFrameDoesNotRepeatItsEvents).')
H2('4.12 Rollback po stronie symulacji')
T([['Funkcja Session', 'Działanie'],
   ['NewSessionOf(setup)', 'Tworzy stan meczu i pierścienie: 12 stanów i 64 klatek zdarzeń, alokowane raz.'],
   ['Advance(in)', 'Zapisuje stan przed klatką do pierścienia, wykonuje GameState.Advance, zapisuje zdarzenia.'],
   ['Rewind(frame)', 'Przywraca stan z początku podanej klatki (najwyżej 8 wstecz).'],
   ['Adjust(frame, in)', 'Tylko w rollback_test.go: cofnij jedną klatkę i przelicz z poprawionym wejściem, czyli to, co robi spóźniony pakiet.'],
   ['Checksum(), Frame(), State()', 'Odczyt bez zmian.'],
   ], [44, 126], mono_cols=(0,))
P('Klatka z rollbackiem 8 klatek uruchamia symulację 9 razy i nadal musi zmieścić się w 16,6 ms. Zmierzone p99 to 0,540 ms (rozdział 12).')

# ==================================================================================================
H1('5. Granica WASM i formaty binarne')
P('Przez granicę WASM przechodzą tylko liczby i bajty snapshotu. GameState nigdy jej nie przekracza, a JSON nie jest używany. '
  'sim/wasm/main.go rejestruje obiekt globalny sim z poniższymi funkcjami. client/src/sim/wasm.ts deklaruje ich typy, czyta snapshot i opakowuje tylko te, do których coś dodaje (reset, eventsAt, roster, stageGeometry); resztę klient woła wprost, np. sim.advance.')
T([['Funkcja JS', 'Argumenty → wynik', 'Działanie'],
   ['advance', '(p1, p2) → void', 'Jedna klatka przez Session.Advance, potem WriteSnapshot do bufora'],
   ['reset', '(training, ai, c1, c2) → void', 'Nowy mecz z podanym ustawieniem'],
   ['rewind', '(frame) → void', 'Session.Rewind, do rollbacku z JS'],
   ['aiPress', '(seat) → uint16', 'Wejście urządzenia AI dla miejsca (bot, ?bot)'],
   ['eventsAt', '(frame) → uint32', 'Zdarzenia klatki z pierścienia, oba gracze'],
   ['frame, checksum', '() → number', 'Numer klatki i FNV-1a stanu'],
   ['snapshotPtr, snapshotLen', '() → number', 'Adres i długość bufora snapshotu w pamięci liniowej'],
   ['numCharacters, characterName', '(i) → number / string', 'Roster dla menu'],
   ['stageHalfWidth, cameraHalfWidth', '() → number', 'Geometria sceny dla widoku'],
   ['limits', '() → obiekt', 'Pełne zdrowie postaci obu miejsc, superMax i roundsToWin: skala pasków HUD z danych, czytana po każdym resecie'],
   ['dataVersion', '() → uint32', 'Version() danych, porównywane w handshake'],
   ['dump', '() → string', 'Wszystkie pola stanu (diagnostyka desync)'],
   ['noop, quit', '() → void', 'Pomiar kosztu przejścia granicy (bench) i zamknięcie'],
   ], [44, 44, 82], mono_cols=(0, 1))
N('Pamięć Go w WASM może urosnąć, a wtedy każdy ArrayBuffer zostaje odłączony. wasm.ts tworzy DataView raz i odtwarza go, gdy '
  'zmieni się wasmMemory.buffer.byteLength. Bez tego widok czyta zera po pierwszym wzroście pamięci.')
H2('5.1 RenderSnapshot (564 B, little-endian)')
G(D.layout_bar('RenderSnapshot', [('nagłówek', 40, D.GREY), ('gracz 1', 204, D.BLUE), ('gracz 2', 204, D.BLUE), ('pociski', 116, D.AMBER)], 564))
T([['Offset', 'Pole', 'Uwagi'],
   ['0', 'Frame', 'uint32'],
   ['4', 'CamX', 'Fix'],
   ['8', 'Hitstop', ''],
   ['12', 'Phase, Timer', 'Timer w klatkach; widok dzieli przez 60, bo tylko widok może mieć liczbę niecałkowitą'],
   ['20', 'Wins[0], Wins[1], RoundWinner, Winner', ''],
   ['36', 'Freeze', 'Klatki super freeze do końca; widok dobiera do nich &lt;id&gt;_freeze (D214)'],
   ['40 + 204·i', 'gracz i: X, Y, Facing, MoveIndex, State, StateFrame, Health, Super, Combo, Counter, Actionable, HasHit, Crouched', '13 × int32 (52 B); Actionable to predykat sim, nie lista stanów w widoku; HasHit = 0 to chybiony ruch (D160); Crouched wybiera blockstun_crouch (D205)'],
   ['+52', 'Pushbox', 'Box: x, y, w, h (16 B), w świecie'],
   ['+68', 'liczba hurtboxów, 4 × Box', '4 + 64 B'],
   ['+136', 'liczba hitboxów, 4 × Box', '4 + 64 B'],
   ['448', 'liczba pocisków, 4 × (Box, Owner, Move, Facing)', '4 + 4 · 28 B. Spakowane od początku, nie po slotach; widok wybiera sprite po właścicielu i ruchu (D184)'],
   ], [22, 76, 72], mono_cols=(1,))
P('Offsety w wasm.ts muszą zgadzać się z snapshot.go; pilnuje tego test TestSnapshotLayout po stronie Go i wasm.test.ts, który '
  'ładuje prawdziwy WASM, nie atrapę.')
H2('5.2 Log wejść (replaylog)')
T([['Bajty', 'Pole', 'Wartość'],
   ['0–3', 'magic', '"UNIV"'],
   ['4', 'wersja formatu', '1'],
   ['5', 'training', '0 / 1'],
   ['6', 'AI', '0 / 1 (flaga, D124)'],
   ['7, 8', 'postacie P1, P2', 'indeksy w rosterze'],
   ['9–11', 'zarezerwowane', '0'],
   ['12–15', 'dataVersion', 'Version() danych, z którymi nagrano log'],
   ['16 + 4·f', 'wejścia klatki f', 'uint16 P1, uint16 P2'],
   ], [24, 40, 106])
P('Mecz 99-sekundowy to około 6 000 klatek, czyli ~24 KB; serwer trzyma te bajty jako BYTEA bez parsowania. Decode odrzuca log o '
  'innej wersji formatu albo z niepełną klatką.')
H2('5.3 Pakiety sieciowe')
T([['Typ', 'Nazwa', 'Zawartość', 'Kiedy'],
   ['1', 'inputs', 'startFrame, count, ostatnie ~8 wejść uint16', 'co klatkę, i ponownie przy wstrzymanym ticku'],
   ['2', 'checksum', 'numer klatki i checksum', 'co 30 klatek, dla klatek, które już się nie zmienią'],
   ['3', 'ping', 'znacznik czasu', 'pomiar RTT'],
   ['4', 'control', 'np. hash danych postaci', 'handshake, sterowanie'],
   ], [12, 22, 68, 68])
P('Kanał WebRTC jest skonfigurowany jako ordered: false, maxRetransmits: 0. Kolejność i utrata nie mają znaczenia, bo każdy pakiet '
  'z wejściami zawiera okno ostatnich klatek, a odbiorca bierze tylko te, których jeszcze nie znał.')
H2('5.4 Fixed-point 16.16')
C('type Fix int32                       // 16.16\n'
  'const FracBits = 16; const One = Fix(1 << FracBits)        // 1.0 = 65536\n'
  'func (a Fix) Mul(b Fix) Fix { return Fix((int64(a) * int64(b)) >> FracBits) }\n'
  'func (a Fix) Div(b Fix) Fix { return Fix((int64(a) << FracBits) / int64(b)) }')
P('Zakres: od −32768 do 32767,99998, rozdzielczość 1/65536 ≈ 0,000015. Scena ma szerokość 640 jednostek, więc zapas jest duży. '
  'ToInt zaokrągla w dół także dla liczb ujemnych. Liczby z JSON (np. "gravity": -0.375) są parsowane arytmetyką całkowitą, '
  'nigdy przez ParseFloat (D68).')

# ==================================================================================================
H1('6. Dane postaci i balansu (data/)')
P('Każda postać to jeden plik data/characters/NN-nazwa.json. Pliki są sortowane po nazwie, a pozycja na liście to indeks postaci '
  'w rosterze (stąd prefiks liczbowy). Limity: 4 postacie, 32 ruchy, 8 keyframe\'ów na ruch, 4 boxy na keyframe.')
P('data.go dekoduje JSON bezpośrednio do struktur symulacji (D128). Klucze JSON to nazwy pól sim, które encoding/json dopasowuje bez '
  'względu na wielkość liter; cienkie wrappery deklarują tylko pola o innym kształcie (blok input, flagi logiczne, identyfikatory after, '
  'pary [vx, vy]). Walidacja to: odmowa nieznanych kluczy (DisallowUnknownFields łapie literówkę, która inaczej wczytałaby się jako '
  'zero), sprawdzenie stałych skoku (D69), limity tablic i nierozwiązane odwołania.')
P('Pliki są wbudowane w binarkę przez go:embed. Version() liczy FNV-1a nazw i surowych bajtów plików, a klienci porównują go przed '
  'meczem. Dlatego w JSON nie ma pola animation: kosmetyczna zmiana nazwy zablokowałaby mecz przy identycznych frame data (D113).')
H2('6.1 Postacie')
T([['', chars[0]['name'], chars[1]['name']],
   ['Plik', '00-shoto.json', '01-grappler.json'],
   ['Styl', 'bokser ze średniego dystansu, słaby z bliska (D161)', 'grappler: chwyty komendowe, lariat, pancerz (D195)'],
   ['Życie', str(chars[0]['health']), str(chars[1]['health'])],
   ['Chód przód / tył', f"{chars[0]['walkForward']} / {chars[0]['walkBack']}", f"{chars[1]['walkForward']} / {chars[1]['walkBack']}"],
   ['Skok (prędkość) / grawitacja', f"{chars[0]['jumpVelocity']} / {chars[0]['gravity']}", f"{chars[1]['jumpVelocity']} / {chars[1]['gravity']}"],
   ['Ruchy', str(len(chars[0]['moves'])), str(len(chars[1]['moves']))],
   ['Super', '236236P, wolna sieć neuronowa: 2–4 trafienia po 600, do 5 (rehit 24), gdy gracz utrzyma rywala nad nią', '236236K, chwyt o najdłuższym zasięgu z jego chwytów (D220), 6000 obrażeń, nietykalny na starcie'],
   ['Specjale', '236K Flicker (trzymany przyciąga), 236P Spark > 6P Shoot, 214P Blitz (trzy ciosy)', '63214P chwyt komendowy, 63214K chwyt w biegu (stop), PP lariat, PPP EX lariat'],
   ], [46, 62, 62])


def frame_table(c):
    rows = [['Ruch', 'Wejście', 'Su', 'Ac', 'Re', 'Dmg', 'Hit', 'Blk', 'Poziom', 'Uwagi']]
    for m in c['moves']:
        inp = m.get('input', {})
        motion = {'qcf': '236', 'qcb': '214', 'dp': '623', 'qcfx2': '236236', 'hcb': '63214', '': ''}[inp.get('motion', '')]
        st = {'stand': '', 'crouch': '2', 'air': 'j.'}[inp.get('stance', 'stand')]
        notes = []
        if m.get('meter'):
            notes.append(f"meter {m['meter']}")
        if m.get('armor'):
            notes.append(f"pancerz {m['armor']}")
        if m.get('knockdown'):
            notes.append('powala')
        if m.get('invuln'):
            notes.append(f"nietyk. {m['invuln'][0]}–{m['invuln'][1]}")
        if m.get('throw'):
            notes.append('rzut')
        if m.get('projectile'):
            notes.append(f"pocisk d{m['projectile'].get('durability', 1)}")
        if m.get('after'):
            a = m['after'] if isinstance(m['after'], list) else [m['after']]
            notes.append('po ' + ', '.join(a))
        if m.get('hold'):
            notes.append('trzymany')
        if m.get('blockPush', 0) < 0:
            notes.append('przyciąga')
        thr = m.get('throw')
        rows.append([m['id'], f"{st}{motion}{inp.get('button', '')}", m['startup'], m['active'], m['recovery'], m['damage'],
                     signed(adv(m, 'hitstun')), '—' if thr else signed(adv(m, 'blockstun')), m.get('attackLevel', ''), ', '.join(notes)])
    T(rows, [22, 20, 9, 9, 9, 12, 11, 11, 17, 50], mono_cols=(0, 1), font=7.4)


H2(f"6.2 Frame data: {chars[0]['name']}")
P('Su/Ac/Re: startup, active, recovery w klatkach. Hit/Blk: przewaga po trafieniu i bloku na pierwszej aktywnej klatce, '
  'liczona jako stun − (active − 1 + recovery). Wartości ujemne na bloku oznaczają ruch do ukarania.')
frame_table(chars[0])
H2(f"6.3 Frame data: {chars[1]['name']}")
frame_table(chars[1])
normals = ['5LP', '5MP', '5HP', '5LK', '5MK', '5HK', '2LP', '2LK', '2MP', '2HP', '2MK', '2HK']
def byid(c):
    return {m['id']: m for m in c['moves']}
k, t = byid(chars[0]), byid(chars[1])
G(D.bar_chart('Przewaga na bloku normali [klatki]', normals, [[adv(k[n], 'blockstun') for n in normals], [adv(t[n], 'blockstun') for n in normals]],
              [chars[0]['name'], chars[1]['name']], -12, 6, 2, height=170, hline=0, hlabel='0 = równo'),
  'Rys. 7. Relu nie ma normala z przewagą na bloku, więc z bliska nie utrzyma presji. Flap ma ją tylko na 5LP, żeby zagrozić chwytem (D224).')
G(D.bar_chart('Startup normali [klatki]', normals, [[k[n]['startup'] for n in normals], [t[n]['startup'] for n in normals]],
              [chars[0]['name'], chars[1]['name']], 0, 22, 2, height=150),
  'Rys. 8. Startup: im mniej, tym szybciej cios trafia. Najszybsze ciosy (4 klatki Relu) to narzędzia do przerywania presji.')
H2('6.4 Pola ruchu')
T([['Pole', 'Znaczenie'],
   ['id', 'Nazwa ruchu w notacji numpad, np. 5LP, 236MK, 236PP, 236236P, a follow-up dopisuje swój przycisk: 236K>KK. Jest też nazwą tagu animacji (D113).'],
   ['input', 'stance (stand, crouch, air), button (LP…HK; P lub K = dowolny jeden; PP lub KK = dowolne dwa; PPP lub KKK = wszystkie trzy; LP/LK = jeden z wymienionych; LP+LK = oba naraz, rzut), motion (qcf, qcb, dp, qcfx2, hcb).'],
   ['startup, active, recovery', 'Klatki do pierwszego trafienia, klatki z hitboxem, klatki powrotu.'],
   ['damage, hitstun, blockstun, hitstop', 'Obrażenia i czasy ogłuszenia oraz zamrożenia po trafieniu.'],
   ['attackLevel', 'mid, high, low, overhead. Low trzeba blokować w kucki, overhead na stojąco, mid i high dowolnie. High mija kucającego, który nie blokuje; overhead trafia każdego kucającego (D172, D183).'],
   ['cancel', 'W co ruch może być anulowany po trafieniu: chain, special, super.'],
   ['boxes', 'Keyframe\'y {frame, hurt, hit, hitNum} z boxami [x, y, szer, wys] względem stóp, dla postaci patrzącej w prawo.'],
   ['meter, super, armor', 'Koszt w jednostkach meter (EX 1000, super 3000), flaga supera postaci, liczba pochłanianych trafień.'],
   ['launch, knockback, juggleLimit', 'Prędkość nadana atakującemu [vx, vy], odrzut obrońcy [vx, vy] albo lista po jednym na trafienie, ostatni się powtarza (D175), limit trafień w powietrzu.'],
   ['stop', 'Klatka ruchu, od której atakujący na ziemi stoi w miejscu mimo launch (bieg Flapa kończy się potknięciem); 0 to nigdy.'],
   ['blockPush', 'Własny odrzut przy bloku zamiast knockbackBlock; ujemny przyciąga (D163).'],
   ['invuln, landing, knockdown, throw', 'Okno nietykalności [od, do), recovery po wylądowaniu, powalenie, rzut.'],
   ['throwDistance, throwTime, throwHits', 'Gdzie rzucający trzyma ofiarę (D156), o ile klatek dłużej trwa trafiony rzut dla obu, klatki (do 4), w których ofiara uderza o ziemię; na nie dzielą się obrażenia (D213).'],
   ['projectile', 'Pocisk: speed, speedY, gravity, life, spawn [x, y], box, durability, rehit (odstęp między trafieniami, D164).'],
   ['after, needsHit, dir, window, hold', 'Follow-upy: po jakich ruchach (zapisanych wcześniej w pliku), czy wymagają trafienia, wymagany kierunek (dół jest pomijany, więc skos też się liczy), okno klatek, czy przycisk ma być trzymany (D162).'],
   ['_comment', 'Komentarz dla człowieka, ignorowany przez loader.'],
   ], [48, 122])
H2('6.5 balance.json')
P('Płaska lista wartości wspólnych dla wszystkich postaci, z kluczami równymi polom sim.Balance:')
groups = [('Rundy', ['roundSeconds', 'roundsToWin', 'maxRounds', 'koFreeze', 'roundEndHold', 'introFrames']),
          ('Wejście, rzut', ['pairFrames', 'throwTechFrames', 'throwSafeFrames', 'throwTechRecovery', 'throwTechPush', 'throwAdvantage', 'throwWallRoom']),
          ('Scena', ['stageHalfWidth', 'cameraHalfWidth', 'cameraMargin', 'startX']),
          ('Powalenie, odrzut, juggle', ['knockdownFrames', 'knockbackHit', 'knockbackBlock', 'knockbackDecay', 'juggleLimit', 'juggleGravityPercent']),
          ('Obrażenia', ['starterLight', 'starterMedium', 'starterHeavy', 'minDamagePercent', 'counterHitPercent', 'counterHitstun', 'punishHitstun', 'chipPercent', 'armorDamagePercent']),
          ('Super meter', ['superMax', 'superDealtPercent', 'superTakenPercent', 'superOnSpecial', 'superFreeze']),
          ('AI', ['aiDecisionFrames', 'aiCloseRange', 'aiMidRange', 'aiAntiAirRange', 'aiThrowPercent', 'aiProjectilePercent', 'aiReversalPercent', 'aiReaction', 'aiBlockPercent', 'aiRandomPercent'])]
T([['Grupa', 'Klucze = wartości']] + [[g, ', '.join(f'{x} = {balance[x]}' for x in keys)] for g, keys in groups]
  + [['Tabela', 'comboScale = ' + str(balance['comboScale'])]], [36, 134])

H2('6.6 Plik postaci krok po kroku')
P('Jednostki: odległości w jednostkach symulacji, prędkości w jednostkach na klatkę, czasy w klatkach (60 na sekundę). Oś x rośnie '
  'do przodu (postać patrzy w prawo), oś y w górę od stóp. Wartości z ułamkiem (prędkości, grawitacja) to fixed-point 16.16, czytane '
  'bez floatów (D68). Jedna jednostka to 2,4 piksela sprite\'a (D140).')
_cf = [('id', 'Indeks postaci, równy pozycji pliku w rosterze.'), ('name', 'Nazwa; małymi literami daje art/&lt;name&gt;/ i arkusz sprite\'ów.'),
       ('health', 'Punkty życia.'), ('walkForward', 'Prędkość chodu do przodu [j/klatkę].'), ('walkBack', 'Prędkość chodu do tyłu.'),
       ('dashDistance', 'Dystans dasha [j].'), ('dashFrames', 'Długość dasha [klatki].'), ('backdashDistance', 'Dystans backdasha [j], własny, bo ciężki zapaśnik cofa się krócej niż doskakuje (D197).'), ('backdashFrames', 'Długość backdasha.'),
       ('jumpVelocity', 'Prędkość pionowa na starcie skoku.'), ('jumpForwardVX', 'Prędkość pozioma skoku w przód/tył.'),
       ('gravity', 'Dodawana do prędkości pionowej co klatkę; ujemna.'), ('preJumpFrames', 'Przysiad przed skokiem [klatki].'),
       ('pushbox', 'Box rozpychania [x, y, szer, wys]: postacie nie wchodzą w siebie.'),
       ('airPushbox', 'Pushbox w powietrzu, ucięty od dołu (D150).'), ('standHurt', 'Hurtbox stojąc, poza atakiem.'),
       ('crouchHurt', 'Hurtbox w kucki, poza atakiem.'), ('airHurt', 'Hurtbox w powietrzu, poza atakiem.'), ('moves', 'Lista ruchów (6.4).')]
T([['Pole', 'Znaczenie', chars[0]['name'], chars[1]['name']]] +
  [[f, d, str(chars[0].get(f, '')) if f != 'moves' else str(len(chars[0]['moves'])),
    str(chars[1].get(f, '')) if f != 'moves' else str(len(chars[1]['moves']))] for f, d in _cf],
  [28, 82, 30, 30], mono_cols=(0, 2, 3))
B('Loader odrzuca nieznany klucz, dodatnią grawitację i skok, który trwa poza 20–90 klatkami (2 · jumpVelocity / −gravity, D69).',
  'Testy w data/ wymagają normala dla każdego przycisku na stojąco i w kucki, rzutu i supera. Maksymalnie 32 ruchy.',
  'Ruch wybiera się według reguł z 4.6; kolejność w pliku to indeks ruchu i kolejność tabeli ruch → tag.',
  'pushbox zwykle ma szerokość standHurt. Nigdy nie trafia ani nie jest trafiany; w powietrzu zastępuje go airPushbox.')

H2('6.7 Boxy: hurtbox, hitbox, pushbox')
P('Box to [x, y, szer, wys]: lewy dolny róg względem stóp postaci patrzącej w prawo. Symulacja odbija go według facing. '
  'Ruch opisuje boxy listą keyframe\'ów {frame, hurt, hit, hitNum}. Keyframe obowiązuje od swojej klatki ruchu (0 = pierwsza klatka) '
  'do klatki następnego keyframe\'a. Każdy keyframe ma do 4 hurtboxów i do 4 hitboxów.')
H3('Hurtbox w czasie ataku')
B('Atak ma własne hurtboxy. Od pierwszego keyframe\'a lista hurt zastępuje standHurt, crouchHurt albo airHurt w całości, nie dokłada się '
  'do nich. Na wyprostowanym ciosie hurtbox wydłuża się do przodu, bo kończyna też może dostać.',
  'Keyframe bez klucza hurt to zero hurtboxów, czyli nietykalność na tych klatkach. Wpisuj hurt w każdym keyframe\'ie, a celową '
  'nietykalność ustaw polem invuln [od, do) (klatki ruchu, przedział prawostronnie otwarty).',
  'Klatki przed pierwszym keyframe\'em używają hurtboxa postawy, dlatego pierwszy keyframe ma zwykle frame 0.',
  'Leżąca postać (knockdown) nie ma hurtboxów wcale.',
  'Hurtbox ataku to ciało (szerokość 24, bez poszerzania) i jeden box kończyny od przedniej krawędzi ciała do najdalszego narysowanego '
  'piksela w danej klatce, bez energii, w pasie wysokości hitboxów ruchu. Trwa przez startup, active i recovery i cofa się razem z rysunkiem, '
  'więc chybiony cios da się ukarać w kończynę; sięga 3 jednostki krócej niż hitbox (D192).')
H3('Hitbox')
B('Hitboxy są tylko w keyframe\'ach. Keyframe z hit zaczyna się na frame = startup, a następny keyframe (bez hit) na '
  'frame = startup + active. Tabela frame data i przewaga na bloku liczą się ze startup, active i recovery, a trafienie z keyframe\'ów, '
  'więc rozjazd daje ruch, który działa inaczej, niż mówi tabela. Test TestBoxesFollowTheFrameData sprawdza to tylko dla pierwszego ruchu; '
  'resztę sprawdź w ?training&amp;boxes.',
  'Jedno okno active trafia raz. Ruch wielotrafieniowy to kolejne keyframe\'y z hitNum 1, 2, 3 (D120).',
  'Rzut ma hitbox jak cios (to zasięg chwytu), throw: true, throwDistance (gdzie trzyma ofiarę, D156) i blockstun 0; nie da się go zablokować. Złapanie zatrzymuje rzucającego, a rzut w biegu niesie ofiarę do pierwszego uderzenia o ziemię (throwHits). Po rzucie z powaleniem rzucający sam odskakuje backdashem i jest wolny throwAdvantage klatek przed ofiarą (D216), więc recovery liczy się tylko przy pudle.',
  'Pocisk ma własny box w projectile.box, względem pozycji pocisku, a punkt startu w projectile.spawn [x, y] względem stóp. Keyframe '
  'ruchu pocisku nie ma hit, to tylko poza rzutu.')
H3('Przeliczanie z rysunku')
P('Dla płótna ze stopami w (77, 182): x = (px − 77) / 2,4, y = (182 − py) / 2,4. Prostokąt narysowany w Aseprite od (x0, y0) do (x1, y1) '
  '(y1 na dole) to box [(x0 − 77) / 2,4, (182 − y1) / 2,4, (x1 − x0) / 2,4, (y1 − y0) / 2,4], zaokrąglone do całych jednostek. Przy innym slice\'u origin podstaw jego współrzędne. '
  'Wygodnie jest narysować boxy na ukrytej warstwie guides, przepisać liczby i sprawdzić w ?training&amp;boxes.')
H3('Przykład: ' + chars[0]['name'] + ' 5HP')
def _move_json(m):
    lines = ['{']
    for k, v in m.items():
        if k == 'boxes':
            lines.append('  "boxes": [')
            lines += [f'    {json.dumps(b)},' for b in v]
            lines[-1] = lines[-1].rstrip(',')
            lines.append('  ],')
        else:
            lines.append(f'  {json.dumps(k)}: {json.dumps(v)},')
    lines[-1] = lines[-1].rstrip(',')
    return '\n'.join(lines + ['}'])
C(_move_json(byid(chars[0])['5HP']))
_h = byid(chars[0])['5HP']
P(f"Klatki 0–{_h['startup'] - 1}: zamach, hurtbox postawy. Klatki {_h['startup']}–{_h['startup'] + _h['active'] - 1}: hitbox przed "
  f"postacią i dłuższy hurtbox. Od klatki {_h['startup'] + _h['active']}: recovery, hurtbox wraca do postawy. Całość "
  f"{_h['startup'] + _h['active'] + _h['recovery']} klatek.")
H3('Po zmianie')
B('go test ./data ./sim, potem gra w ?training&amp;boxes.',
  'Nowy albo przemianowany ruch: python3 tools/sprites.py (tabela ruch → tag).',
  'Każda zmiana w data/ zmienia Version(): wygeneruj logi korpusu jak w 15.1.')

# ==================================================================================================
H1('7. Klient (client/)')
P('Klient to aplikacja Vite. src/main.tsx wybiera stronę: zwykle App, a dla ?sweep stronę pomiarową. Cała powłoka (menu, opcje, '
  'historia, nakładki) to jeden ekran „arcade” 398×224 w React, tego samego rozmiaru co mecz (D138, D142), dopasowany do okna (arcade.ts), z fontem Press '
  'Start 2P i animacjami steps(). PixiJS rysuje tylko mecz.')
T([['Plik', 'Co robi', 'Dlaczego'],
   ['main.tsx', 'Wybiera App albo stronę pomiarową Sweep.', 'Pomiar M-A sam steruje symulacją.'],
   ['App.tsx', 'Uruchamia przebieg gry według ustawień, zapisuje log wejść, nakładki nad meczem: menu Esc, lobby online, ekran wyniku, splash.', 'Spina menu, grę i sieć w jeden przebieg.'],
   ['Menu.tsx', 'Strony ekranu arcade: tytuł (tryby, replay z pliku, historia, sterowanie, opcje), wybór postaci z przypisaniami obu miejsc (online tylko własne miejsce, przeciwnik jako ?), wybór sceny offline (D136), ekran VS, historia meczów, lista ruchów jednej postaci (w pauzie tylko tej, którą się gra; w local versus obu), bez klawiszy, bo te są w opcjach.', 'Tryb i para postaci to jedyne decyzje potrzebne do startu.'],
   ['Options.tsx, options.ts', 'Głośność efektów i muzyki oraz klawisze obu graczy (11 akcji), w localStorage pod kluczem universus.options, z walidacją pola po polu (D127).', 'Ustawienia rozwiązują się przed bitfieldem.'],
   ['flags.ts', 'Wszystkie parametry URL, czytane raz.', 'Jedno miejsce zamiast parsowania po całym kodzie.'],
   ['setup.ts', 'Tryby (local, ai, training, online) i ustawienia przebiegu z URL.', 'Każdy przebieg da się opisać linkiem.'],
   ['arcade.ts', 'Rozdzielczość ekranu arcade, skalowanie do okna, nawigacja strzałkami po siatce, kursor menu zostaje na ostatniej pozycji po utracie fokusu, który wraca przy pierwszym klawiszu, ukrywanie bezczynnego kursora myszy.', 'Menu i mecz mają ten sam letterbox.'],
   ['audio.ts', 'Odtwarzanie /sounds/&lt;nazwa&gt;.mp3 przez Web Audio, efekty i muzyka.', 'Jeden punkt dźwięku dla menu i meczu.'],
   ['sim/wasm.ts', 'Ładuje WASM, czyta RenderSnapshot przez jeden DataView, odtwarza go po wzroście pamięci.', 'Jedyny most do symulacji po stronie TS.'],
   ['game/game.ts', 'Główna pętla: zegar 60 Hz, odczyt wejść, krok symulacji lub netplay, raportowanie.', 'Wszystko, co dzieje się podczas walki.'],
   ['game/draw.ts', 'Scena Pixi budowana raz i jedno rysowanie na wyświetlaną klatkę: tło, sprite\'y, pociski, boxy, błysk supera.', 'Widok tylko czyta snapshot.'],
   ['game/hud.ts', 'Teksty HUD z liczb: życie, meter, timer, rundy, statystyki debug.', 'Oddzielone od rysowania, łatwe do testów.'],
   ['game/sound.ts', 'Mapa flaga zdarzenia → dźwięk.', 'Dźwięki meczu tylko z potwierdzonych klatek.'],
   ['game/clock.ts', 'Akumulator stałego kroku.', 'Gra działa w 60 Hz niezależnie od monitora.'],
   ['game/input.ts', 'Klawiatura i gamepad → bitfield, rozwiązanie SOCD, przypisania z opcji.', 'Ustawienia gracza rozwiązują się tutaj.'],
   ['game/sprites.ts', 'Czyta eksport Aseprite i wybiera klatkę animacji na podstawie snapshotu.', 'Animacja wynika ze stanu.'],
   ['game/events.ts', 'Odpala efekty tylko dla zdarzeń z potwierdzonych klatek.', 'Brak wielokrotnych dźwięków przy rollbacku.'],
   ['game/lab.ts, dummy.ts', 'Trening: frame advantage, wyświetlanie wejść, manekin z pięcioma zachowaniami (klawisze 0–5). Bez nagrywania (D125).', 'Nauka i testowanie frame data.'],
   ['game/bot.ts', 'Deterministyczne źródło wejść z ziarnem.', 'Pomiary rollbacku wymagają zmiennych wejść.'],
   ['game/log.ts', 'Zapis logu wejść w formacie replaylog.', 'Każda sesja daje log regresyjny.'],
   ['game/stats.ts', 'Okno próbek czasu (domyślnie 10 min klatek, czyli cała komórka pomiaru; RTT 600 próbek dla synchronizacji czasu) i percentyle.', 'Rozkłady i p99, nigdy sama średnia.'],
   ['game/sweep.ts, Sweep.tsx', 'Pomiar czasu klatki przy wymuszonym rollbacku 0–8 (?sweep).', 'Pomiar M-A do pracy.'],
   ['net/packet.ts', 'Kodowanie i dekodowanie pakietów.', 'Wspólny format sieciowy.'],
   ['net/peer.ts', 'Połączenie WebRTC DataChannel z ręczną sygnalizacją.', 'Transport P2P.'],
   ['net/room.ts', 'Sygnalizacja i relay przez WebSocket, fallback po 5 s. Gość wysyła pick N za swoim answerem, host ogłasza parę w werdykcie (p2p 0,1).', 'Działa też tam, gdzie P2P nie przechodzi.'],
   ['net/netplay.ts', 'Rollback netcode (rozdział 8).', 'Rdzeń gry sieciowej.'],
   ['net/impair.ts', 'Sztuczne opóźnienie, jitter i utrata pakietów z ziarnem.', 'Pomiary w kontrolowanych warunkach.'],
   ['net/NetPanel.tsx', 'Lobby online i macierz pomiarowa M-B jako przyciski.', 'Pomiar M-B jednym kliknięciem.'],
   ['net/account.ts, SignIn.tsx', 'Logowanie i rejestracja, token, profil z historią meczów.', 'Potrzebne tylko do gry online.'],
   ['net/report.ts', 'Wysłanie wyniku meczu, logu i checksumów na serwer.', 'Weryfikacja po stronie serwera.'],
   ], [36, 82, 52])
H2('7.1 Tryb treningowy')
B('Nieskończone zasoby (życie i meter uzupełniane, gdy nikt nie jest w stunie), zegar stoi, nakładka boxów włączona.',
  'lab.ts pokazuje przewagę klatek ostatniej wymiany i historię wejść obu graczy.',
  'Manekin (drugie miejsce): 0 manual (klawiatura), 1 stand, 2 crouch, 3 block, 4 jump, 5 reversal. Zachowanie liczy się z '
  'poprzedniego snapshotu, więc manekin nie ma uprzywilejowanego dostępu do stanu.')
H2('7.2 Testy klienta')
P('Testy (*.test.ts, vitest + jsdom) obejmują format pakietów, netplay, zegar, sprite\'y, opcje, flagi, logi, zdarzenia, SOCD i '
  'bot-vs-bot: dwa klienty z prawdziwymi WASM-ami grają przez symulowaną sieć (100 ms, jitter 15 ms, 5% utraty) i muszą mieć zgodne checksumy.')

# ==================================================================================================
H1('8. Rollback netcode (client/src/net/)')
P('netplay.ts to sterownik rollbacku. Nie zna transportu: dostaje funkcję wysyłania i zdarzenia przyjścia pakietu, a z symulacją '
  'rozmawia przez SimBridge (advance, rewind, checksum, dataVersion).')
T([['Stała', 'Wartość', 'Znaczenie'],
   ['INPUT_DELAY', '2', 'Własne wejście trafia do klatki o 2 dalej: ~33 ms czasu na dotarcie pakietu'],
   ['MAX_ROLLBACK', '8', 'Najgłębsze cofnięcie; starsza pomyłka nie może być poprawiona, więc gra czeka (stall)'],
   ['AHEAD_LIMIT', '2', 'O ile klatek można wyprzedzać drugą stronę, zanim zacznie się synchronizacja czasu'],
   ['SKIP_EVERY', '6', 'Przy wyprzedzaniu pomijana jest co szósta klatka (niewidoczne spowolnienie)'],
   ['CHECKSUM_EVERY', '30', 'Co ile klatek obie strony wymieniają checksum (2 razy na sekundę)'],
   ['TIMELINE', '180', 'Długość paska wizualizacji rollbacku (3 s) w ?debug'],
   ], [32, 16, 122], mono_cols=(0,))
G(D.rollback_timeline(), 'Rys. 9. Przykład rollbacku o głębokości 4.')
H2('8.1 Jeden tick krok po kroku')
B('<b>Strażnik okna</b>: jeśli najstarsze niepotwierdzone wejście zdalne jest starsze niż MAX_ROLLBACK, tick nie symuluje (stall) '
  'i tylko ponownie wysyła ostatnie okno wejść.',
  '<b>Synchronizacja czasu</b>: jeśli ta strona wyprzedza drugą o więcej niż AHEAD_LIMIT (po odjęciu czasu lotu pakietu), co '
  'SKIP_EVERY klatek tick jest pomijany. Płaci tylko strona, która jest z przodu (D85).',
  '<b>Zgodność danych</b>: przy różnym hashu danych postaci gra nie symuluje (dataMismatch).',
  '<b>Własne wejście</b> jest zapisywane dla klatki teraz + INPUT_DELAY i wysyłane razem z ostatnimi klatkami.',
  '<b>Przewidywanie</b>: brakujące wejście zdalne = ostatnie znane. Klatka jest oznaczana jako FRAME_PREDICTED.',
  '<b>Przyjście pakietu</b>: dla każdej nowej klatki, która była przewidziana i różni się od prawdy, zapamiętywana jest '
  'najwcześniejsza pomyłka; przed następną klatką następuje rewind do niej i ponowne przeliczenie (FRAME_CORRECTED).',
  '<b>Rozliczenie</b> (settle): klatki, które są i zasymulowane, i potwierdzone, trafiają do logu w kolejności klatek, a ich '
  'checksumy co 30 klatek są wysyłane i porównywane.')
N('<b>D90</b>: wejście klatki jest ustalane raz, w ticku, który tę klatkę symuluje. Tick, który postanawia nie symulować, wysyła '
  'ponownie zamiast zapisywać. Pierwszy prawdziwy mecz przez dwie przeglądarki rozjechał się właśnie na tym (73 niezgodności w 60 s); '
  'testy w lockstepie nie mogły tego wykryć, bo nigdy nie mają stall ani skip.')
H2('8.2 Statystyki (NetplayStats)')
T([['Licznik', 'Znaczenie', 'Do czego w pracy'],
   ['frames', 'Zasymulowane klatki bez powtórek', 'mianownik częstości'],
   ['rollbacks, depths[1..8]', 'Liczba rollbacków i histogram ich głębokości', 'częstość, rozkład i p99 głębokości (M-B)'],
   ['predicted, mispredicted', 'Klatki na przewidywaniu i ile z nich było błędnych', 'misprediction rate'],
   ['stalls', 'Ticki wstrzymane, bo druga strona była za daleko', 'granica grywalności (M-B)'],
   ['skipped', 'Klatki celowo pominięte przez synchronizację czasu', 'koszt synchronizacji'],
   ['dropped, malformed', 'Poprawki spóźnione poza okno i pakiety nie do odczytania', 'powinno być 0'],
   ['dataMismatch', 'Różne dane postaci u obu stron', 'handshake'],
   ['verified, desyncs, desyncFrame', 'Klatki ze zgodnym checksumem, niezgodne i pierwsza niezgodna', 'dowód braku desync'],
   ['rtt', 'Próbki RTT z pakietów ping', 'oś X wykresów M-B'],
   ['replayByDepth[d]', 'Czas powtórki rozbity na głębokość, która ją spowodowała', 'obserwowana wersja M-A'],
   ], [44, 70, 56], mono_cols=(0,))
H2('8.3 Połączenie')
G(D.connection(), 'Rys. 10. Nawiązanie połączenia: sygnalizacja przez serwer, potem P2P albo relay.')
P('Serwer w trybie pokoju tylko kopiuje bajty między dwoma gniazdami i nie parsuje ruchu (D88). Z bazą danych pokój po kodzie '
  'też wymaga konta (D104). ?ice=off wyłącza ICE, więc przeglądarka naprawdę nie może się połączyć i po 5 s przechodzi na relay; '
  'tak sprawdzono, że fallback działa (1156 klatek przez relay, 0 desync).')
H2('8.4 Sztuczne warunki sieci (impair.ts)')
P('Warstwa między netplay a transportem dodaje opóźnienie (połowa RTT w każdą stronę), jitter i utratę pakietów, wszystko z ziarnem, '
  'więc komórka macierzy jest powtarzalna. Ustawia się ją z URL (?rtt=200&amp;loss=5&amp;jitter=15) albo przyciskami w NetPanel. '
  'Obie strony powinny mieć te same warunki (D81).')

# ==================================================================================================
H1('9. Serwer (server/)')
P('Jeden plik binarny Go na net/http (D93). Baza danych jest opcjonalna: bez DATABASE_URL serwer działa jako pokój i relay (tryby '
  'offline i gra po kodzie pokoju). Z bazą włącza konta, matchmaking, ranking, historię meczów i weryfikację.')
T([['Plik', 'Co robi', 'Dlaczego'],
   ['main.go', 'Flagi -addr i -static, pokoje (/ws?room=KOD), kopiowanie wiadomości między graczami, start reszty usług przy obecnej bazie, serwowanie klienta.', 'Ta sama ścieżka obsługuje sygnalizację WebRTC i relay.'],
   ['queue.go', 'Matchmaking /ws/queue?mode=ranked|casual, dobór po LP i RTT w poszerzających się pasmach.', 'Gra z obcymi bez wymiany kodów.'],
   ['auth.go', 'Rejestracja, logowanie (bcrypt), token JWT (24 h), /api/profile z historią, /api/replay/{id}.', 'Ranking wymaga tożsamości. Token idzie w pierwszej ramce WebSocket, nie w URL.'],
   ['users.go', 'Dostęp do tabeli users bez hasha hasła.', 'Hash nie może trafić do JSON.'],
   ['match.go', 'Wyniki od obu klientów, check 1, ranking, historia, powtórki, unieważnienie.', 'Oba klienty raportują niezależnie.'],
   ['verify.go', 'Dwa workery weryfikacji: check 2 (ponowna symulacja) i check 3.', 'Serwer liczy mecz tym samym kodem.'],
   ['plausibility.go', 'Check 3: czy wejścia wyglądają na ludzkie.', 'Wykrywa boty grające zgodnie z zasadami; tylko flaguje.'],
   ['unilateral.go', 'Rozliczenie meczu zgłoszonego przez jedną stronę po 30 s karencji.', 'Wyjście z gry nie unieważnia przegranej (D52).'],
   ['rating.go', 'Punkty LP i progi rang, liczby całkowite.', 'Ranking musi być identyczny i czytelny.'],
   ['migrate.go', 'Własny runner migracji: numerowane pliki .sql, tabela zastosowanych.', 'Brak frameworka migracji.'],
   ], [26, 86, 58])
H2('9.1 Od końca meczu do rankingu')
G(D.match_flow(), 'Rys. 11. Przepływ wyniku meczu i trzy kontrole anty-cheat.')
T([['Kontrola', 'Co sprawdza', 'Skutek niepowodzenia'],
   ['Check 1: agree()', 'Czy oba przesłane logi wejść są identyczne', 'Mecz unieważniony, oba konta oflagowane'],
   ['Check 2: resimulate()', 'Czy natywna sim z logu daje ten sam wynik, klatkę końca i checksumy co 30 klatek', 'verified = mismatch, LP cofnięte dokładnie o wypłaconą kwotę; wskazuje klatkę manipulacji'],
   ['Check 3: plausibility', 'Mediana reakcji poniżej 12 klatek (min. 10 obserwacji) lub odchylenie poniżej 0,75 klatki', 'Konto flagged = true do przeglądu, nigdy automatyczny ban'],
   ], [34, 76, 60])
P('Casual jest przyjmowany tak, jak go zgłoszono (D19): weryfikacja działa tylko dla ranked. Pomiary (transport, avg_rtt_ms, '
  'rollback_avg) są zapisywane przy każdym meczu, więc każda gra w czasie rozwoju to punkt danych do pracy.')
H2('9.2 Baza danych')
G(D.schema(), 'Rys. 12. Schemat po czterech migracjach.')
T([['Migracja', 'Zawartość'],
   ['001_init.sql', 'users, ratings, matches, match_submissions, verification_jobs; indeksy na meczach gracza, LP i kolejce zadań.'],
   ['002_match_facts_arrive_late.sql', 'Postacie i rng_seed mogą być NULL (fakty przychodzą po meczu; sim używa dziś stałego ziarna).'],
   ['003_record_what_the_ladder_paid.sql', 'p1_lp_change, p2_lp_change: ile LP mecz faktycznie zmienił, żeby cofnięcie było dokładne.'],
   ['004_disconnects.sql', 'ratings.disconnects, unilateral_wins, matches.disconnected: sygnały do przeglądu, nie kary.'],
   ], [58, 112], mono_cols=(0,))
H2('9.3 Endpointy')
C('GET  /ws?room=KOD                  pokój: para graczy, sygnalizacja i relay\n'
  'GET  /ws/queue?mode=ranked|casual  matchmaking (tylko z bazą)\n'
  'POST /api/auth/register            {email, password, displayName} -> {token, user}\n'
  'POST /api/auth/login               {email, password} -> {token, user}\n'
  'GET  /api/profile                  -> {user, ostatnie 20 meczów online}\n'
  'POST /api/match/{id}/result        wynik meczu, log wejść i checksumy (base64, czytane jako []byte)\n'
  'GET  /api/match/{id}/result        stan rozliczenia meczu dla pytającego\n'
  'GET  /api/replay/{id}              log wejść meczu, tylko dla jego dwóch graczy\n'
  'GET  /                             zbudowany klient (gdy podano -static)')
H2('9.4 Matchmaking i ranking')
T([['Czas w kolejce', 'Ranked: różnica LP', 'Casual: różnica LP', 'Maks. ping'],
   ['0 s', '100', '500', '60 ms'], ['15 s', '250', '1500', '100 ms'], ['30 s', '500', 'bez limitu', '150 ms'], ['60 s', 'bez limitu', 'bez limitu', 'bez limitu']],
  [40, 44, 44, 42])
P('Kolejka jest przeglądana co interwał i przy każdym dołączeniu; obowiązuje pasmo dłużej czekającego gracza.')
C('wygrana:  zmiana = clamp(30 + (LP przegranego − LP zwycięzcy) / 40, 10, 50)\n'
  'przegrana: LP − zmiana, ale nigdy poniżej progu obecnej rangi')
T([['Ranga', 'Freshman', 'Sophomore', 'Junior', 'Senior', 'Graduate', 'Master'],
   ['Próg LP', '0', '1000', '2500', '5000', '8000', '12000']], [22, 24.6, 24.6, 24.6, 24.6, 24.6, 24.6])
H2('9.5 Stałe czasowe serwera')
T([['Stała', 'Wartość', 'Znaczenie'],
   ['tokenLife', '24 h', 'Ważność tokenu JWT'],
   ['handshakeTimeout / writeTimeout', '10 s / 5 s', 'WebSocket: czas na pierwszą ramkę, na zapis'],
   ['verifyWorkers / verifyPoll', '2 / 3 s', 'Liczba workerów weryfikacji i odpytywanie kolejki'],
   ['unilateralGrace / Poll', '30 s / 10 s', 'Karencja dla meczu z jednym raportem'],
   ], [52, 28, 90], mono_cols=(0,))

# ==================================================================================================
H1('10. Narzędzia (tools/)')
T([['Narzędzie', 'Co robi', 'Dlaczego'],
   ['tools/replay', 'replay gen N plik: deterministyczny log; replay bot plik: mecz AI kontra AI; replay run plik: checksum każdej klatki; replay dump plik klatka: wszystkie pola stanu.', 'Symulacja natywnie bez przeglądarki.'],
   ['tools/determinism.sh', 'Buduje WASM, puszcza każdy log z testdata/ natywnie i w WASM (Node), porównuje checksumy klatka po klatce, przy rozjeździe pokazuje różnicę stanu.', 'Bramka determinizmu, najważniejszy test projektu.'],
   ['tools/wasm-replay.mjs, wasm-load.mjs', 'Uruchamiają WASM pod Node i wypisują checksumy w formacie replay run.', 'Druga strona porównania.'],
   ['tools/bench.mjs', 'Mierzy przejście granicy, krok i klatkę z rollbackiem 8 w WASM (partie po 500/100, rozgrzewka JIT, percentyle).', 'Regresja wydajności: progi M0 0,5 ms i 4 ms.'],
   ['tools/sprites.py', 'Zastępcze arkusze sprite\'ów, tabela indeks ruchu → tag i tło sceny; nakłada rysunki z art/ tag po tagu; przycina każdy rysunek do jego pikseli i pakuje je w rzędy (D149).', 'Arkusz zawsze pasuje do rostera.'],
   ['tools/sounds.py', 'Syntezuje dźwięki i pętle muzyczne; nagranie z art/sounds/ wygrywa (numpy, lame, espeak-ng).', 'Dźwięk nie blokuje pracy.'],
   ['tools/trailer/', 'run.sh relu|flap: gen skryptuje ruchy postaci przeciw Relu i sprawdza każde trafienie natywnie, capture.mjs gra ten log w prawdziwym kliencie (headless Chrome, sztuczny zegar, zrzut co klatkę symulacji), music.py (Relu) i phonk.py (Flap, brazylijski phonk na brzmieniach układu z automatu) syntezują muzykę, build.py tnie całość z dźwiękami gry, u Flapa każde cięcie w takcie; wynik docs/relu-trailer.mp4 i docs/flap-trailer.mp4.', 'Zwiastuny na prezentację, odtwarzalne po każdej zmianie grafiki.'],
   ['tools/dev.sh', 'Dzieli kartę kitty: Postgres z compose, pnpm dev, go run ./server, lazydocker.', 'Jedno polecenie na pętlę deweloperską.'],
   ], [34, 90, 46])
T([['Log w testdata/', 'Skąd', 'Co pokrywa'],
   ['m0-10k.inputs', 'replay gen 10000', '10 000 klatek szumu wejść'],
   ['botmatch.inputs', 'replay bot', 'Pełny mecz AI kontra AI: rundy, KO, koniec meczu'],
   ['playtest.inputs, playtest-m1.inputs', 'zapisane sesje', 'Prawdziwa gra człowieka'],
   ['relu-combo.inputs', 'praktyczne combo Relu', '11 trafień, 3660: flicker, super, Spark, kucany HP, Blitz'],
   ['relu-combo-hard.inputs', 'trudne combo Relu', '13 trafień, 4085: HK z wyskoku, kucany HP, super, dash, HP, HK, LP, Blitz'],
   ], [52, 36, 82], mono_cols=(0,))
P('Zmiana czegokolwiek w data/ zmienia Version(), więc oba generowane logi trzeba wtedy wygenerować ponownie (rozdział 15).')

# ==================================================================================================
H1('11. Testy i CI')
G(D.ci(), 'Rys. 13. Workflow CI i bramka determinizmu.')
B('<b>Test poprawności rollbacku:</b> 100 klatek, zapis checksumu, potem te same wejścia z wymuszonymi rollbackami o głębokości 1–8 '
  'w 20 losowych (z ziarnem) klatkach. Końcowy checksum musi być identyczny. Od razu wykrywa stan trzymany poza GameState.',
  '<b>Testy jednostkowe</b> tam, gdzie poprawność to wzór: fixed-point, kolejność skalowania obrażeń, każdy motion (DP przed QCF, '
  'super przed DP), każda kombinacja SOCD, krawędzie przecięć boxów, progi LP.',
  '<b>Testy mechanik:</b> EX i super (koszt, priorytet, spadanie do specjala), super freeze, zderzenia i lot pocisków, rzuty, powalenia, '
  'juggle, rundy, trening, AI (powtarzalność i cofanie decyzji).',
  '<b>Testy na prawdziwym rosterze</b> (data/data_test.go): każdy target combo się łączy, każdy ruch wielotrafieniowy trafia wszystkimi '
  'trafieniami, każdy drugi etap wychodzi po chybieniu.',
  '<b>Serwer z bazą</b>: migracje, rejestracja, kolejka, wynik ranked, niezgodność, weryfikacja, mecz jednostronny, podmieniony checksum, '
  'makro (check 3). Uruchamiają się z TEST_DATABASE_URL (w CI ustawiony).')
def count(pattern, glob):
    return sum(len(re.findall(pattern, f.read_text(), re.M)) for f in REPO.glob(glob))
GO_T, GO_B = r'^func Test\w+\(t ', r'^func Benchmark'
T([['Obszar', 'Testy', 'Gdzie'],
   ['Symulacja', f"{count(GO_T, 'sim/*_test.go')} + {count(GO_B, 'sim/*_test.go')} benchmarki", 'sim/*_test.go'],
   ['Log wejść', str(count(GO_T, 'sim/replaylog/*_test.go')), 'sim/replaylog/'],
   ['Prawdziwy roster', str(count(GO_T, 'data/*_test.go')), 'data/data_test.go'],
   ['Serwer', f"{count(GO_T, 'server/*_test.go')} (część wymaga Postgresa)", 'server/*_test.go'],
   ['Narzędzia', str(count(GO_T, 'tools/**/*_test.go')), 'tools/replay/'],
   ['Klient', f"{count(r'^\s*(?:test|it)\(', 'client/src/**/*.test.ts')} (vitest)", 'client/src/**/*.test.ts'],
   ], [40, 60, 70])

# ==================================================================================================
H1('12. Pomiary')
P('Wyniki to rozdział, który zmienia sprawozdanie z implementacji w ewaluację. Metoda jest ustalona przed liczbami. <b>Pomiary do '
  'pracy wykonuje się na przepisanym repozytorium</b>; liczby poniżej pochodzą z implementacji referencyjnej (M0) i są punktem odniesienia.')
H2('12.1 Wyniki M0 (zmierzone)')
T([['Kryterium', 'Próg', 'Zmierzono', 'Wynik'],
   ['Krok symulacji w WASM', '&lt; 0,5 ms', 'p99 0,023 ms', 'PASS (~22× zapasu)'],
   ['Rollback 8 klatek', '&lt; 4 ms', 'p99 0,540 ms', 'PASS (~7×, 3,2% budżetu klatki)'],
   ['Checksumy natywnie vs WASM', 'identyczne, 10 000 klatek', '10 001 identycznych', 'PASS'],
   ['P2P między dwoma komputerami', 'łączy, RTT zmierzone', 'zmierzone między dwiema przeglądarkami', 'otwarte: potrzebny drugi komputer'],
   ['60 fps przy ciągłym rollbacku', 'stałe 60 fps', 'p50 16,7 ms, p99 16,8 ms', 'PASS'],
   ], [44, 34, 46, 46])
P('Maszyna: AMD Ryzen 7 5800H, 32 GB, Linux, Go 1.26.5, Node 26, Firefox 153. Laptop nie jest środowiskiem kontrolowanym; w M5 pomiary '
  'trzeba powtórzyć, ale zapas jest tak duży, że wniosek od tego nie zależy.')
G(D.bar_chart('tools/bench.mjs, Node + V8 [ms]', ['przejście granicy (noop)', 'krok symulacji', 'klatka + rollback 8'],
              [[0.0119, 0.0123, 0.1188], [0.0257, 0.0227, 0.5398]], ['p50', 'p99'], 0, 0.6, 0.1, height=160, fmt='%.3f'),
  'Rys. 14. 200 próbek, każda to partia 500 wywołań (100 dla rollbacku) podzielona przez liczność; JIT rozgrzany 5 partiami. '
  'Przejście granicy kosztuje tyle co cały krok sim, więc koszt rollbacku rośnie z liczbą przejść.')
H3('Pod prawdziwym rollbackiem (dwie przeglądarki, warstwa impair, boty z ziarnem, 30 s na komórkę)')
T([['RTT', 'utrata', 'RTT p50/p99', 'rollback', 'głęb. p99', 'mispred.', 'stall', 'skip', 'klatka p50/p99', 'checksumy'],
   ['0', '0%', '8 / 11', '0,0%', '0', '0,0%', '0', '0', '16,7 / 16,8', '112 / 0'],
   ['0', '2%', '8 / 45', '0,0%', '0', '0,0%', '0', '0', '16,7 / 16,8', '104 / 0'],
   ['50', '0%', '58 / 79', '6,1%', '3', '6,5%', '0', '3', '16,7 / 16,8', '64 / 0'],
   ['50', '2%', '65 / 94', '6,4%', '2', '6,7%', '0', '2', '16,7 / 16,8', '107 / 0'],
   ['100', '0%', '112 / 162', '13,9%', '3', '15,3%', '0', '2', '16,7 / 16,8', '108 / 0'],
   ['100', '5%', '110 / 143', '14,1%', '3', '16,0%', '0', '34', '16,7 / 16,8', '106 / 0'],
   ['200', '2%', '212 / 284', '13,6%', '7', '15,3%', '0', '17', '16,7 / 16,8', '101 / 0'],
   ['200', '5%', '224 / 242', '13,7%', '7', '15,4%', '0', '14', '16,7 / 16,8', '100 / 0'],
   ], [10, 12, 20, 16, 15, 16, 11, 11, 22, 18], font=7.3)
a = D.line_chart('Głębokość rollbacku p99 vs RTT', [[(0, 0), (50, 3), (100, 3), (200, 7)], [(0, 0), (50, 2), (100, 3), (200, 7)]],
                 ['utrata 0–2%', 'utrata 2–5%'], 'zadane RTT [ms]', 'klatki', 200, 8, 2, hline=8, hlabel='MAX_ROLLBACK = 8')
b = D.line_chart('Częstość rollbacku i pomyłek vs RTT', [[(0, 0), (50, 6.1), (100, 13.9), (200, 13.6)], [(0, 0), (50, 6.5), (100, 15.3), (200, 15.3)]],
                 ['rollback', 'mispredykcja'], 'zadane RTT [ms]', '% klatek', 200, 20, 5)
G(D.side_by_side(a, b), 'Rys. 15. Dane M0 z sieci sztucznej. Głębokość rośnie z RTT; przy 200 ms dochodzi do 7 z 8 klatek okna. '
  'To jest granica parametrów, a nie niespodzianka. Zero stalli i zero niezgodnych checksumów w ~800 porównaniach.')
H2('12.2 Plan pomiarów do pracy')
T([['Pomiar', 'Teza', 'Jak', 'Wynik'],
   ['M-A: czas klatki vs głębokość rollbacku', 'Architektura mieści się w budżecie czasu rzeczywistego', '?sweep w zbudowanym kliencie, karta na pierwszym planie; wymuszone głębokości 0–8 na wejściach z ziarnem (D101)', 'Tabela p25/p50/p75/p99/max na głębokość, wykres pudełkowy z linią 16,6 ms, CSV z przeglądarką i liczbą prób'],
   ['M-B: częstość i głębokość rollbacku vs RTT', 'Netcode zachowuje się zgodnie z projektem', 'Flagi ?rtt, ?loss, ?jitter albo NetPanel: 0/50/100/150/200 ms × 0/2/5% utraty, dwa okna widoczne', 'Macierz, wykres głębokości od RTT; RTT, przy którym zaczynają się stalle = zakres grywalności'],
   ['M-C: opóźnienie od wciśnięcia do obrazu', 'Gra online jest tak responsywna jak offline (teza główna)', 'Kamera 240 fps (4,17 ms na klatkę), ≥30 prób na warunek: offline, P2P niskie RTT, P2P ~100 ms, relay', 'Mediana i rozrzut; oczekiwana różnica offline vs online ≈ 2 klatki (33 ms)'],
   ['Sesja na dwóch komputerach', 'P2P przez prawdziwą sieć', 'Serwer z jednego portu przez tunel, ?room=KOD&amp;bot na obu', 'RTT p50/p99 z HUD; zamyka ostatnie kryterium M0'],
   ], [32, 36, 56, 46])
H2('12.3 Pułapki i zasady raportowania')
B('<b>Karta w tle to nie pomiar.</b> Chrome dławi requestAnimationFrame w niewidocznej karcie do ~10 fps. Obie strony uruchamia się w '
  '<b>osobnych, widocznych oknach</b>, nigdy jako dwie karty jednego okna. Komórka z klatką ~100 ms p50 albo rosnącymi stallami przy '
  'czystym łączu jest do powtórki.',
  'Zawsze rozkład, nigdy sama średnia. Podawać sprzęt, wersję przeglądarki, częstotliwość odświeżania i liczbę prób.',
  'Raportować porażki i wartości odstające zamiast je cicho odrzucać. Każdy wykres podaje metodę w podpisie.',
  'Bazą porównania jest własna gra offline tego projektu, nie opublikowane liczby Street Fightera 6 (inny sprzęt i metoda).',
  'Bot musi naciskać przyciski: nieruchomy drążek nigdy nie daje błędnego przewidywania, więc pomiar bez wejść mierzy koszt, którego gra nie płaci (D90).')


# ==================================================================================================
# Line counts for the port guide and the repository overview, read from the tree on every build.
def nlines(path):
    return len((REPO / path).read_text().splitlines())


def line_of(path, pattern, start=1):
    """1-based number of the first line from `start` matching pattern, so split points follow the code."""
    for i, l in enumerate((REPO / path).read_text().splitlines(), 1):
        if i >= start and re.search(pattern, l):
            return i
    raise SystemExit(f'{path}: no line matches {pattern}')


def num(n, step=1):
    """Rounded to step, with a space between thousands as Polish writes it."""
    return f'{round(n / step) * step:,}'.replace(',', ' ')


def hours(x):
    return f'{x:g}'.replace('.', ',')


def linii(n):
    """Polish plural of "linia" for n."""
    return 'linia' if n == 1 else 'linie' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'linii'


PROJ_SPLIT = line_of('sim/projectile.go', r'^}$', line_of('sim/projectile.go', r'^type Projectile struct'))
INPUT_SPLIT = line_of('sim/input.go', r'^const InputHistory')
STATE_SPLIT = line_of('sim/state.go', r'^func \(s \*GameState\) Advance\(') - 1

PORT = [
    ('1', [('go.mod', None, None, ''), ('sim/fix.go', None, None, ''), ('sim/rand.go', None, None, ''), ('sim/checksum.go', None, None, ''),
           ('sim/projectile.go', 1, PROJ_SPLIT, 'tylko struktura'), ('sim/input.go', 1, INPUT_SPLIT, 'tylko InputHistory'), ('sim/state.go', 1, STATE_SPLIT, 'Advance jako namiastka')]),
    ('2', [('sim/input.go', None, None, '')]),
    ('3', [('sim/character.go', None, None, ''), ('sim/resource.go', None, None, ''), ('sim/damage.go', None, None, ''),
           ('sim/events.go', None, None, ''), ('sim/fighter.go', None, None, ''), ('sim/knockback.go', None, None, ''),
           ('sim/throw.go', None, None, ''), ('sim/projectile.go', PROJ_SPLIT + 1, None, ''), ('sim/round.go', None, None, ''),
           ('sim/state.go', STATE_SPLIT + 1, None, 'bez gałęzi AI'), ('data/data.go', None, None, '')]),
    ('4', [('sim/rollback.go', None, None, ''), ('sim/dump.go', None, None, ''), ('sim/replaylog/log.go', None, None, ''),
           ('tools/replay/main.go', None, None, 'bez bot'), ('.github/workflows/ci.yml', None, None, 'rośnie z etapami')]),
    ('5', [('sim/snapshot.go', None, None, ''), ('sim/wasm/main.go', None, None, ''), ('tools/wasm-load.mjs', None, None, ''),
           ('tools/wasm-replay.mjs', None, None, ''), ('tools/determinism.sh', None, None, ''), ('tools/bench.mjs', None, None, ''),
           ('client/package.json', None, None, ''), ('client/tsconfig.json', None, None, ''), ('client/tsconfig.app.json', None, None, ''),
           ('client/tsconfig.node.json', None, None, ''), ('client/index.html', None, None, ''), ('client/vite.config.ts', None, None, ''),
           ('client/.oxlintrc.json', None, None, ''), ('client/tests/setup.ts', None, None, ''),
           ('client/src/flags.ts', None, None, ''), ('client/src/setup.ts', None, None, ''), ('client/src/main.tsx', None, None, ''),
           ('client/src/sim/wasm.ts', None, None, ''), ('client/src/game/clock.ts', None, None, ''), ('client/src/game/input.ts', None, None, ''),
           ('client/src/game/events.ts', None, None, ''), ('client/src/audio.ts', None, None, ''), ('client/src/game/sound.ts', None, None, ''),
           ('client/src/game/sprites.ts', None, None, ''), ('client/src/game/draw.ts', None, None, ''), ('client/src/game/hud.ts', None, None, ''),
           ('client/src/game/game.ts', None, None, 'w częściach: 5, 6, 8, 9')]),
    ('6', [('client/src/net/packet.ts', None, None, ''), ('client/src/net/impair.ts', None, None, ''), ('client/src/game/stats.ts', None, None, ''),
           ('client/src/game/bot.ts', None, None, ''), ('client/src/game/log.ts', None, None, ''), ('client/src/net/netplay.ts', None, None, ''),
           ('client/src/net/peer.ts', None, None, ''), ('client/src/net/room.ts', None, None, ''), ('server/main.go', None, None, '')]),
    ('7', [('client/src/game/sweep.ts', None, None, ''), ('client/src/game/Sweep.tsx', None, None, '')]),
    ('8', [('sim/ai.go', None, None, ''), ('client/src/game/dummy.ts', None, None, ''), ('client/src/game/lab.ts', None, None, ''),
           ('client/src/options.ts', None, None, ''), ('client/src/Options.tsx', None, None, ''), ('client/src/arcade.ts', None, None, ''),
           ('client/src/Menu.tsx', None, None, ''), ('client/src/App.tsx', None, None, 'bez NetPanel')]),
    ('9', [('server/migrate.go', None, None, ''), *[(str(p.relative_to(REPO)), None, None, '') for p in sorted((REPO / 'server/migrations').glob('*.sql'))],
           ('server/users.go', None, None, ''), ('server/auth.go', None, None, ''), ('server/rating.go', None, None, ''),
           ('server/queue.go', None, None, ''), ('server/match.go', None, None, ''), ('server/verify.go', None, None, ''),
           ('server/unilateral.go', None, None, ''), ('client/src/net/account.ts', None, None, 'token() już w etapie 6'),
           ('client/src/net/report.ts', None, None, ''), ('client/src/net/SignIn.tsx', None, None, ''),
           ('client/src/net/NetPanel.tsx', None, None, ''), ('server/plausibility.go', None, None, 'ostatni')]),
]
GO_DECL = re.compile(r'^(?:func (?:\([^)]*\) )?(\w+)|type (\w+)|const (\w+)|var (\w+))', re.M)
TS_DECL = re.compile(r'^(?:export )?(?:default )?(?:async )?(?:function\*? (\w+)|(?:const|let) (\w+)\s*[:=]|(?:interface|type|class|enum) (\w+))', re.M)


def port_file(path, lo, hi):
    lines = (REPO / path).read_text().splitlines()
    part = '\n'.join(lines[(lo or 1) - 1:hi])
    if path.endswith('.go'):
        decls = [d for d in (next(g for g in m if g) for m in GO_DECL.findall(part)) if d != '_']
        deps = sorted(set(re.findall(r'"universus/([\w/]+)"', part)))
    elif re.search(r'\.(ts|tsx|mjs)$', path):
        decls = [next(g for g in m if g) for m in TS_DECL.findall(part)]
        deps = sorted({Path(d).name for d in re.findall(r"""from ['"](\.{1,2}/[^'"]+)['"]""", part)})
    else:
        decls, deps = [], []
    return len(part.splitlines()), decls, deps


GATE_GO = [
    ('1', ['TestFromIntToInt', 'TestToIntFloorsNegatives', 'TestMul', 'TestMulCommutes', 'TestDiv', 'TestDivThenToIntFloors', 'TestMulDivRoundTrip',
           'TestAbs', 'TestMulHoldsFullInt32Range', 'TestFixDecodesDocumentedConstants'], 'arytmetyka 16.16: konwersje, zaokrąglanie w dół ujemnych, Mul i Div przez int64, pełny zakres int32, stałe z JSON'),
    ('1', ['TestFNV1aMatchesKnownVectors'], 'FNV-1a daje znane wartości wektorów testowych'),
    ('1', ['TestSaveLoadReplayReproducesChecksum'], 'kopia stanu i powtórka od niej dają ten sam checksum'),
    ('1', ['TestGameStateIsFlatAndFixedSize'], 'w stanie nie ma wskaźników, slice\'ów ani map, rozmiar jest stały'),
    ('1', ['TestGameStateHasNoImplicitPadding'], 'refleksją: brak niejawnego paddingu i floatów ukrytych za aliasem typu'),
    ('2', ['TestMotionsAreRecognised'], 'każdy motion z tabeli jest rozpoznawany'),
    ('2', ['TestDPBeatsQCF'], 'DP ma pierwszeństwo przed QCF'),
    ('2', ['TestSuperMotionBeatsDP'], '236236 jest skanowane przed DP'),
    ('2', ['TestInputHistoryRollsBack'], 'historia wejść jest w stanie i cofa się razem z nim'),
    ('3', ['TestScalingFollowsTheTable', 'TestMinimumDamageHoldsUnderTheScaling', 'TestCounterBonusIsAppliedAfterTheFloor'], 'kolejność obrażeń: skalowanie, minimum, counter po minimum'),
    ('3', ['TestBoxOverlapEdges'], 'przypadki brzegowe nakładania się prostokątów'),
    ('3', ['TestBoxMirrorsWithFacing'], 'box odbija się zgodnie z kierunkiem postaci'),
    ('3', ['TestTradeDoesNotDependOnPlayerOrder'], 'wymiana ciosów daje ten sam wynik niezależnie od kolejności graczy'),
    ('3', ['TestEqualFireballsCancel'], 'pociski o równej wytrzymałości się znoszą (D130)'),
    ('3', ['TestALobbedProjectileArcsIntoTheFloor'], 'pocisk z grawitacją leci łukiem i znika na podłodze (D131)'),
    ('3', ['TestEmbeddedRosterLoads'], 'wbudowany roster się ładuje'),
    ('3', ['TestCoupledJumpConstantsAreChecked'], 'loader sprawdza powiązane stałe skoku (D69)'),
    ('3', ['TestUnknownKeyIsRefused'], 'nieznany klucz w JSON jest odrzucany'),
    ('3', ['TestEveryPairingCanJumpOver'], 'skok w przód z bliska przelatuje nad przeciwnikiem w każdej parze postaci (D145)'),
    ('4', ['TestRollbackReplayMatchesStraightRun'], 'test poprawności rollbacku: głębokości 1–8 dają ten sam checksum co bieg prosty'),
    ('4', ['TestAdjustReplaysTheCorrectedInput', 'TestAdjustRejectsOutsideTheWindow'], 'korekta wejścia w oknie jest odtwarzana, poza oknem odrzucana'),
    ('4', ['BenchmarkAdvance', 'BenchmarkAdvanceWithRollback8'], 'koszt kroku i klatki z rollbackiem 8 (natywnie)'),
    ('4', ['TestReplayingAFrameDoesNotRepeatItsEvents'], 'powtórzenie klatki w rollbacku nie odpala zdarzeń drugi raz'),
    ('4', ['TestTheByteLayoutIsTheDocumentedOne'], 'nagłówek logu ma dokładnie udokumentowany układ bajtów'),
    ('5', ['TestSnapshotLayout'], 'offsety RenderSnapshot zgodne z dokumentacją'),
    ('6', ['TestPairAndForward'], 'serwer łączy dwóch w pokoju i przekazuje bajty'),
    ('8', ['TestAnAIMatchIsReproducible'], 'mecz z AI jest powtarzalny'),
    ('8', ['TestAIDecisionsRollBack'], 'decyzje AI są w stanie i cofają się z nim'),
    ('9', ['TestMigrationsApplyAndAreNotAppliedTwice'], 'migracje stosują się raz'),
    ('9', ['TestRegisterThenLogIn'], 'rejestracja i logowanie'),
    ('9', ['TestTwoInAQueueArePairedAtOnce'], 'dwóch w kolejce dostaje mecz od razu'),
    ('9', ['TestARankedResultMovesBothRatings'], 'wynik ranked zmienia LP obu graczy'),
    ('9', ['TestADisagreementVoidsTheMatchAndFlagsBoth'], 'niezgodne raporty unieważniają mecz i flagują obu'),
    ('9', ['TestAnHonestMatchSurvivesVerification'], 'uczciwy mecz przechodzi ponowną symulację'),
    ('9', ['TestAMatchThatFailsResimulationIsReversed'], 'mecz, który nie przechodzi symulacji, zostaje cofnięty'),
    ('9', ['TestALoneSubmissionWaitsBeforeItCounts'], 'pojedynczy raport czeka na karencję'),
    ('9', ['TestATamperedChecksumIsCaughtAtTheFrameItHappened'], 'podmieniony checksum wykryty w klatce, w której go zmieniono'),
    ('9', ['TestHistoryAndReplaysBelongToThePlayers'], 'historia i powtórki widoczne tylko dla graczy meczu (D129)'),
    ('9', ['TestAMacroIsCaught'], 'check 3: makro wykryte (tylko z plausibility.go)'),
]
GATE_TS = [
    ('5', 'client/src/game/input.test.ts', ['SOCD'], 'SOCD: lewo+prawo = neutral, góra wygrywa, wszystkie kombinacje, także między urządzeniami'),
    ('5', 'client/src/game/events.test.ts', ['a predicted frame fires only once'], 'przewidziana klatka odpala efekt dopiero po potwierdzeniu, raz'),
    ('6', 'client/src/net/packet.test.ts', None, 'kodowanie i dekodowanie pakietów'),
    ('6', 'client/src/net/impair.test.ts', None, 'opóźnienie, jitter i utrata z ziarnem'),
    ('6', 'client/src/net/botmatch.test.ts', None, 'dwa boty, dwa prawdziwe WASM, zła sieć, brak desyncu'),
    ('6', 'client/src/net/netplay.test.ts', ['a wrong prediction rolls back once', 'stalls rather than outrunning', 'two ends running the same inputs',
                                              'one bad frame on one end', 'a checksum for an unsettled frame', 'checkpoints go out only'],
     'rollback po błędnej predykcji, stall zamiast wyjścia poza okno, wymiana checksumów'),
    ('7', 'client/src/game/sweep.test.ts', None, 'harness M-A'),
    ('8', 'client/src/options.test.ts', None, 'opcje i klawisze'),
]


def go_test_lines(name):
    for f in list(REPO.glob('sim/**/*_test.go')) + list(REPO.glob('data/*_test.go')) + list(REPO.glob('server/*_test.go')):
        lines = f.read_text().splitlines()
        for i, l in enumerate(lines):
            if l.startswith(f'func {name}('):
                j = next(k for k in range(i, len(lines)) if lines[k] == '}')
                return str(f.relative_to(REPO)), j - i + 1
    return '<b>BRAK</b>', 0

TEST_START = re.compile(r"^(\s*)(?:test|it)\(['\"`](.+?)['\"`],")


def ts_test_lines(path, titles):
    """A whole gate file, or only the named tests in it, each from its test( line to its closing }) line."""
    lines = (REPO / path).read_text().splitlines()
    if titles is None:
        return len(lines)
    n = 0
    for i, l in enumerate(lines):
        m = TEST_START.match(l)
        if m and any(m.group(2).startswith(x) or x in m.group(2) for x in titles):
            n += next(k for k in range(i, len(lines)) if lines[k] == m.group(1) + '})') - i + 1
    return n


# The stage-5 App.tsx that runs a match from the URL until the menu replaces it in stage 8.
TEMP_APP = 25
RATE = 80  # lines an hour, read and understood, tests included
stage_code = {s: sum(port_file(p, lo, hi)[0] for p, lo, hi, _ in files) for s, files in PORT}
stage_code['5'] += TEMP_APP
stage_tests = dict.fromkeys(stage_code, 0)
for st, names, _ in GATE_GO:
    stage_tests[st] += sum(go_test_lines(n)[1] for n in names)
stage_tests['3'] += nlines('sim/main_test.go')
for st, path, titles, _ in GATE_TS:
    stage_tests[st] += ts_test_lines(path, titles)
stage_hours = {st: round((stage_code[st] + stage_tests[st]) / RATE * 2) / 2 for st in stage_code}
code_total, gate_total = sum(stage_code.values()), sum(stage_tests.values())
part = {'sim': 0, 'server': 0, 'client': TEMP_APP}
for _, files in PORT:
    for path, lo, hi, _ in files:
        where = 'sim' if path.startswith(('sim/', 'data/', 'go.mod')) else 'server' if path.startswith('server/') else 'client'
        part[where] += port_file(path, lo, hi)[0]
all_tests = sum(len(f.read_text().splitlines()) for g in ('sim/**/*_test.go', 'data/*_test.go', 'server/*_test.go', 'tools/**/*_test.go',
                                                          'client/src/**/*.test.ts', 'client/src/**/*.test.tsx') for f in REPO.glob(g))


# ==================================================================================================
H1('13. Przewodnik przepisywania')
P('Bronione repozytorium (~/Dev/universus) powstaje przez ręczne przepisanie tego kodu w dziewięciu etapach. Do przepisania jest około '
  f'<b>{num(code_total, 100)} linii</b> (sim i dane ~{num(part["sim"], 100)}, serwer ~{num(part["server"], 100)}, klient i narzędzia '
  f'~{num(part["client"], 100)}) i do tego ~{num(gate_total, 100)} linii testów bramkowych. '
  'Resztę się kopiuje albo zostaje w referencji. Ten rozdział zbiera wszystko, czego przepisywanie wymaga: przygotowanie, rutynę, '
  'kontrakty, których nie wolno zmienić, każdy etap z pułapkami i poleceniami weryfikacji, pomiary, kalendarz, drabinę cięć, dziennik '
  'postępu, rozwiązywanie problemów i listę kontrolną przed oddaniem. Dodatek C to mapa plików z deklaracjami w kolejności, a dodatek D '
  'to katalog testów bramkowych. Oba są generowane z kodu przy każdym budowaniu tego dokumentu.')
N('<b>Zmiana z 6 XII 2026:</b> harness i pomiary są teraz etapem 7, przed AI, menu i backendem. Do M-A, M-B, M-C i sesji na dwóch '
  'komputerach wystarczą etapy 1–6, a pomiary odłożone na sam koniec to główne ryzyko projektu (R3). Kolejność: etapy 1–6, '
  'potem <b>pomiary</b>, potem AI i menu, na końcu backend.')

H2('13.1 Etap 0: przygotowanie repozytorium (pół dnia)')
B('Narzędzia: Go 1.26, Node 24 z pnpm 11, Python 3 z Pillow (tools/sprites.py), Docker (Postgres potrzebny dopiero w etapie 9) i Chrome. '
  'Headless Chrome renderuje płótno Pixi na czarno, więc widok sprawdza się w zwykłej przeglądarce.',
  'Repozytorium ~/Dev/universus to jeden moduł Go o nazwie universus, z takim samym układem katalogów jak w referencji: sim/, data/, '
  'server/, client/, tools/, testdata/, art/. Plików CLAUDE.md i docs/ z referencji się nie kopiuje.',
  'Wszystko, czego się nie przepisuje, kopiuje się jednym poleceniem, a potem robi pierwszy commit. Katalog data/ musi być '
  '<b>identyczny bajt w bajt</b>: Version() liczy hash z surowych bajtów, więc jeden zmieniony bajt psuje i diff z referencją, '
  'i handshake online.',
  'Jeśli repozytorium ma być na GitHubie, CI (13.12) rusza od etapu 1. Bez GitHuba te same kroki uruchamia się ręcznie przed każdym commitem.')
C('R=~/Dev/universus-ai; P=~/Dev/universus\nmkdir -p $P/data $P/tools $P/client\ncp -r $R/data/characters $R/data/balance.json $P/data/\ncp -r $R/testdata $R/art $P/\ncp -r $R/client/public $P/client/\ncp $R/tools/sprites.py $R/tools/sounds.py $R/tools/dev.sh $P/tools/\ncp $R/Dockerfile $R/.dockerignore $R/compose.yaml $R/.gitignore $P/\ncd $P && git init && git add -A\ngit commit -m "copied data, corpus, assets and deployment files"\n# data/ identyczne z referencją (brak wyjścia = OK):\ndiff -r $R/data/characters data/characters && cmp $R/data/balance.json data/balance.json')
B('Najpierw przeczytać cały plik referencji, potem przepisać go ze zrozumienia, bez wklejania. Komentarze pisać własne, bo '
  'komentarze w referencji napisało AI.',
  'Można przepisać wersję prostszą od referencji, o ile bramka etapu i diff z referencją nadal przechodzą. Zachowania zmieniać nie wolno, '
  'a kontraktów z 13.4 nie wolno ruszać w ogóle. Nazwy nieeksportowanych funkcji i zmiennych lokalnych są dowolne.',
  'Po każdym pliku uruchomić go build ./... &amp;&amp; go vet ./..., a w client/ pnpm exec tsc -b. Pliki są podane w kolejności '
  'zależności (dodatek C pokazuje importy), więc każdy kompiluje się z tymi, które są nad nim.',
  'Test bramkowy przepisuje się razem z pomocnikami, które wywołuje, a nie cały plik testów. Dodatek D podaje, gdzie każdy test leży i ile ma linii.',
  'Od etapu 4 diff z referencją (13.3) uruchamia się po każdej zmianie w sim.',
  'Każde zaskoczenie i każdy znaleziony błąd zapisuje się z datą w Implementation Log. Z tego dziennika powstaje rozdział 5 pracy (13.14).',
  'Co najmniej jeden commit na etap, z opisami pisanymi samodzielnie. Po etapie wpis w dzienniku postępu (13.10).',
  'Gdy nie wiadomo, dlaczego linia referencji jest taka, a nie inna: rozdziały 4–9 tej dokumentacji, potem Decision Log w vaulcie (D-numer '
  'często stoi w komentarzu albo w opisie commita referencji: git log -S "fragment" w universus-ai).')

H2('13.3 Diff z referencją')
P('Przepisane repozytorium ma data/ skopiowane bajt w bajt, więc Version() się zgadza, a wierna symulacja daje <b>ten sam checksum '
  'w każdej klatce</b> co referencja. Od etapu 4 każda literówka w sim wychodzi po jednym poleceniu:')
C('diff <(cd ~/Dev/universus-ai && go run ./tools/replay run testdata/botmatch.inputs) \\\n'
  '     <(cd ~/Dev/universus    && go run ./tools/replay run testdata/botmatch.inputs)\n'
  '# ta sama para dla testdata/m0-10k.inputs\n\n'
  '# pierwsza różna klatka N -> które pole:\n'
  'diff <(cd ~/Dev/universus-ai && go run ./tools/replay dump testdata/botmatch.inputs N) \\\n'
  '     <(cd ~/Dev/universus    && go run ./tools/replay dump testdata/botmatch.inputs N)')
P('Pierwsza różniąca się linia to klatka, w której przepisany kod się pomylił. Zrzut (dump) wypisuje każde pole stanu w kolejności '
  'deklaracji, więc diff zrzutów wskazuje pole. Wtedy czyta się każdą funkcję, która to pole zapisuje, i porównuje z referencją. '
  'Warto też zrzucić klatkę N−1: jeśli jest zgodna, błąd jest w kodzie, który wykonał się w klatce N. Diff uruchamia się na '
  'botmatch.inputs (przebieg rund, nokauty, koniec meczu) i na m0-10k.inputs (10 000 klatek losowych wejść). To mocniejsza kontrola '
  'niż bramka determinizmu, która porównuje kod tylko z nim samym.')
B('<b>Jeśli błąd jest w referencji</b>, najpierw poprawia się go w universus-ai (z testem i wpisem w Implementation Log), a potem przenosi poprawkę.',
  'Zmiana czegokolwiek w data/ zmienia Version() i wymaga ponownego nagrania korpusu w obu repozytoriach (replay gen 10000 '
  'testdata/m0-10k.inputs, replay bot testdata/botmatch.inputs). Dlatego data/ w porcie się nie edytuje.',
  'Przed etapem 8 brakuje gałęzi AI w Advance. Nie przeszkadza to, bo botmatch.inputs przechowuje zwykłe wejścia, a nie flagę AI.')

H2('13.4 Kontrakty, których nie wolno zmienić')
P('Wszystko poniżej jest czytane przez więcej niż jedną stronę: drugi język, drugi proces, plik na dysku albo checksum. Zmiana któregoś '
  'kontraktu nie wywołuje błędu kompilacji. Wychodzi dopiero jako niezgodny checksum, śmieci w widoku albo odrzucony handshake.')
T([['Kontrakt', 'Gdzie jest zdefiniowany', 'Kto go czyta', 'Co się psuje po zmianie'],
   ['Kolejność, typy i liczba pól GameState, PlayerState, Projectile (same pola 4-bajtowe, 720 B)', 'sim/state.go, sim/projectile.go', 'Checksum, Dump, diff z referencją', 'każdy checksum, choć gra działa tak samo'],
   ['data/*.json bajt w bajt; klucze JSON = nazwy pól struktur (D128); nieznany klucz odrzucany', 'data/', 'data.go, Version(), tools/sprites.py', 'handshake online, diff z referencją, tabela tagów'],
   ['Bitfield wejścia uint16: bit 0 góra, 1 dół, 2 lewo, 3 prawo, 4 LP, 5 MP, 6 HP, 8 LK, 9 MK, 10 HK (7 i 11 wolne)', 'sim/input.go, game/input.ts', 'sim, sieć, log, serwer', 'wszystko naraz'],
   ['RenderSnapshot: 564 B, little-endian (rozdział 5.1)', 'sim/snapshot.go', 'client/src/sim/wasm.ts', 'widok czyta śmieci; TestSnapshotLayout i wasm.test.ts'],
   ['Log wejść: nagłówek 16 B + pary uint16 (rozdział 5.2)', 'sim/replaylog/log.go', 'tools/replay, game/log.ts, server/verify.go', 'korpus się nie wczytuje, weryfikacja odrzuca mecze'],
   ['Pakiet: [uint8 typ][uint32 startFrame][uint8 count][uint16 × count], typy 1 wejścia, 2 checksum, 3 ping, 4 kontrola', 'net/packet.ts', 'netplay.ts po obu stronach', 'gra online'],
   ['Eksporty WASM na globalThis.sim: advance, reset, aiPress, rewind, eventsAt, numCharacters, stageHalfWidth, cameraHalfWidth, limits, characterName, dataVersion, dump, frame, checksum, snapshotPtr, snapshotLen, noop, quit', 'sim/wasm/main.go', 'sim/wasm.ts, tools/wasm-*.mjs, bench.mjs', 'klient i bramka determinizmu'],
   ['Kadencja checksumów: co 30 klatek, mniej niż 32 klatki historii wejść', 'net/netplay.ts', 'server/verify.go, test kadencji', 'weryfikacja i wykrywanie desynców'],
   ['Tag sprite\'a = id ruchu albo nazwa stanu (D113); tabela indeks ruchu → tag w arkuszu; pocisk gra &lt;tag&gt;_shot, a taki, który widać już na rysunku postaci, &lt;tag&gt;_left po wyjściu właściciela z ruchu (D184); po jednorazowym tagu gra w pętli &lt;tag&gt;_loop, jeśli arkusz go ma (D148); idle zaczyna się od &lt;tag&gt;_end poprzedniego stanu (D151), a ruch od &lt;skąd&gt;_to_&lt;ruch&gt; (D187); trafiony w powietrzu gra hitstun_air (D153); blok przyjęty w kucki (Crouched w snapshot) gra blockstun_crouch (D196, D205); knockdown po rzucie gra knockdown_floor (D155); kucanie po kucanym ruchu albo bloku zaczyna się od crouch_loop (D200, D205); ruch, który nie trafił, gra &lt;tag&gt;_whiff, jeśli arkusz go ma (D160)', 'tools/sprites.py (kopiowany)', 'game/sprites.ts', 'zła animacja, bez błędu'],
   ['HTTP: POST /api/auth/register, POST /api/auth/login, GET /api/profile, POST i GET /api/match/{id}/result, GET /api/replay/{id}; WebSocket /ws i /ws/queue', 'server/auth.go, server/main.go', 'net/*.ts, vite.config.ts (proxy)', 'konta, kolejka, wyniki'],
   ['Serwer: flagi -addr (:8080) i -static; zmienne DATABASE_URL, UNIVERSUS_JWT_SECRET, TEST_DATABASE_URL', 'server/main.go, testy', 'Dockerfile, compose.yaml, CI', 'uruchomienie i CI'],
   ['localStorage: universus.options, universus.session', 'options.ts, net/account.ts', 'przeglądarka gracza', 'utrata ustawień i sesji (niegroźne)'],
   ['Parametry URL (rozdział 14.7)', 'client/src/flags.ts', 'pomiary, sesja zdalna, ten dokument', 'polecenia z 13.7 przestają działać'],
   ], [52, 34, 38, 46], font=7.2)

H2('13.5 Etapy w skrócie')
stages = [('1', 'fixed-point, stan, checksum', 340, 'go.mod, fix.go, rand.go, checksum.go, projectile.go 1–' + str(PROJ_SPLIT) + ' (struktura Projectile), stała InputHistory, state.go 1–' + str(STATE_SPLIT) + ' z namiastką Advance. <b>Trzy struktury w całości od razu</b>: układ to checksum', 'cały fix_test.go, TestFNV1aMatchesKnownVectors, TestSaveLoadReplayReproducesChecksum, TestGameStateIsFlatAndFixedSize, TestGameStateHasNoImplicitPadding; CI: vet, zakaz floatów, go test'),
          ('2', 'wejście', 210, 'input.go', 'TestMotionsAreRecognised, TestDPBeatsQCF, TestSuperMotionBeatsDP, TestInputHistoryRollsBack'),
          ('3', 'postać, ruchy, trafienia, rundy', 2410, 'character, resource, damage, events, fighter, knockback, throw, projectile.go ' + f'{PROJ_SPLIT + 1}–{nlines("sim/projectile.go")}' + ' (zderzenia, lot 2D), round, state.go ' + f'{STATE_SPLIT + 1}–{nlines("sim/state.go")}' + ' bez gałęzi AI, data.go', 'main_test.go, testy skalowania, TestBoxOverlapEdges, TestBoxMirrorsWithFacing, TestTradeDoesNotDependOnPlayerOrder, TestEqualFireballsCancel, TestALobbedProjectileArcsIntoTheFloor, TestEmbeddedRosterLoads, TestCoupledJumpConstantsAreChecked, TestUnknownKeyIsRefused, TestEveryPairingCanJumpOver'),
          ('4', 'rollback i replay', 510, 'rollback.go, dump.go, replaylog/log.go, tools/replay (bez bot), ci.yml', 'rollback_test.go, TestReplayingAFrameDoesNotRepeatItsEvents, TestTheByteLayoutIsTheDocumentedOne; <b>diff z referencją pusty</b> dla obu logów'),
          ('5', 'WASM, snapshot, widok', 2300, 'snapshot.go, wasm/main.go, bramka determinizmu, bench, szkielet klienta, main/flags/setup, wasm.ts, clock, input, events, audio, sound, sprites, draw, hud, game.ts (część lokalna), <b>tymczasowy App.tsx</b> (~25 linii: setupFromURL → startGame)', 'TestSnapshotLayout, testy SOCD, events.test.ts, <b>determinism.sh zgodny</b>, dwóch graczy na jednej klawiaturze w przeglądarce (?p1=0&amp;p2=1)'),
          ('6', 'netplay i serwer pokoi', 1600, 'packet, impair, stats, bot, log, netplay, account.ts (tylko token), peer, room, server/main.go, game.ts (część netplay)', 'packet/impair.test.ts, <b>botmatch.test.ts</b>, wybrane netplay.test.ts, TestPairAndForward; test w dwóch widocznych oknach, ?ice=off na jednym'),
          ('7', 'harness, potem pomiary', 285, 'sweep.ts, Sweep.tsx', 'sweep.test.ts, potem <b>M-A, M-B, M-C i sesja na dwóch komputerach</b> (13.7)'),
          ('8', 'AI, trening, menu, opcje', 1650, 'ai.go z gałęzią w Advance i replay bot, lab, dummy, options, Options.tsx, arcade.ts, Menu.tsx, App.tsx (bez NetPanel)', 'TestAnAIMatchIsReproducible, TestAIDecisionsRollBack, options.test.ts, pięć trybów startuje z menu; <b>replay bot daje plik identyczny z botmatch.inputs</b> (cmp)'),
          ('9', 'backend', 2550, 'migrate + migracje, users, auth, rating, queue, match (z historią, D129), verify, unilateral, reszta account, report, SignIn, NetPanel, plausibility (ostatnie)', 'po jednym teście na przepływ: migracje, logowanie, kolejka, ranking, niezgodność, weryfikacja, odrzucenie, jednostronny, checksum, historia; z check 3 TestAMacroIsCaught')]
# The line column is the stage's files as appendix C counts them, plus the temporary App.tsx in stage 5.
stages = [(st, z, stage_code[st], p, g) for st, z, _, p, g in stages]
T([['Etap', 'Zakres', 'Linie', 'Pliki', 'Gotowe, gdy przechodzi']] + [[s, z, f'~{num(n, 10)}', p, g] for s, z, n, p, g in stages],
  [10, 24, 12, 60, 64], font=7.2)
big3 = sum(stage_code[x] for x in '359') / code_total
G(D.bar_chart('Linie do przepisania na etap', [f'etap {s}' for s, *_ in stages], [[n for _, _, n, _, _ in stages]], ['linie'], 0,
              -(-max(stage_code.values()) // 500) * 500, 500, height=150, fmt='%d'),
  f'Rys. 16. Etapy 3, 5 i 9 to {round(big3 * 100)}% pracy. Pomiary wymagają etapów 1–7, czyli '
  f'~{num(sum(stage_code[x] for x in "1234567"), 50)} linii.')

H2('13.6 Każdy etap szczegółowo')
P(f'Dla każdego etapu: cel, szacowany czas przy ~{RATE} przepisanych i zrozumianych liniach na godzinę (z testami), pułapki i polecenia, '
  'które etap zamykają. Pułapki pochodzą z Implementation Log: to błędy, które referencja już raz popełniła, więc przepisanie najłatwiej '
  'je odtworzy. Deklaracje plików w kolejności są w dodatku C.')

H3(f'Etap 1: fixed-point, stan, checksum (~{hours(stage_hours["1"])} h)')
P('<b>Cel:</b> typ Fix, generator losowy, checksum i pełny kształt stanu, zanim cokolwiek go wypełni.')
B('<b>Same pola 4-bajtowe</b> w GameState, PlayerState i Projectile: int32, uint32, Fix i tablice z nich. Bez uint64, bool, int, '
  'uint8. Pole innej szerokości wprowadza padding, a padding to niezainicjowane bajty w checksumie: oba komputery zgodne co do każdego '
  'pola, a checksum inny. Referencja ma 720 B (rozdział 4.2), a unsafe.Sizeof(sim.GameState{}) w porcie musi dać to samo.',
  '<b>Kolejność pól jest formatem.</b> Checksum liczy się z surowej pamięci, więc zamiana dwóch pól zmienia każdy checksum, choć gra '
  'działa identycznie, i diff z referencją przestaje cokolwiek mówić. Przepisywać pola dokładnie w kolejności referencji, razem z '
  'polami, które wypełnią dopiero późniejsze etapy (AI, AIPlan, Freeze, zdarzenia, VY i Hits pocisku).',
  'Mul i Div przez int64. ToInt to przesunięcie arytmetyczne, więc zaokrągla w dół także liczby ujemne (−0,5 → −1). UnmarshalJSON '
  'parsuje liczbę dziesiętną arytmetyką całkowitą, bez ParseFloat (D68).',
  'RNG to xorshift32 ze stanem w GameState.RNG. math/rand odpada: ma globalny stan, wskaźnik i algorytm niezamrożony między wersjami Go.',
  'Checksum to FNV-1a po unsafe.Slice z adresu stanu. Save i load to zwykłe przypisanie struktury (saved := s), bez kodu.',
  'Pakiet sim importuje tylko kilka pakietów biblioteki standardowej (fmt, strings, reflect, math/bits, unsafe). encoding/binary odpada, bo pociąga math i łamie zakaz floatów.',
  'Namiastka Advance tylko zwiększa Frame. Prawdziwa przychodzi w etapie 3, a struktury już się nie zmienią.')
C('go vet ./... && ! grep -rnE \'\\b(float32|float64)\\b|"math"\' ./sim/\nT=\'TestFromIntToInt|TestToIntFloorsNegatives|TestMul|TestDiv|TestAbs|TestFixDecodes\'\nT+=\'|TestFNV1aMatchesKnownVectors|TestSaveLoadReplayReproducesChecksum\'\nT+=\'|TestGameStateIsFlatAndFixedSize|TestGameStateHasNoImplicitPadding\'\ngo test ./sim -run "$T"')
P('<b>Do pracy:</b> dlaczego 16.16 w int32 (rozdział 5.4), dlaczego brak paddingu jest testowany refleksją, a nie stałą rozmiaru.')

H3(f'Etap 2: wejście (~{hours(stage_hours["2"])} h)')
P('<b>Cel:</b> pierścień historii wejść w stanie, krawędzie wciśnięć, bufor i rozpoznawanie motionów.')
B('InputHistory = 32 klatki w pierścieniu w stanie. Od tej liczby zależy kadencja checksumów (30 &lt; 32) w etapie 6.',
  '<b>Tabela motionów jest w kolejności priorytetu i skanuje się wstecz</b>: 236236 przed 623 przed 236. Super idzie przed DP, bo '
  '↓↘→↓↘→ czytane wstecz zawiera DP. DP idzie przed QCF, bo inaczej każdy DP to fireball.',
  'Motion ocenia się w klatce wciśnięcia, nie w klatce, w której ruch wychodzi. Podwójny motion spełnia też pojedynczy w nim zawarty, '
  'więc 236236 z pustym paskiem daje zwykły specjal, a nie nic.',
  'Krawędź wciśnięcia to <b>dowolny nowo wciśnięty przycisk zbioru</b>, a nie „zbiór przeszedł z puszczonego w wciśnięty”. Inaczej '
  'trzymana pięść blokuje supera.',
  'Dash: oba stuknięcia to czysty kierunek poziomy, przerwa to neutral, wszystko inne kończy sekwencję. Każde poluzowanie tej zasady '
  'czytało intencję, której gracz nie miał.',
  'Drugi przycisk pary może przyjść do pairFrames później (D94). Wtedy zabiera ruch jednoprzyciskowy, ale tylko taki, który jest jeszcze '
  'w startupie, niczego nie trafił i dzieli z parą przycisk.',
  'SOCD do tego etapu nie należy: rozwiązuje je klient przed spakowaniem bitfieldu (etap 5).')
C('T=\'TestMotionsAreRecognised|TestDPBeatsQCF|TestSuperMotionBeatsDP|TestInputHistoryRollsBack\'\ngo test ./sim -run "$T"')
H3(f'Etap 3: postać, ruchy, trafienia, rundy (~{hours(stage_hours["3"])} h)')
P('<b>Cel:</b> cała gra w symulacji: maszyna stanów, wybór ruchu, ruch i grawitacja, pushboxy, pociski, wykrywanie i rozstrzyganie '
  'trafień, obrażenia, meter, rundy, kamera, loader danych. Etap długi, więc dzielić go na commity po pliku.')
B('Najpierw data.go, bo testy potrzebują rosteru. Binarka testów ma własny punkt wejścia, więc main_test.go ładuje roster w TestMain. '
  'Bez tego testy grają postaciami zerowymi i przechodzą z najgorszego możliwego powodu.',
  '<b>Advance to dziewięć kroków w ustalonej kolejności</b>, każdy jedną funkcją (rozdział 4.1). Nie przestawiać.',
  '<b>clearEvents na samej górze Advance</b>, nad wczesnymi powrotami hitstopu i fazy rundy. Niżej flaga przeżywa cały hitstop i efekt '
  'odpala się sześć razy.',
  'Wykrywanie trafień: najpierw hitboxy P1 przeciw hurtboxom P2, potem odwrotnie. Numer trafienia (hitNum) zapisuje się przy '
  'wykrywaniu, zanim którakolwiek strona zostanie rozstrzygnięta (D120). Wykrywanie tylko czyta obu graczy, dopiero rozstrzyganie pisze.',
  'Kierunek (facing) zmienia się tylko w naziemnych stanach, z których można działać. Przy równym X zostaje bieżący. Liczy się go po '
  'ustaleniu pozycji, a przed wykrywaniem trafień. Nieaktualny facing oznacza gracza, który nie może blokować.',
  'Pociski: pula 4 w stanie. Trafienie pociskiem nie oznacza ruchu właściciela jako trafionego. Zderzenia rozstrzyga się na końcu '
  'kroku 5, ze wszystkich par naraz (D130). Prędkość pionowa i grawitacja są z danych, lustrzane według facing właściciela przy '
  'spawnie, a pocisk znika na podłodze (D131).',
  'Hitstun w powietrzu kończy się dopiero przy lądowaniu, które staje się knockdownem i zeruje licznik juggle.',
  'Odrzut w rogu: to, co clamp sceny zabiera obrońcy, odpycha atakującego, ale tylko gdy obrońca jest w stunie. Odrzut maleje co '
  'klatkę na ziemi.',
  'Kamera z martwą strefą. cameraMargin musi być większy niż połowa szerokości pushboxa, inaczej kamera nigdy nie ruszy; loader to sprawdza.',
  'Meter sprawdza się przy wyborze ruchu, nie po jego wyjściu. Ruch, który wydał meter, nie jest zastępowany przez późniejszy przycisk '
  'w oknie pary. Kolejność wyboru: super → EX → special → normal; special wygrywa z normalem na tym samym przycisku i ignoruje postawę.',
  'Jedno wciśnięcie, jedna akcja: klatka, w której wciśnięcie zostało zużyte, jest w stanie. Skok to flaga trzymania, nie krawędź: '
  'trzymana góra skacze raz.',
  'startRound kopiuje świeżego gracza, ale przenosi to, co dotyczy meczu (super meter, pole AI). Zgubienie pola AI oznacza, że od rundy 2 '
  'przeciwnik stoi.',
  'CharacterAt zwraca postać zerową dla złego indeksu. Indeks waliduje się przez NumCharacters.',
  'Obrażenia: base → ×starterScale/100 → ×comboScale[n]/100 → max(minDamage) → ×counterHit/100. Wszystkie dzielenia po mnożeniach. '
  'Chip i obrażenia przez pancerz mogą zabić (D122).',
  'Super freeze liczy się w GameState.Freeze (D126); zamrożony mecz nie przyjmuje wejść ani trafień.',
  'Gałąź AI na górze Advance czeka do etapu 8. Pole AI jest już w stanie.')
C('T=\'TestScalingFollowsTheTable|TestMinimumDamageHoldsUnderTheScaling\'\nT+=\'|TestCounterBonusIsAppliedAfterTheFloor|TestBoxOverlapEdges|TestBoxMirrorsWithFacing\'\nT+=\'|TestTradeDoesNotDependOnPlayerOrder|TestEqualFireballsCancel\'\nT+=\'|TestALobbedProjectileArcsIntoTheFloor\'\ngo test ./sim -run "$T"\ngo test ./data -run \\\n  \'TestEmbeddedRosterLoads|TestCoupledJumpConstantsAreChecked|TestUnknownKeyIsRefused\'\ngo test ./data -run TestEveryPairingCanJumpOver')
P('Diffu z referencją jeszcze nie ma (brak narzędzia replay), więc w tym etapie najlepszą kontrolą są testy i uważne czytanie. '
  'Pierwsze uruchomienie diffu w etapie 4 zwykle znajduje kilka błędów z etapu 3. To normalne i na to jest zaplanowany czas etapu 4.')

H3(f'Etap 4: rollback i narzędzie replay (~{hours(stage_hours["4"])} h)')
P('<b>Cel:</b> pierścień snapshotów, Rewind (Adjust to pomocnik testu), zrzut stanu, format logu, narzędzie replay i pierwsza wersja CI.')
B('Pierścień 12 snapshotów alokowany raz. Test poprawności rollbacku: 100 klatek, potem te same wejścia z wymuszonym rollbackiem '
  'o głębokości 1–8 w 20 klatkach z ziarnem. Checksum końcowy musi być identyczny. Pada od razu, jeśli jakikolwiek stan żyje poza GameState.',
  'Dump używa reflect i jako jedyny w sim. Pole dodane do struktury pojawia się w zrzucie bez żadnej edycji.',
  'Nagłówek logu ma 16 B (tryb, flaga AI, dwie postacie, wersja danych), potem pary uint16. Układ z rozdziału 5.2, sprawdzany testem dosłownie.',
  'main w tools/replay ładuje roster przed dotknięciem sim, a test narzędzia ma własny TestMain.',
  'Od teraz diff z referencją po każdej zmianie w sim. <b>Pusty diff dla obu logów oznacza symulację zgodną z referencją klatka w klatkę</b>, '
  'czyli mocniejszy dowód niż jakikolwiek pojedynczy test.')
C('T=\'TestRollbackReplayMatchesStraightRun|TestAdjust\'\nT+=\'|TestReplayingAFrameDoesNotRepeatItsEvents\'\ngo test ./sim -run "$T" -bench .\ngo test ./sim/replaylog -run TestTheByteLayoutIsTheDocumentedOne\n# + diff z referencją (13.3) dla botmatch.inputs i m0-10k.inputs')
H3(f'Etap 5: WASM, snapshot, widok (~{hours(stage_hours["5"])} h)')
P('<b>Cel:</b> ta sama symulacja w przeglądarce, bramka determinizmu, benchmark i grywalny mecz lokalny dwóch graczy.')
B('<b>main w WASM nie może się zakończyć.</b> Publikuje jeden obiekt sim na globalThis i czeka na kanale. quit() pozwala uruchomieniu '
  'w Node wyjść z kodem 0. Natywnie select{} to deadlock, a w WASM nie: dwa cele, dwa cykle życia.',
  'Bufor snapshotu to tablica na poziomie pakietu (stały adres). JS czyta go przez jeden DataView, odtwarzany, gdy zmienia się '
  'wasmMemory.buffer.byteLength, bo wzrost pamięci Go odłącza każdy ArrayBuffer.',
  'Zapisy little-endian w snapshot.go są ręczne, bez encoding/binary.',
  'Offsety w wasm.ts muszą zgadzać się z snapshot.go. wasm.test.ts czyta prawdziwy main.wasm, więc pnpm wasm musi się wykonać przed vitest, także w CI.',
  'Druga instancja WASM nadpisuje globalThis.sim, więc trzeba ją przechwycić zaraz po starcie (bramka, bench, botmatch.test.ts).',
  'Zegar: delta w granicach 1,5 ms od całkowitej liczby kroków jest do niej przyciągana. Bez tego 60 Hz na 60 Hz daje 0 albo 2 kroki '
  'w ~13% klatek i wygląda jak lag.',
  'Wejście: klawisz wciśnięty od ostatniego pollingu liczy się w tej klatce jako trzymany (krótkie stuknięcie). Utrata fokusu zwalnia '
  'klawisze. SOCD (lewo+prawo = neutral, góra wygrywa z dołem) przed spakowaniem, także między klawiaturą a padem.',
  'Zdarzenia: widok opróżnia zapis zdarzeń tylko dla klatek potwierdzonych. Każdy slot pierścienia trzyma własny numer klatki. '
  'Nie diffować snapshotów: przewidywana teraźniejszość nie może niczego odpalić.',
  'wasm_exec.js i main.wasm to wynik budowania: w .gitignore, kopiowane z GOROOT przy każdym pnpm wasm.',
  'Vite przekierowuje /api i /ws na :8080. Watcher musi przebudować WASM także po zmianie data/*.json, bo dane są wbudowane w binarkę.',
  'Tymczasowy App.tsx (~25 linii) uruchamia mecz z parametrów URL. W etapie 8 zastępuje go prawdziwa powłoka.',
  'Headless Chrome renderuje płótno na czarno. Widok sprawdza się w prawdziwej przeglądarce.')
C("go test ./sim -run TestSnapshotLayout\n"
  "tools/determinism.sh                 # cały korpus natywnie vs WASM\n"
  "node tools/bench.mjs\n"
  "cd client && pnpm install && pnpm wasm && pnpm lint\n"
  "pnpm exec vitest run src/game/input.test.ts -t 'SOCD'\n"
  "pnpm exec vitest run src/game/events.test.ts -t 'a predicted frame fires only once'\n"
  "pnpm dev   # http://localhost:5173/?p1=0&p2=1")

H3(f'Etap 6: netplay i serwer pokoi (~{hours(stage_hours["6"])} h)')
P('<b>Cel:</b> rollback przez sieć: pakiety, predykcja, korekty, synchronizacja czasu, wymiana checksumów, WebRTC z fallbackiem na relay.')
B('<b>Lokalne wejście zapisuje się i wysyła dopiero za strażnikami</b> twardego stallu i pominięcia klatki. Wejście klatki jest ustalane '
  'raz (D90), a tick bez symulacji wysyła ponownie to samo okno. Złamanie tej zasady dało w referencji 73 niezgodne checksumy na 108 '
  'porównań w minutę, a mecz wyglądał dobrze.',
  'Każdy pakiet niesie ostatnie ~8 klatek. Odbiorca zachowuje pierwszą widzianą kopię klatki. Kanał danych: ordered: false, maxRetransmits: 0.',
  'Opóźnienie wejścia 2 klatki, okno rollbacku 8, predykcja powtarza ostatnie wejście. Poza oknem: stall, nigdy rollback głębszy niż 8.',
  'Synchronizacja czasu: strona więcej niż 2 klatki z przodu pomija jedną, najwyżej co szóstą klatkę, i nikt nie przyspiesza. Przewagę '
  'koryguje się o połowę RTT; przed pierwszym pingiem przewaga wynosi 0.',
  'Checksum co 30 klatek, czyli mniej niż 32 klatki historii wejść: rozbieżność ograniczona do pierścienia sama znika po 32 klatkach. '
  'Jest test, który pada, gdy ktoś wydłuży odstęp.',
  'ICE: zakończyć zbieranie kandydatów po 1 s ciszy, nie czekać na complete (oszczędza ~2,5 s). Po 5 s bez P2P przejść na relay przez '
  'WebSocket. Schemat ws albo wss z location.protocol, adres z location.host.',
  'Zniekształcony pakiet jest liczony i odrzucany, nigdy nie rzuca wyjątku. Peer z inną wersją danych dostaje odmowę gry.',
  'botmatch.test.ts gra dwiema prawdziwymi instancjami WASM. Sim resetuje się przed utworzeniem drivera, inaczej harness sam robi desync. '
  'Test sprawdza, że to naprawdę dwie osobne symulacje. Budżet czasu skaluje się z BOT_SEEDS.',
  'account.ts na razie tylko token(), bo room.ts go importuje. Bez serwera z bazą zwraca pusty token, a pokój działa.',
  'Test dwóch przeglądarek: dwa osobne, <b>widoczne</b> okna. Ukryta karta dostaje ~3 ticki timera zamiast 137.')
C("go test ./server -run TestPairAndForward\ncd client\npnpm exec vitest run src/net/packet.test.ts src/net/impair.test.ts src/net/botmatch.test.ts\npnpm exec vitest run src/net/netplay.test.ts \\\n  -t 'rolls back once|stalls rather than|checksum exchange'\nBOT_SEEDS=50 pnpm exec vitest run src/net/botmatch.test.ts   # soak, raz przed pomiarami\npnpm relay & pnpm dev    # dwa okna: ?room=TEST, drugie z ?ice=off")
H3(f'Etap 7: harness, potem pomiary (~{hours(stage_hours["7"])} h)')
P('<b>Cel:</b> M-A w przeglądarce, potem wszystkie pomiary na przepisanym kodzie (13.7).')
B('Pętla sweepu oddaje sterowanie przez MessageChannel, nie przez setTimeout(0), bo ukryta karta przycina timeout do sekundy.',
  'Strona sama ostrzega i zapisuje w CSV, że karta była ukryta. Taki wynik się odrzuca, a nie poprawia.',
  'Boty muszą naciskać przyciski: nieruchomy drążek nigdy nie daje błędnej predykcji, więc pomiar bez wejść mierzy koszt, którego gra nie płaci.',
  'Przed pomiarami: pnpm build (nie dev), zamknąć inne karty, zasilanie z sieci, zapisać przeglądarkę, system i sprzęt.')
C("cd client && pnpm exec vitest run src/game/sweep.test.ts && pnpm build\n"
  "cd .. && go run ./server -static client/dist     # http://localhost:8080/?sweep")

H3(f'Etap 8: AI, trening, menu, opcje (~{hours(stage_hours["8"])} h)')
P('<b>Cel:</b> pięć trybów z menu, jedno AI, tryb treningowy z manekinem, opcje z klawiszami.')
B('Gałąź AI na górze Advance zastępuje wejście siedzenia sterowanego przez AI, zanim zostanie zapisane do historii. Dzięki temu '
  'wciśnięcia AI są buforowane i rozpoznawane jak ludzkie.',
  'Odwrót (reversal) manekina zapętla ↓ ↙ ← z dwoma ciosami: to EX, gdy jest na niego pasek.',
  'Opcje i klawisze w localStorage (universus.options), rozwiązywane przed spakowaniem bitfieldu. Nic, co czyta sim, nie zależy od '
  'ustawienia lokalnego (D127).',
  'replay bot musi dać plik identyczny bajt w bajt z testdata/botmatch.inputs referencji. To sprawdza AI tak, jak diff sprawdza symulację.',
  'Menu: ekran 398×224 dopasowany do okna przez arcade.ts, nawigacja strzałkami po siatce. Esc przełącza panel tylko w trakcie meczu. '
  'Wybór postaci czyta przypisania klawiszy każdego siedzenia.')
C("go test ./sim -run 'TestAnAIMatchIsReproducible|TestAIDecisionsRollBack'\ngo run ./tools/replay bot /tmp/bot.inputs\ncmp /tmp/bot.inputs ~/Dev/universus-ai/testdata/botmatch.inputs   # brak wyjścia = OK\ncd client && pnpm exec vitest run src/options.test.ts")
H3(f'Etap 9: backend (~{hours(stage_hours["9"])} h)')
P('<b>Cel:</b> konta, kolejka, wyniki z porównaniem obu raportów, ranking, weryfikacja przez ponowną symulację, historia, anty-cheat.')
B('Runner migracji sam tworzy schema_migrations. Migracje to numerowane pliki .sql, stosowane przy starcie, każda dokładnie raz.',
  'Mecz z kolejki powstaje przed wyborem postaci, więc kolumny postaci są nullable (migracja 002): 0 to Relu, a nie „brak”.',
  'Wynik liczy się, gdy oba raporty się zgadzają. Niezgodność unieważnia mecz i flaguje obu. Pojedynczy raport czeka 30 s karencji, '
  'inaczej gracz, który uciekł, ściga się ze swoją ofiarą o to, czyj pakiet dojdzie pierwszy.',
  'Weryfikacja ranked: ponowna symulacja logu po stronie serwera (sim natywnie), porównanie checksumów co 30 klatek, odrzucenie z numerem klatki.',
  'Wynik LP klient odczytuje przez GET /api/match/{id}/result, bo pierwszy z dwóch uploadów dostaje odpowiedź, zanim wynik istnieje.',
  'Bez DATABASE_URL serwer działa jako sam relay. Testy z bazą czytają TEST_DATABASE_URL i bez niej się pomijają.',
  'Check 3: wariancja czasu wciśnięć i wykrywanie makr. Sprawdzania 1-klatkowych linków celowo nie ma (D112), bo bufor sprawia, że trafia je każdy.')
C('docker compose up -d\nexport TEST_DATABASE_URL=postgres://postgres:dev@localhost:5432/universus\nT=\'TestMigrationsApplyAndAreNotAppliedTwice|TestRegisterThenLogIn\'\nT+=\'|TestTwoInAQueueArePairedAtOnce|TestARankedResultMovesBothRatings\'\nT+=\'|TestADisagreementVoidsTheMatchAndFlagsBoth|TestAnHonestMatchSurvivesVerification\'\nT+=\'|TestAMatchThatFailsResimulationIsReversed|TestALoneSubmissionWaitsBeforeItCounts\'\nT+=\'|TestATamperedChecksumIsCaughtAtTheFrameItHappened\'\nT+=\'|TestHistoryAndReplaysBelongToThePlayers|TestAMacroIsCaught\'\ngo test ./server -run "$T"')
T([['Pomiar', 'Przygotowanie', 'Koszt'],
   ['M-A', 'pnpm build, ?sweep, karta na pierwszym planie; zapisać CSV', 'minuty'],
   ['M-B', 'dwa widoczne okna, ?room=KOD&amp;bot&amp;rtt=…&amp;loss=…&amp;jitter=… na komórkę: 0/50/100/150/200 ms × 0/2/5%', 'jeden wieczór'],
   ['Sesja na dwóch komputerach', 'go run ./server -static client/dist i cloudflared tunnel --url http://localhost:8080; najpierw P2P, potem ?ice=off '
    '<b>tego samego wieczoru</b>; log do testdata/', 'jeden wieczór, potrzebny partner'],
   ['M-C', 'kamera 240 fps, 30 prób na warunek: offline, P2P niskie RTT, P2P ~100 ms, relay', '~2 godziny'],
   ], [36, 104, 30])
B('Etapy 8 i 9 nie ruszają sim ani netcode, poza jedną gałęzią AI w Advance. Na sam koniec <b>powtarza się M-A</b> (kilka minut), '
  'żeby pokazać, że wyniki się nie zmieniły.',
  'Raportuje się rozkłady i percentyle (p50, p99, max), nigdy same średnie. Każdy wykres podaje metodę w podpisie. Wartości odstające się '
  'opisuje, a nie po cichu odrzuca.',
  'Liczby trafiają do następcy notatki M0 Results w vaulcie, a pliki CSV i logi do repozytorium.',
  'Ranked na dwóch komputerach wymaga etapu 9. Jeśli sesja zdalna jest przed nim, ranked sprawdza się na końcu w dwóch oknach na jednej maszynie.')

H2('13.8 Kalendarz: terminy liczone wstecz od 1 I 2027')
T([['Do kiedy', 'Co', 'Dlaczego ten termin'],
   ['nd 13 XII', 'etapy 1–4, diff z referencją pusty', 'wszystko dalej stoi na sprawdzonej symulacji'],
   ['sb 19 XII', 'etapy 5–7', 'pomiary zaczynają się najpóźniej teraz'],
   ['wt 22 XII', 'M-A, M-B, sesja na dwóch komputerach, M-C', '~3 wieczory i termin partnera: <b>umówić go od razu</b>'],
   ['nd 27 XII', 'etap 8', ''],
   ['pt 1 I', 'etap 9, powtórzone M-A, CI na zielono', 'termin oddania kodu'],
   ], [26, 70, 74])
P('Terminy to daty graniczne, a nie daty rozpoczęcia: bez względu na to, gdzie jest przepisywanie, liczy się najbliższy wiersz. '
  f'Szacunki z 13.6 sumują się do ~{hours(sum(stage_hours[x] for x in "1234567"))} h dla etapów 1–7 i '
  f'~{hours(stage_hours["8"] + stage_hours["9"])} h dla etapów 8–9. To więcej niż 30 h tygodniowo do 1 stycznia, więc '
  'różnicę pokrywa drabina cięć, a nie skracanie pomiarów czy testów. Tempo 80 linii/h to założenie: po pierwszym etapie zastąpić je '
  'zmierzonym (13.10).')

H2('13.9 Drabina cięć')
P('Gdy któryś termin z 13.8 przepadnie, tnie się od góry:')
B(f'1. <b>Skopiować index.css</b> zamiast go przepisywać ({nlines("client/src/index.css")} {linii(nlines("client/src/index.css"))} stylów bez logiki).',
  f'2. plausibility.go i jego test, czyli check 3 anty-cheatu '
  f'(~{num(nlines("server/plausibility.go") + nlines("server/plausibility_test.go") + go_test_lines("TestAMacroIsCaught")[1], 10)} linii).',
  '3. Historia meczów i powtórki (D129): strona historii w Menu.tsx, dwa endpointy w match.go i ich test (~250 linii). '
  'Powtórki i tak pokrywa zapisany plik logu.',
  '4. Kolejka casual, zostaje tylko ranked.',
  '5. Mniejsze menu: ekran tytułowy, lista trybów i wybór postaci, bez portretów i bez strony sterowania.',
  '6. W ostateczności cały backend (etap 9). Praca opisuje go wtedy na podstawie referencji i mówi to wprost.')
N('Pomiary, bramka determinizmu, test poprawności rollbacku i etap 7 <b>nigdy</b> nie trafiają na drabinę cięć.')

H2('13.10 Dziennik postępu')
P('Po każdym etapie jeden wiersz. Tempo z prawdziwych godzin zastępuje założone 80 linii/h, a pozostały czas liczy się tak: '
  '<b>pozostałe linie ÷ zmierzone tempo</b>. Jeśli wychodzi data późniejsza niż termin z 13.8, schodzi się o szczebel drabiny cięć '
  '<b>od razu</b>, a nie przy następnym terminie. Ten sam dziennik to dane do rozdziału 5 (ile kosztował każdy podsystem).')
T([['Etap', 'Start', 'Koniec', 'Godziny', 'Linie', 'Linie/h', 'Bramka', 'Uwagi']] + [[str(i), '', '', '', '', '', '', ''] for i in range(1, 10)],
  [12, 18, 18, 18, 18, 18, 22, 46])

H2('13.11 Rozwiązywanie problemów')
T([['Objaw', 'Najczęstsza przyczyna', 'Gdzie szukać'],
   ['Diff z referencją różni się już w klatce 0', 'inna kolejność lub typ pola, inny Setup, data/ nie bajt w bajt', 'state.go, Setup; cmp plików data/'],
   ['Różnica od pierwszego trafienia', 'kolejność obrażeń, kolejność wykrywania P1/P2, hitNum czytany przy rozstrzyganiu', 'damage.go, krok 6 i 7 w state.go'],
   ['Różnica przy zmianie rundy', 'startRound nie przenosi pola meczu, timer, fazy', 'round.go'],
   ['Różnica tylko w Inputs', 'indeks Frame%InputHistory, nagłówek logu czytany jako wejście', 'input.go, replaylog'],
   ['Natywnie zgodne z referencją, WASM nie', 'iteracja po mapie, int zamiast int32, padding, import math', 'grep, TestGameStateHasNoImplicitPadding'],
   ['Online co jakiś czas niezgodny checksum, mecz wygląda dobrze', 'wejście zapisane lub wysłane przed strażnikami stall/skip', 'netplay.ts, kolejność w tick'],
   ['Dźwięk lub efekt odpala się kilka razy', 'zdarzenia z niepotwierdzonych klatek, clearEvents pod wczesnym powrotem', 'events.ts, początek Advance'],
   ['Widok pokazuje śmieci albo „detached ArrayBuffer”', 'offsety niezgodne z snapshot.go, DataView nieodtworzony po wzroście pamięci', 'wasm.ts, TestSnapshotLayout'],
   ['Eksporty WASM rzucają po starcie; Node: „all goroutines are asleep”', 'main w WASM się zakończył albo użyto select{}', 'sim/wasm/main.go'],
   ['Dwie instancje WASM grają tym samym stanem', 'nieprzechwycony globalThis.sim', 'harness, wasm-load.mjs'],
   ['vitest: brak main.wasm', 'pnpm wasm nie uruchomiony przed testami', 'CI, kolejność kroków'],
   ['Zmiana w JSON nie działa w przeglądarce', 'WASM nie przebudowany', 'pnpm wasm, watcher Vite'],
   ['Czarne płótno', 'headless Chrome', 'sprawdzić w zwykłej przeglądarce'],
   ['Mecz w dev czasem zamarza przy ładowaniu: „reading push” w TexturePool', 'app.destroy(true) opróżnia wspólne pule Pixi, a StrictMode uruchamia grę dwa razy', 'dispose() w game.ts: {removeView: true}'],
   ['Gracz nie może blokować po przeskoczeniu', 'facing nieaktualizowany', 'fighter.go, krok po pozycjach'],
   ['Każdy DP to fireball albo każdy super to DP', 'kolejność tabeli motionów', 'input.go'],
   ['Super nie wychodzi z trzymaną pięścią albo EX zastępuje super', 'krawędź wciśnięcia, zastępowanie ruchu po wydaniu metera', 'input.go, fighter.go'],
   ['Od rundy 2 AI stoi', 'startRound gubi pole AI', 'round.go'],
   ['Testy przechodzą, ale nic nie sprawdzają', 'roster nie załadowany w TestMain', 'main_test.go, tools/replay/main_test.go'],
   ['Pomiar zbyt wolny, dziwne stalle', 'karta w tle, dwie karty w jednym oknie', 'dwa widoczne okna, ostrzeżenie w CSV'],
   ['Połączenie zestawia się 3 s i dłużej', 'czekanie na iceGatheringState = complete', 'peer.ts'],
   ['Strona przez https nie łączy się z ws://', 'schemat wpisany na sztywno', 'room.ts: location.protocol, serwer z -static'],
   ], [56, 66, 48], font=7.2)

H2('13.12 Zależności, wersje i CI')
GO_REQ = re.search(r'require \((.*?)\)', (REPO / 'go.mod').read_text(), re.S).group(1)
GO_DIRECT = re.findall(r'^\t(\S+) (v\S+)$', GO_REQ, re.M)
PKG = json.loads((REPO / 'client/package.json').read_text())
P(f"Go: {re.search(r'^go (\S+)', (REPO / 'go.mod').read_text(), re.M).group(1)}, cztery zależności bezpośrednie (D93), "
  "reszta pośrednia i dopisuje ją go mod tidy. Klient: pnpm, wersje z package.json; pnpm install tworzy lockfile.")
T([['Zależność', 'Wersja', 'Do czego']] +
  [[n, v, {'github.com/coder/websocket': 'relay i kolejka przez WebSocket', 'github.com/golang-jwt/jwt/v5': 'tokeny sesji',
           'github.com/jackc/pgx/v5': 'Postgres', 'golang.org/x/crypto': 'bcrypt haseł'}.get(n, '')] for n, v in GO_DIRECT] +
  [[n, v, 'runtime klienta'] for n, v in PKG['dependencies'].items()] +
  [[n, v, 'budowanie i testy'] for n, v in PKG['devDependencies'].items()],
  [70, 30, 70], mono_cols=(0, 1))
P('Skrypty klienta (package.json):')
C('\n'.join(f'pnpm {k:<14} {v}' for k, v in PKG['scripts'].items()))
P('CI (.github/workflows/ci.yml) rośnie razem z etapami. Kolejność kroków jest ważna: pnpm wasm przed vitest.')
T([['Krok CI', 'Od etapu', 'Co pilnuje'],
   ['go vet ./...', '1', 'błędy statyczne'],
   ['zakaz floatów: grep float32|float64|"math" w ./sim/', '1', 'determinizm symulacji'],
   ['go test ./... (z Postgresem jako usługą od etapu 9)', '1', 'testy bramkowe, rollback'],
   ['tools/determinism.sh', '5', 'natywnie vs WASM na całym korpusie'],
   ['node tools/bench.mjs', '5', 'regresja wydajności'],
   ['tools/sprites.py i git diff arkuszy JSON', '5', 'tabela tagów zgodna z rosterem'],
   ['pnpm install --frozen-lockfile, pnpm lint', '5', 'zależności i lint klienta'],
   ['pnpm wasm, potem pnpm exec vitest run (BOT_SEEDS=3)', '5', 'testy klienta z prawdziwym WASM, bot-vs-bot od etapu 6'],
   ['pnpm build', '5', 'bundle klienta'],
   ], [80, 18, 72])

H2('13.13 Lista kontrolna przed oddaniem kodu')
B('CI na zielono na ostatnim commicie; go vet i zakaz floatów czyste.',
  'Diff z referencją pusty dla botmatch.inputs i m0-10k.inputs; tools/determinism.sh zgodny na całym korpusie.',
  'replay bot w porcie daje plik identyczny z referencją.',
  'BOT_SEEDS=50 bot-vs-bot przechodzi (soak, raz).',
  'Pięć trybów startuje z menu; mecz lokalny, AI, trening, online P2P i online przez relay sprawdzone w prawdziwej przeglądarce.',
  'Jeden mecz ranked w dwóch zalogowanych oknach kończy się zmianą LP na ekranie wyniku (jeśli etap 9 nie został ucięty).',
  'M-A powtórzone na końcowym kodzie; CSV, logi i liczby w repozytorium i w vaulcie.',
  'Każda pozycja drabiny cięć, z której skorzystano, zapisana: w pracy trzeba powiedzieć, czego bronione repozytorium nie ma.',
  'W repozytorium nie ma komentarzy ani tekstów skopiowanych z referencji (grep po charakterystycznych zdaniach), nie ma CLAUDE.md.',
  'README z instrukcją uruchomienia (rozdział 14 tej dokumentacji jest punktem wyjścia).',
  'Ta dokumentacja i prezentacja zaktualizowane tam, gdzie port różni się od referencji.')

H2('13.14 Co z przepisywania trafia do pracy')
T([['Rozdział pracy', 'Co z przepisywania'],
   ['4. Projekt systemu', 'kontrakty z 13.4 jako granice między modułami; kolejność kroków Advance'],
   ['5. Implementacja', 'wpisy w Implementation Log z przepisywania: błędy, które diff z referencją znalazł, i ile kosztowały; dziennik postępu (13.10)'],
   ['6. Testy', 'diff z referencją jako metoda (porównanie z wyrocznią klatka w klatkę), bramka determinizmu, test poprawności rollbacku, soak bot-vs-bot'],
   ['7. Wyniki i pomiary', 'M-A, M-B, M-C i sesja na dwóch komputerach z etapu 7, powtórzone M-A z końca'],
   ['8. Podsumowanie', 'czego bronione repozytorium nie ma (drabina cięć) i dlaczego'],
   ], [40, 130])

H2('13.15 Co się kopiuje, a co zostaje')
B('Kopiowane, nie przepisywane: data/*.json (muszą być identyczne bajt w bajt), testdata/*.inputs, client/public/ (sprite\'y, '
  'dźwięki, fonty, stages/), client/src/stages.ts (generowany przez sprites.py), art/, tools/sprites.py, tools/sounds.py, Dockerfile, .dockerignore, compose.yaml, tools/dev.sh. '
  'index.css to Twoja decyzja wobec warunku „minimalnego AI”: to pierwszy szczebel drabiny cięć.',
  f'Zostaje w referencji: ~{num(all_tests - gate_total, 100)} linii testów, które sprawdzają to, co już pokrywa diff z referencją. Jeśli diff znajdzie błąd, '
  'który przeszedł przez testy bramkowe, przenosi się test referencji dla tego zachowania.',
  'docs/ (ta dokumentacja i prezentacja) opisuje referencję. Tam, gdzie przepisany kod się od niej różni, trzeba ją zaktualizować '
  'przed obroną. CLAUDE.md i komentarze referencji też zostają.')

# ==================================================================================================
H1('14. Instalacja i uruchomienie')
H2('14.1 Wymagania')
T([['Narzędzie', 'Wersja', 'Do czego'],
   ['Go', '1.26', 'Symulacja, serwer, narzędzia, build WASM'],
   ['Node.js', '24', 'Klient, testy, bramka determinizmu, benchmark'],
   ['pnpm', '11', 'Zależności klienta'],
   ['Python + Pillow', '3.13', 'tools/sprites.py'],
   ['numpy, lame, espeak-ng', 'dowolna', 'Tylko tools/sounds.py (gotowe pliki .mp3 są w repo)'],
   ['PostgreSQL', '16', 'Opcjonalnie: konta, ranking, historia, weryfikacja'],
   ['Docker', 'dowolna', 'Opcjonalnie: najprostszy sposób na Postgresa albo cały serwer'],
   ], [40, 22, 108])
H2('14.2 Pierwsze uruchomienie (gra lokalna)')
C('git clone <repozytorium> universus\ncd universus/client\npnpm install\npnpm dev            # buduje WASM, startuje Vite (zwykle http://localhost:5173)')
P('pnpm dev buduje public/main.wasm i uruchamia Vite. Vite obserwuje sim/ i data/ i przebudowuje WASM po każdej zmianie plików .go lub '
  '.json, a potem przeładowuje stronę. Bez serwera Go działają tryby lokalne: versus, versus AI, trening i odtwarzanie logu z pliku.')
H2('14.3 Gra przez sieć w trybie deweloperskim')
C('# terminal 1\ncd client && pnpm relay      # = go run ../server   (port 8080, bez bazy)\n'
  '# terminal 2\ncd client && pnpm dev        # Vite przekazuje /ws i /api do localhost:8080')
P('Obaj gracze otwierają ten sam adres z tym samym kodem pokoju, np. http://localhost:5173/?room=ABC (w dwóch osobnych oknach). Z bazą '
  '(14.4) działają też konta, kolejki i historia. Serwer z bazą wymaga zalogowania także do gry po kodzie (D104); do szybkiego testu '
  'pokoju uruchamiaj relay bez DATABASE_URL. Całą pętlę uruchamia też tools/dev.sh w terminalu kitty.')
H2('14.4 Baza danych (opcjonalnie)')
C('docker compose up -d --wait db      # Postgres 16 na 127.0.0.1:5432, hasło "dev"\n\n'
  'export DATABASE_URL=postgres://postgres:dev@localhost:5432/universus\nexport UNIVERSUS_JWT_SECRET=<długi losowy ciąg>\ngo run ./server')
P('Migracje uruchamiają się same przy starcie. Bez UNIVERSUS_JWT_SECRET serwer podpisuje tokeny losowym kluczem, więc logowania giną po restarcie.')
H2('14.5 Pełna wersja z jednego portu (jak na produkcji)')
C('cd client && pnpm build                 # -> client/dist (z main.wasm)\ncd ..\n'
  'DATABASE_URL=... UNIVERSUS_JWT_SECRET=... \\\n    go run ./server -static client/dist -addr :8080\n# otwórz http://localhost:8080\n\n'
  '# albo wszystko w kontenerach (serwer + klient + Postgres):\ndocker compose up --build')
P('Serwer podaje zbudowanego klienta i WebSocket na jednym originie (D93). Tego potrzebuje sesja zdalna: jeden port do wystawienia przez '
  'tunel, a gość na https może otworzyć socket do tego samego hosta. Po zmianie danych trzeba zrestartować serwer.')
H2('14.6 Testy lokalnie')
C('go vet ./... && go test ./...\ntools/determinism.sh\nnode tools/bench.mjs\ncd client && pnpm lint && pnpm exec vitest run && pnpm build\n\n'
  '# testy z prawdziwym Postgresem\ndocker run --rm -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=universus \\\n    -p 55432:5432 postgres:16-alpine\n'
  'TEST_DATABASE_URL=postgres://postgres:dev@localhost:55432/universus go test ./server/')
H2('14.7 Parametry URL')
P('Parametry czyta tylko client/src/flags.ts. Adres bez parametrów przebiegu otwiera menu; każdy przebieg da się opisać linkiem.')
T([['Parametr', 'Działanie'],
   ['(brak)', 'Menu: ekran tytułowy, wybór postaci, historia, sterowanie, opcje.'],
   ['?training', 'Tryb treningowy: nieskończone zasoby, bez zegara, nakładka boxów, manekin.'],
   ['?ai', 'Walka z jedynym AI (bez wartości, bez poziomów, D124).'],
   ['?p1=0&amp;p2=1', 'Wybór postaci po indeksie w rosterze. Online ?p1 to własna postać gracza, a ?p2 jest pomijane: host sadza siebie jako P1, a gościa jako P2 (D132).'],
   ['?room=KOD', 'Gra online z drugą osobą z tym samym kodem.'],
   ['?relay=ws://host', 'Inny adres serwera sygnalizacji i relay.'],
   ['?ice=off', 'Wyłącza ICE, wymuszając relay (test fallbacku, D15, D88).'],
   ['?rtt=200&amp;loss=5&amp;jitter=15', 'Sztuczne warunki sieci (ms, %, ms).'],
   ['?bot', 'Zamiast klawiatury deterministyczny bot wejść (do pomiarów).'],
   ['?boxes', 'Nakładka hitboxów i hurtboxów poza treningiem.'],
   ['?debug', 'Teksty HUD debug, pasek rollbacku i przyciski warunków sieci. Koszt klatki na HUD to ostatnie 10 s; pełną sesję podaje universus().'],
   ['?sweep', 'Strona pomiarowa: czas klatki przy rollbacku 0–8 (M-A).'],
   ['?bench', 'Pozostawia symulację nietkniętą dla zewnętrznego narzędzia pomiarowego.'],
   ], [50, 120], mono_cols=(0,))
P('Przykład komórki M-B: http://host:8080/?room=TEST&amp;bot&amp;rtt=100&amp;loss=2&amp;jitter=15 w dwóch widocznych oknach.')
H2('14.8 Sterowanie')
P('Domyślne klawisze; oba miejsca można przemapować w OPTIONS. Przypisanie klawisza zabiera go akcji, która miała go wcześniej, w '
  'dowolnym miejscu. Gamepada nie da się przemapować.')
T([['Akcja', 'Gracz 1', 'Gracz 2'],
   ['Kierunki', 'WASD', 'Strzałki'],
   ['LP / MP / HP', 'U / I / O', 'Numpad 7 / 8 / 9'],
   ['LK / MK / HK', 'J / K / L', 'Numpad 4 / 5 / 6'],
   ['Rzut (LP+LK)', 'H', 'Numpad 0'],
   ['EX', 'motion + dwa ciosy (PP)', 'jak obok'],
   ['Gamepad', 'standardowe mapowanie: ciosy w górnym rzędzie, kopnięcia w dolnym', ''],
   ['Menu', 'drążek = ruch, dowolny cios lub Enter = wybór, dowolne kopnięcie = wstecz (D191, D225)', ''],
   ['W meczu', 'Esc otwiera i zamyka menu pauzy; mecz offline stoi, online biegnie dalej', ''],
   ['Trening', 'klawisze 0–5: zachowanie manekina (0 = sterowanie ręczne)', ''],
   ], [34, 76, 60])
P('Strona CONTROLS pokazuje ruchy jednej postaci, strzałki w lewo i prawo zmieniają postać. W menu pauzy są tylko postaci z '
  'bieżącego meczu. Pola tekstowe (logowanie w lobby) i otwarte menu nad meczem dostają klawisze, gra ich nie czyta.')
P('Notacja ruchów: klawiatura numeryczna przy postaci patrzącej w prawo. 6 = do przodu, 4 = do tyłu, 2 = dół, 236 = QCF, 623 = DP, '
  '214 = QCB, 63214 = HCB, 236236 = podwójne QCF (super).')

# ==================================================================================================
H1('15. Typowe zadania')
H2('15.1 Dodanie lub zmiana ruchu')
B('Edytuj plik postaci w data/characters/. Loader od razu zgłosi nieznany klucz albo złe odwołanie.',
  'Uruchom python3 tools/sprites.py, żeby tabela ruch → tag i placeholdery pasowały do listy ruchów (CI tego pilnuje).',
  'Uruchom go test ./data ./sim. Test na prawdziwym rosterze sprawdzi, czy combo się łączy.',
  'Zmiana danych zmienia Version(). Wygeneruj logi korpusu: go run ./tools/replay gen 10000 testdata/m0-10k.inputs oraz '
  'go run ./tools/replay bot testdata/botmatch.inputs, uruchom tools/determinism.sh i zrestartuj serwer.')
H2('15.2 Dodanie postaci')
B('Utwórz data/characters/NN-nazwa.json (kolejny numer = indeks) z pełnym zestawem normali w obu postawach, rzutem i jednym superem.',
  'Uruchom tools/sprites.py: każda postać dostaje arkusz nazwany jak jej pole name małymi literami (D118).',
  'Testy w data/ sprawdzą kompletność normali, rzut i supera. Potem jak w 15.1: nowe logi korpusu.')
H2('15.3 Grafika w Aseprite')
P('Krótko: płótno 230×192, stopy w (77, 182) zaznaczone slice\'em origin, postać patrzy w prawo, jeden tag na animację nazwany '
  'dokładnie jak niżej, czasy klatek w wielokrotnościach 17 ms, eksport JSON Array bez przycinania, ze slice\'ami, do art/&lt;postać&gt;/, '
  'potem python3 tools/sprites.py.')
H3('Nowy projekt')
B('File → New: szerokość 230, wysokość 192, Color Mode RGBA, tło przezroczyste. Plik .aseprite zapisz w art/&lt;postać&gt;/, gdzie '
  'nazwa to pole name z JSON postaci małymi literami (art/relu/, art/flap/). Pliki .aseprite to źródła, commituj je obok eksportów.',
  'Liczba plików jest dowolna (D118): jeden na animację (idle.aseprite, 5HP.aseprite), jeden na grupę (normals, specials) albo jeden '
  'na wszystko. Każdy plik może mieć własne płótno, np. szerokie dla knockdown. Generator wyrównuje je po stopach. Warunki: każdy '
  'plik ma własny slice origin, a każdy tag jest tylko w jednym pliku.',
  'Ołówek z włączonym Pixel-perfect, mała paleta, onion skin na osi czasu przy animowaniu.')
H3('Stopy: slice origin (D117)')
B('Narzędzie Slice (Shift+C), przeciągnij dowolny prostokąt, dwuklik otwiera Slice Properties: nazwa origin, bounds x 77, y 182, '
  'w 1, h 1, zaznacz Pivot i ustaw 0, 0.',
  'Slice stoi w połowie między stopami, pod biodrami: to pozycja postaci w symulacji, środek hurtboxa i oś odbicia sprite\'a.',
  'Slice nie rusza się między klatkami. Wypad rysuje się w miejscu, a przesuwa postać gra. Generator odrzuca brak slice\'a i slice, '
  'który się porusza. Zmiana rozmiaru płótna (Sprite → Canvas Size) przesuwa slice razem z pikselami.')
H3('Warstwa pomocnicza')
P('Dodaj warstwę guides w jaskrawym kolorze i ukryj ją przed eksportem (eksportują się tylko widoczne warstwy). Narysuj na niej '
  'linię ziemi, hurtbox stojący, który ciało powinno wypełniać, górę hurtboxa w kucki i pionową linię zasięgu bieżącego ciosu. '
  'Jednostka symulacji to 2,4 piksela grafiki (świat rysowany jest w skali 2,4 px na jednostkę, sprite\'y 1:1, D140). Wartości z data/:')
def _hurt(c):
    x, y, w, h = c['standHurt']
    cx, cy, k = 77, 182, 2.4
    return [c['name'], f'{round(cx + k * x)}–{round(cx + k * (x + w))}, {round(cy - k * (y + h))}–{round(cy - k * y)} ({round(k * w)}×{round(k * h)} px)',
            str(round(cy - k * (c['crouchHurt'][1] + c['crouchHurt'][3]))), '182']
T([['Postać', 'Hurtbox stojący (x, y na płótnie)', 'Góra w kucki (y)', 'Ziemia (y)']] + [_hurt(c) for c in chars], [30, 70, 35, 35])
H3('Kierunek i skala')
B('Rysuj zawsze postać patrzącą w prawo. Widok odbija sprite według facing z symulacji (draw.ts: f.scale.set(p.facing, 1)), więc '
  'wersji patrzącej w lewo nie ma i nie trzeba jej rysować. Asymetryczne detale (opaska na jednym oku, broń w jednej ręce) odbijają się '
  'razem z postacią, jak w większości bijatyk 2D.',
  'Płótno daje 77 px za stopami, 153 px przed nimi i 182 px nad nimi. Gdy cios się nie mieści, powiększ płótno tego pliku. Arkusz '
  'jest przycięty (D149): każdy rysunek zajmuje tylko swoje piksele, więc duże płótno nic nie kosztuje; generator odrzuca arkusz większy niż 4096 px.',
  'Wszystko większe od ciała (błysk supera, smuga, kurz) to osobny efekt, nie klatka arkusza. Pociski rysuje gra; ruch pocisku to '
  'tylko poza rzutu.')
H3('Czas klatek')
P('Czas trwania klatki w Aseprite staje się klatkami gry: ms ÷ 16,7, zaokrąglone. Ustawia się go prawym przyciskiem na numerze klatki '
  '→ Frame Properties → Duration (kilka zaznaczonych klatek naraz). Podgląd w Aseprite (Enter) odpowiada temu, co pokaże gra.')
T([['ms'] + [str(round(n * 1000 / 60)) for n in range(1, 9)], ['klatki gry'] + [str(n) for n in range(1, 9)]],
  [24] + [18] * 8)
B('W pętli: idle, walk_f, walk_b. Ostatnia klatka powinna przechodzić w pierwszą.',
  'Raz, potem trzyma ostatnią klatkę: wszystko inne. Stan może trwać dłużej niż rysunek (długi hitstun, lot w skoku), więc ostatnia '
  'klatka to poza, którą da się trzymać.',
  'Rysunek dłuższy od stanu zostaje ucięty. Nic się nie psuje.',
  'Atak ma trzy fazy zgodne z frame data z rozdziału 6: zamach (startup, kończyna jeszcze schowana), wyprost (active, to jest hitbox), '
  'powrót (recovery). Każda siła ma własny tag (236LK, 236MK, 236HK), więc każdą rysuje się pod jej frame data (D143).')
H3('Tagi (D113)')
P('Zaznacz klatki na osi czasu, prawy przycisk → New Tag, nazwa dokładnie jak w tabeli, kierunek Forward. Tag stanu to nazwa stanu, '
  'tag ataku to id ruchu. Rzucany gra osobny tag dla każdego chwytu w rosterze, thrown_&lt;rzucający&gt;_&lt;id chwytu&gt; (np. '
  'thrown_flap_63214HP), zsynchronizowany z animacją rzucającego; zwykły thrown to tech i zapas (D143). Literówka jest zgłaszana przez generator i ignorowana. Każdy nienarysowany tag zostaje szarym '
  'placeholderem, więc gra działa na każdym etapie rysowania. Lista czytana z obecnych arkuszy:')
_sheets = [(c['name'], json.loads((REPO / f"client/public/sprites/{c['name'].lower()}.json").read_text())) for c in chars]
T([['Postać', 'Tagi (liczba klatek placeholdera)']] +
  [[n, ', '.join(f"{t['name']} ({t['to'] - t['from'] + 1})" for t in s['meta']['frameTags'])] for n, s in _sheets],
  [20, 150], mono_cols=(1,))
H3('Eksport')
P('File → Export → Export Sprite Sheet (Ctrl+E). Aseprite pamięta ustawienia w pliku, więc robi się to raz.')
T([['Zakładka', 'Ustawienie'],
   ['Layout', 'Sheet type By Rows (Packed też działa)'],
   ['Sprite', 'Layers: Visible layers (guides zostaje poza eksportem), Frames: All frames'],
   ['Borders', 'Trim Sprite i Trim Cells wyłączone. Padding dowolny'],
   ['Output', 'Output File art/&lt;postać&gt;/&lt;plik&gt;.png, JSON Data art/&lt;postać&gt;/&lt;plik&gt;.json, format Array, '
              'Meta: Tags i Slices zaznaczone'],
   ], [24, 146])
C('python3 tools/sprites.py')
P('Skrypt wypisuje, ile tagów wziął z rysunków, i ostrzega o nieznanych nazwach. Odmawia z podanym powodem, gdy eksport jest '
  'przycięty, jest typu Hash, ma tag inny niż Forward, nie ma slice\'a origin albo slice się rusza, ten sam tag jest w dwóch plikach '
  'albo arkusz przekracza 4096 px.')
H3('Sprawdzenie i commit')
B('cd client &amp;&amp; pnpm dev, potem http://localhost:5173/?training&amp;boxes: tryb treningowy z boxami na sprite\'cie.',
  'Stopy na linii ziemi (inaczej slice origin jest w złym miejscu), ciało w hurtboxie, pięść lub stopa na krawędzi hitboxa w klatkach '
  'active, płynne pętle idle i walk.',
  'Commituj art/&lt;postać&gt;/ (pliki .aseprite i eksporty) razem z client/public/sprites/&lt;postać&gt;.*. CI uruchamia generator '
  'ponownie i pada na nieaktualnym arkuszu.',
  'Tło sceny to art/stages/&lt;nazwa&gt;.png, 1536×320, stopy postaci na y=300, a tylna krawędź podłogi na y=288, '
  'żeby postacie stały na podłodze, a nie na jej krawędzi. Niebo nad ekranem widać, gdy kamera się oddala (D141). Narysowana scena zastępuje placeholder o tej samej '
  'nazwie, nowa nazwa dochodzi do wyboru sceny po wyborze postaci (D136).')
H3('Grafika z AI (D137)')
B('Grafikę postaci i scen wolno robić narzędziami AI; w pracy trzeba podać narzędzie i to, co nim powstało. Przed oddaniem sprawdź '
  'zasady uczelni dotyczące treści generowanych przez AI.',
  'Narzędzie: PixelLab (rozszerzenie Aseprite i serwer MCP). Generuj w widoku z boku (view: side), postać patrzącą w prawo, w '
  'docelowej wysokości (wysokość hurtboxa z tabeli wyżej). Gdy rozmiar się nie zgadza, skaluj tylko o całkowitą wielokrotność.',
  'Najpierw jedna postać bazowa w pozie idle, potem animacje z niej (animacja szkieletowa albo z opisu), żeby postać nie zmieniała '
  'się między klatkami.',
  'Wynik wklej do pliku .aseprite jak rysunek: wyczyść piksele, sprowadź do palety postaci, ustaw stopy na slice\'u origin, ustaw czasy '
  'klatek pod frame data, nadaj tagi i eksportuj jak wyżej. Potok się nie zmienia.',
  'Zapisuj, które tagi powstały z AI, bo to wchodzi do deklaracji w pracy.')
H2('15.4 Dodanie dźwięku')
B('Nazwy dźwięków są w client/public/sounds/README.txt: hit, block, throw, super, fireball, swing, jump, land, knockdown, ko, fight, '
  'win, lose, menu, select, confirm, back, found, match.',
  'Nagranie zapisz jako art/sounds/&lt;nazwa&gt;.mp3 i uruchom python3 tools/sounds.py; nagranie wygrywa z wygenerowanym klipem.')
H2('15.5 Po znalezieniu desync')
B('Zapisz log wejść z sesji przyciskiem zapisu logu w kliencie (plik w formacie replaylog).',
  'Uruchom tools/determinism.sh albo replay dump w klatce rozjazdu, żeby zobaczyć, które pole się różni.',
  'Najczęstsze przyczyny: stan poza GameState, wejście ustalone dwa razy dla tej samej klatki (D90), iteracja po mapie, float.',
  'Po naprawie dodaj log do testdata/, żeby bramka determinizmu pilnowała go na zawsze, i wpis do dziennika implementacji.')

# ==================================================================================================
H1('16. Stan projektu')
B('M0–M3 gotowe w kodzie: symulacja, rollback, netcode, trening, AI, harness bot-vs-bot, cały backend (konta, Postgres, kolejki ranked '
  'i casual, wyniki, ranking, rozłączenia, weryfikacja, trzy kontrole anty-cheat), menu, wybór postaci, opcje i ekran wyniku.',
  'Refaktoryzacja do implementacji referencyjnej zakończona (fazy 1–4, 16 XI 2026): jeden pasek (D122), jeden super (D123), jedno AI '
  '(D124), manekin bez nagrywania (D125), super freeze (D126), opcje po stronie klienta (D127), prostszy loader (D128).',
  'Po refaktoryzacji: historia meczów i powtórki (D129), zderzenia pocisków (D130), pociski 2D (D131), powłoka arcade.',
  'Zmierzone progi M0: krok p99 0,023 ms, rollback 8 klatek p99 0,540 ms, 10 001 identycznych checksumów, stałe 60 fps przy rollbacku.',
  'Otwarty punkt: RTT przez prawdziwą sieć między dwoma komputerami. Kod jest gotowy, potrzebny jest partner i tunel.',
  'Grafika: część inżynierska gotowa; obie postacie są narysowane w całości, sceny to placeholdery.',
  'Pozostało: ręczne przepisanie, pomiary M-A, M-B, M-C i sesja na dwóch komputerach (na przepisanym kodzie, zaraz po etapie 6, rozdział 13), rysunki i tekst pracy. '
  '<b>Kod do początku stycznia 2027, tekst do końca stycznia 2027.</b>')
P('Źródłem prawdy o tym, co i dlaczego budować, jest vault Obsidian (/home/kyzelm/Obsidian/Universus/): Decision Log (D1–D225), '
  'dziennik implementacji (z niego powstaje rozdział 5 pracy), plan refaktoryzacji, Port Guide, tablica zadań, metodologia pomiarów '
  'i notatki architektury.')

# ==================================================================================================
H1('Dodatek A. Funkcje pakietu sim')
P('Wszystkie funkcje poza testami, z opisem po polsku. Pominięte są tylko jednolinijkowe pomocniki zapisu bajtów. Kolejność jak w plikach.')
FUNCS = [
    ('fix.go', [('FromInt, ToInt', 'Konwersja int ↔ Fix; ToInt zaokrągla w dół, także dla ujemnych'), ('Mul, Div', 'Mnożenie i dzielenie przez pośrednie int64; Div obcina w stronę zera'),
                ('Abs', 'Wartość bezwzględna'), ('UnmarshalJSON, digits', 'Parsowanie liczby dziesiętnej z JSON arytmetyką całkowitą (D68)')]),
    ('rand.go', [('Rand, RandN, xorshift, scale', 'Następna wartość xorshift32 i wartość z [0, n); stan w GameState.RNG, ten sam krok dla urządzenia AI')]),
    ('checksum.go', [('Checksum, fnv1a', 'FNV-1a nad surowymi bajtami GameState')]),
    ('state.go', [('New, NewMatch, NewStateOf', 'Konstruktory stanu; NewStateOf(Setup) to ogólny przypadek, także dla treningu i AI'),
                  ('Advance, fight', 'Jedna klatka: zdarzenia, AI, historia, potem hitstop, freeze, faza albo kroki 1–8 (fight); na końcu krok 9'),
                  ('integrate', 'Krok 3: grawitacja, prędkość, lądowanie'), ('detectHits', 'Krok 6: P1 → P2, potem P2 → P1'),
                  ('resolveHits', 'Krok 7: rozstrzygnięcie obu kontaktów'), ('updateTimers', 'Krok 8: zasoby, runda, freeze'),
                  ('connects', 'Czy hitboxy atakującego nachodzą na hurtboxy obrońcy (z juggle i nietykalnością)'),
                  ('hitNum', 'Numer trafienia hitboxów w bieżącej klatce ruchu'),
                  ('applyHit', 'Część kontaktu po stronie obrońcy: pancerz, blok albo czyste trafienie'),
                  ('absorbHit', 'Trafienie pochłonięte przez pancerz: zmniejszone obrażenia, bez stunu'),
                  ('blockHit', 'Blok: blockstun, chip, odrzut; nie zaczyna ani nie kończy combo'),
                  ('cleanHit', 'Trafienie: stun, obrażenia, meter, odrzut, w tej kolejności'),
                  ('separate, clampToStage, wallCorrection', 'Krok 4: rozsunięcie pushboxów (po połowie, albo całe na gracza w powietrzu, D146; nie w trakcie trzymania w rzucie, D219) i ściany'),
                  ('updateFacing', 'Obrót postaci do siebie'), ('centreCamera, updateCamera, clampCamera', 'Kamera: środek między graczami, ruch tylko gdy trzeba, w granicach sceny')]),
    ('input.go', [('direction', 'Bitfield → kierunek numpad względem strony'), ('at', 'Odczyt historii z pierścienia'),
                  ('MotionAt, scan, satisfies', 'Rozpoznanie motion o najwyższym priorytecie, skan wstecz'),
                  ('pressed, held, count', 'Krawędź wciśnięcia i liczba wciśniętych przycisków zbioru'),
                  ('pressFrame, pressWithin', 'Najnowsza klatka świeżego wciśnięcia w oknie bufora')]),
    ('fighter.go', [('Actionable, stunned, Airborne', 'Predykaty stanu'), ('enter, stay, knockdown, land, hurt, forward', 'Zmiana stanu, powalenie, lądowanie z recovery, obrażenia, kierunek'),
                    ('enterMove', 'Start ataku; zużywa wciśnięcia do tej klatki (Eaten)'), ('resolveInputs', 'Krok 1: wejście → przejście stanu, ruch, follow-up, para spóźniona'),
                    ('resolveMovement, doubleTapped', 'Kierunkowa część kroku 1: dash, skok, kucanie, chód'), ('cancelMask, followOpen', 'Czy i w co można teraz anulować; czy follow-up jest otwarty'),
                    ('moveFor, tierOf', 'Wybór ruchu: najnowsze wciśnięcie, potem kategoria, z kosztem meter'), ('pairLate', 'Drugi przycisk pary spóźniony o klatkę lub dwie zamienia normal na parę (D94)'),
                    ('advanceState', 'Krok 2: zegar stanu i prędkość'), ('move, absorbs', 'Bieżący ruch; czy pancerz pochłonie trafienie'),
                    ('Hurtboxes, Hitboxes, Pushbox', 'Boxy w świecie dla klatki'), ('blocking', 'Czy gracz blokuje dany poziom ataku (do tyłu, kucanie dla low)')]),
    ('character.go', [('Box: UnmarshalJSON, Empty, World, Overlaps', 'Box z JSON, pusty box, przeniesienie do świata z lustrzanym odbiciem, przecięcie'),
                      ('Move: IsSpecial, Armored, Launches, Invulnerable, Category, presses', 'Właściwości ruchu z danych'),
                      ('Move: Total', 'Długość ruchu, liczona'), ('Character.find', 'Pierwszy ruch postaci spełniający warunek'), ('Move: BoxesAt, HitNumber', 'Keyframe obowiązujący w klatce ruchu'),
                      ('ProjectileSpec.Exists', 'Czy ruch wystrzeliwuje pocisk'), ('LoadCharacters, CharacterAt, NumCharacters', 'Roster globalny, ładowany raz')]),
    ('damage.go', [('counterClass', 'Rodzaj trafienia: zwykły, counter, punish'), ('starterScale, comboScale', 'Mnożniki startera i n-tego trafienia'),
                   ('scaledDamage', 'Pełny wzór obrażeń w stałej kolejności'), ('counterHitstun', 'Dodatkowy hitstun counter/punish')]),
    ('knockback.go', [('Knockback, JuggleLimitOf', 'Odrzut danego trafienia ruchu, limit juggle'),
                      ('applyKnockback, pushedIntoWall', 'Odepchnięcie obrońcy; przy ścianie cofa się atakujący'), ('juggled, gravity', 'Odmowa trafienia po limicie; rosnąca grawitacja w juggle')]),
    ('projectile.go', [('advanceProjectiles', 'Krok 5: lot, wygaśnięcie, nowe pociski, zderzenia'), ('clashProjectiles', 'Wszystkie pary wrogich pocisków tracą po trafieniu (D130)'),
                       ('spawn, spec', 'Nowy pocisk w pierwszym wolnym slocie; dane ruchu, który go wystrzelił'), ('resolveProjectiles', 'Trafienia pocisków (kroki 6–7)'),
                       ('ProjectileBox', 'Hitbox pocisku w świecie')]),
    ('throw.go', [('throwable, techFrame', 'Czy obrońcę można rzucić; czy wcisnął tech w oknie'), ('throwOf, applyThrow, tech', 'Zwykły rzut postaci, skutek rzutu (ofiara ustawiona w throwDistance, D156, rzucający staje), ucieczka: obaj odsuwają się płynnie (D152)'), ('holding, carry', 'Rzut, w którym postać trzyma drugą; ofiara przy rękach, para z dala od ściany (D215, D216)'), ('slam, throwDamage', 'Uderzenia o ziemię i ich część obrażeń; zabija tylko ostatnie (D213)'), ('moveLength', 'Długość ruchu; rzut z powaleniem kończy się odskokiem (D216)')]),
    ('resource.go', [('LoadBalance, BalanceOf', 'Instalacja i odczyt tunables'), ('updateResources, anyoneStunned, gainSuper, earnSuper', 'Krok 8: zasoby, trening, przyrost meter z limitem; super nie daje meter atakującemu')]),
    ('round.go', [('updateRound, aheadOnHealth, endRound', 'KO i koniec czasu, zwycięzca rundy'), ('enterPhase, phaseLength, advancePhase', 'Fazy przejściowe'),
                  ('matchWinner, startRound', 'Koniec meczu; reset postaci na następną rundę')]),
    ('events.go', [('clearEvents, packEvents', 'Czyszczenie flag; obie postacie w jednym słowie')]),
    ('ai.go', [('aiInput, aiStep, aiDecide', 'Wejście AI na klatkę (plan w stanie albo w urządzeniu); lista reguł w kolejności priorytetu'), ('aiPress, press', 'Plan → przyciski'), ('aiCanShoot, aiCanEscape, aiHasCommandGrab', 'Czy otwarty jest drugi etap pocisku; czy stać go na niewrażliwy EX na 214; czy postać ma chwyt na półkole'),
               ('aiSeen, aiIncoming, aiRecovering, aiDistance', 'Percepcja z opóźnieniem reakcji'), ('aiRoll, aiHasProjectile, aiProjectileUp', 'Losowanie z RNG stanu; czy postać ma pocisk i czy jej pocisk już leci'),
               ('NewAIDevice, Press, RandN', 'Urządzenie AI z własnym ziarnem dla bota i replay bot')]),
    ('rollback.go', [('NewSession, NewSessionOf', 'Sesja z pierścieniami'), ('Advance, Rewind, EventsAt', 'Klatka z zapisem, cofnięcie, zdarzenia'),
                     ('State, Frame, Checksum', 'Odczyt')]),
    ('snapshot.go', [('WriteSnapshot', 'Pakowanie RenderSnapshot (564 B) do bufora')]),
    ('dump.go', [('Dump', 'Każde pole stanu w kolejności deklaracji, linia po linii')]),
    ('replaylog/log.go', [('Encode, Decode', 'Zapis i odczyt logu; Decode odrzuca wszystko, czego nie odtworzy wiernie')]),
    ('wasm/main.go', [('main', 'Ładuje dane, rejestruje obiekt sim z 17 funkcjami, czeka')]),
]
rows = [['Plik', 'Funkcje', 'Działanie']]
for f, fs in FUNCS:
    for i, (name, desc) in enumerate(fs):
        rows.append([f if i == 0 else '', name, desc])
T(rows, [24, 62, 84], mono_cols=(1,), font=7.6)

H1('Dodatek B. Decyzje przywołane w dokumencie')
DEC = [('D6', 'Symulacja w Go, kompilowana do WASM dla przeglądarki.'), ('D15', 'Fallback przez relay WebSocket na serwerze Go zamiast TURN.'),
       ('D19', 'Weryfikacja działa tylko dla ranked.'), ('D44', 'Ranking: ligi LP w stylu SF6.'), ('D49', 'Harness bot-vs-bot przez sieć jest wymagany.'),
       ('D52', 'Mecz zgłoszony przez jedną stronę się liczy.'), ('D68', 'Liczby z JSON postaci bez ParseFloat, arytmetyką całkowitą.'),
       ('D69', 'Loader sprawdza powiązane stałe (skok).'), ('D74', 'Cancel wymaga kontaktu; nie ma cancelowania chybień.'),
       ('D81', 'Warstwa sztucznych warunków sieci.'), ('D85', 'Synchronizacja czasu jednostronna, płaci strona z przodu.'),
       ('D88', 'Jeden endpoint, jeden kod pokoju; serwer kopiuje bajty, których nie czyta.'), ('D90', 'Wejście klatki ustalane raz; tick bez symulacji wysyła ponownie.'),
       ('D93', 'Backend na net/http bez frameworka; klient i socket z jednego originu.'), ('D94', 'Drugi przycisk pary może się spóźnić o klatkę lub dwie.'),
       ('D101', 'M-A mierzone na dwa sposoby; wymuszony jest wynikiem.'), ('D104', 'Pokój po kodzie wymaga konta (z bazą).'),
       ('D113', 'Tagi Aseprite = id ruchu i nazwa stanu; brak pola animation.'), ('D117', 'Rozmiar płótna z eksportu, stopy ze slice\'a origin.'),
       ('D118', 'Arkusz dla każdej postaci, dowolna liczba eksportów.'), ('D119', 'Target combo jako osobne ruchy z "after".'),
       ('D120', 'Wielotrafieniowe ruchy numerują trafienia (hitNum).'), ('D121', 'Follow-upy wieloetapowe: dir, needsHit, window.'),
       ('D122', 'Bez Drive i Burnout; EX z super meter; chip może zabić.'), ('D123', 'Jeden super na postać.'), ('D124', 'Jedno AI, bez poziomów.'),
       ('D125', 'Manekin bez nagrywania.'), ('D126', 'Super freeze 40 klatek w GameState.Freeze.'), ('D127', 'Opcje w localStorage, rozwiązywane przed bitfieldem.'),
       ('D128', 'Loader dekoduje JSON prosto do struktur sim.'), ('D129', 'Historia i powtórki z danych weryfikacji, bez nowej tabeli.'),
       ('D130', 'Zderzenia pocisków z wytrzymałością.'), ('D131', 'Pociski w dwóch wymiarach z grawitacją.'),
       ('D132', 'Online każdy wybiera własną postać; host sadza obie.'), ('D133', 'Kod tylko dla testów żyje w testach.'),
       ('D134', 'Ekran 320 jednostek, widok przybliża.'), ('D135', 'Kilka scen jako tła, tylko w widoku.'), ('D136', 'Scena wybierana po wyborze postaci offline, losowa online.'),
       ('D137', 'Grafika może powstać z AI (PixelLab), deklarowane w pracy.'),
       ('D138', 'Mecz i menu 384×224 jak CPS3, ekran 192 jednostki, bez zoomu, sharp bilinear do okna.'),
       ('D139', 'Meter z 3 pasków: EX 1 pasek, super 3.'),
       ('D140', 'Świat w skali 2,4 px na jednostkę, ekran 160 jednostek: Relu ma 115 px wzrostu.'),
       ('D141', 'Skok niższy o 30% przy tym samym czasie lotu; widok płynnie oddala się do 0,8 przy wysokim skoku i dużym dystansie.'),
       ('D142', 'Ekran 398×224, najbliżej 16:9 przy wysokości CPS3; kamera 83 jednostki; pozycja startowa w danych (startX).'),
       ('D143', 'Każdy tag ma własną animację: osobne siły specjali, prejump i landing, rzucany osobno dla każdego chwytu.'),
       ('D144', 'Skok w przód i w tył o 40% krótszy przy tym samym czasie lotu (jumpForwardVX 1,5 i 1,25).'),
       ('D145', 'Pushbox niższy od ciała (40 i 44), skok 1,8 i 1,5: z bliska da się przeskoczyć przeciwnika w każdej parze.'),
       ('D146', 'Gdy jeden gracz jest w powietrzu, a drugi stoi, całe nachodzenie pushboxów przesuwa tylko tego w powietrzu.'),
       ('D147', 'Scanlines jako opcja: nad meczem i menu (domyślnie), tylko nad menu albo wcale.'),
       ('D148', 'Po jednorazowym tagu widok gra w pętli &lt;tag&gt;_loop, jeśli arkusz go ma (kucanie z oddechem).'),
       ('D149', 'Arkusz sprite\'ów przycięty: każdy rysunek tylko swoimi pikselami, upakowany w rzędy; ok. 1000 rysunków na postać.'),
       ('D150', 'Pushbox w powietrzu ucięty od dołu o 8 jednostek (airPushbox): przeskok działa z 4–6 jednostek dalej.'),
       ('D151', 'Wstawanie z kucania: idle zaczyna się od &lt;stan&gt;_end stanu, z którego postać wyszła; widok pamięta tylko poprzedni stan.'),
       ('D152', 'Tech odsuwa obu graczy płynnie: prędkość wygasa jak odrzut, ok. 24 jednostki w ok. 10 klatek, zamiast skoku w jednej klatce.'),
       ('D153', 'Trafiony w powietrzu ma własną animację hitstun_air; widok wybiera ją, gdy postać w hitstunie jest nad podłogą.'),
       ('D154', 'Okno techu 5 → 10 klatek, liczone wstecz od klatki, w której rzut trafia.'),
       ('D196', 'Blok z kucnięcia ma własną animację blockstun_crouch; widok wybiera ją, gdy blockstun przyszedł z kucnięcia.'),
       ('D200', 'Kucany ruch kończy się w Crouch, nie w Idle: bez klatki na stojąco, gdy gracz trzyma dół.'),
       ('D201', 'Hurtboxy Flapa pasują do rysunku: 36 jednostek szerokości zamiast 28 (czubki butów i palce wystają), box w powietrzu podniesiony na 8–55; pushbox bez zmian.'),
       ('D202', 'Hurtbox Flapa w kucki 36 → 42 jednostki wysokości, także w kucanych ruchach: nowy rysunek kucnięcia ma ok. 104 px, a niżej PixelLab go nie rysuje.'),
       ('D203', 'Pushbox Flapa 28 → 36 jednostek szerokości, jak hurtbox (także w powietrzu): z bliska nie wchodzi już rysunkiem w przeciwnika; zasięg chwytów bez zmian.'),
       ('D204', 'Hurtboxy Relu dopasowane do rysunku: w kucki 32 → 40 jednostek (2MK 44, 2HK 35), w powietrzu 4–44 → 3–37 (jHP 3–41); szerokość bez zmian.'),
       ('D205', 'Stun przyjęty w kucki (Crouched = 1: Crouch, kucany ruch albo trzymany dół w chwili trafienia) ma hurtbox kucania i kończy się w Crouch, nie w Idle; RenderSnapshot niesie Crouched, więc widok wybiera blockstun_crouch bez zgadywania z poprzedniej klatki.'),
       ('D209', 'Lariaty Flapa stoją w miejscu i sięgają tyle, co rysunek: PP 42 → 28 jednostek z przodu. EX ma własną animację, jeden obrót w 14 klatek i hitbox idący za rękami; wczesne trafienia nie odpychają.'),
       ('D210', 'Wzmocniony Flap czerwienieje: EX lariat i trzymany 5HP. Kolor jest namalowany w sprite’ach (art/pump.py), widok go nie rysuje.'),
       ('D211', 'Trafiony rzut gra od pierwszej klatki active, niezależnie od tego, jak późno złapał.'),
       ('D212', 'Widok oddala się do 0,8, gdy ktoś jest rzucany, aż ofiara wstanie.'),
       ('D213', 'Długie rzuty: throwTime wydłuża je dla obu, throwHits to klatki uderzeń o ziemię (do 4) z częścią obrażeń; zabija tylko ostatnie, zegar rundy czeka, a trzymającego nie da się trafić.'),
       ('D214', 'Super może mieć własne rysunki na czas super freeze, tag &lt;id&gt;_freeze; snapshot niesie pozostałe klatki Freeze.'),
       ('D215', 'Długi rzut odsuwa się od ściany o throwWallRoom, żeby nie grał poza ekranem.'),
       ('D216', 'Po każdym rzucie z powaleniem rzucający odskakuje backdashem i jest wolny 4 klatki przed ofiarą: najszybszy kolejny chwyt wchodzi 11–12 klatek po jej wstaniu.'),
       ('D217', 'Chwyty Flapa biją mocniej (super 3500 → 6000), bo trudno je wykonać; zwykły rzut bez zmian.'),
       ('D218', 'Flap jako ofiara rzutu jest animowany osobno, w swoich proporcjach, i rysowany przed rzucającym, z wyciętymi ramionami rzucającego (art/caught.py).'),
       ('D219', 'Pushboxy nie rozpychają, gdy rzut trzyma ofiarę: rzucający nie jest już odpychany przez trzymanego Flapa.'),
       ('D220', 'Super Flapa sięga 46 jednostek zamiast 26, najdalej z jego chwytów.'),
       ('D221', 'Zwykły rzut każdej postaci sięga tak samo: 18 jednostek za własny pushbox (Flap 42 → 36, Relu 38 → 30).'),
       ('D222', '63214MP i 63214HP sięgają trochę dalej: 34 → 37 i 28 → 32 jednostki.'),
       ('D223', 'Hurtboxy ataków Flapa idą za narysowaną kończyną (jak u Relu, D192), a hitboxy leżą na niej; jHP obejmuje całe ciało bez ramion. Relu: poprawione boxy LPLK, 2LP i 2HP.'),
       ('D224', 'Normale łączą się w combo: więcej hitstunu na 5MP i lekkich, 5HP wchodzi w specjale, PP Flapa rusza do przodu, a jego super nie jest już cancelem. Po stunie i powaleniu przez 6 klatek nie da się rzucić (throwSafeFrames), więc chwyt po zablokowanym ciosie nigdy nie jest gwarantowany.'),
       ('D225', 'Enter wybiera w każdym menu obok ciosów graczy (zmiana D191); przypisany w opcjach zachowuje swoje przypisanie, a przy wyborze postaci zatwierdza pierwsze wolne miejsce.'),
       ('D155', 'Knockdown po rzucie zaczyna się od leżenia (knockdown_floor): upadek rysuje animacja rzucanego.'),
       ('D156', 'Rzut ustawia ofiarę w throwDistance przed rzucającym, niezależnie od zasięgu, z którego chwycił (Relu 30 jednostek).'),
       ('D157', 'Rzut i rzucany generowani jako jedna animacja dwóch postaci (ofiara na zielono), rozdzielana kolorem na dwa eksporty (art/pair.py).'),
       ('D158', 'Trafienie odwraca obrońcę twarzą do atakującego, także w powietrzu i w hitstunie, gdzie sam się nie obraca.'),
       ('D159', 'Postaci w backdashu nie da się rzucić żadnym rzutem, także komendowym.'),
       ('D160', 'Chybiony rzut ma własną animację &lt;id&gt;_whiff; RenderSnapshot niesie HasHit, widok gra ją, dopóki ruch nie trafił.'),
       ('D161', 'Relu wzorowany na Edzie ze Street Fighter 6: bokser z neuronami z pięści, silny na średnim dystansie, słaby z bliska; 32 ruchy.'),
       ('D162', 'Follow-up z hold wychodzi, jeśli przycisk jest trzymany w klatce okna; bez licznika ładowania w stanie.'),
       ('D163', 'Ruch może mieć własny odrzut przy bloku (blockPush); ujemny przyciąga.'),
       ('D164', 'Pocisk z rehit trafia co N klatek, aż skończy się durability; te trafienia nie liczą się do juggle.'),
       ('D165', 'Follow-up specjala jest specjalem: chip, bonus meter, ciężki starter, bez wymogu postawy.'),
       ('D166', 'Super nie daje meter atakującemu; obrońca dostaje swoją część.'),
       ('D167', 'Neurony Relu rysował kod widoku; zastąpione przez D179 i D184.'),
       ('D168', 'AI wyprowadza drugi etap własnego pocisku i ucieka tylko niewrażliwym, opłaconym DP.'),
       ('D169', 'Ćwierćkole z chodu daje ruch QCF, jeśli na tym przycisku nie ma DP.'),
       ('D170', 'Kierunek follow-upu pomija dół: 4 przyjmuje też 1, a 6 też 3.'),
       ('D171', 'Dasha nic nie przerywa, nawet specjal; → ↓ ↘ po chodzie i krótkiej przerwie daje więc dash.'),
       ('D172', 'High mija kucającego, który nie blokuje; overhead trafia. Blok w kucki: patrz D183.'),
       ('D173', 'Blitz (214P, trzy ciosy w biegu) zastępuje uppercut Relu; EX jest niewrażliwy do pierwszego ciosu i to jego jedyna ucieczka.'),
       ('D174', 'Super Relu podbija rywala przy każdym dotknięciu kuli; więcej trafień gracz zdobywa, utrzymując go nad nią.'),
       ('D175', 'knockback może być listą, po jednym na trafienie (Blitz: ostatni cios odpycha, w EX wyrzuca w górę).'),
       ('D176', 'Pocisk z rehit trafia w klatce dotknięcia, gdy minął odstęp; odlicza go pole Wait pocisku, nie Life.'),
       ('D177', 'Blitz nie ma limitu trafień w powietrzu (juggleLimit 99) i kończy combo; Spark sięga tylko z bliska.'),
       ('D178', 'Stojące kopnięcia i ciężki cios z wyskoku Relu sięgają energią z pięści, nie długą ręką; jLP jest krótki (22).'),
       ('D179', 'Energia Relu jest fioletowa, wielkości hitboxa i namalowana w sprite’ach (na razie 5LK, 5MK, 5HK, jHP), a nie rysowana w grze; atakujący jest rysowany z przodu.'),
       ('D180', 'W powietrzu Relu ma krótki cios na LP i MP, mocny cios energią tylko na HP i kolano na każdym kopnięciu.'),
       ('D181', '5MK Relu to low z daleka, w stopy, a 5HK to high na wysokości głowy; stojącego overheada już nie ma.'),
       ('D182', 'Te cztery ciosy to sierpowe ze zgiętą ręką, a trafia osobny łuk włókien nerwowych przed Relu, jak u Eda (art/arc.py).'),
       ('D183', 'High da się zablokować także w kucki; blok w kucki przełamuje tylko overhead. Kucający bez bloku nadal unika higha.'),
       ('D184', 'Flickery Relu rzucają sieć neuronów z pięści, Blitz to trzy sierpowe w kroku, a pociski to namalowane sieci neuronów (art/web.py) jako sprite’y; snapshot niesie właściciela, ruch i zwrot pocisku.'),
       ('D185', 'Wybór postaci pokazuje narysowaną twarz 48×48 (client/public/portraits/&lt;imię&gt;.png); postać bez pliku dostaje głowę ze sprite’a.'),
       ('D186', 'Lekki Flicker Relu ma 12 klatek startupu zamiast 14; przytrzymanie dalej sprawdzane w klatce 10.'),
       ('D187', 'Lekki Flicker ma własny zamach, żeby przeciwnik odróżnił go od średniego; ruch może zaczynać się od &lt;skąd&gt;_to_&lt;ruch&gt;, gdy wychodzi z innego ruchu; widok pamięta poprzedni tag.'),
       ('D188', '5MK Relu to mid na wysokości brzucha: sierpowy na korpus z łukiem energii; blokuje się go stojąc i w kucki.'),
       ('D189', '5HK Relu można anulować w specjale, nie tylko w supera.'),
       ('D190', 'Strona sterowania dzieli ruchy na kategorie (special, super, target combo, universal) z opisem wybranego ruchu obok; Relu ma nazwy z sieci neuronowych (activation, backprop, gradient step, boost, dropout, forward pass, epoch, input/output layer, attention is all you need), tylko w Menu.tsx.'),
       ('D191', 'Menu obsługuje się jak automat: tylko klawiszami graczy z ustawień (drążek, cios wybiera, kopnięcie cofa), bez myszy, Enter i spacji; Esc otwiera menu w meczu; legenda klawiszy na dole każdego ekranu.'),
       ('D192', 'Hurtboxy ataków Relu idą za narysowaną kończyną, zmierzoną ze sprite’a (bez energii) w pasie wysokości hitboxu, przez startup, active i recovery; chybiony cios da się ukarać.'),
       ('D193', 'Kai nazywa się teraz Relu (od funkcji aktywacji ReLU), jak jego ruchy z nazwami z sieci neuronowych; zmienia się tylko nazwa, sprite’y bez zmian.')]
T([['Nr', 'Decyzja']] + [list(x) for x in DEC], [14, 156])
P('Pełne uzasadnienia: vault, 00 Meta/Decision Log.md.')

# ==================================================================================================
# Port appendices: generated from the tree, so they cannot drift from the code they describe.
H1('Dodatek C. Mapa plików do przepisania')
P('Generowana z drzewa referencji przy każdym budowaniu dokumentu. Dla każdego etapu pliki są w kolejności przepisywania, z liczbą linii '
  '(z komentarzami), importami z własnego projektu i deklaracjami najwyższego poziomu w kolejności z pliku. Deklaracje to mapa do '
  f'odhaczania: plik jest przepisany, gdy każda nazwa z listy istnieje w porcie. Zakresy linii (np. state.go 1–{STATE_SPLIT}) dzielą plik '
  'między etapy; granice wyznacza kod (koniec struktury, początek Advance), a nie numer wpisany na sztywno.')
port_total = 0
for stage, files in PORT:
    rows, total = [], 0
    for path, lo, hi, note in files:
        n, decls, deps = port_file(path, lo, hi)
        total += n
        rng = f' {lo or 1}–{hi or ""}' if lo or hi else ''
        name = path + rng + (f'<br/><i>{note}</i>' if note else '')
        rows.append([name, str(n), ', '.join(deps) or '—', ', '.join(decls) or '—'])
    port_total += total
    H2(f'C.{stage} Etap {stage}: {dict((s, z) for s, z, *_ in stages)[stage]} ({num(total)} {linii(total)} w plikach)')
    T([['Plik', 'Linie', 'Importuje', 'Deklaracje w kolejności']] + rows, [42, 11, 30, 87], mono_cols=(3,), font=7)
P(f'Razem we wszystkich plikach: <b>{num(port_total)} {linii(port_total)}</b>. Kolumna linii w 13.5 to te same sumy plus tymczasowy App.tsx '
  f'z etapu 5 ({TEMP_APP} linii). game.ts, account.ts i App.tsx liczą się w całości w etapie, w którym się zaczynają, choć rosną '
  'jeszcze w późniejszych.')

H1('Dodatek D. Katalog testów bramkowych')
P('Generowany z kodu: plik i liczba linii każdego testu odczytane z referencji, opis po polsku. Test przepisuje się razem z pomocnikami, '
  'które wywołuje (zwykle na górze tego samego pliku), a nie cały plik testów. „BRAK” oznacza, że test zmienił nazwę w referencji i '
  'ten dokument trzeba poprawić.')
rows, gate_go_total = [], 0
for stage, names, desc in GATE_GO:
    found = [go_test_lines(n) for n in names]
    n = sum(c for _, c in found)
    gate_go_total += n
    rows.append([stage, '<br/>'.join(names), found[0][0], str(n), desc])
T([['Etap', 'Test', 'Plik', 'Linie', 'Co dowodzi']] + rows, [11, 57, 38, 10, 54], mono_cols=(1, 2), font=6.8)
P(f'Testy Go razem: <b>{gate_go_total} linii</b>, bez pomocników i bez main_test.go (fikstura etapu 3, '
  f'{len((REPO / "sim/main_test.go").read_text().splitlines())} linii, przepisywana w całości).')
H2('D.1 Testy klienta (vitest)')
rows = []
for stage, path, titles, desc in GATE_TS:
    src = (REPO / path).read_text()
    alln = re.findall(r'''^\s*(?:test|it)\(['"`](.+?)['"`],''', src, re.M)
    picked = alln if titles is None else [t for t in alln if any(t.startswith(x) or x in t for x in titles)]
    rows.append([stage, path.replace('client/', ''), f'{len(picked)} z {len(alln)}', desc])
T([['Etap', 'Plik', 'Testy', 'Co dowodzi']] + rows, [10, 52, 18, 90], mono_cols=(1,), font=7.4)

Doc(sys.argv[2]).multiBuild(story)
