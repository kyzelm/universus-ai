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
P('Stan repozytorium: 26 listopada 2026 (Decision Log do D131)', small)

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
   ['GameState', 'Jedna płaska struktura z całym stanem gry: 688 bajtów. Zapis i odczyt stanu to zwykła kopia bajtów (saved := s).'],
   ['RenderSnapshot', 'Binarny obraz stanu dla widoku (496 bajtów), zapisywany w pamięci WASM i czytany przez jeden DataView.'],
   ['Checksum', 'Skrót FNV-1a liczony z bajtów stanu. Dwie maszyny porównują checksumy co 30 klatek i tak wykrywają rozjazd (desync).'],
   ['Desync', 'Dwie maszyny mają inny stan dla tej samej klatki. Zawsze błąd: stan poza GameState, float, kolejność albo nierówne wejścia.'],
   ['Frame data', 'Liczby opisujące ruch: startup (klatki do trafienia), active (klatki z hitboxem), recovery (klatki powrotu), hitstun, blockstun.'],
   ['Frame advantage', 'Ile klatek wcześniej atakujący może działać niż obrońca po trafieniu (on hit) albo bloku (on block). Liczone, nie zapisywane w danych.'],
   ['Hitbox / hurtbox / pushbox', 'Prostokąty: hitbox zadaje trafienie, hurtbox je przyjmuje, pushbox nie pozwala postaciom na siebie wejść.'],
   ['Hitstop', 'Kilka klatek zamrożenia całego meczu po trafieniu, żeby uderzenie było czytelne.'],
   ['SOCD', 'Jednoczesne przeciwne kierunki (lewo+prawo, góra+dół). Lewo+prawo daje neutral, góra wygrywa z dołem. Rozwiązywane w kliencie przed spakowaniem.'],
   ['Cancel', 'Przerwanie ruchu, który trafił, innym ruchem (np. normal w special), zanim skończy się jego recovery.'],
   ['Motion', 'Sekwencja kierunków przed przyciskiem w notacji numpad: 236 (QCF) dla fireballa, 623 (DP) dla uppercuta, 214 (QCB), 63214 (HCB), 236236 dla supera.'],
   ['Super meter', 'Jedyny zasób postaci (D122): 2000 jednostek. EX kosztuje 400, super 1000.'],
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
   ['tools/', 'Narzędzia: replay (powtórki i checksumy), bramka determinizmu, benchmark, generator sprite\'ów, generator dźwięków, skrypt dev.'],
   ['testdata/', 'Korpus logów wejść. Każdy znaleziony błąd desync trafia tu jako log regresyjny.'],
   ['art/', 'Ręcznie rysowane eksporty z Aseprite (art/&lt;postać&gt;/), tło sceny (art/stage.png) i nagrania dźwięków (art/sounds/). Katalog powstaje razem z pierwszą grafiką.'],
   ['docs/', 'Ta dokumentacja.'],
   ['.github/workflows/', 'Jeden workflow CI: lint, testy, bramka determinizmu, wydajność, build klienta.'],
   ['Dockerfile, compose.yaml', 'Obraz z serwerem i zbudowanym klientem; compose stawia go razem z Postgresem.'],
   ], [38, 132])
P('To monorepo z jednym modułem Go (universus, Go 1.26). Kod Go to około 12 400 linii w sim/, server/, data/ i tools/ (z testami). '
  'Klient to 49 plików TypeScript (z testami). Zależności Go: tylko cztery (sterownik Postgresa pgx, bcrypt, JWT, WebSocket).')
T([['Część', 'Pliki źródłowe', 'Linie (bez testów)', 'Uwagi'],
   ['sim/ + data/', '20', '~3 300', 'state.go 628, fighter.go 583, character.go 328, data.go 302, ai.go 276'],
   ['server/', '11 + 4 migracje', '~2 500', 'match.go 479, auth.go 330, verify.go 298, main.go 286'],
   ['client/src/', '33', '~4 900', 'Menu.tsx 527, netplay.ts 448, draw.ts 412, game.ts 389, App.tsx 385'],
   ['tools/', '8', '~800', 'replay, determinism.sh, bench.mjs, sprites.py, sounds.py'],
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
   ['throw.go', 'Rzuty i tech (ucieczka z rzutu w oknie 5 klatek).', 'Bez rzutu blok wygrywa ze wszystkim.'],
   ['resource.go', 'Super meter (2000 jednostek), przyrost, tryb treningowy z pełnymi zasobami; struktura Balance.', 'Płaci za EX i super (D122). Wartości z balance.json.'],
   ['round.go', 'Rundy: do dwóch wygranych, 99 s, KO, czas, fazy przejściowe, zwycięzca meczu.', 'Przejścia rund to stan symulacji, więc też się cofają.'],
   ['events.go', '12 flag zdarzeń w stanie (bity 0–11 na gracza).', 'Bez tego dźwięk trafienia zagrałby 8 razy podczas rollbacku.'],
   ['rand.go', 'Generator xorshift32 ze stanem w GameState.', 'Losowość musi się cofać i powtarzać tak samo jak reszta stanu.'],
   ['checksum.go', 'FNV-1a nad bajtami stanu.', 'Wykrywanie desync.'],
   ['rollback.go', 'Session: pierścień 12 stanów, pierścień 64 zdarzeń, Rewind do 8 klatek wstecz.', 'Mechanizm rollbacku po stronie symulacji, alokowany raz.'],
   ['snapshot.go', 'RenderSnapshot: 496 bajtów little-endian.', 'GameState nigdy nie przechodzi przez granicę WASM.'],
   ['ai.go', 'Jeden przeciwnik skryptowy (D124): reguły w kolejności priorytetu, plan co 8 klatek, opóźnienie reakcji 16 klatek.', 'AI generuje tylko bitfield wejścia, dokładnie jak gracz.'],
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

H2('4.2 GameState: cały stan w 688 bajtach')
G(D.layout_bar('GameState (688 B, wszystkie pola 4-bajtowe, bez paddingu)',
               [('nagłówek meczu', 64, D.GREY), ('Players[0]', 232, D.BLUE), ('Players[1]', 232, D.BLUE), ('Projectiles[4]', 160, D.AMBER)], 688))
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
   ['64', 'Players[2]', '2×232 B', 'Dwie postacie, patrz niżej'],
   ['528', 'Projectiles[4]', '4×40 B', 'Active, Owner, Move, X, Y, VX, VY, Facing, Life, Hits'],
   ], [14, 38, 20, 98], mono_cols=(1,))
