#!/usr/bin/env python3
"""Send a ballistic profile to a Bushnell Nitro 1800 without the Bushnell app.

  python3 nitro_sync.py profiles.json --query         connect and ask for device info only
  python3 nitro_sync.py profiles.json --pair          first-time pair a reset device (asks for its PIN)
  python3 nitro_sync.py profiles.json 22lr            show what would be sent (no Bluetooth)
  python3 nitro_sync.py profiles.json 22lr --send     send it
  python3 nitro_sync.py --code NITRO-CC00151          just print a device's unlock code

The unlock code is derived from the rangefinder's name automatically, so this
works on any Nitro/Bone Collector without capturing anything first. Put a numeric
"unlock" in profiles.json only if you want to override that.

Unofficial, worked out by reverse-engineering. Check every solution against
another solver, and on paper or steel, before relying on it.
Needs:  python3 -m pip install bleak
"""
import argparse
import asyncio
import json
import math
import sys
import time

WRITE_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
SERVICE_UUID = "49535343-fe7d-4ae5-8fa9-9fafd205e455"

# key: (lowest, highest) accepted
PROFILE = {
    "bc": (0.05, 1.2), "weight_gr": (10, 800), "diameter_in": (0.17, 0.51),
    "length_in": (0.2, 3.0), "muzzle_velocity_fps": (300, 4500), "zero_m": (10, 1000),
    "sight_height_in": (0, 5), "twist_in": (5, 80),
}
CONDITIONS = {
    "temperature_c": (-40, 60), "pressure_hpa": (500, 1100), "humidity_pct": (0, 100),
    "wind_mps": (0, 40), "wind_direction_deg": (0, 360), "azimuth_deg": (0, 360),
    "latitude_deg": (-90, 90),
}


def command(prefix):
    """Append checksum and carriage return. prefix must end with a comma."""
    acc = 0x8A
    for ch in prefix:
        acc ^= ord(ch)
    return "%s%02X\r" % (prefix, acc)


def _i32(x):
    """Wrap to a signed 32-bit int, the way Java arithmetic overflows."""
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x


def create_unlock_code(name):
    """The device's unlock code, derived from its advertised name.
    Reimplemented from the official app (create_unlock_code); verified against
    NITRO-CC00151 -> 536871241 and BC-011183 -> 2141604705."""
    s = name.replace("BoneCollector", "BC") if "BoneCollector" in name else name
    i = 0
    for ch in s.encode("latin-1", "replace"):
        byte = ch - 256 if ch >= 128 else ch               # Java byte is signed
        m = int(math.fmod(i, 12))                           # Java % keeps the sign
        i = _i32(i + (byte + i + (m * 21) + 5) * 343)
    i3 = _i32(i * 3)
    return _i32(i * -3) if i3 < 0 else i3


def resolve_unlock(device_name, override):
    """Use an explicit code from profiles.json if given, else derive from the name."""
    if override and override.isdigit():
        return override, "from profiles.json"
    if not device_name:
        sys.exit("No device name seen and no numeric \"unlock\" in profiles.json — "
                 "can't work out the code.")
    return str(create_unlock_code(device_name)), "derived from name %r" % device_name


