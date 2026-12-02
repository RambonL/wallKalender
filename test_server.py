"""Selbsttest: .venv/bin/python test_server.py [ordner]  (mit Ordner: Vorschau-PNGs dort ablegen)"""
import queue
import sys
import tempfile
from datetime import date, timedelta

import icalendar

import server

# Outlook-artig: Windows-TZID mit eigenem VTIMEZONE-Block
ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:test
BEGIN:VTIMEZONE
TZID:W. Europe Standard Time
BEGIN:STANDARD
DTSTART:16010101T030000
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
RRULE:FREQ=YEARLY;INTERVAL=1;BYDAY=-1SU;BYMONTH=10
END:STANDARD
BEGIN:DAYLIGHT
DTSTART:16010101T020000
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
RRULE:FREQ=YEARLY;INTERVAL=1;BYDAY=-1SU;BYMONTH=3
END:DAYLIGHT
END:VTIMEZONE
BEGIN:VEVENT
UID:1
SUMMARY:Daily Standup
DTSTART;TZID=W. Europe Standard Time:20261005T093000
DTEND;TZID=W. Europe Standard Time:20261005T094500
RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR
END:VEVENT
BEGIN:VEVENT
UID:2
SUMMARY:Urlaub
DTSTART;VALUE=DATE:20261118
DTEND;VALUE=DATE:20261121
END:VEVENT
BEGIN:VEVENT
UID:3
SUMMARY:Abgesagt
STATUS:CANCELLED
DTSTART:20261105T120000Z
DTEND:20261105T130000Z
END:VEVENT
BEGIN:VEVENT
UID:4
SUMMARY:Bis Mitternacht
DTSTART:20261106T220000Z
DTEND:20261106T230000Z
END:VEVENT
BEGIN:VEVENT
UID:5
SUMMARY:Team Weekly – Projektstatus und Planung Q1
DTSTART;TZID=W. Europe Standard Time:20261103T110000
DTEND;TZID=W. Europe Standard Time:20261103T120000
RRULE:FREQ=WEEKLY;BYDAY=TU
END:VEVENT
"""
for i, (h, title) in enumerate([(13, "Zahnarzt"), (14, "Review Release 4.2"), (15, "1:1 Chef"),
                                (16, "Kundencall Müller GmbH"), (17, "Paket abholen"), (19, "Kino")]):
    ICS += f"BEGIN:VEVENT\nUID:x{i}\nSUMMARY:{title}\nDTSTART:20261112T{h - 1:02d}0000Z\nDTEND:20261112T{h:02d}0000Z\nEND:VEVENT\n"
ICS += "BEGIN:VEVENT\nUID:esc\nSUMMARY:Tom & Jerry <Party>\nDTSTART;VALUE=DATE:20261105\nDTEND;VALUE=DATE:20261106\nEND:VEVENT\n"
ICS += "BEGIN:VEVENT\nUID:ruf\nSUMMARY:Rufbereitschaft\nDTSTART:20261113T070000Z\nDTEND:20261116T070000Z\nEND:VEVENT\n"  # ≥24 h mit Uhrzeit
ICS += "END:VCALENDAR\n"

server._cals = {"test": icalendar.Calendar.from_ical(ICS)}
evs = server.events(date(2026, 11, 1), date(2026, 11, 30))

assert (True, "09:30", "Daily Standup", "") in evs[date(2026, 11, 9)], evs[date(2026, 11, 9)]  # Winterzeit
assert not any(t == "Daily Standup" for _, _, t, _ in evs.get(date(2026, 11, 7), []))         # Samstag
for day in (18, 19, 20):
    assert (False, "", "Urlaub", "") in evs[date(2026, 11, day)]
assert not any(t == "Urlaub" for _, _, t, _ in evs.get(date(2026, 11, 21), []))               # DTEND exklusiv
assert not any(t == "Abgesagt" for items in evs.values() for _, _, t, _ in items)
assert (True, "23:00", "Bis Mitternacht", "") in evs[date(2026, 11, 6)]
assert not any(t == "Bis Mitternacht" for _, _, t, _ in evs.get(date(2026, 11, 7), []))
assert evs[date(2026, 11, 18)][0][0] is False                                               # ganztägig zuerst
for day in (13, 14, 15, 16):                                                                # ≥24 h wie ganztägig, ohne Uhrzeit
    assert (False, "", "Rufbereitschaft", "") in evs[date(2026, 11, day)]
assert ('<div class="ev allday urlaub" data-titel="Urlaub" data-zeit="Mi 18.11. – Fr 20.11.2026">Urlaub</div>'
        in server.html_items(evs[date(2026, 11, 18)]))                                         # Urlaub pink, Popup-Daten
assert 'data-zeit="Mi 18.11.2026, 09:30–09:45"' in server.html_items(evs[date(2026, 11, 18)])

# Popup: Zeittext, Beschreibung ohne HTML, Links und Teams-Einwahlblock
P, at0 = server.popup_zeit, lambda d, h, m=0: server.datetime(2026, 11, d, h, m, tzinfo=server.TZ)
assert P(at0(6, 23), at0(7, 0), False) == "Fr 6.11.2026, 23:00–00:00"                       # bis Mitternacht
assert P(at0(13, 8), at0(16, 8), True) == "Fr 13.11. – Mo 16.11.2026"                        # ≥24 h mit Uhrzeit
assert P(at0(6, 22), at0(7, 2), False) == "Fr 6.11. 22:00 – Sa 7.11.2026 02:00"
assert server.klartext("Agenda <b>Q4</b> &amp; Ziele\r\nhttps://x.de/a?b=1\n\n\n\nPunkt 2\n"
                       "________________\nMicrosoft Teams Meeting-ID: 123 https://teams.microsoft.com/l/x") == "Agenda Q4 & Ziele\n\nPunkt 2"
assert server.klartext(None) == "" and server.klartext("www.x.de") == ""
assert server.klartext("Von: Max Muster <max.muster@firma.de>; An: a.b@c.co.uk") == "Von: Max Muster ; An:"
assert server.klartext("Info.\n\nMicrosoft Teams meeting\n\nJoin:\nMeeting ID:\n123 456\nPasscode:\nab1") == "Info."  # ohne ____
assert server.klartext('<html><head><style>p{margin:0}</style></head><body><p>Hallo&nbsp;Andrea,</p><p></p><p>Lange Agenda'
                       '<br>Punkt 2</p><div>________________</div><p><a href="https://t.ms/x">Join</a></p></body></html>') \
    == "Hallo Andrea,\n\nLange Agenda\nPunkt 2"                                               # Outlook-HTML
assert "feiertag" in server.day_class(date(2026, 11, 1), date(2026, 11, 5), 6, 7, [])              # Allerheiligen pink
assert "feiertag" not in server.day_class(date(2026, 11, 7), date(2026, 11, 5), 5, 7, [])
assert "urlaubstag" in server.day_class(date(2026, 11, 18), date(2026, 11, 5), 2, 7, evs[date(2026, 11, 18)])  # ganze Zelle
assert server.urlaub("Gleitzeit") and server.urlaub("halber Tag Urlaub") and not server.urlaub("Daily") and not server.urlaub("Urlaub, Urlaub Zurückn.")
assert "urlaubstag" not in server.day_class(date(2026, 11, 17), date(2026, 11, 5), 1, 7, evs[date(2026, 11, 17)])

# Zeitanzeige-Schalter: von–bis bzw. Dauer
for mode, standup, weekly in (("bis", "09:30–09:45", "11:00–12:00"), ("dauer", "09:30 · 15 min", "11:00 · 1 h")):
    server.zeit = mode
    e2 = server.events(date(2026, 11, 9), date(2026, 11, 10))
    assert (True, standup, "Daily Standup", "") in e2[date(2026, 11, 9)], (mode, e2[date(2026, 11, 9)])
    assert (True, weekly, "Team Weekly – Projektstatus und Planung Q1", "") in e2[date(2026, 11, 10)], mode
server.zeit = "start"

f = server.font(26)
assert server.wrap("Team Weekly – Projektstatus und Planung Q1", f, 239, 3) == ["Team Weekly –", "Projektstatus und", "Planung Q1"]
assert server.wrap("Ein Titel der viel zu lang ist für drei Zeilen in einer Spalte", f, 239, 3)[-1].endswith("…")
assert server.wrap("", f, 239, 3) == []

L = server.tag_label
assert L(date(2027, 1, 1)) == "Neujahr" and L(date(2027, 1, 4)) == "AT 1"                  # Fr Feiertag -> Mo ist AT 1
assert L(date(2027, 3, 26)) == "Karfreitag" and L(date(2027, 5, 27)) == "Fronleichnam"     # Ostern 2027: 28.3.
assert L(date(2026, 11, 2)) == "AT 1" and L(date(2026, 11, 30)) == "AT 21"
assert L(date(2026, 11, 7)) == "" and L(date(2026, 11, 1)) == "Allerheiligen"              # Sa leer, Feiertag auch am So
assert L(date(2026, 11, 18)) == "AT 13"                                                    # Urlaub zählt als AT

today = date(2026, 11, 5)  # Do, damit auch ohne Wochenende sichtbar
# Anzahl Tageszellen; Nov 2026 ohne Wochenende: Zeile 26.–30.10. hat keinen Novembertag und fällt weg
cells = {("month", True): 42, ("month", False): 25, ("week", True): 7, ("week", False): 5}
for (name, we), n in cells.items():
    server.view, server.weekend = name, we
    img = server.VIEWS[name][1](server.shown_date(today), today)
    assert img.size == (server.W, server.H) and img.mode == "L"
    html = server.page(today)
    assert html.count('class="day') == n, (name, we)
    assert 'class="day today"' in html and ">AT 4<" in html and ('data-d="Do 5.11."' in html) == (name == "month")                                 # Do 5.11. eingekreist, AT 4
    assert "Tom &amp; Jerry &lt;Party&gt;" in html and "<Party>" not in html                 # Titel escaped
    assert f'const state = "{name}|{we:d}|0|start|1|0||0|2026-11-05|{server.START}"' in html  # Raster ist Standard, hell
    if len(sys.argv) > 1:
        out = f"{sys.argv[1]}/{name}{'' if we else '-mofr'}"
        img.save(f"{out}.png")
        open(f"{out}.html", "w").write(html)

# Pfeile: Monat/Woche blättern, auch über den Jahreswechsel
server.view, server.weekend = "month", True
for off, want in ((0, date(2026, 11, 1)), (2, date(2027, 1, 1)), (-11, date(2025, 12, 1))):
    server.offset = off
    assert server.shown_date(today) == want, (off, server.shown_date(today))
server.offset = 1
html = server.page(today)
assert "<h1>Dezember 2026</h1>" in html and "class=stand>Stand" in html and 'class="day today"' not in html                    # heute nicht im Dezember
server.view = "week"
assert server.shown_date(today) == date(2026, 11, 12)
assert "<span class=kurz>KW 46 · 9.11.–15.11.</span>" in server.page(today)                  # kurzer Titel fürs Handy
server.offset = 0

# KW im Montagsfeld der Monatsansicht (Nov 2026: erste Zeile ab 26.10. = KW 44, sechs Zeilen)
server.view = "month"
html = server.page(today)
assert "<span class=kwm>KW 44</span>" in html and "<span class=kwm>KW 49</span>" in html and html.count("class=kwm") == 6

# Outlook-Raster: Überschneidungen nebeneinander, Blöcke in Minuten ab Mitternacht
a, b, c = (600, 660, "x"), (840, 930, "y"), (840, 895, "z")
assert server.columns([b, a, c]) == [(a, 0, 1), (b, 0, 2), (c, 1, 2)]
assert server.columns([(540, 600), (570, 630), (600, 660)]) == [((540, 600), 0, 2), ((570, 630), 1, 2), ((600, 660), 0, 2)]
week = [date(2026, 11, 2) + server.timedelta(days=i) for i in range(7)]
bl = server.blocks(week)
assert (1380, 1440, "23:00", "Bis Mitternacht", "") in bl[date(2026, 11, 6)]
assert (570, 585, "09:30", "Daily Standup", "") in bl[date(2026, 11, 2)]
assert not any(t == "Tom & Jerry <Party>" for items in bl.values() for *_, t, _ in items)  # ganztägig: oben, nicht im Raster
server.view, server.raster = "week", True
html = server.page(today)
assert html.count('class="blk') == 7 and 'class="now"' in html and "Tom &amp; Jerry" in html  # 5× Standup, Weekly, Mitternacht
assert html.count('class="col') == 7
img = server.VIEWS["week"][1](server.shown_date(today), today)
assert img.size == (server.W, server.H)
if len(sys.argv) > 1:
    img.save(f"{sys.argv[1]}/week-raster.png")
    open(f"{sys.argv[1]}/week-raster.html", "w").write(html)
server.view = "month"

# THEME_CSS: eigene Farben landen hinter dem eingebauten CSS, fehlende Datei stört nicht
with tempfile.NamedTemporaryFile("w", suffix=".css") as f:
    f.write(".dark{--bg:#123456}")
    f.flush()
    server.THEME_CSS = f.name
    assert ".dark{--bg:#123456}</style>" in server.page(today)
assert "#123456" not in server.page(today)  # Datei weg
server.THEME_CSS = ""

# TERMINE: monatliche Regeln, n-ter Tag oder n-ter Arbeitstag (Feiertage zählen nicht)
R = server.regel_tage
assert R("1.AT", date(2027, 1, 1), date(2027, 1, 31)) == [date(2027, 1, 4)]                  # 1.1. Neujahr
assert R("31.", date(2026, 11, 1), date(2027, 1, 31)) == [date(2026, 12, 31), date(2027, 1, 31)]
assert R("25.12.", date(2026, 11, 1), date(2027, 12, 31)) == R("25.12", date(2026, 11, 1), date(2027, 12, 31)) \
    == [date(2026, 12, 25), date(2027, 12, 25)]                                                 # jährlich
assert R("24.12.2026", date(2026, 1, 1), date(2027, 12, 31)) == R("24.12.26", date(2026, 1, 1), date(2027, 12, 31)) \
    == [date(2026, 12, 24)]                                                                     # einmal
assert R("29.2.", date(2026, 1, 1), date(2028, 12, 31)) == [date(2028, 2, 29)]                # nur im Schaltjahr
assert R("-1.AT", date(2026, 11, 1), date(2027, 1, 31)) == [date(2026, 11, 30), date(2026, 12, 31), date(2027, 1, 29)]
assert R("-2.AT", date(2026, 12, 1), date(2026, 12, 31)) == [date(2026, 12, 30)]               # vorletzter Arbeitstag
assert R("-1.", date(2027, 2, 1), date(2027, 2, 28)) == [date(2027, 2, 28)]                   # letzter Kalendertag
assert not server.REGEL.fullmatch("-24.12. x") and server.REGEL.fullmatch("-1.at x")
W = server.regel_wann
assert (W("-1.AT"), W("-2.AT"), W("-1."), W("4.AT")) == ("letzter AT", "2.-letzter AT", "letzter Tag", "jeden 4. AT")
assert not server.REGEL.fullmatch("25.122026 Quatsch") and not server.REGEL.fullmatch("Quatsch")
with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
    f.write("# Kommentar\n4.AT 09:00 Reisekosten\n4. 10:00-10:45 Miete\n1.at Zeiterfassung\nQuatsch\n24.12.26 18:00 Bescherung\n")
    f.flush()
    server.TERMINE = f.name
    evs = server.events(date(2026, 11, 1), date(2026, 11, 30))
    assert (True, "09:00", "Reisekosten", "") in evs[date(2026, 11, 5)]                    # AT 4 = Do 5.11.
    assert (True, "10:00", "Miete", "") in evs[date(2026, 11, 4)]
    assert (False, "", "Zeiterfassung", "") in evs[date(2026, 11, 2)]                       # ganztägig, AT 1
    assert (True, "18:00", "Bescherung", "") in server.events(date(2026, 12, 1), date(2026, 12, 31))[date(2026, 12, 24)]
    assert sum(t in ("Reisekosten", "Miete", "Zeiterfassung") for i in evs.values() for *_, t, _ in i) == 3
    assert any(t == "Miete" and (a, b) == (600, 645) for a, b, _, t, _ in server.blocks([date(2026, 11, 4)])[date(2026, 11, 4)])
    # Formular „+ Termin“: Felder -> Regelzeile, anhängen und löschen, Kommentar bleibt
    Z = server.termin_zeile
    assert Z({"art": "at", "nr": "4", "von": "09:00", "titel": " Reise\nkosten "}) == "4.AT 09:00 Reise kosten"
    assert Z({"art": "einmal", "datum": "2026-12-24", "von": "18:00", "bis": "19:00", "titel": "X"}) == "24.12.2026 18:00-19:00 X"
    assert Z({"art": "jahr", "datum": "2026-12-25", "titel": "Feier"}) == "25.12. Feier"
    assert Z({"art": "monat", "nr": "1", "titel": "Miete"}) == "1. Miete"
    assert Z({"art": "atende", "nr": "1", "titel": "Abschluss"}) == "-1.AT Abschluss"
    assert Z({"art": "ende", "nr": "2", "titel": "x"}) == "-2. x"
    assert Z({"art": "jahr", "datum": "2026-12-25", "von": "18:00", "farbe": "#e53935", "titel": "Feier"}) == "25.12. 18:00 #e53935 Feier"
    assert Z({"art": "monat", "nr": "1", "farbe": "#123456", "titel": "x"}) == "1. x"           # nur Farben aus FARBEN
    for bad in ({"art": "monat", "nr": "32", "titel": "x"}, {"art": "at", "nr": "4", "titel": " "},
                {"art": "einmal", "datum": "", "titel": "x"}, {"art": "at", "nr": "4", "von": "25:00", "titel": "x"}, {}):
        assert Z(bad) is None, bad
    server.termine_schreiben("1. Neu")
    server.termine_schreiben(weg="4. 10:00-10:45 Miete")
    text = open(f.name, encoding="utf-8").read()
    assert text.startswith("# Kommentar\n") and text.endswith("1. Neu\n") and "Miete" not in text, text
    html = server.page(today)
    assert "<dialog id=tdlg>" in html and 'value="1. Neu"' in html and ">+ Termin</a>" in html
    # Farbe: läuft statt des Kalendernamens mit und färbt den Termin auf der Webseite
    server.termine_schreiben("5. 08:00 #43A047 Gießen")
    assert (True, "08:00", "Gießen", "#43a047") in server.events(date(2026, 11, 5), date(2026, 11, 5))[date(2026, 11, 5)]
    assert ('<div class="ev" data-farbe style="--c:#43a047" data-titel="Gießen" data-zeit="Do 5.11.2026, 08:00–08:30" '
            'data-regel="5. 08:00 #43A047 Gießen" data-form=') in server.page(today)
    # Ort und Beschreibung: in der Datei hinter "|", im Formular eigene Felder (eine Zeile, | wird /)
    assert Z({"art": "monat", "nr": "2", "titel": "A|B", "ort": "Büro", "text": "Belege\nmitnehmen"}) == "2. A/B | Büro | Belege mitnehmen"
    assert Z({"art": "monat", "nr": "2", "titel": "A", "text": "nur Text"}) == "2. A |  | nur Text"
    server.termine_schreiben("2. 07:00 Bäcker | Ecke | Brötchen holen")
    t = next(t for i in server.events(date(2026, 11, 2), date(2026, 11, 2)).values() for *_, t, _ in i if t == "Bäcker")
    assert (t.ort, t.text, t.zeit) == ("Ecke", "Brötchen holen", "Mo 2.11.2026, 07:00–07:30")
    assert 'data-ort="Ecke" data-text="Brötchen holen"' in server.page(today) and "<dialog id=edlg>" in server.page(today)
    # Bearbeiten: Regel -> Formularfelder -> wieder dieselbe Regel; Speichern ersetzt die Zeile an ihrer Stelle
    for line in ("4.AT 09:00 #4a90d9 Reisekosten", "1. 10:00-10:30 Miete | Online-Banking", "-2.AT 7:05 Ende |  | Text",
                 "-1. X", "25.12. #e53935 Feier", "24.12.2026 18:00 Bescherung"):
        assert Z(server.regel_form(line)) == line.replace("7:05", "07:05"), (line, server.regel_form(line))
    assert server.regel_form("24.12.26 X")["datum"] == "2026-12-24" and server.regel_form("25.12 X")["art"] == "jahr"
    before = open(f.name, encoding="utf-8").read().splitlines()
    server.termine_schreiben("2. 08:00 Bäcker | Ecke", weg="2. 07:00 Bäcker | Ecke | Brötchen holen")
    after = open(f.name, encoding="utf-8").read().splitlines()
    assert len(after) == len(before) and after[before.index("2. 07:00 Bäcker | Ecke | Brötchen holen")] == "2. 08:00 Bäcker | Ecke"
    html = server.page(today)
    assert 'data-regel="2. 08:00 Bäcker | Ecke" data-form="{&quot;titel&quot;: &quot;Bäcker&quot;' in html
    assert server.REGEL.fullmatch("1. #Hashtag Titel")[7] == "#Hashtag Titel"                  # kein Farbcode: Teil vom Titel
server.TERMINE = ""
assert ">+ Termin</a>" not in server.page(today) and "<dialog id=tdlg" not in server.page(today)
assert "<link rel=manifest href=/manifest.json>" in server.page(today)                     # Startbildschirm: Name, Symbol
assert server.json.loads(server.MANIFEST)["name"] == "wallKalender" and server.ICON[:8] == b"\x89PNG\r\n\x1a\n"
assert not any(t == "Miete" for i in server.events(date(2026, 11, 1), date(2026, 11, 30)).values() for *_, t, _ in i)

# Teams: trotz 10er-Grenze pro Antwort kommen alle Termine an, und die ICS-Datei landet richtig im Kalender
import teams_ics  # noqa: E402


def g(uid, start, end, allday=False, cancelled=False):
    return {"id": uid, "subject": uid, "isAllDay": allday, "isCancelled": cancelled,
            "start": {"dateTime": start + ".0000000", "timeZone": "UTC"}, "end": {"dateTime": end + ".0000000", "timeZone": "UTC"}}


G = [g(f"T{d}", f"2026-11-{d:02d}T09:00:00", f"2026-11-{d:02d}T09:30:00") for d in range(2, 28)]
G += [g("Messe", "2026-11-23T00:00:00", "2026-11-26T00:00:00", allday=True),
      g("Abgesagt", "2026-11-04T12:00:00", "2026-11-04T13:00:00", cancelled=True)]
utc = teams_ics.utc


def fake_ask(start, end):  # wie teams-for-linux vor 2.32: wenige Termine (dort 10, hier 3), sonst nextLink
    hit = [x for x in G if utc(x["start"]) < end and utc(x["end"]) > start]
    return {"value": hit[:3], **({"@odata.nextLink": "…"} if len(hit) > 3 else {})}


def fake_ask_neu(start, end):  # wie ab 2.32: alles auf einmal; mehr als eine Woche kommt beim Broker nicht durch
    if end - start > timedelta(days=7):
        raise queue.Empty
    return {"value": [x for x in G if utc(x["start"]) < end and utc(x["end"]) > start]}


start, end = teams_ics.month_range(date(2026, 11, 9))
assert (start.isoformat(), end.isoformat()) == ("2026-10-25T23:00:00+00:00", "2027-01-03T23:00:00+00:00")  # 26.10.–3.1. Berlin
got = teams_ics.fetch(fake_ask, start, end)
assert {x["id"] for x in got} == {x["id"] for x in G}
assert {x["id"] for x in teams_ics.fetch(fake_ask_neu, start, end)} == {x["id"] for x in G}
ws, wend = teams_ics.wide_range(date(2026, 11, 9))
assert (ws.isoformat(), wend.isoformat()) == ("2026-08-31T22:00:00+00:00", "2027-05-31T22:00:00+00:00")  # 1.9.–31.5. Berlin
gone = g("Gelöscht", "2026-11-10T08:00:00", "2026-11-10T09:00:00")  # im stündlichen Abruf, inzwischen in Teams gelöscht
far = g("Weit", "2027-03-01T08:00:00", "2027-03-01T09:00:00")
assert {x["id"] for x in teams_ics.merge(got, [gone, far], start, end)} == {x["id"] for x in G} | {"Weit"}
x = icalendar.Calendar.from_ical(teams_ics.to_ics([dict(g("D", "2026-11-09T09:00:00", "2026-11-09T10:00:00"),
    location={"displayName": "Raum 1"}, bodyPreview="gekürzt",
    body={"contentType": "html", "content": "<p>Agenda https://x.de</p><div>____________</div><p>Microsoft Teams Join: https://t.ms/1</p>"})]))
ev = next(iter(x.walk("VEVENT")))
assert (str(ev["LOCATION"]), str(ev["DESCRIPTION"])) == ("Raum 1", "Agenda")                  # ohne Link, ohne Einwahl
ev = next(iter(icalendar.Calendar.from_ical(teams_ics.to_ics([dict(g("E", "2026-11-09T09:00:00", "2026-11-09T10:00:00"),
    location={"displayName": "Microsoft Teams Meeting"}, bodyPreview="________________ Join")])).walk("VEVENT")))
assert "LOCATION" not in ev and "DESCRIPTION" not in ev
server._cals = {"teams": icalendar.Calendar.from_ical(teams_ics.to_ics(got))}
evs = server.events(date(2026, 11, 1), date(2026, 11, 30))
assert (True, "10:00", "T9", "Teams") in evs[date(2026, 11, 9)]                            # 09:00 UTC = 10:00 Winterzeit
assert all((False, "", "Messe", "Teams") in evs[date(2026, 11, d)] for d in (23, 24, 25))
assert '<div class="ev teams" ' in server.html_items(evs[date(2026, 11, 9)])               # Teams blau
assert '<div class="ev allday teams" ' in server.html_items(evs[date(2026, 11, 23)])
assert not any(t == "Messe" for _, _, t, _ in evs.get(date(2026, 11, 26), []))
assert not any(t == "Abgesagt" for items in evs.values() for _, _, t, _ in items)

# Kalender-Menü ab zwei Kalendern, Name aus ICS_NAMES oder X-WR-CALNAME; ausgeblendet fehlt in Terminen und Webseite
server.ICS_URLS, server.ICS_NAMES = ["privat", "teams"], ["Privat"]
server._cals["privat"] = icalendar.Calendar.from_ical(ICS)
html = server.page(today)
assert '<details><summary>Kalender</summary><div><a href="/cal/1">☑ Privat</a><a href="/cal/2">☑ Teams</a>' in html
server.hidden = {1}
evs = server.events(date(2026, 11, 1), date(2026, 11, 30))
assert evs[date(2026, 11, 9)] and not any(n == "Teams" for items in evs.values() for *_, n in items)
html = server.page(today, kal=True)
assert "<details open><summary class=aus>Kalender<" in html and "☐ Teams" in html and "|1|0|2026-11-05|" in html

# /next: nächster Termin mit Uhrzeit, laufender als "bis", ganztägige zählen nicht
at = lambda d, h, m: server.datetime(2026, 11, d, h, m, tzinfo=server.TZ)
assert server.next_text(at(9, 9, 0)) == "09:30\nDaily\nStandup", server.next_text(at(9, 9, 0))
assert server.next_text(at(9, 9, 40)) == "bis 09:45\nDaily\nStandup"
assert server.next_text(at(9, 9, 0), 2) == "Di 09:30\nDaily\nStandup"                         # anderer Tag mit Wochentag
assert server.next_text(at(9, 9, 0), 99) == ""                                                # mehr Tasten als Termine: leer

# /heute, /morgen: ein Satz zum Vorlesen, Uhrzeit zuerst, ganztägig und Feiertag am Ende; Teams ist noch ausgeblendet
H = server.heute_text
assert H(date(2026, 11, 5)) == "Heute hast du einen Termin. Um 09:30: Daily Standup. Außerdem ganztägig: Tom Jerry Party.", H(date(2026, 11, 5))  # ohne <>&, ohne Abgesagt
assert H(date(2026, 11, 14)) == "Heute steht ganztägig an: Rufbereitschaft."                          # nur ganztägig
assert H(date(2026, 11, 1)) == "Heute steht ganztägig an: Allerheiligen."                             # Feiertag ohne Termine
assert H(date(2026, 11, 8), "Morgen") == "Morgen hast du keine Termine."
_ev = server.events  # mehrere Termine: Anzahl vorn, "Danach" ab dem zweiten
server.events = lambda a, b: {a: [(1, "09:30", "Daily", 0), (1, "14:00", "Review", 0)]}
assert H(date(2026, 11, 5)) == "Heute hast du 2 Termine. Um 09:30: Daily. Danach um 14:00: Review."
server.events = _ev
server.zeit = "bis"
assert H(date(2026, 11, 9)) == "Heute hast du einen Termin. Von 09:30 bis 09:45: Daily Standup."
server.zeit = "start"
assert server.vorlesbar("🎉 Party 🎂🏻 #1 <b>!</b>.") == "Party 1 b ! /b" and server.vorlesbar("👨‍👩‍👧 Familie ❤️") == "Familie"

# /kalender.ics: wie die Webseite (ohne ausgeblendete und abgesagte), Feiertage ganztägig, UIDs eindeutig und stabil
feed = server.ics_feed(date(2026, 11, 5))
ics = {(str(e["SUMMARY"]), e.decoded("DTSTART")): e for e in icalendar.Calendar.from_ical(feed).walk("VEVENT")}
assert ("Allerheiligen", date(2026, 11, 1)) in ics and ("Neujahr", date(2027, 1, 1)) in ics
assert ("Daily Standup", server.datetime(2026, 11, 9, 8, 30, tzinfo=server.timezone.utc)) in ics          # 09:30 Berlin
assert ics[("Rufbereitschaft", date(2026, 11, 13))].decoded("DTEND") == date(2026, 11, 17)              # ≥24 h: ganztägig
assert not any(t in ("Abgesagt", "T9") for t, _ in ics)                                               # abgesagt, Teams aus
uids = lambda f: [line for line in f.split(b"\r\n") if line.startswith(b"UID:")]
assert len(set(uids(feed))) == len(uids(feed)) and uids(feed) == uids(server.ics_feed(date(2026, 11, 5)))

# Kalenderfarbe aus X-APPLE-CALENDAR-COLOR (z. B. eigene japan.ics) tönt die Termine wie eine Regelfarbe; Unsinn wird ignoriert
for farbe, cal in (("#F9A825ff", "#f9a825"), ('red" onclick="x', "Japan")):
    server._cals = {"j": icalendar.Calendar.from_ical(f"BEGIN:VCALENDAR\nX-WR-CALNAME:Japan\nX-APPLE-CALENDAR-COLOR:{farbe}\n"
        "BEGIN:VEVENT\nUID:j\nSUMMARY:Flug\nDTSTART;VALUE=DATE:20261205\nDTEND;VALUE=DATE:20261206\nEND:VEVENT\nEND:VCALENDAR\n")}
    server.ICS_URLS, server.hidden = ["j"], set()
    assert server.events(date(2026, 12, 5), date(2026, 12, 5))[date(2026, 12, 5)] == [(False, "", "Flug", cal)]
assert 'data-farbe style="--c:#f9a825"' in server.html_items([(False, "", "Flug", "#f9a825")])

# /frei: Wochenende, Feiertag, ganztägig Urlaub/Gleitzeit → "1"; Zurückn. und Urlaub mit Uhrzeit nicht
server._cals = {"j": icalendar.Calendar.from_ical("BEGIN:VCALENDAR\n" + "".join(
    f"BEGIN:VEVENT\nUID:{i}\nSUMMARY:{t}\nDTSTART{s}\nDTEND{e}\nEND:VEVENT\n" for i, (t, s, e) in enumerate([
        ("Gleitzeit", ";VALUE=DATE:20261208", ";VALUE=DATE:20261209"),
        ("Urlaub, Urlaub Zurückn.", ";VALUE=DATE:20261209", ";VALUE=DATE:20261210"),
        ("Urlaub beantragen", ":20261210T090000Z", ":20261210T093000Z")])) + "END:VCALENDAR\n")}
F = lambda d: server.frei_text(date(2026, 12, d))
assert [F(d) for d in (7, 8, 9, 10, 12, 25)] == ["0", "1", "0", "0", "1", "1"]  # Mo, Gleitzeit, Zurückn., mit Uhrzeit, Sa, Weihnachten
print("ok")