H3('PlayerState (232 B)')
T([['Offset', 'Pola', 'Znaczenie'],
   ['0', 'X, Y, VX, VY (Fix)', 'Pozycja i prędkość w 16.16'],
   ['16', 'Facing, Char, Health, Super', '+1/−1, indeks w rosterze, życie, meter w jednostkach'],
   ['32', 'Combo, ComboStarter, Counter', 'Liczba trafień w combo, mnożnik startera, klasa counter hit'],
   ['44', 'State, StateFrame, MoveIndex', 'Stan maszyny, klatka w stanie, aktywny ruch (−1 gdy brak)'],
   ['56', 'HasHit, Armor, Stun, Landing, Down', 'Ostatni trafiony hitNum, pochłonięte trafienia, pozostały stun, dług lądowania, powalenie'],
   ['76', 'Eaten, Events, Juggle', 'Ostatnia zużyta klatka wciśnięć, flagi zdarzeń, licznik juggle'],
   ['88', 'JumpVX, JumpHeld', 'Prędkość pozioma skoku, czy góra jest nadal trzymana'],
   ['96', 'AI, AIPlan', 'Czy AI steruje miejscem, plan z ostatniej decyzji'],
   ['104', 'Inputs[32] (uint32)', 'Pierścień historii wejść: Inputs[Frame % 32]'],
   ], [14, 60, 96], mono_cols=(1,))

H2('4.3 Maszyna stanów postaci')
G(D.state_machine(), 'Rys. 4. Stany PlayerState.State (wartość w nawiasie to liczba zapisana w stanie; nowe stany tylko dopisuje się na końcu).')
T([['Stan', 'Wejście', 'Wyjście', 'Actionable'],
   ['Idle, WalkF, WalkB, Crouch', 'Brak akcji / kierunek', 'Dowolna akcja', 'tak'],
   ['Dash, Backdash', 'Dwa stuknięcia w 10 klatek', 'Po dashFrames / backdashFrames', 'nie'],
   ['PreJump', 'Góra', 'Air po preJumpFrames; ta klatka sprawia, że rzut bije skok', 'nie'],
   ['Air', 'Koniec PreJump, odrzut', 'Lądowanie (Idle) albo atak w powietrzu', 'atak'],
   ['Attack', 'moveFor wybrał ruch', 'Koniec ruchu, cancel, trafienie przeciwnika', 'tylko cancel'],
   ['Hitstun, Blockstun', 'Trafienie / blok', 'Stun = 0 → Idle (albo Knockdown przy Down = 1)', 'nie'],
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
   ], [30, 16, 26, 98])
P('Rozpoznawanie motion skanuje historię <b>wstecz</b> i zwraca motion o najwyższym priorytecie: <b>236236 (podwójne QCF) → '
  '63214 (HCB) → 623 (DP) → 236 (QCF) → 214 (QCB)</b>. DP musi wygrywać z QCF, bo ruch 6-2-3 zawiera w sobie 2-3, i bez tego '
  'każdy DP byłby fireballem (test TestDPBeatsQCF). Prostszy motion może być spełniony przez bardziej złożony (satisfies). '
  'Kierunki są względne do strony, w którą patrzy postać (notacja numpad: 6 = do przodu).')

H2('4.6 Jak działa wybór ruchu')
P('Co klatkę fighter.go sprawdza, czy gracz może działać. Jeśli tak, moveFor przegląda listę ruchów postaci i wybiera ten, '
  'którego przycisk wciśnięto najpóźniej. Przy remisie wygrywa wyższa kategoria: <b>super &gt; EX &gt; special &gt; rzut &gt; normal</b>. '
  'Ruch, na który nie stać gracza (pole meter), jest pomijany, więc dwa ciosy na 236236 z pełnym paskiem dają supera, a z pustym '
  'spadają do zwykłego specjala (D123). Wciśnięcie żyje w buforze przez 6 klatek, więc przycisk naciśnięty trochę za wcześnie '
  '(np. w czasie hitstopu) i tak zadziała w pierwszej możliwej klatce.')
P('Wciśnięcie ruchu to zbiór przycisków i liczba wymaganych (Button, Need): „P” to dowolny cios, „PP” dowolne dwa ciosy. '
  'Krawędź wciśnięcia to dowolny nowo wciśnięty przycisk zbioru, więc trzymany cios nie połyka supera. Ruch już opłacony nigdy '
  'nie jest cofany przez drugi przycisk spóźniony o klatkę. Eaten zapamiętuje ostatnią klatkę, której wciśnięcia zostały zużyte, '
  'żeby jedno wciśnięcie nie wywołało dwóch ruchów.')
P('Ruch, który trafił (albo został zablokowany), otwiera okno cancel od pierwszej aktywnej klatki. W tym oknie może wyjść tylko '
  'ruch z kategorii wymienionej w polu cancel (chain, special, super). Ruch, który chybił, nie daje cancela (D74).')
H2('4.7 Combosy, ruchy wieloetapowe i wielokrotne trafienia')
B('Target combo (5LP &gt; 5LK &gt; 5MP u Kaia, 5HP &gt; 5HP u Torva): kolejny cios to osobny ruch z polem "after". Wychodzi tylko w oknie '
  'cancel poprzednika, a poza nim ten sam przycisk daje zwykły normal (D119).',
  'Drugi etap specjala (u Kaia 236P, potem 6+LP rzuca drugi fireball): ruch z "after", "dir" (wymagany kierunek), "needsHit": false '
  '(może wyjść po chybieniu) i opcjonalnym "window" (zakres klatek poprzednika) (D121).',
  'Wiele trafień w jednym ruchu (np. 214HP Torva): keyframe z hitboxem ma "hitNum". Każdy numer trafia raz, a HasHit pamięta numer '
  'ostatniego trafienia (D120).')