def checked(section, name, limits):
    out = {}
    for key, (lo, hi) in limits.items():
        if key not in section:
            sys.exit("%s: '%s' is missing" % (name, key))
        value = section[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
            sys.exit("%s: '%s' is %r, expected a number from %s to %s" % (name, key, value, lo, hi))
        out[key] = float(value)
    return out


def profile_command(p, c, drag, twist_sign="+"):
    fields = [
        "%.3f" % p["bc"], {"G1": "00000", "G7": "00001"}[drag],
        "%05d" % round(p["weight_gr"]), "%.3f" % p["diameter_in"], "%.3f" % p["length_in"],
        "%05d" % round(p["muzzle_velocity_fps"]), "%05d" % round(p["zero_m"] / 0.9144),
        "%.3f" % p["sight_height_in"], "%s%.2f" % (twist_sign, p["twist_in"]),
    ]
    fields += ["0.000", "1.000"] * 6                       # drop-scale table: neutral
    fields += ["00001", "-00.0", "+00.0", "1.000", "1.000"]  # slot, zero offsets, scale factors
    fields += ["%.2f" % v for v in (
        c["temperature_c"] * 9 / 5 + 32, c["pressure_hpa"] / 33.8638867, c["humidity_pct"],
        c["wind_mps"] / 0.44704, c["wind_direction_deg"], c["azimuth_deg"], c["latitude_deg"], 0)]
    return command(":BP," + ",".join(fields) + ",")


VELOCITY_TABLE = command(":AV," + "00000," * 12)           # no powder-temperature correction


def warnings_for(p, drag):
    out = []
    # Bullet mass compared with a solid lead cylinder of the same size.
    volume = math.pi / 4 * p["diameter_in"] ** 2 * p["length_in"]
    ratio = p["weight_gr"] / (volume * 2870)
    if not 0.5 <= ratio <= 0.95:
        out.append("weight, diameter and length don't fit together (density ratio %.2f, "
                   "normally 0.5 to 0.95)" % ratio)
    if drag == "G7" and p["bc"] > 0.45:
        out.append("BC %.3f is very high for G7; is it a G1 figure?" % p["bc"])
    return out


class Link:
    def __init__(self, client):
        self.client = client
        self.buffer = bytearray()
        self.inbox = asyncio.Queue()
        self.packets = 0
        self.heartbeats = 0
        self.start = time.monotonic()

    def log(self, text):
        print("  %6.2fs  %s" % (time.monotonic() - self.start, text))

    def on_data(self, _sender, data):
        self.packets += 1
        self.buffer += data
        while b"\r" in self.buffer:
            line, _, rest = bytes(self.buffer).partition(b"\r")
            self.buffer = bytearray(rest)
            start = line.rfind(b":")                       # skips heartbeat framing bytes
            if start >= 0:
                text = line[start:].decode("latin-1")
                if text == ":A+":
                    self.heartbeats += 1
                    self.log("Nitro: heartbeat")
                else:
                    self.inbox.put_nowait(text)

    async def send(self, text):
        await self.client.write_gatt_char(WRITE_UUID, text.encode("ascii"), response=True)

    async def reply(self, timeout):
        try:
            return await asyncio.wait_for(self.inbox.get(), timeout)
        except asyncio.TimeoutError:
            return None

    async def send_acked(self, text, label):
        while not self.inbox.empty():
            self.inbox.get_nowait()
        await self.send(text)
        for _ in range(5):
            answer = await self.reply(2.0)
            if answer == ":AK":
                print("  %s: acknowledged" % label)
                return
            if answer is None:
                break
        sys.exit("  %s: NO acknowledgement. Don't trust what is on the rangefinder now." % label)


async def find_and_connect():
    try:
        from bleak import BleakClient, BleakScanner
    except ImportError:
        sys.exit("bleak is not installed. Run:  python3 -m pip install bleak")
    print("Looking for the rangefinder. Press Fire to wake it...")
    def _match(d, adv):                              # match the whole Bushnell AB family, or anything advertising the service
        name = (adv.local_name or d.name or "").upper()
        if any(name.startswith(p) for p in ("NITRO", "FORGE", "BC", "BONECOLLECTOR", "R5-", "R9-", "PRIME")):
            return True
        return SERVICE_UUID.lower() in [u.lower() for u in (adv.service_uuids or [])]
    device = await BleakScanner.find_device_by_filter(_match, timeout=30)
    if device is None:
        sys.exit("Not found. Force-quit the Bushnell app and nRF Connect, then try again.")
    return BleakClient(device), device


async def pair(override):
    """First-time pairing for a reset/forgotten device, mirroring the captured
    :DU + :PN handshake. The rangefinder shows a short PIN you read off and type in."""
    client, device = await find_and_connect()
    async with client:
        print("Connected to %s" % device.name)
        unlock, how = resolve_unlock(device.name, override)
        print("Unlock code %s (%s)" % (unlock, how))
        link = Link(client)
        await client.start_notify(NOTIFY_UUID, link.on_data)
        await asyncio.sleep(2)
        await link.send(command(":DU,%s," % unlock))        # present this device's code
        await asyncio.sleep(0.6)                             # let it put the PIN on screen
        loop = asyncio.get_event_loop()
        pin = (await loop.run_in_executor(
            None, input, "\nEnter the PIN shown on the rangefinder: ")).strip()
        if not pin.isdigit():
            sys.exit("PIN must be digits.")
        while not link.inbox.empty():
            link.inbox.get_nowait()
        await link.send(command(":PN,%s," % pin))
        ack = None
        for _ in range(5):
            ack = await link.reply(2.0)
            if ack == ":AK":
                break
        if ack != ":AK":
            sys.exit("No acknowledgement of the PIN. The device only pairs when it has been "
                     "reset or forgotten and is showing a PIN. Check the number and retry.")
        print("PIN accepted.")
        await asyncio.sleep(0.5)                             # confirm the pairing took
        await link.send(command(":DU,%s," % unlock))
        await asyncio.sleep(0.6)
        await link.send(command(":DD,"))
        seen = set()
        while ":VR" not in seen:
            answer = await link.reply(4.0)
            if answer is None:
                break
            kind = answer.split(",")[0]
            seen.add(kind)
            link.log("Nitro: %s" % (kind + ",<hidden>" if kind in (":GI", ":GK") else answer))
        if ":VR" in seen:
            print("Paired. The device answers queries now — you can --send profiles.")
        else:
            print("PIN was accepted, but the follow-up query went unanswered. Try --query; "
                  "it may just need a fresh connection.")


async def run(override, messages):
    client, device = await find_and_connect()
    async with client:
        print("Connected to %s" % device.name)
        unlock, how = resolve_unlock(device.name, override)
        print("Unlock code %s (%s)" % (unlock, how))
        link = Link(client)
        await client.start_notify(NOTIFY_UUID, link.on_data)
        link.log("subscribed, listening first")
        await asyncio.sleep(3)
        unlock_line = command(":DU,%s," % unlock)
        seen = set()
        for attempt in range(1, 4):
            link.log("attempt %d: unlock (%d digits, checksum %s), then query"
                     % (attempt, len(unlock), unlock_line.strip()[-2:]))
            await link.send(unlock_line)                   # the app gets no reply to this
            await asyncio.sleep(0.6)
            await link.send(command(":DD,"))
            while ":VR" not in seen:
                answer = await link.reply(4.0)
                if answer is None:
                    break
                kind = answer.split(",")[0]
                seen.add(kind)
                link.log("Nitro: %s" % (kind + ",<hidden>" if kind in (":GI", ":GK") else answer))
            if ":VR" in seen:
                break
        if ":VR" not in seen:
            print("\n%d packets received, %d of them heartbeats. No device info, so nothing "
                  "else was sent." % (link.packets, link.heartbeats))
            sys.exit(1)
        for label, text in messages:
            if len(text) > client.mtu_size - 3:
                sys.exit("This connection only allows %d-byte writes and %s needs %d. Nothing sent."
                         % (client.mtu_size - 3, label, len(text)))
        for label, text in messages:
            await link.send_acked(text, label)
        print("Done." if messages else "Query only. Nothing was changed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("profile", nargs="?")
    ap.add_argument("--query", action="store_true")
    ap.add_argument("--pair", action="store_true", help="first-time pair a reset device")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--force", action="store_true", help="send despite warnings")
    ap.add_argument("--code", metavar="NAME",
                    help="print the unlock code for a device name (e.g. NITRO-CC00151) and exit")
    a = ap.parse_args()
    if a.code:
        print(create_unlock_code(a.code))
        return
    if not a.file:
        ap.error("need a profiles.json file (or use --code NAME)")
    with open(a.file, encoding="utf-8") as fh:
        data = json.load(fh)
    override = str(data.get("unlock") or "")            # optional; code is derived if absent
    if a.pair:
        asyncio.run(pair(override))
        return
    if a.query:
        asyncio.run(run(override, []))
        return
    if a.profile not in data["profiles"]:
        sys.exit("Choose a profile: " + ", ".join(data["profiles"]))
    raw = data["profiles"][a.profile]
    drag = raw.get("drag_model")
    if drag not in ("G1", "G7"):
        sys.exit("%s: drag_model must be G1 or G7" % a.profile)
    if raw.get("twist_direction") not in ("right", "left"):
        sys.exit("%s: twist_direction must be right or left" % a.profile)
    p = checked(raw, a.profile, PROFILE)
    c = checked(data["conditions"], "conditions", CONDITIONS)
    line = profile_command(p, c, drag, "+" if raw["twist_direction"] == "right" else "-")
    print("Profile '%s'  %s" % (a.profile, drag))
    for key, value in list(p.items()) + list(c.items()):
        print("  %-22s %g" % (key, value))
    print("\n" + line.strip() + "\n")
    problems = warnings_for(p, drag)
    for w in problems:
        print("WARNING: " + w)
    if not a.send:
        print("Dry run. Add --send to write this to the Nitro.")
        return
    if problems and not a.force:
        sys.exit("Not sent. Fix the profile, or add --force if the values are right.")
    asyncio.run(run(override, [("Profile", line), ("Velocity table", VELOCITY_TABLE)]))


if __name__ == "__main__":
    main()
