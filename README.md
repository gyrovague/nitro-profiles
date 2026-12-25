# Nitro Profiles

A small, open-source web app for pushing ballistic profiles to **Bushnell Nitro**
and **Bone Collector** laser rangefinders (the Applied Ballistics Ultralite ones
that pair over Bluetooth).

It exists because the official *Bushnell Ballistics* app corrupts and mixes up its
saved profiles — a long-standing bug that has gone unfixed. This app keeps each
profile as a separate, complete record and sends it straight to the rangefinder, so
there is no shared list for anything to scramble.

> **Unofficial.** Not affiliated with or endorsed by Bushnell, nVisti, or Applied
> Ballistics. The Bluetooth protocol was reverse-engineered for interoperability
> with hardware you own. Always verify firing solutions against another solver and
> confirm on paper or steel before trusting them in the field.

## What it runs on

One HTML file, no build step, no native app:

- **Android** — open it in **Chrome** (Web Bluetooth is built in).
- **iPhone / iPad** — open it in **Bluefy** (a Web Bluetooth browser; Safari does
  not support Web Bluetooth).

Web Bluetooth needs a secure origin, so host it over HTTPS (see below) rather than
opening the file directly.

## Deploy in two minutes (GitHub Pages)

1. Put these files in a repository:
   `index.html`, `manifest.webmanifest`, `sw.js`, and the four PNG icons.
2. **Settings → Pages →** deploy from your default branch, root.
3. Open the resulting `https://<you>.github.io/<repo>/` URL on your phone
   (Chrome on Android, Bluefy on iOS).

Any static HTTPS host works just as well.

### Install to the home screen

On **Android Chrome** you'll get an "Add to Home screen" / install prompt — it
runs full-screen and works offline (an app-shell service worker caches it). On
**iOS** the app has to live in **Bluefy** because of the Web Bluetooth requirement,
so add a Bluefy bookmark rather than a Safari home-screen icon.

## Using it

1. Switch the rangefinder to **AbU** mode and press **Fire** to wake it.
2. Tap **Connect** and pick your device. The app derives the unlock code from the
   device's name, unlocks, and confirms by reading the device back.
3. **Profiles** — Add / Edit / Duplicate / Delete. Tap **Send** on a profile to
   push it. Values are stored in the browser, each profile independent.
4. **Conditions** — the atmospherics sent with every profile (set wind to 0 unless
   you want it baked into the onboard solution).
5. **Pair…** — only needed for a factory-reset device: it shows a short PIN, which
   you type in once.

The rangefinder only holds **one** profile at a time, so whichever you send last is
the one it uses — send the right one before you shoot.

## How it works (for the curious)

- BLE serial service `49535343-fe7d-4ae5-8fa9-9fafd205e455`, write on `FFF1`,
  notify on `FFF2`. Commands are plain ASCII lines ending in `\r`, with a one-byte
  XOR checksum (seeded `0x8A`) as two hex digits.
- `:DU,<code>,` unlocks the device; the code is a deterministic hash of the device's
  **advertised name** (e.g. `NITRO-CC00151`) — computed locally, no server.
- First-time pairing adds `:PN,<pin>,` with the PIN shown on the rangefinder.
- `:BP,...` carries the 34-field profile + atmospherics; `:AV,...` the
  powder-temperature table. The device replies `:AK` to each.

## Status / roadmap

**v1 (now):** profile list + editable fields, connect, pair, send. The rangefinder
does its own onboard solution from what you send.

**Later ideas:** a PWA you can fully install on iOS if/when Web Bluetooth lands in
Safari; an in-app solver / range cards; profile import-export (JSON); support for
more AB Ultralite Bushnell devices.

A companion command-line tool (`nitro_sync.py`, Python + [bleak]) does the same from
a desktop and is handy for testing.

## Contributing

Issues and PRs welcome — especially test reports from other Nitro/Bone Collector
model numbers (please include the exact device name as it advertises, e.g.
`NITRO-XXXXXXX`).

## License

MIT. See `LICENSE`. Use at your own risk; see the safety note above.

[bleak]: https://github.com/hbldh/bleak