H2('4.8 Super, EX i super freeze')
B('Jeden pasek super meter, 2000 jednostek (superMax). Drive i Burnout zostały usunięte (D122).',
  'EX: motion i dwa ciosy albo dwa kopnięcia, koszt 400. Każdy EX to osobny ruch z własnymi frame data i tagiem sprite\'a.',
  'Jeden super na postać, 236236 i dowolny przycisk swojego rodzaju: Kai 236236P, Torv 236236K, koszt 1000 (D123).',
  'Start supera ustawia EventSuper; krok 8 ustawia Freeze = superFreeze (40). Widok błyska na tej samej fladze, tylko na potwierdzonych klatkach (D126).',
  'Chip (chipPercent = 12%) dotyczy zablokowanych specjali, EX i superów i może zabić, tak samo jak zmniejszone obrażenia przez pancerz (armorDamagePercent = 40%).')

H2('4.9 Obrażenia i meter')
cs = balance['comboScale']
G(D.bar_chart('comboScale: mnożnik n-tego trafienia w combo [%]', [str(i) for i in range(1, 11)], [cs], ['comboScale'], 0, 100, 20,
              hline=balance['minDamagePercent'], hlabel=f"minDamagePercent = {balance['minDamagePercent']}% (podłoga)", fmt='%d', height=160),
  'Rys. 6. Skalowanie combo z balance.json. Od 11. trafienia obowiązuje ostatnia wartość tabeli.')
P(f"Starter (ruch rozpoczynający combo) mnoży całe combo: lekki {balance['starterLight']}%, średni {balance['starterMedium']}%, "
  f"ciężki {balance['starterHeavy']}%. Counter hit to ×{balance['counterHitPercent']}% po podłodze i +{balance['counterHitstun']} klatki "
  f"hitstunu; punish daje +{balance['punishHitstun']} klatek hitstunu.")
P('<b>Przykład</b>: Kai, combo 5MP (600) → 5MP (600) → 236HP (600), starter średni (90%):')
ex = []
for n, base in enumerate([600, 600, 600], 1):
    v = base * balance['starterMedium'] // 100
    v = v * cs[n - 1] // 100
    v = max(v, base * balance['minDamagePercent'] // 100)
    ex.append(v)
C(f"trafienie 1: 600 × 90/100 = 540 × 100/100 = {ex[0]}\n"
  f"trafienie 2: 600 × 90/100 = 540 × 100/100 = {ex[1]}\n"
  f"trafienie 3: 600 × 90/100 = 540 ×  80/100 = {ex[2]}      max(432, 600×15/100=90) = {ex[2]}\n"
  f"razem: {sum(ex)} z 10000 życia Kaia")
P(f"Meter: atakujący dostaje damage × {balance['superDealtPercent']}/100, obrońca damage × {balance['superTakenPercent']}/100, a za "
  f"wykonanie specjala +{balance['superOnSpecial']}. Przykład: trafienie za 600 daje atakującemu 180 jednostek, obrońcy 90; EX "
  f"(400) to więc około trzech średnich trafień plus specjal.")
H2('4.10 Pociski')
B('Lot w dwóch wymiarach (D131): speed (do przodu), speedY (w górę przy wystrzale) i gravity (dodawana do prędkości pionowej co klatkę). '
  'Pocisk znika po czasie life albo przy podłodze. Kierunek właściciela zapisuje się w pocisku przy wystrzale.',
  'Zderzenia (D130): każdy pocisk ma Hits z pola durability. Każda nakładająca się para wrogich pocisków kosztuje oba jedno trafienie na '
  'klatkę; pocisk z zerem znika. Wszystkie pary są wyznaczane przed odjęciem, więc kolejność slotów nie wybiera zwycięzcy. U Kaia '
  'fireball ma 1, EX 2, super 5. Zdarzenie EventClash daje sygnał dźwiękowy.',
  'Pula 4 pocisków na cały mecz; spawn bierze pierwszy wolny slot. Snapshot pakuje żywe pociski od początku, nie po slotach.')
H2('4.11 Zdarzenia')
T([['Bit', 'Flaga', 'Na kim', 'Bit', 'Flaga', 'Na kim'],
   ['0', 'EventHit', 'trafiony', '6', 'EventFireball', 'właściciel pocisku'],
   ['1', 'EventBlock', 'blokujący', '7', 'EventJump', 'skaczący'],
   ['2', 'EventThrown', 'rzucany', '8', 'EventLand', 'lądujący'],
   ['3', 'EventKnockdown', 'powalony', '9', 'EventKO', 'pokonany'],
   ['4', 'EventSuper', 'używający supera', '10', 'EventFight', 'gracz 0 (start rundy)'],
   ['5', 'EventAttack', 'atakujący', '11', 'EventClash', 'właściciel pocisku'],
   ], [10, 30, 45, 10, 30, 45])
P('Session trzyma pierścień 64 klatek zdarzeń (EventsAt), spakowanych po 16 bitów na gracza. Klient odpala efekt dopiero wtedy, '
  'gdy klatka jest potwierdzona (oba wejścia znane), więc rollback nie powtarza dźwięku (test TestReplayingAFrameDoesNotRepeatItsEvents).')
H2('4.12 Rollback po stronie symulacji')
T([['Funkcja Session', 'Działanie'],
   ['NewSessionOf(setup)', 'Tworzy stan meczu i pierścienie: 12 stanów i 64 klatek zdarzeń, alokowane raz.'],
   ['Advance(in)', 'Zapisuje stan przed klatką do pierścienia, wykonuje GameState.Advance, zapisuje zdarzenia.'],
   ['Rewind(frame)', 'Przywraca stan z początku podanej klatki (najwyżej 8 wstecz).'],
   ['Adjust(frame, in)', 'Przypadek jednej klatki: cofnij i przelicz z poprawionym wejściem.'],
   ['Checksum(), Frame(), State()', 'Odczyt bez zmian.'],
   ], [44, 126], mono_cols=(0,))
P('Klatka z rollbackiem 8 klatek uruchamia symulację 9 razy i nadal musi zmieścić się w 16,6 ms. Zmierzone p99 to 0,540 ms (rozdział 12).')

# ==================================================================================================
H1('5. Granica WASM i formaty binarne')
P('Przez granicę WASM przechodzą tylko liczby i bajty snapshotu. GameState nigdy jej nie przekracza, a JSON nie jest używany. '
  'sim/wasm/main.go rejestruje obiekt globalny sim z poniższymi funkcjami; client/src/sim/wasm.ts je opakowuje.')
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
   ['dataVersion', '() → uint32', 'Version() danych, porównywane w handshake'],
   ['dump', '() → string', 'Wszystkie pola stanu (diagnostyka desync)'],
   ['noop, quit', '() → void', 'Pomiar kosztu przejścia granicy (bench) i zamknięcie'],
   ], [44, 44, 82], mono_cols=(0, 1))
