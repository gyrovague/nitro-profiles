# Nitro Profiles

A small, open-source web app for pushing ballistic profiles to the **Bushnell Nitro 1800**
laser rangefinder (an Applied Ballistics Ultralite unit that pairs over Bluetooth).

It exists because the official *Bushnell Ballistics* app corrupts and mixes up its
saved profiles — a long-standing bug that has gone unfixed. This app keeps each
profile as a separate, complete record and sends it straight to the rangefinder, so
there is no shared list for anything to scramble.

> **Unofficial.** Not affiliated with or endorsed by Bushnell, nVisti, or Applied
> Ballistics. The Bluetooth protocol was reverse-engineered for interoperability
> with hardware you own. Always verify firing solutions against another solver and
> confirm on paper or steel before trusting them in the field.

## Screenshots

*Current as of 2026-12-29.*

<table>
<tr>
<td align="center"><img src="screenshots/main_screen.png" width="240"><br><sub>Main screen — connect, profiles, reorder &amp; active</sub></td>
<td align="center"><img src="screenshots/main_screen_ranged.png" width="240"><br><sub>Live firing solution after a range</sub></td>
<td align="center"><img src="screenshots/profile_edit.png" width="240"><br><sub>Editing a profile</sub></td>
</tr>
<tr>
<td align="center"><img src="screenshots/range_card.png" width="240"><br><sub>Range card — solver vs. device + custom distance</sub></td>
<td align="center"><img src="screenshots/conditions_edit.png" width="240"><br><sub>Conditions (latitude obscured)</sub></td>
<td align="center"><img src="screenshots/settings.png" width="240"><br><sub>Settings</sub></td>
</tr>
</table>

## Compatibility

Built and tested against the author's **Bushnell Nitro 1800 Laser Rangefinder** (6x24mm,
model **LN1800IGG**), which advertises over Bluetooth as `NITRO-xxxxxxxx`.

The following models all seem to require the Bushnell Ballistics app too, based on
their product pages, so they share the same Bluetooth setup and very likely the same
protocol:

- **Nitro** (`NITRO-…`) — tested
- **Forge** (`FORGE-…`) — untested
- **Bone Collector** (`BC-…`) — untested
- **R5 2000 AB** (`R5-…`) — untested
- **R9 / Prime** (`R9-…` / `PRIME-…`; the app treats Prime as R9) — untested

