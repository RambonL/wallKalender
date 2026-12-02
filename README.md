# wallKalender

Self-hosted wall calendar. The server reads ICS calendars (Google, Teams, Nextcloud, …) and shows them
as a web page and as a grayscale PNG (1872×1404) for an e-ink display.

- **Month** and **week** view; the week as an Outlook-style time grid (with dashed half-hour lines) or as a list;
  weekends can be hidden
- Paging with ‹ › and "Heute" (today), calendar week number in the Monday cell
- **Working days** "AT n" per month; vacation counts as a working day, public holidays (NRW, Germany) don't
- Vacation ("Urlaub" or "Gleitzeit" in the title, but not a withdrawn one with "Zurückn.") and holidays highlighted
  pink, Teams meetings blue, all-day events gray; a calendar can bring its own color
- Event time as start, start–end, or start with duration
- Dark mode
- Click an event for its time, location and description (plain text, links removed)
- Calendars can be hidden and shown again from the "Kalender" menu
- **Own recurring events** from a text file or the "+ Termin" form: every month on a day or working day
  (e.g. "4th working day"), counted from the month's end, yearly or once; with color, location and description
- **Phone:** compact month with a bar per event, the tapped week as a list below, starting at today;
  can be added to the home screen as an app
- For **Home Assistant**: today's events as a spoken sentence, a "day off?" switch, and all events as one feed
  to subscribe to (e.g. for reminders); for a **Stream Deck**: the next events on keys
- The page reloads by itself when the view changes (e.g. from a Stream Deck) and every 5 minutes

The interface is in German.

![Month view](docs/month.png)

| Week as time grid | Week as list |
|---|---|
| ![Week view as time grid](docs/week.png) | ![Week view as list](docs/week-list.png) |

| Working week only | Week with weekend |
|---|---|
| ![Month view without weekends](docs/month-workweek.png) | ![Week list with weekend](docs/week-weekend.png) |

| Event details | "+ Termin" form | Phone |
|---|---|---|
| ![Popup with time, location and description](docs/popup.png) | ![Form for own recurring events](docs/form.png) | ![Phone: month with week list](docs/phone.png) |

E-ink PNG (`/image.png`, 1872×1404 grayscale):

![E-ink week view](docs/eink-week.png)

All screenshots use made-up demo events.

> **The server has no login.** Anyone who can reach it sees all your events. Run it on your home network only,
> never expose it to the internet.

## Getting started

Needs Python 3.11 or newer (tested with 3.11 and 3.14). The PNG needs the DejaVu Sans font (Debian/Ubuntu: `fonts-dejavu-core`).

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # add your calendar URLs
set -a; . ./.env; set +a
.venv/bin/python server.py    # http://localhost:8080
```

Self-test: `.venv/bin/python test_server.py` prints `ok`.

### Docker

```sh
cp .env.example .env          # add your calendar URLs
cp docker-compose.example.yml docker-compose.yml
docker compose up -d          # http://host:8080 (or PORT from .env)
```

Files for the container go into `./data/` (mounted as `/data`): for example `theme.css` with
`THEME_CSS=/data/theme.css`. To fetch the Teams calendar in a second container, set `TEAMS_MQTT`,
add `file:///data/teams.ics` to `ICS_URLS` and start with `docker compose --profile teams up -d`.

## Control

Everything works by clicking on the page or by calling a URL, e.g. from a Stream Deck: `curl http://host:8080/view/week`.
Settings apply to all browsers at once and are kept in memory only.

| URL | Effect |
|---|---|
| `/` | web page |
| `/image.png` | current view as PNG for the e-ink display |
| `/view/month`, `/view/week` | switch view |
| `/prev`, `/next`, `/today` | one month or week back/forward, back to today |
| `/weekend` | show/hide weekends |
| `/raster` | week as time grid or list |
| `/zeit` | event time: start → start–end → duration |
| `/dark` | dark mode on/off (the PNG stays light) |
| `/termin`, `/termin/2`, … | next (second, …) event with a time as three short lines, e.g. for a Stream Deck key (see below) |
| `/heute`, `/morgen` | today's (tomorrow's) events as short German text for text-to-speech, e.g. Home Assistant → Alexa: `Heute hast du einen Termin. Um 09:30: Daily Standup. Außerdem ganztägig: Urlaub.` Timed events first, then all-day events and the public holiday; no location or description |
| `/frei`, `/frei/morgen` | `1` if today (tomorrow) is a day off: weekend, public holiday, or an all-day "Urlaub"/"Gleitzeit" event (not "Zurückn."); otherwise `0`. E.g. for Home Assistant to skip an alarm |
| `/kalender.ics` | all events as a calendar feed to subscribe to, e.g. from Home Assistant or a phone (see below) |
| `/cal/1`, `/cal/2`, … | hide/show a calendar, numbered in `ICS_URLS` order (menu "Kalender" from two calendars on) |