N('Pamięć Go w WASM może urosnąć, a wtedy każdy ArrayBuffer zostaje odłączony. wasm.ts tworzy DataView raz i odtwarza go, gdy '
  'zmieni się wasmMemory.buffer.byteLength. Bez tego widok czyta zera po pierwszym wzroście pamięci.')
H2('5.1 RenderSnapshot (496 B, little-endian)')
G(D.layout_bar('RenderSnapshot', [('nagłówek', 36, D.GREY), ('gracz 1', 196, D.BLUE), ('gracz 2', 196, D.BLUE), ('pociski', 68, D.AMBER)], 496))
T([['Offset', 'Pole', 'Uwagi'],
   ['0', 'Frame', 'uint32'],
   ['4', 'CamX', 'Fix'],
   ['8', 'Hitstop', ''],
   ['12', 'Phase, Timer', 'Timer w klatkach; widok dzieli przez 60, bo tylko widok może mieć liczbę niecałkowitą'],
   ['20', 'Wins[0], Wins[1], RoundWinner, Winner', ''],
   ['36 + 196·i', 'gracz i: X, Y, Facing, MoveIndex, State, StateFrame, Health, Super, Combo, Counter, Actionable', '11 × int32 (44 B); Actionable to predykat sim, nie lista stanów w widoku'],
   ['+44', 'Pushbox', 'Box: x, y, w, h (16 B), w świecie'],
   ['+60', 'liczba hurtboxów, 4 × Box', '4 + 64 B'],
   ['+128', 'liczba hitboxów, 4 × Box', '4 + 64 B'],
   ['428', 'liczba pocisków, 4 × Box', 'Spakowane od początku, nie po slotach'],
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
   ['Styl', 'wszechstronny: fireball, uppercut', 'grappler: rzuty komendowe, pancerz'],
   ['Życie', str(chars[0]['health']), str(chars[1]['health'])],
   ['Chód przód / tył', f"{chars[0]['walkForward']} / {chars[0]['walkBack']}", f"{chars[1]['walkForward']} / {chars[1]['walkBack']}"],
   ['Skok (prędkość) / grawitacja', f"{chars[0]['jumpVelocity']} / {chars[0]['gravity']}", f"{chars[1]['jumpVelocity']} / {chars[1]['gravity']}"],
   ['Ruchy', str(len(chars[0]['moves'])), str(len(chars[1]['moves']))],
   ['Super', '236236P, 1400 obrażeń, pocisk (durability 5)', '236236K, 2100 obrażeń, pancerz 2'],
   ['Specjale', '236 fireball, 623 uppercut, 236P > 6P drugi fireball', '63214 rzut komendowy, 214 atak z pancerzem'],
   ], [46, 62, 62])


def frame_table(c):
    rows = [['Ruch', 'Wejście', 'Su', 'Ac', 'Re', 'Dmg', 'Hit', 'Blk', 'Poziom', 'Uwagi']]
    for m in c['moves']:
        inp = m.get('input', {})
        motion = {'qcf': '236', 'qcb': '214', 'dp': '623', 'qcfx2': '236236', 'hcf': '63214', '': ''}[inp.get('motion', '')]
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
        thr = m.get('throw')
        rows.append([m['id'], f"{st}{motion}{inp.get('button', '')}", m['startup'], m['active'], m['recovery'], m['damage'],
                     signed(adv(m, 'hitstun')), '—' if thr else signed(adv(m, 'blockstun')), m.get('attackLevel', ''), ', '.join(notes)])
    T(rows, [22, 20, 9, 9, 9, 12, 11, 11, 17, 50], mono_cols=(0, 1), font=7.4)


H2(f"6.2 Frame data: {chars[0]['name']}")
P('Su/Ac/Re: startup, active, recovery w klatkach. Hit/Blk: przewaga po trafieniu i bloku na pierwszej aktywnej klatce, '
  'liczona jak Move.OnHit/OnBlock: stun − (active − 1 + recovery). Wartości ujemne na bloku oznaczają ruch do ukarania.')
frame_table(chars[0])
H2(f"6.3 Frame data: {chars[1]['name']}")
frame_table(chars[1])
normals = ['5LP', '5MP', '5HP', '5LK', '5MK', '5HK', '2LP', '2LK', '2MP', '2HP', '2MK', '2HK']
def byid(c):
    return {m['id']: m for m in c['moves']}
k, t = byid(chars[0]), byid(chars[1])
G(D.bar_chart('Przewaga na bloku normali [klatki]', normals, [[adv(k[n], 'blockstun') for n in normals], [adv(t[n], 'blockstun') for n in normals]],
              [chars[0]['name'], chars[1]['name']], -12, 6, 2, height=170, hline=0, hlabel='0 = równo'),
  'Rys. 7. Lekkie ciosy są bezpieczne (dodatnie), ciężkie dają się ukarać. Torv jest wolniejszy, ale bije mocniej.')
G(D.bar_chart('Startup normali [klatki]', normals, [[k[n]['startup'] for n in normals], [t[n]['startup'] for n in normals]],
              [chars[0]['name'], chars[1]['name']], 0, 14, 2, height=150),
  'Rys. 8. Startup: im mniej, tym szybciej cios trafia. Najszybsze ciosy (4 klatki Kaia) to narzędzia do przerywania presji.')
