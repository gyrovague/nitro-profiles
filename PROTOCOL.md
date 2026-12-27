# Bushnell Applied Ballistics rangefinder — Bluetooth LE protocol

Unofficial, reverse-engineered notes on the Bluetooth Low Energy protocol used by
Bushnell's Applied Ballistics Ultralite laser rangefinders (Nitro, Forge, Bone
Collector, R5, R9/Prime) and the official *Bushnell Ballistics* app.

This document exists for **interoperability** with hardware you own. It was derived by
observing BLE traffic and reading the publicly distributed app; nothing here comes from
Bushnell, nVisti or Applied Ballistics. Verify any firing solution against another
solver before trusting it in the field.

Only the **Nitro 1800** (model LN1800IGG) has been tested first-hand. The other models
share the same app and platform and are expected — but not confirmed — to behave
identically. Inferred (vs observed) points are noted at the end.

## Transport

- **GATT service:** `49535343-fe7d-4ae5-8fa9-9fafd205e455` (Microchip transparent UART).
- **Write (app → device):** `0000fff1-0000-1000-8000-00805f9b34fb`, Write With Response.
- **Notify (device → app):** `0000fff2-0000-1000-8000-00805f9b34fb`.

Messages are plain ASCII lines:

    <prefix><checksum>\r

`<prefix>` is the command text including its trailing comma (e.g. `:DU,536871241,`),
`<checksum>` is two uppercase hex digits, and the line ends in a carriage return.

### Checksum

XOR accumulator seeded with `0x8A` over every byte of `<prefix>` (trailing comma
included), emitted as two uppercase hex digits:

    sum = 0x8A
    for each byte b in prefix: sum ^= b
    checksum = uppercase hex of (sum & 0xFF)

(Equivalently `XOR(prefix_without_trailing_comma) ^ 0xA6`, since `0x8A ^ ',' = 0xA6`.)

## Device discovery

Devices advertise the service UUID above and a name in the family `NITRO-…`, `FORGE-…`,
`BC-…` (Bone Collector), `R5-…`, `R9-…` / `PRIME-…`. The official app renames
`BC`→`BoneCollector` and `PRIME`→`R9` for display only; the advertised name — and the
name used for the unlock code — is the raw one.

## Connection sequence

1. Connect GATT, subscribe to the notify characteristic.
2. **Unlock:** send `:DU,<code>,` (code derived from the advertised name, below). Device replies `:AK`.
3. **Query:** send `:DD,`. Device replies `:VR` (firmware version), `:GI` (device id), `:GK` (key).
4. Send the profile (`:BP`, `:AV`, optionally `:BC`) and settings (`:BS`).
5. **Keepalive:** the session times out after ~18–20 s of silence. Re-send `:BS` every
   ~5 s (echoing the device's own reported settings) to hold it open. Only `:BS` resets
   the timer; other commands do not.

First-time pairing on a factory-reset device uses `:PN,<pin>,` (the device briefly shows
the PIN). A previously-used device needs only unlock + query, so pairing is optional.

## Unlock code

A 32-bit hash of the device's advertised name:

    function createUnlockCode(name):
        s = name with "BoneCollector" replaced by "BC"
        i = 0                               # 32-bit signed, wraps on overflow
        for each character c in s:
            b = signed byte value of c      # -128..127
            i = i + (b + i + (i % 12) * 21 + 5) * 343    # all 32-bit wrapping
        r = i * 3                           # 32-bit wrapping
        if r < 0: r = i * -3
        return r

Verified: `NITRO-CC00151` → `536871241`, `BC-011183` → `2141604705`.
Watch for: signed bytes, 32-bit two's-complement wrapping throughout, and the sign
fix-up at the end.

## Sending a profile — `:BP` (34 fields)

| # | Field | Notes |
|---|---|---|
| 1 | Ballistic coefficient | `1.000` when using a custom drag model |
| 2 | Drag model | `00000`=G1, `00001`=G7, `00010`=custom curve (see `:BC`) |
| 3 | Bullet weight | grains |
| 4 | Bullet diameter | inches |
| 5 | Bullet length | inches |
| 6 | Muzzle velocity | fps |
| 7 | Zero range | yards |
| 8 | Sight height | inches |
| 9 | Twist rate | signed `+`=right / `-`=left, 1-in-X inches |
| 10–21 | 6 × (velocity, drop-scale-factor) | per-band drop truing; neutral = `0.000,1.000` |
| 22 | Scope units | `1`=MIL, `2`=MOA |
| 23 | Elevation zero offset | sent negated |
| 24 | Windage zero offset | |
| 25 | Scope scale factor, vertical | click truing; `1.000` = none |
| 26 | Scope scale factor, horizontal | |
| 27–34 | temperature °F, pressure inHg, humidity %, wind mph, wind dir (clock×30°), azimuth°, latitude°, target speed | atmospherics |

**`:AV` — MV/temperature table (12 fields):** six temperatures (°F) then six muzzle
velocities (fps), 5-digit integers. All zeros = no temperature compensation.

**`:BC` — custom drag curve (32 fields):** only when the `:BP` drag model is `00010`.
Not used by this project (G1/G7 only).

The device replies `:AK` to each of `:BP`, `:AV`, `:BC`, `:BS`.

## Settings / keepalive — `:BS`

Short form (Nitro / Ultralite):

    :BS,device_type,range_mode,device_mode,range_units,scope_units,reticle_mode,brightness,profile_id

Long form (R-series): the same leading fields plus temperature, pressure, humidity, wind
speed, wind dir×30, azimuth, latitude, target speed, fog mode, wind-direction units,
declination, dot mode and wind-speed units.

Stable field indices (0-based, after `:BS,`): **3 = range units** (`1`=yd, `2`=m),
**4 = scope units** (`1`=MIL, `2`=MOA). The leading order is identical in both forms.

## Messages from the device

- `:SL,` — ranging solution on each Fire: `range, hold_units, elevation, windage, time_of_flight, energy, velocity`. Range is **yards** regardless of display unit; hold units `1`=MIL / `2`=MOA. Elevation is signed with **negative = hold up** (negate for up-positive); windage sign unverified.
- `:AB,` — a richer solution variant (not decoded here).
- `:A+` — ~5 s heartbeat (HDLC-framed); ignore.
- `:AK` — command acknowledgement.
- `:RA` — device requests disconnect.
- `:NA` — observed; purpose unknown.

## Commands to avoid

Seen in the app but **not** used here and potentially destructive — do not send without
knowing exactly what they do: `:GB` (bootloader), `:GP` / `:OT` (firmware / YMODEM),
`:RS` (reset), `:SK` (license-key provisioning).

## Status of these notes

**Observed / verified on a Nitro 1800:** transport, checksum, unlock code, `:DU` / `:DD`
/ `:BP` / `:AV` / `:BS` / `:SL`, keepalive timing, and the range/scope unit fields.
**Inferred** (from the app or not yet tested on hardware): the full R-series `:BS`
layout, `:BC` custom curves, `:AB`, reset-device pairing, and the exact behaviour of
several `:BP` truing fields. Corrections and test reports from other models are welcome.