Owner's manuals for these rangefinders (AbU-mode setup, operating modes, etc.) are on
[Bushnell's rangefinder manuals page](https://www.bushnell.com/pages/laser-rangefinder-manuals).

Everything except the Nitro is **untested**. The app now discovers this whole set
(it matches those names plus the shared BLE service), but whether the unlock and
profile protocol behave identically on each is unconfirmed. R9/Prime in particular
has a name-rename quirk in the official app that could affect the name-derived unlock
code. If you own any of these, a report — success or failure — would genuinely help.

For any bug report, the single most useful detail is the exact name the device
advertises over Bluetooth (e.g. `NITRO-CC00151`).

## Try it

Open **https://gyrovague.github.io/nitro-profiles/** on your phone — that's the whole app:

- **Android** — in **Chrome** (Web Bluetooth is built in).
- **iPhone / iPad** — in **Bluefy** (a Web Bluetooth browser; Safari does not
  support Web Bluetooth unless you add the **beacio** extension from the App Store —
  see [Offline use on iPhone](#offline-use-on-iphone-field-use)).

*(To run it offline — e.g. in the field with no signal — see [Install / offline](#install--offline).)*

## Using it

1. Switch the rangefinder to **AbU** mode (Applied Ballistics Ultralite — the device's
   mode that runs its on-board solver and enables the Bluetooth link) and press
   **Fire** to wake it.
2. Tap **Connect**. The app derives the unlock code from the device's name, unlocks,
   and confirms by reading the device back. The **first** time you connect a device (or
   after a factory reset) it also pairs — the rangefinder shows a short PIN and the app
   asks you to type it in, confirming the device is in your hands. After that the device
   is remembered and reconnects automatically with no picker and no PIN, though
   **Pair…** stays available for a manual re-pair.
3. **Profiles** — Add / Edit / Duplicate / Delete, each stored independently in the
   browser. Tap **Set active** to make a profile the one loaded on the rangefinder;
   the active profile is highlighted and marked *active*. It is sent automatically on
   connect, and — while connected — editing the active profile re-syncs it to the
   device a moment after you stop typing. (Deleting the active or the last profile is
   handled cleanly: the next profile takes over, and a brand-new first profile
   becomes active automatically.)
4. **Last laser range** — each time you press Fire, this panel shows the device's own
   firing solution (range, elevation/windage hold, time of flight, velocity, energy)
   under the active profile's name.
5. **Conditions** — the atmospherics sent with every profile (set wind to 0 unless
   you want it baked into the onboard solution). A **Fetch weather** button fills
   temperature, pressure and humidity (plus your latitude) from your phone's location via
   a free weather service (Open-Meteo); wind is deliberately left to you, since an auto
   speed with no matching direction would skew every row. A read-only **density altitude**
   (feet or metres, set in Settings) is shown below the inputs — the single air-density
   figure shooters use to log and
   reuse dope across conditions. Wind direction follows the
   Nitro's own
   *clock-dial* convention (12 o'clock is the way you're pointing — so 0° = headwind,
   90° = wind from your right, 270° = from your left).
6. **Range card** — a modelled trajectory table for the active profile, from half its
   zero distance out to 5× zero: drop, come-up hold and wind drift (MIL/MOA), time of
   flight, velocity and energy per row (wind drift uses the Conditions wind speed and
   direction, lag-time model). It also shows a row for your **last lasered range** (only while
   it matches the active profile) with *this app's* solution beside the *device's* own — a
   quick side-by-side check — and a **custom distance** box for any range you type in.
   It's an independent G1/G7 point-mass estimate (humid-air density and speed of sound
   taken from Conditions). In testing, its elevation **and** wind holds matched the
   Bushnell Nitro 1800's own on-board solution exactly out to ~400 m (the furthest ranged
   so far) — but none of it has been verified on steel at distance, so treat it as a
   cross-check, not gospel.
7. **Settings** — pick the velocity (fps / m/s) and energy (ft·lb / joules) readout
   units used by both the range panel and the range card; the range card's **hold**
   (MIL / MOA) and **drop** (auto / cm / mm / in) units; and the units you *enter*
   profile values in (weight gr/g; diameter, length and sight height in/mm; muzzle
   velocity fps / m/s). Profiles are always stored in the device's native units, so
   changing display units never alters what the rangefinder receives. Zero range keeps
   its own m/yd selector in the editor. *Forget paired device(s)* also lives here.

Range and the MIL/MOA holds follow the rangefinder's own unit settings — the app
reads them from the device and never overrides them.

The rangefinder holds **one** profile at a time, so whatever is *active* is what it
uses. Set the right one active before you shoot.

## Run your own copy

Fork it, or drop these files on any static HTTPS host:
`index.html`, `manifest.webmanifest`, `sw.js`, and the four PNG icons. Web Bluetooth
needs a secure origin, so it must be HTTPS — opening the file directly won't work.

**GitHub Pages:** **Settings → Pages →** deploy from your default branch, root,
then open the `https://<you>.github.io/<repo>/` URL on your phone.

**Quick local test (no deploy):** serve the folder and put a throwaway HTTPS tunnel in
front of it —

```sh
python3 -m http.server 8000
cloudflared tunnel --url http://localhost:8000
```

— then open the `https://….trycloudflare.com` URL it prints, in Bluefy or Chrome.
Handy for trying a change on the phone without publishing anything.

### Install / offline

An app-shell service worker caches the app for offline use and makes it installable.
On **Android Chrome** you'll get an "Add to Home screen" prompt and it runs
full-screen offline. On **iOS** the usual route is **Bluefy** (for Web Bluetooth), added as a bookmark
rather than a Safari home-screen icon — but Bluefy can't cache offline. For use with
no signal, see the next section.

### Offline use on iPhone (field use)

Bluefy does Web Bluetooth but can't cache anything offline (non-Safari iOS browsers
don't get service workers), so it needs a connection to load. If you need the app
somewhere with no signal, there's a workaround that gives both offline loading and
Bluetooth, entirely on the phone:

1. Install a Safari Web Bluetooth extension — e.g. **beacio** ("Web Bluetooth for
   Safari") from the App Store — and enable it (Safari Page Menu → Manage Extensions
   → turn it on → set site access to Always Allow).
2. Open the app in a normal **Safari tab** (not Bluefy) and confirm Connect works.
3. Load it once while online so Safari's service worker caches it; after that it
   loads and ranges with no connection.

Use a plain Safari tab or bookmark, **not** "Add to Home Screen" — iOS doesn't run
Safari extensions inside standalone home-screen web apps, so the home-screen icon
loses Bluetooth.

Caveats: these extensions are third-party, and beacio uses a time-limited "website
pass", so open the app online occasionally to keep it current; Safari's offline
caching on iOS can also be flaky. For rock-solid offline field use, a cheap Android
phone (where the app installs as a real offline PWA with native Web Bluetooth) is the
most reliable option.

## How it works (for the curious)

- BLE serial service `49535343-fe7d-4ae5-8fa9-9fafd205e455`, write on `FFF1`,
  notify on `FFF2`. Commands are plain ASCII lines ending in `\r`, with a one-byte
  XOR checksum (seeded `0x8A`) as two hex digits.
- `:DU,<code>,` unlocks the device; the code is a deterministic hash of the device's
  **advertised name** (e.g. `NITRO-CC00151`) — computed locally, no server.
- First-time pairing uses `:PN,<pin>,`: the app sends a PIN the rangefinder displays,
  and you type it back to confirm possession.
- `:BP,...` carries the 34-field profile + atmospherics; `:AV,...` the
  powder-temperature table. The device replies `:AK` to each.
- `:BS,...` is the device's own settings; the app echoes them back every few seconds
  as a keep-alive so the link stays up (like the official app) without changing any
  of your on-device settings — and it holds off briefly after a shot so a fresh
  reading stays on the rangefinder's screen.
- `:SL,...` is the live ranging solution the device pushes on each Fire; the app
  decodes it for the range panel (the reported range is in yards and is converted for
  a metre display).

For a complete, standalone description of the Bluetooth protocol — transport, checksum,
unlock-code algorithm, and every command and field map — see **[PROTOCOL.md](PROTOCOL.md)**.

## Status / roadmap

**Now:** independent profile list with editable fields and metric/imperial input;
reorderable profiles; a single *active* profile that syncs on connect and re-syncs
after edits; auto-reconnect to a known device; first-time PIN pairing with remembered
devices; a live range panel showing the device's firing solution; configurable readout
units; and a **range card** — an independent G1/G7 point-mass solver tabulating drop,
MIL/MOA elevation hold and wind drift, time of flight, velocity and energy for the
active profile, with rows for
the last lasered range (side-by-side with the device's own solution) and any custom
distance. The rangefinder also does its own onboard solution from what you send.

**Later ideas:** full iOS install (depends on Web Bluetooth reaching Safari; for now
iOS runs in Bluefy); spin drift and Coriolis in the range card; support for more AB
Ultralite Bushnell devices.

A companion command-line tool (`nitro_sync.py`, Python + [bleak]) does the same from
a desktop and is handy for testing.

## Contributing

Issues and PRs welcome — especially test reports from other Bushnell AB Ultralite
models (Bone Collector, R5 2000, and so on). Please include the exact device name as
it advertises, e.g. `NITRO-XXXXXXX`.

## Acknowledgements

Thanks to [gmascagni/gunnies](https://github.com/gmascagni/gunnies) — a native Android
Applied Ballistics solver that also syncs rifle profiles to the Bushnell Bone Collector
1800 over Bluetooth. It was a helpful reference while reverse-engineering this protocol,
and provided a second real-world data point (a Bone Collector) that confirmed the
unlock-code derivation generalises beyond the Nitro.

## License

MIT No Attribution (MIT-0). See [LICENSE](LICENSE). Use at your own risk; see the safety note above.

[bleak]: https://github.com/hbldh/bleak