H2('6.4 Pola ruchu')
T([['Pole', 'Znaczenie'],
   ['id', 'Nazwa ruchu w notacji numpad, np. 5LP, 236HP, 236EX, 236236P. Jest też nazwą tagu animacji (D113).'],
   ['input', 'stance (stand, crouch, air), button (LP…HK; P lub K = dowolny jeden; PP lub KK = dowolne dwa; LP+LK = rzut), motion (qcf, qcb, dp, qcfx2, hcf).'],
   ['startup, active, recovery', 'Klatki do pierwszego trafienia, klatki z hitboxem, klatki powrotu.'],
   ['damage, hitstun, blockstun, hitstop', 'Obrażenia i czasy ogłuszenia oraz zamrożenia po trafieniu.'],
   ['attackLevel', 'mid, high, low, overhead (overhead to high z dłuższym startupem). Low trzeba blokować w kucki, high na stojąco.'],
   ['cancel', 'W co ruch może być anulowany po trafieniu: chain, special, super.'],
   ['boxes', 'Keyframe\'y {frame, hurt, hit, hitNum} z boxami [x, y, szer, wys] względem stóp, dla postaci patrzącej w prawo.'],
   ['meter, super, armor', 'Koszt w jednostkach meter (EX 400, super 1000), flaga supera postaci, liczba pochłanianych trafień.'],
   ['launch, knockback, juggleLimit', 'Prędkość nadana atakującemu [vx, vy], odrzut obrońcy [vx, vy], limit trafień w powietrzu.'],
   ['invuln, landing, knockdown, throw', 'Okno nietykalności [od, do), recovery po wylądowaniu, powalenie, rzut.'],
   ['projectile', 'Pocisk: speed, speedY, gravity, life, spawn [x, y], box, durability.'],
   ['after, needsHit, dir, window', 'Follow-upy: po jakich ruchach, czy wymagają trafienia, wymagany kierunek, okno klatek.'],
   ['_comment', 'Komentarz dla człowieka, ignorowany przez loader.'],
   ], [48, 122])
H2('6.5 balance.json')
P('Płaska lista wartości wspólnych dla wszystkich postaci, z kluczami równymi polom sim.Balance:')
groups = [('Rundy', ['roundSeconds', 'roundsToWin', 'maxRounds', 'koFreeze', 'roundEndHold', 'introFrames']),
          ('Wejście, rzut', ['pairFrames', 'throwTechFrames', 'throwTechRecovery', 'throwTechPush']),
          ('Scena', ['stageHalfWidth', 'cameraHalfWidth', 'cameraMargin']),
          ('Powalenie, odrzut, juggle', ['knockdownFrames', 'knockbackHit', 'knockbackBlock', 'knockbackDecay', 'juggleLimit', 'juggleGravityPercent']),
          ('Obrażenia', ['starterLight', 'starterMedium', 'starterHeavy', 'minDamagePercent', 'counterHitPercent', 'counterHitstun', 'punishHitstun', 'chipPercent', 'armorDamagePercent']),
          ('Super meter', ['superMax', 'superDealtPercent', 'superTakenPercent', 'superOnSpecial', 'superFreeze']),
          ('AI', ['aiDecisionFrames', 'aiCloseRange', 'aiMidRange', 'aiAntiAirRange', 'aiThrowPercent', 'aiProjectilePercent', 'aiReversalPercent', 'aiReaction', 'aiBlockPercent', 'aiRandomPercent'])]
T([['Grupa', 'Klucze = wartości']] + [[g, ', '.join(f'{x} = {balance[x]}' for x in keys)] for g, keys in groups]
  + [['Tabela', 'comboScale = ' + str(balance['comboScale'])]], [36, 134])

# ==================================================================================================
H1('7. Klient (client/)')
P('Klient to aplikacja Vite. src/main.tsx wybiera stronę: zwykle App, a dla ?sweep stronę pomiarową. Cała powłoka (menu, opcje, '
  'historia, nakładki) to jeden ekran „arcade” 384×216 w React, 16:9 jak mecz, powiększany do okna (arcade.ts), z fontem Press '
  'Start 2P i animacjami steps(). PixiJS rysuje tylko mecz.')
T([['Plik', 'Co robi', 'Dlaczego'],
   ['main.tsx', 'Wybiera App albo stronę pomiarową Sweep.', 'Pomiar M-A sam steruje symulacją.'],
   ['App.tsx', 'Uruchamia przebieg gry według ustawień, zapisuje log wejść, nakładki nad meczem: menu Esc, lobby online, ekran wyniku, splash.', 'Spina menu, grę i sieć w jeden przebieg.'],
   ['Menu.tsx', 'Strony ekranu arcade: tytuł (tryby, replay z pliku, historia, sterowanie, opcje), wybór postaci z przypisaniami obu miejsc, ekran VS, historia meczów, lista ruchów.', 'Tryb i para postaci to jedyne decyzje potrzebne do startu.'],
   ['Options.tsx, options.ts', 'Głośność efektów i muzyki oraz klawisze obu graczy (11 akcji), w localStorage pod kluczem universus.options, z walidacją pola po polu (D127).', 'Ustawienia rozwiązują się przed bitfieldem.'],
   ['flags.ts', 'Wszystkie parametry URL, czytane raz.', 'Jedno miejsce zamiast parsowania po całym kodzie.'],
   ['setup.ts', 'Tryby (local, ai, training, online) i ustawienia przebiegu z URL.', 'Każdy przebieg da się opisać linkiem.'],
   ['arcade.ts', 'Rozdzielczość ekranu arcade, skalowanie do okna, nawigacja strzałkami po siatce.', 'Menu i mecz mają ten sam letterbox.'],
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
   ['game/stats.ts', 'Okno próbek czasu i percentyle.', 'Rozkłady i p99, nigdy sama średnia.'],
   ['game/sweep.ts, Sweep.tsx', 'Pomiar czasu klatki przy wymuszonym rollbacku 0–8 (?sweep).', 'Pomiar M-A do pracy.'],
   ['net/packet.ts', 'Kodowanie i dekodowanie pakietów.', 'Wspólny format sieciowy.'],
   ['net/peer.ts', 'Połączenie WebRTC DataChannel z ręczną sygnalizacją.', 'Transport P2P.'],
   ['net/room.ts', 'Sygnalizacja i relay przez WebSocket, fallback po 5 s.', 'Działa też tam, gdzie P2P nie przechodzi.'],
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
  'POST /api/match/{id}/result        wynik meczu, log wejść i checksumy (base64)\n'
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
   ['tools/sprites.py', 'Zastępcze arkusze sprite\'ów, tabela indeks ruchu → tag i tło sceny; nakłada rysunki z art/ tag po tagu.', 'Arkusz zawsze pasuje do rostera.'],
   ['tools/sounds.py', 'Syntezuje dźwięki i pętle muzyczne; nagranie z art/sounds/ wygrywa (numpy, lame, espeak-ng).', 'Dźwięk nie blokuje pracy.'],
   ['tools/dev.sh', 'Dzieli kartę kitty: Postgres z compose, pnpm dev, go run ./server, lazydocker.', 'Jedno polecenie na pętlę deweloperską.'],
   ], [34, 90, 46])
