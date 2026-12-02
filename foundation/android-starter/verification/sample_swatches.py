"""Sample the showcase color swatches on a device and compare them with resolved design tokens (stdlib only).

Usage (app open on the Components tab, Dark switch set to the mode being checked):
  ANDROID_SERIAL=<serial> python3 sample_swatches.py light|dark <theme>.resolved.json up|down
`up`/`down` is the scroll direction used to reach the Color roles section. Output: one line per role.
"""
import json, os, re, subprocess, sys, zlib, struct, time
SER = os.environ.get("ANDROID_SERIAL") or sys.exit("set ANDROID_SERIAL (see `adb devices`)")
def adb(*a, binary=False):
    return subprocess.run(["adb", "-s", SER, *a], capture_output=True, check=True).stdout if binary else \
        subprocess.run(["adb", "-s", SER, *a], capture_output=True, text=True, check=True).stdout
def png(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"; i = 8; idat = b""
    while i < len(data):
        n, t = struct.unpack(">I4s", data[i:i+8]); c = data[i+8:i+8+n]; i += 12 + n
        if t == b"IHDR": w, h, bd, ct = struct.unpack(">IIBB", c[:10])
        elif t == b"IDAT": idat += c
    bpp = {6: 4, 2: 3}[ct]; raw = zlib.decompress(idat); stride = w * bpp; rows = []; prev = bytearray(stride); p = 0
    for _ in range(h):
        f = raw[p]; line = bytearray(raw[p+1:p+1+stride]); p += 1 + stride
        for x in range(stride):
            a = line[x-bpp] if x >= bpp else 0; b = prev[x]; cc = prev[x-bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - cc), abs(a - cc), abs(a + b - 2 * cc)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else cc)) & 255
        rows.append(line); prev = line
    return lambda x, y: tuple(rows[y][x*bpp:x*bpp+3])
DENSITY = int(re.search(r"(\d+)\s*$", adb("shell", "wm", "density").strip()).group(1)) / 160
BOX = round(24 * DENSITY)  # centre of the 48dp colour box
mode = sys.argv[1]; resolved = json.load(open(sys.argv[2]))["modes"][mode]["color"]
found = {}
for step in range(14):
    adb("shell", "uiautomator", "dump", "/sdcard/aif.xml"); xml = adb("shell", "cat", "/sdcard/aif.xml")
    hits = [(m.group(1), *map(int, m.groups()[1:])) for m in re.finditer(
        r'resource-id="swatch_(\w+)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)]
    hits = [h for h in hits if h[0] not in found and h[2] > 330 and h[2] + 2 * BOX + 4 < 2130]
    if hits:
        px = png(adb("exec-out", "screencap", "-p", binary=True))
        for role, x1, y1, x2, y2 in hits:
            found[role] = "#%02X%02X%02X" % px((x1 + x2) // 2, y1 + BOX)
    if len(found) >= 23: break
    y0, y1_ = ("1000", "1700") if sys.argv[3] == "up" else ("1700", "1000")
    adb("shell", "input", "swipe", "540", y0, "540", y1_, "500"); time.sleep(0.7)
worst = 0; rows = []
for role, got in found.items():
    exp = resolved[role].upper()[:7]
    d = max(abs(int(got[i:i+2], 16) - int(exp[i:i+2], 16)) for i in (1, 3, 5)); worst = max(worst, d)
    rows.append((role, exp, got, d))
for r in rows: print(f"{mode:5} {r[0]:24} token {r[1]}  device {r[2]}  Δmax {r[3]}")
print(f"{mode}: {len(rows)} swatches, max channel delta {worst}")