### Next event on a Stream Deck key

`/termin` returns the next event that has a time (running now or within 7 days) as three short lines that fit
a 72 px key, e.g. `09:30` / `Daily` / `Standup`, or `bis 09:45` while it is running. All-day events and hidden
calendars are skipped. `/termin/2`, `/termin/3`, … return the following events, empty if there are none.

With [StreamController](https://github.com/StreamController/StreamController) use the action "Run Command":

- command `curl -sf http://host:8080/termin`
- "Display output" on, "Auto run" e.g. 15 seconds, "Detached" off (otherwise the output is dropped)
- leave the key's own label text empty, it would cover the output

### Subscribe to all events (Home Assistant, phone)

`/kalender.ics` is one calendar with everything the page shows: all calendars except hidden ones, rules from
`TERMINE`, public holidays as all-day events; cancelled events are left out. It covers 1 month back to 6 months ahead,
with time, location and description. Recurring events come as single events.

- Home Assistant: add the integration "Remote Calendar" with `http://host:8080/kalender.ics`. Automations with a
  calendar trigger (e.g. 10 minutes before an event starts) can then send a notification, make an announcement, etc.
- Android: subscribe with [ICSx⁵](https://icsx5.bitfire.at/); desktop: e.g. Thunderbird.

The feed has no colors: Home Assistant and phone calendars give each subscribed calendar one color of their own.

Remote Calendar fetches the feed only once a day. For reminders that is too rare, a new event would show up a day
late. Turn off "Enable polling for changes" in the integration's system options and fetch every 15 minutes instead:

```yaml
alias: wallKalender aktualisieren
triggers:
  - trigger: time_pattern
    minutes: /15
actions:
  - action: homeassistant.update_entity
    target:
      entity_id: calendar.wallkalender
```

A reminder 10 minutes before every event with a time, here as a push to the Home Assistant app:

```yaml
alias: Termin-Erinnerung
mode: queued
triggers:
  - trigger: calendar
    event: start
    offset: "-0:10:0"
    entity_id: calendar.wallkalender
conditions:
  - condition: template
    value_template: "{{ not trigger.calendar_event.all_day }}"
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "{{ trigger.calendar_event.summary }}"
      message: "{{ as_timestamp(trigger.calendar_event.start) | timestamp_custom('%H:%M') }}, in 10 Minuten"
      data:
        ttl: 0          # Android delivers it right away instead of batching it
        priority: high
```

Home Assistant's calendar trigger looks ahead in 15-minute steps, so an event added less than about half an hour
before its reminder time may get no reminder.

The client has to reach the server, so this works in your home network (or VPN) only. Outlook or Google can't subscribe,
their servers would need to fetch the feed from the internet.

## Settings (`.env`)

| Variable | Meaning |
|---|---|
| `ICS_URLS` | calendar URLs separated by spaces (`https://`, `webcal://`, `file://`), refetched every 5 min |
| `ICS_NAMES` | names for the "Kalender" menu, separated by spaces, same order as `ICS_URLS`; without it the name comes from the calendar file |
| `PORT` | default 8080 |
| `TZ` | default `Europe/Berlin` |
| `DEVICE_REFRESH_URL` | receives a POST on every view change so the display refreshes right away |
| `DARK` | `1` starts in dark mode |
| `THEME_CSS` | path to your own CSS file, added after the built-in styles (see below) |
| `TERMINE` | path to a file with monthly, yearly and single events (see below) |
| `TEAMS_MQTT`, `TEAMS_ICS`, `TEAMS_TOPIC` | only for `teams_ics.py`, see below |

Public holidays are defined at the top of `server.py` (`FEIERTAGE_FEST`, `FEIERTAGE_OSTERN`). For another region,
comment days in or out there.

## Own colors

All colors are CSS variables. Put the ones you want to change into a file and set `THEME_CSS` to its path.
The file is read on every page load, so edits show up after a reload. Light mode is `:root`, dark mode `.dark`:

```css
.dark{--bg:#1e1e2e;--fg:#cdd6f4;--line:#45475a;--we:#181825;--red:#f38ba8;--urlaub:#5e3a4a;--urlaub-edge:#f38ba8}
```

All variables are listed at the top of `CSS` in `server.py`.

A calendar can bring its own color: if the ICS file has `X-APPLE-CALENDAR-COLOR:#f9a825` (e.g. below
`X-WR-CALNAME` in a file you write yourself), its events are tinted with it on the web page, like colored monthly events.

## Monthly events

Events that repeat every month or year, or single dates, go into a text file, one rule per line.
Copy `termine.example.txt` to `termine.txt` and set `TERMINE` to its path (Docker: put it into `./data/` and
use `/data/termine.txt`). The file is read again on
every request, so changes show up without a restart.

```
# "4." = every 4th, "4.AT" = 4th working day (Mon–Fri without public holidays, like "AT 4"),
# "-1.AT" = last working day ("-2.AT" second to last, "-1." last day of the month),
# "25.12." = every year, "24.12.2026" or "24.12.26" = once
4.AT 09:00 Reisekosten abrechnen
4. 10:00-10:30 Miete prüfen
1.AT Zeiterfassung
-1.AT 15:00 Monatsabschluss
25.12. #e53935 Weihnachtsfeier
24.12.2026 18:00 Bescherung
1. 10:00 Jour fixe | Raum 3 | Agenda vorher rumschicken
```

Without an end time an event lasts 30 minutes, without a time it is all-day. A color like `#e53935` before the
title tints the event on the web page (the e-ink PNG stays gray). After the title, `| location | description`
show up when you click the event. If the day doesn't exist in a month
(the 31st in April, the 29th of February), the event is skipped. Lines that don't match are ignored.

With `TERMINE` set, "+ Termin" in the menu opens a form to add a rule and lists the existing ones with ✕ to delete.
Clicking one of these events on the page shows "Bearbeiten" (edit) in the popup, which opens the form filled in.
The server rewrites the file then, so in Docker `./data` must be writable (no `:ro`).

## Phone

Below 700 px width the month becomes a compact grid with one bar per event; tap a week to list its events below,
the list starts at today. The header gets shorter, the desktop view doesn't change.

To get an app icon, use "Add to home screen" (or "Install app") in Chrome, Firefox, Samsung Internet or Edge:
the page brings a name ("wallKalender"), an icon and opens without the address bar. DuckDuckGo ignores this and
always names the shortcut after the host name and opens it as a normal tab.

## Google Calendar

Open calendar.google.com on a computer → ⚙ Settings → under "Settings for my calendars" pick your calendar →
"Integrate calendar" → copy the **Secret address in iCal format** into `ICS_URLS`.
Events from the Samsung Calendar app come along if they are stored in the Google account.

## Teams calendar (optional)

If your Outlook calendar can't be published as ICS, `teams_ics.py` fetches the events through
[teams-for-linux](https://github.com/IsmaelMartinez/teams-for-linux) (MQTT command `get-calendar`, Microsoft Graph)
and writes them to `teams.ics` every 5 minutes. The file contains titles, times, location and the description as
plain text, without links, the dial-in block (join link, meeting ID, passcode) or attendees.

1. In the teams-for-linux `config.json`, set `"graphApi": {"enabled": true}` and configure MQTT
   (`commandTopic` `command`). If you changed its `topicPrefix` from `teams`, set the same value as `TEAMS_TOPIC`.
2. Set `TEAMS_MQTT` in `.env` and add `file:///…/teams.ics` to `ICS_URLS`.
3. Keep `set -a; . ./.env; set +a; .venv/bin/python teams_ics.py` running.

The file goes to `teams.ics` in the current directory. Use `-o /path/teams.ics` (or `TEAMS_ICS`) to put it
somewhere else, and point `ICS_URLS` there.

`teams_ics.py` asks for one week at a time: since teams-for-linux 2.32 a whole range comes back in one answer,
with the HTML body about 20 kB per event, and answers above roughly 2 MB don't get through an MQTT broker.
Older versions return at most 10 events per request
([#3202](https://github.com/IsmaelMartinez/teams-for-linux/issues/3202)); then the week is split further
until everything is there.

## License

[MIT](LICENSE)