T([['Log w testdata/', 'Skąd', 'Co pokrywa'],
   ['m0-10k.inputs', 'replay gen 10000', '10 000 klatek szumu wejść'],
   ['botmatch.inputs', 'replay bot', 'Pełny mecz AI kontra AI: rundy, KO, koniec meczu'],
   ['playtest.inputs, playtest-m1.inputs', 'zapisane sesje', 'Prawdziwa gra człowieka'],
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
   ['M-B: częstość i głębokość rollbacku vs RTT', 'Netcode zachowuje się zgodnie z projektem', 'NetPanel: 0/50/100/150/200 ms × 0/2/5% utraty, dwa okna widoczne', 'Macierz, wykres głębokości od RTT; RTT, przy którym zaczynają się stalle = zakres grywalności'],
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
H1('13. Przewodnik przepisywania')
P('Bronione repozytorium (~/Dev/universus) powstaje przez ręczne przepisanie tego kodu etapami. Około <b>11 100 linii do przepisania</b> '
  '(sim i dane ~3 300, serwer ~2 500, klient i narzędzia ~5 300) plus ~2 500 linii testów bramkowych. Reszta jest kopiowana albo zostaje.')
H2('13.1 Sztuczka, która czyni przepisywanie sprawdzalnym')
P('Przepisane repozytorium kopiuje data/ bajt w bajt, więc Version() się zgadza, a wierna symulacja daje <b>ten sam checksum w każdej '
  'klatce</b> co referencja. Od etapu 4 każda literówka w sim jest o jedno polecenie od wykrycia:')
C('diff <(cd ~/Dev/universus-ai && go run ./tools/replay run testdata/botmatch.inputs) \\\n'
  '     <(cd ~/Dev/universus    && go run ./tools/replay run testdata/botmatch.inputs)')
P('Pierwsza różna linia to klatka, w której przepisanie się pomyliło; replay dump &lt;log&gt; &lt;klatka&gt; w obu repozytoriach wskazuje pole. '
  'To mocniejsze niż bramka determinizmu, która porównuje kod tylko z nim samym. Uruchamiać na botmatch.inputs i m0-10k.inputs.')
H2('13.2 Etapy')
stages = [('1', 'fixed-point, stan, checksum', 770, 'go.mod, fix.go, rand.go, checksum.go, state.go 1–195 (<b>obie struktury w całości</b>)', 'fix_test.go, TestFNV1aMatchesKnownVectors, TestSaveLoadReplayReproducesChecksum, TestGameStateIsFlatAndFixedSize, TestGameStateHasNoImplicitPadding'),
          ('2', 'wejście', 210, 'input.go', 'TestMotionsAreRecognised, TestDPBeatsQCF, TestSuperMotionBeatsDP, TestInputHistoryRollsBack'),
          ('3', 'postać, ruchy, trafienia, rundy', 1920, 'character, resource, damage, events, fighter, knockback, throw, projectile, round, state.go 196–628, data.go (najpierw skopiuj JSON)', 'main_test.go, testy skalowania, TestBoxOverlapEdges, TestTradeDoesNotDependOnPlayerOrder, TestEmbeddedRosterLoads, TestUnknownKeyIsRefused'),
          ('4', 'rollback i replay', 400, 'rollback.go, dump.go, replaylog/log.go, tools/replay, ci.yml (start)', 'rollback_test.go, TestReplayingAFrameDoesNotRepeatItsEvents; <b>diff z referencją pusty</b>'),
          ('5', 'WASM, snapshot, widok', 2400, 'snapshot.go, wasm/main.go, bramka, bench, szkielet klienta, wasm.ts, clock, input, events, audio, sound, sprites, draw, hud, game.ts', 'TestSnapshotLayout, testy SOCD, events.test.ts, <b>determinism.sh zgodny</b>, gra 2 graczy w przeglądarce'),
          ('6', 'netplay', 1490, 'packet, impair, stats, bot, log, netplay, peer, room, server/main.go', 'packet/impair.test.ts, <b>botmatch.test.ts</b>, netplay.test.ts, TestPairAndForward, test dwóch przeglądarek'),
          ('7', 'backend', 2440, 'migrate + migracje, users, auth, rating, queue, match, verify, unilateral, account, report, SignIn, NetPanel, plausibility (ostatnie)', 'po jednym teście na przepływ (migracje, logowanie, kolejka, ranking, niezgodność, weryfikacja, jednostronny, checksum)'),
          ('8', 'AI, trening, menu, opcje', 1090, 'ai.go, lab, dummy, options, Options.tsx, Menu.tsx, App.tsx', 'TestAnAIMatchIsReproducible, TestAIDecisionsRollBack, options.test.ts; replay bot daje identyczny plik'),
          ('9', 'harness, potem pomiary', 290, 'sweep.ts, Sweep.tsx', 'sweep.test.ts, potem <b>M-A, M-B, M-C i sesja na dwóch komputerach</b>')]
T([['Etap', 'Zakres', 'Linie', 'Pliki', 'Gotowe, gdy przechodzi']] + [[s, z, f'~{n}', p, g] for s, z, n, p, g in stages],
  [10, 26, 12, 58, 64], font=7.4)
G(D.bar_chart('Linie do przepisania na etap', [f'etap {s}' for s, *_ in stages], [[n for _, _, n, _, _ in stages]], ['linie'], 0, 2600, 500, height=150, fmt='%d'),
  'Rys. 16. Etapy 3, 5 i 7 to ponad 60% pracy.')
H2('13.3 Kalendarz i reguły')
T([['Tydzień', 'Daty', 'Etapy'],
   ['1', '18–24 XI', '1, 2, 3'], ['2', '25 XI – 1 XII', '4, 5'], ['3', '2–8 XII', '6, test dwóch przeglądarek'],
   ['4', '9–15 XII', '7: <b>jeśli nie zacznie się do 9 XII, odpada check 3 i kolejka casual</b>'], ['5', '16–22 XII', '8, 9'],
   ['—', '23 XII – 1 I', 'M-A, M-B, M-C, sesja na dwóch komputerach. To nie jest zapas.']], [18, 34, 118])
B('Pliki w etapie przepisuje się w podanej kolejności; każdy kompiluje się z poprzednimi. Test przepisuje się z pomocnikami, nie cały plik.',
  'Kopiowane, nie przepisywane: data/*.json, testdata/*.inputs, client/public/, art/, tools/sprites.py, tools/sounds.py, Dockerfile, '
  'compose.yaml, tools/dev.sh. index.css (708 linii) to Twoja decyzja wobec warunku „minimalnego AI”.',
  'Zostaje w referencji: ~5 500 linii testów, które powielają to, co pokrywa diff z referencją. Jeśli diff znajdzie błąd, który '
  'przeszedł przez testy bramkowe, przenosi się test referencji dla tego zachowania.')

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
   ['?p1=0&amp;p2=1', 'Wybór postaci po indeksie w rosterze. Obaj gracze online muszą podać tę samą parę.'],
   ['?room=KOD', 'Gra online z drugą osobą z tym samym kodem.'],
   ['?relay=ws://host', 'Inny adres serwera sygnalizacji i relay.'],
   ['?ice=off', 'Wyłącza ICE, wymuszając relay (test fallbacku, D15, D88).'],
   ['?rtt=200&amp;loss=5&amp;jitter=15', 'Sztuczne warunki sieci (ms, %, ms).'],
   ['?bot', 'Zamiast klawiatury deterministyczny bot wejść (do pomiarów).'],
   ['?boxes', 'Nakładka hitboxów i hurtboxów poza treningiem.'],
   ['?debug', 'Teksty HUD debug, pasek rollbacku i przyciski warunków sieci.'],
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
   ['EX', 'motion + dwa ciosy albo dwa kopnięcia', 'jak obok'],
   ['Gamepad', 'standardowe mapowanie: ciosy w górnym rzędzie, kopnięcia w dolnym', ''],
   ['Menu', 'strzałki, Enter/Spacja = wybór, Esc = wstecz', ''],
   ['W meczu', 'Esc otwiera i zamyka menu pauzy', ''],
   ['Trening', 'klawisze 0–5: zachowanie manekina (0 = sterowanie ręczne)', ''],
   ], [34, 76, 60])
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
H2('15.3 Dodanie grafiki')
B('Rysuj w Aseprite. Tag animacji = id ruchu albo nazwa stanu symulacji (D113).',
  'Każdy eksport potrzebuje slice\'a origin wskazującego stopy (D117). Eksportuj jako JSON Array do art/&lt;postać&gt;/, nigdy do '
  'client/public/sprites/. Rozmiar płótna wynika z eksportu; placeholder ma 192×160 ze stopami w (64, 152).',
  'Czasy trwania klatek z Aseprite stają się klatkami symulacji, więc suma powinna odpowiadać długości ruchu (Su + Ac + Re z rozdziału 6).',
  'Tło sceny to art/stage.png, 1280×450, linia podłogi na y=380.',
  'Uruchom tools/sprites.py. Narysowane tagi zastępują placeholdery jeden po drugim.')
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
  'Grafika: część inżynierska gotowa; w grze są placeholdery.',
  'Pozostało: ręczne przepisanie, pomiary M-A, M-B, M-C i sesja na dwóch komputerach (na przepisanym kodzie), rysunki i tekst pracy. '
  '<b>Kod do początku stycznia 2027, tekst do końca stycznia 2027.</b>')
P('Źródłem prawdy o tym, co i dlaczego budować, jest vault Obsidian (/home/kyzelm/Obsidian/Universus/): Decision Log (D1–D131), '
  'dziennik implementacji (z niego powstaje rozdział 5 pracy), plan refaktoryzacji, Port Guide, tablica zadań, metodologia pomiarów '
  'i notatki architektury.')

# ==================================================================================================
H1('Dodatek A. Funkcje pakietu sim')
P('Wszystkie funkcje poza testami, z opisem po polsku. Pominięte są tylko jednolinijkowe pomocniki zapisu bajtów. Kolejność jak w plikach.')
FUNCS = [
    ('fix.go', [('FromInt, ToInt', 'Konwersja int ↔ Fix; ToInt zaokrągla w dół, także dla ujemnych'), ('Mul, Div', 'Mnożenie i dzielenie przez pośrednie int64; Div obcina w stronę zera'),
                ('Abs', 'Wartość bezwzględna'), ('UnmarshalJSON, digits', 'Parsowanie liczby dziesiętnej z JSON arytmetyką całkowitą (D68)')]),
    ('rand.go', [('Rand, RandN', 'Następna wartość xorshift32 i wartość z [0, n); stan w GameState.RNG')]),
    ('checksum.go', [('Checksum, fnv1a', 'FNV-1a nad surowymi bajtami GameState')]),
    ('state.go', [('New, NewTraining, NewAIMatch, NewMatch, NewStateOf', 'Konstruktory stanu; NewStateOf(Setup) to ogólny przypadek'),
                  ('Advance', 'Jedna klatka: zdarzenia, AI, historia, hitstop/freeze, fazy, potem 9 kroków'),
                  ('integrate', 'Krok 3: grawitacja, prędkość, lądowanie'), ('detectHits', 'Krok 6: P1 → P2, potem P2 → P1'),
                  ('resolveHits, resolveHit', 'Krok 7: rozstrzygnięcie obu kontaktów'), ('updateTimers', 'Krok 8: zasoby, runda, freeze'),
                  ('connects', 'Czy hitboxy atakującego nachodzą na hurtboxy obrońcy (z juggle i nietykalnością)'),
                  ('hitNum', 'Numer trafienia hitboxów w bieżącej klatce ruchu'),
                  ('applyHit', 'Część kontaktu po stronie obrońcy: pancerz, blok albo czyste trafienie'),
                  ('absorbHit', 'Trafienie pochłonięte przez pancerz: zmniejszone obrażenia, bez stunu'),
                  ('blockHit', 'Blok: blockstun, chip, odrzut; nie zaczyna ani nie kończy combo'),
                  ('cleanHit', 'Trafienie: stun, obrażenia, meter, odrzut, w tej kolejności'),
                  ('separate, clampToStage, wallCorrection', 'Krok 4: rozsunięcie pushboxów po połowie i ściany'),
                  ('updateFacing', 'Obrót postaci do siebie'), ('centreCamera, updateCamera, clampCamera', 'Kamera: środek między graczami, ruch tylko gdy trzeba, w granicach sceny')]),
    ('input.go', [('direction, Direction, DirectionAt', 'Bitfield → kierunek numpad względem strony'), ('at, latest', 'Odczyt historii z pierścienia'),
                  ('Motion, MotionAt, matches, scan, satisfies', 'Rozpoznanie motion o najwyższym priorytecie, skan wstecz'),
                  ('Pressed, PressedAt, pressed, held, count', 'Krawędź wciśnięcia i liczba wciśniętych przycisków zbioru'),
                  ('pressFrame, pressWithin, Buffered, BufferedAt', 'Najnowsza klatka świeżego wciśnięcia w oknie bufora')]),
    ('fighter.go', [('Actionable, stunned, Airborne', 'Predykaty stanu'), ('enter, stay, knockdown, land, hurt, forward', 'Zmiana stanu, powalenie, lądowanie z recovery, obrażenia, kierunek'),
                    ('enterMove', 'Start ataku; zużywa wciśnięcia do tej klatki (Eaten)'), ('resolveInputs', 'Krok 1: wejście → przejście stanu, ruch, follow-up, para spóźniona'),
                    ('resolveMovement, doubleTapped', 'Kierunkowa część kroku 1: dash, skok, kucanie, chód'), ('cancelMask, followOpen', 'Czy i w co można teraz anulować; czy follow-up jest otwarty'),
                    ('moveFor, tierOf', 'Wybór ruchu: najnowsze wciśnięcie, potem kategoria, z kosztem meter'), ('pairLate', 'Drugi przycisk pary spóźniony o klatkę lub dwie zamienia normal na parę (D94)'),
                    ('advanceState', 'Krok 2: zegar stanu i prędkość'), ('move, absorbs', 'Bieżący ruch; czy pancerz pochłonie trafienie'),
                    ('Hurtboxes, Hitboxes, Pushbox', 'Boxy w świecie dla klatki'), ('blocking', 'Czy gracz blokuje dany poziom ataku (do tyłu, kucanie dla low)')]),
    ('character.go', [('Box: UnmarshalJSON, Empty, World, Overlaps', 'Box z JSON, pusty box, przeniesienie do świata z lustrzanym odbiciem, przecięcie'),
                      ('Move: IsThrow, KnocksDown, Armored, Launches, Invulnerable, Category, presses', 'Właściwości ruchu z danych'),
                      ('Move: Total, OnHit, OnBlock', 'Długość ruchu i przewaga klatek, liczone'), ('Move: BoxesAt, HitNumber', 'Keyframe obowiązujący w klatce ruchu'),
                      ('ProjectileSpec.Exists', 'Czy ruch wystrzeliwuje pocisk'), ('LoadCharacters, CharacterAt, NumCharacters', 'Roster globalny, ładowany raz')]),
    ('damage.go', [('counterClass', 'Rodzaj trafienia: zwykły, counter, punish'), ('starterScale, comboScale', 'Mnożniki startera i n-tego trafienia'),
                   ('scaledDamage', 'Pełny wzór obrażeń w stałej kolejności'), ('counterHitstun', 'Dodatkowy hitstun counter/punish')]),
    ('knockback.go', [('Knockback, Launcher, JuggleLimitOf', 'Odrzut ruchu, czy wyrzuca w powietrze, limit juggle'),
                      ('applyKnockback, pushedIntoWall', 'Odepchnięcie obrońcy; przy ścianie cofa się atakujący'), ('juggled, gravity', 'Odmowa trafienia po limicie; rosnąca grawitacja w juggle')]),
    ('projectile.go', [('advanceProjectiles', 'Krok 5: lot, wygaśnięcie, nowe pociski, zderzenia'), ('clashProjectiles', 'Wszystkie pary wrogich pocisków tracą po trafieniu (D130)'),
                       ('spawn, spec', 'Nowy pocisk w pierwszym wolnym slocie; dane ruchu, który go wystrzelił'), ('resolveProjectiles', 'Trafienia pocisków (kroki 6–7)'),
                       ('ProjectileBox', 'Hitbox pocisku w świecie')]),
    ('throw.go', [('throwable, techFrame', 'Czy obrońcę można rzucić; czy wcisnął tech w oknie'), ('throwOf, applyThrow, tech', 'Zwykły rzut postaci, skutek rzutu, ucieczka')]),
    ('resource.go', [('LoadBalance, BalanceOf', 'Instalacja i odczyt tunables'), ('updateResources, anyoneStunned, gainSuper', 'Krok 8: zasoby, trening, przyrost meter z limitem')]),
    ('round.go', [('updateRound, aheadOnHealth, endRound', 'KO i koniec czasu, zwycięzca rundy'), ('enterPhase, phaseLength, advancePhase', 'Fazy przejściowe'),
                  ('matchWinner, startRound', 'Koniec meczu; reset postaci na następną rundę')]),
    ('events.go', [('clearEvents, packEvents', 'Czyszczenie flag; obie postacie w jednym słowie')]),
    ('ai.go', [('aiInput, aiDecide', 'Wejście AI na klatkę; lista reguł w kolejności priorytetu'), ('aiPress, press', 'Plan → przyciski'),
               ('aiSeen, aiIncoming, aiRecovering, aiDistance', 'Percepcja z opóźnieniem reakcji'), ('aiRoll, aiHasMotion, aiHasProjectile', 'Losowanie z RNG stanu, możliwości postaci'),
               ('NewAIDevice, Press, RandN', 'Urządzenie AI z własnym ziarnem dla bota i replay bot')]),
    ('rollback.go', [('NewSession, NewSessionOf', 'Sesja z pierścieniami'), ('Advance, Rewind, Adjust, EventsAt', 'Klatka z zapisem, cofnięcie, poprawka jednej klatki, zdarzenia'),
                     ('State, Frame, Checksum', 'Odczyt')]),
    ('snapshot.go', [('WriteSnapshot', 'Pakowanie RenderSnapshot (496 B) do bufora')]),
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
       ('D130', 'Zderzenia pocisków z wytrzymałością.'), ('D131', 'Pociski w dwóch wymiarach z grawitacją.')]
T([['Nr', 'Decyzja']] + [list(x) for x in DEC], [14, 156])
P('Pełne uzasadnienia: vault, 00 Meta/Decision Log.md.')

Doc(sys.argv[2]).multiBuild(story)
