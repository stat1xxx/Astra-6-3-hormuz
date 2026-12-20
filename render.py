import cv2, numpy as np, json, math, sys, cairocffi as cairo
W, H = 1920, 1080; FPS = 30; DUR = 21.0
K = 111320 * math.cos(math.radians(26)) / 10   # world px (10 m) per degree lon
KY = 110950 / 10                                # world px per degree lat
LON0, LAT0 = 54.9, 27.4
def G2W(lon, lat): return ((lon - LON0) * K, (LAT0 - lat) * KY)

def pyr(img, n):
    P = [img]
    for _ in range(n): P.append(cv2.pyrDown(P[-1]))
    return P
def feather(h, w, px):
    m = np.zeros((h, w), np.float32); m[px:-px, px:-px] = 1
    return cv2.GaussianBlur(m, (0, 0), px / 2)
def source(fn, R, levels, fe=0):
    img = cv2.imread(fn); h, w = img.shape[:2]
    s = dict(P=pyr(img, levels), ax=w / ((R[2] - R[0]) * K), ay=h / ((R[3] - R[1]) * KY),
             bx=(LON0 - R[0]) * w / (R[2] - R[0]), by=(R[3] - LAT0) * h / (R[3] - R[1]))
    if fe:
        f = feather(h // 8, w // 8, fe)
        s['F'] = dict(P=[f], ax=s['ax'] / 8, ay=s['ay'] / 8, bx=s['bx'] / 8, by=s['by'] / 8)
    return s
OV = source('hormuz_ov.jpg', [54.9, 24.6, 57.6, 27.4], 3)
L20 = [source('str20.jpg', [55.85, 26.25, 56.95, 27.25], 4, 30), source('fuj20.jpg', [56.30, 24.62, 57.10, 25.50], 4, 30)]
L10 = [source('ba10.jpg', [56.22, 26.94, 56.50, 27.13], 4, 25), source('fuj10.jpg', [56.41, 25.10, 56.70, 25.45], 4, 25),
       source('fujS10.jpg', [56.42, 24.70, 56.70, 25.00], 4, 25)]

def warp(S, cam, interp=None):
    cx, cy, ww = cam; k = W / ww; x0 = cx - ww / 2; y0 = cy - ww * H / W / 2
    L = max(0, min(len(S['P']) - 1, int(math.floor(math.log2(max(1e-9, S['ax'] / k))))))
    sc = 2 ** L
    M = np.float32([[k * sc / S['ax'], 0, -(S['bx'] / S['ax'] + x0) * k], [0, k * sc / S['ay'], -(S['by'] / S['ay'] + y0) * k]])
    up = k * sc / S['ax']
    fl = interp if interp is not None else (cv2.INTER_CUBIC if up > 1.3 else cv2.INTER_LINEAR)
    return cv2.warpAffine(S['P'][L], M, (W, H), flags=fl, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
def base(cam):
    img = warp(OV, cam).astype(np.float32)
    ww = cam[2]
    for grp, lo, hi in ((L20, 9000, 16000), (L10, 3500, 7000)):
        a = 1 - ss(lo, hi, ww)
        if a <= 0: continue
        for S in grp:
            fm = warp(S['F'], cam, cv2.INTER_LINEAR)
            if fm.max() <= 0: continue
            n = warp(S, cam).astype(np.float32)
            m = (fm * a)[..., None]
            img = img * (1 - m) + n * m
    img = np.clip(img, 0, 255).astype(np.uint8)
    if ww < 600:   # gentle sharpen on the extreme close-up
        bl = cv2.GaussianBlur(img, (0, 0), 2)
        img = cv2.addWeighted(img, 1.5, bl, -0.5, 0)
    return img

def ss(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def ease(t): t = min(1, max(0, t)); return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def lerp(a, b, t): return a + (b - a) * t
def lerplog(a, b, t): return math.exp(lerp(math.log(a), math.log(b), t))

SH = json.load(open('ships_all.json'))
for s in SH: s['wx'], s['wy'] = G2W(s['lon'], s['lat'])
STR = [s for s in SH if s['zone'] == 'strait']; FUJ = [s for s in SH if s['zone'] == 'fujairah']
HERO = [s for s in FUJ if s['src'] == 'fuj10' and abs(s['px'] - 1476.5) < 1 and abs(s['py'] - 2925.5) < 1][0]
NBIG = sum(1 for s in SH if s['cls']); CAPT = sum(s['cap'] for s in SH)
CLS = ['VLCC', 'SUEZMAX', 'AFRAMAX', 'PRODUCT']
CNT = {c: sum(1 for s in SH if s['cls'] == c) for c in CLS}

C_STR = G2W(56.36, 27.035); C_FUJ = G2W(56.555, 25.27); C_MID = G2W(56.45, 26.15)
C0 = G2W(56.2, 26.0); C_HERO = (HERO['wx'], HERO['wy']); C_FUJW = G2W(56.555, 25.27)
def zoomto(Ca, wa, Cb, wb, u):
    w = lerplog(wa, wb, u); f = (w - wb) / (wa - wb)
    return (Cb[0] + (Ca[0] - Cb[0]) * f, Cb[1] + (Ca[1] - Cb[1]) * f, w)
def camera(t):
    if t < 3.4:
        return zoomto(C0, 23000, C_STR, 3200, ease(t / 3.4))
    if t < 6.6:
        u = (t - 3.4) / 3.2; return (C_STR[0], C_STR[1], lerp(3200, 2800, u))
    if t < 9.0:
        u = ease((t - 6.6) / 2.4)
        w = math.exp(lerp(math.log(2800), math.log(3300), u) + math.log(5.5) * math.sin(math.pi * u))
        return (lerp(C_STR[0], C_FUJ[0], u), lerp(C_STR[1], C_FUJ[1], u), w)
    if t < 11.6:
        u = (t - 9.0) / 2.6; return (C_FUJ[0], C_FUJ[1], lerp(3300, 2900, u))
    if t < 13.0:
        return zoomto(C_FUJ, 2900, C_HERO, 230, ease((t - 11.6) / 1.4))
    if t < 15.4:
        u = (t - 13.0) / 2.4; return (C_HERO[0], C_HERO[1], lerp(230, 205, u))
    cx, cy, w = zoomto(C_HERO, 205, C_FUJW, 5200, ease((t - 15.4) / 1.4))
    return (cx, cy, w * (1 + 0.03 * ss(16.8, DUR, t)))
def w2o(cam, x, y):
    cx, cy, ww = cam; k = W / ww; return ((x - cx + ww / 2) * k, (y - cy + ww * H / W / 2) * k)

CY = (0, 0.898, 1.0); AMB = (1, 0.72, 0.16); RED = (1, 0.3, 0.25); WHITE = (1, 1, 1)
CCOL = {'VLCC': (1, 0.32, 0.22), 'SUEZMAX': (1, 0.6, 0.15), 'AFRAMAX': (1, 0.88, 0.25), 'PRODUCT': (0.2, 0.85, 1.0), None: (0.75, 0.8, 0.85)}
MONO = 'DejaVu Sans Mono'; SANS = 'Inter'
def txt(c, s, x, y, size, col=WHITE, a=1, font=SANS, bold=True, anchor='l', shadow=True):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); e = c.text_extents(s)
    if anchor == 'c': x -= e[4] / 2
    elif anchor == 'r': x -= e[4]
    if shadow:
        c.set_source_rgba(0, 0, 0, 0.65 * a)
        for dx, dy in ((2, 2), (0, 2), (2, 0)): c.move_to(x + dx, y + dy); c.show_text(s)
    c.set_source_rgba(*col, a); c.move_to(x, y); c.show_text(s); c.new_path(); return e[4]
def panel(c, x, y, w, h, a=1, alpha=0.62):
    c.set_source_rgba(0.02, 0.05, 0.08, alpha * a); c.rectangle(x, y, w, h); c.fill()
    c.set_source_rgba(*CY, 0.9 * a); c.set_line_width(2)
    c.move_to(x, y + 18); c.line_to(x, y); c.line_to(x + 18, y); c.stroke()
    c.move_to(x + w - 18, y + h); c.line_to(x + w, y + h); c.line_to(x + w, y + h - 18); c.stroke()

def hud(c, t, cam):
    cx, cy, ww = cam
    lon = LON0 + cx / K; lat = LAT0 - cy / KY
    a = ss(0.0, 0.4, t) * (1 - ss(17.8, 18.4, t))
    panel(c, 40, 36, 530, 92, a)
    txt(c, 'ASTRA 6.3', 62, 76, 30, CY, a, MONO)
    txt(c, 'ORBITAL ANALYSIS · LIVE', 252, 76, 20, WHITE, 0.8 * a, MONO, False)
    txt(c, f'{lat:.4f}°N  {lon:.4f}°E', 62, 110, 22, WHITE, 0.9 * a, MONO, False)
    txt(c, f'FOV {ww * 10 / 1000:6.2f} km', W - 50, 76, 22, WHITE, 0.85 * a, MONO, False, 'r')
    txt(c, 'SRC  ESA SENTINEL-2 · DEC 13', W - 50, 108, 18, WHITE, 0.55 * a, MONO, False, 'r')
    c.set_source_rgba(*CY, 0.35 * a); c.set_line_width(2)
    for (x, y, dx, dy) in ((30, 30, 1, 1), (W - 30, 30, -1, 1), (30, H - 30, 1, -1), (W - 30, H - 30, -1, -1)):
        c.move_to(x, y + dy * 40); c.line_to(x, y); c.line_to(x + dx * 40, y); c.stroke()
    if 3.4 < t < 16.0:
        fov = ww * 10
        m = 100 if fov < 1500 else 1000 if fov < 8000 else 5000 if fov < 60000 else 50000
        px = m / (ww * 10) * W
        y = H - 58; x = W - 60 - px
        c.set_source_rgba(1, 1, 1, 0.85 * a); c.set_line_width(3)
        c.move_to(x, y); c.line_to(x + px, y); c.stroke()
        for xx in (x, x + px): c.move_to(xx, y - 8); c.line_to(xx, y + 8); c.stroke()
        txt(c, (f'{m // 1000} km' if m >= 1000 else f'{m} m'), x + px / 2, y - 16, 20, WHITE, 0.85 * a, MONO, False, 'c')

def marks(c, cam, ships, t0, t1, t, fade, sx_mode=True):
    """Reveal ship markers as the scan line passes; return count revealed."""
    sx = lerp(-60, W + 60, ss(t0, t1, t)); n = 0
    for s in ships:
        x, y = w2o(cam, s['wx'], s['wy'])
        if x < -20 or x > W + 20 or y < -20 or y > H + 20: continue
        if x > sx: continue
        n += 1
        age = t - (t0 + (x + 60) / (W + 120) * (t1 - t0))
        g = ss(0, 0.25, age) * fade
        if g <= 0: continue
        col = CCOL[s['cls']]; r = 9 if s['cls'] else 5
        rr = r * (2 - g)
        c.set_source_rgba(*col, 0.95 * g if s['cls'] else 0.6 * g); c.set_line_width(2.2 if s['cls'] else 1.5)
        c.new_sub_path(); c.arc(x, y, rr, 0, 2 * math.pi); c.stroke()
    return sx, n

def scanline(c, sx):
    g = cairo.LinearGradient(sx - 160, 0, sx, 0); g.add_color_stop_rgba(0, *CY, 0); g.add_color_stop_rgba(1, *CY, 0.25)
    c.set_source(g); c.rectangle(sx - 160, 0, 160, H); c.fill()
    c.set_source_rgba(*CY, 0.95); c.set_line_width(3); c.move_to(sx, 0); c.line_to(sx, H); c.stroke()

def overlay(t, cam, bg):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    hud(c, t, cam)
    a = ss(0.3, 0.8, t) * (1 - ss(2.9, 3.4, t))
    if a > 0:
        txt(c, 'STRAIT OF HORMUZ', W / 2, H - 190, 84, WHITE, a, SANS, True, 'c')
        txt(c, "one fifth of the world's oil passes through here", W / 2, H - 136, 34, WHITE, 0.85 * a, SANS, False, 'c')
    # --- inside the strait
    if 3.4 <= t < 7.2:
        fade = 1 - ss(6.6, 7.1, t)
        sx, n = marks(c, cam, STR, 3.6, 5.8, t, fade)
        if 3.6 < t < 5.9: scanline(c, sx)
        A = ss(3.6, 3.9, t) * fade
        if A > 0:
            panel(c, 40, H - 190, 600, 140, A)
            txt(c, 'INSIDE THE STRAIT · off Bandar Abbas', 64, H - 148, 22, WHITE, 0.8 * A, MONO, False)
            txt(c, f'{int(len(STR) * ss(3.6, 5.8, t))}', 64, H - 86, 60, CY, A, MONO)
            txt(c, 'vessels at anchor', 230, H - 94, 22, WHITE, 0.6 * A, MONO, False)
    # --- outside: Fujairah
    if 9.0 <= t < 12.2:
        fade = 1 - ss(11.6, 12.1, t)
        sx, n = marks(c, cam, FUJ, 9.2, 11.4, t, fade)
        if 9.2 < t < 11.5: scanline(c, sx)
        A = ss(9.2, 9.5, t) * fade
        if A > 0:
            panel(c, 40, H - 190, 600, 140, A)
            txt(c, 'WAITING OUTSIDE · Fujairah anchorage', 64, H - 148, 22, WHITE, 0.8 * A, MONO, False)
            txt(c, f'{int(len(FUJ) * ss(9.2, 11.4, t))}', 64, H - 86, 60, CY, A, MONO)
            txt(c, 'vessels at anchor', 230, H - 94, 22, WHITE, 0.6 * A, MONO, False)
    # --- hero tanker
    if 12.6 < t < 16.0:
        A = ss(12.9, 13.3, t) * (1 - ss(15.4, 15.8, t))
        hx, hy = w2o(cam, HERO['wx'], HERO['wy']); k = W / cam[2]
        Lp = (HERO['len'] / 10) * k; Wp = 60 / 10 * k
        if A > 0:
            # bracket box around the hull (ship is roughly north-south)
            bw, bh = Wp * 1.9 + 30, Lp * 1.15 + 30
            c.set_source_rgba(*CY, A); c.set_line_width(3)
            x0, y0 = hx - bw / 2, hy - bh / 2; q = 26
            for (x, y, dx, dy) in ((x0, y0, 1, 1), (x0 + bw, y0, -1, 1), (x0, y0 + bh, 1, -1), (x0 + bw, y0 + bh, -1, -1)):
                c.move_to(x, y + dy * q); c.line_to(x, y); c.line_to(x + dx * q, y); c.stroke()
            px = hx + bw / 2 + 60; py = hy - bh / 2 + 10
            panel(c, px, py, 560, 104, A)
            txt(c, 'TARGET #214 · CRUDE TANKER', px + 22, py + 44, 28, CY, A, MONO)
            txt(c, 'AT ANCHOR · no wake · 0 kn', px + 22, py + 84, 22, WHITE, 0.85 * A, MONO, False)
        B = ss(13.6, 14.0, t) * (1 - ss(15.4, 15.8, t))
        if B > 0:
            # length dimension line on the left
            lx = hx - Wp * 1.6 - 30
            c.set_source_rgba(*AMB, B); c.set_line_width(3)
            c.move_to(lx, hy - Lp / 2); c.line_to(lx, hy + Lp / 2); c.stroke()
            for yy in (hy - Lp / 2, hy + Lp / 2): c.move_to(lx - 12, yy); c.line_to(lx + 12, yy); c.stroke()
            txt(c, f'LOA {HERO["len"]:.0f} m', lx - 24, hy + 8, 26, AMB, B, MONO, True, 'r')
            by = hy + Lp / 2 + 36
            c.move_to(hx - Wp / 2, by); c.line_to(hx + Wp / 2, by); c.stroke()
            txt(c, 'BEAM 60 m', hx, by + 36, 24, AMB, B, MONO, True, 'c')
        D = ss(14.3, 14.7, t) * (1 - ss(15.4, 15.8, t))
        if D > 0:
            px = hx + Wp * 1.9 / 2 + 75; py = hy + 30
            panel(c, px, py, 560, 150, D)
            txt(c, 'CLASS', px + 22, py + 42, 22, WHITE, 0.7 * D, MONO, False)
            txt(c, 'VLCC', px + 22, py + 104, 60, CCOL['VLCC'], D, MONO)
            txt(c, '≈ 2.0M bbl', px + 230, py + 100, 36, WHITE, 0.9 * D, MONO)
    # --- all classes + totals
    if t >= 16.0:
        F = ss(16.2, 16.6, t) * (1 - ss(18.0, 18.5, t))
        if F > 0:
            for s in SH:
                x, y = w2o(cam, s['wx'], s['wy'])
                if x < -20 or x > W + 20 or y < -20 or y > H + 20: continue
                col = CCOL[s['cls']]
                c.set_source_rgba(*col, (0.95 if s['cls'] else 0.5) * F)
                c.new_sub_path(); c.arc(x, y, 7 if s['cls'] else 4, 0, 2 * math.pi)
                if s['cls']: c.set_line_width(2.4); c.stroke()
                else: c.fill()
            panel(c, 40, H - 330, 600, 290, F, 0.85)
            txt(c, 'TANKER-SIZE HULLS DETECTED', 64, H - 290, 22, WHITE, 0.8 * F, MONO, False)
            yy = H - 246
            for cl, lab in (('VLCC', '≥300 m · 2.0M bbl'), ('SUEZMAX', '250–300 m · 1.0M'), ('AFRAMAX', '200–250 m · 0.7M'), ('PRODUCT', '120–200 m · 0.3M')):
                c.set_source_rgba(*CCOL[cl], F); c.new_sub_path(); c.arc(76, yy - 8, 8, 0, 2 * math.pi); c.set_line_width(3); c.stroke()
                txt(c, f'{cl:<8}', 100, yy, 26, CCOL[cl], F, MONO)
                txt(c, f'{CNT[cl]:>4}', 330, yy, 26, WHITE, F, MONO, True, 'r')
                txt(c, lab, 350, yy, 18, WHITE, 0.6 * F, MONO, False)
                yy += 46
            txt(c, f'CAPACITY  {CAPT * ss(16.4, 17.4, t):6.1f}M bbl', 64, H - 64, 30, CY, F, MONO)
    # --- final card
    if t >= 18.2:
        a = ss(18.2, 18.7, t)
        txt(c, 'ASTRA 6.3 · HORMUZ READ', W / 2, 190, 40, CY, a, MONO, True, 'c')
        b1 = ss(18.5, 18.9, t); b2 = ss(18.9, 19.3, t); b3 = ss(19.4, 19.8, t)
        panel(c, W / 2 - 760, 240, 470, 220, b1, 0.8)
        txt(c, 'VESSELS WAITING', W / 2 - 730, 290, 22, WHITE, 0.8 * b1, MONO, False)
        txt(c, f'{len(SH)}', W / 2 - 730, 400, 96, WHITE, b1, MONO)
        panel(c, W / 2 - 235, 240, 470, 220, b2, 0.8)
        txt(c, 'TANKER CAPACITY IDLE', W / 2 - 205, 290, 22, WHITE, 0.8 * b2, MONO, False)
        txt(c, f'{CAPT:.0f}M', W / 2 - 205, 400, 96, CY, b2, MONO)
        txt(c, 'bbl', W / 2 + 120, 400, 34, CY, b2, MONO)
        panel(c, W / 2 + 290, 240, 470, 220, b3, 0.8)
        txt(c, 'BRENT · DEC 18 CLOSE', W / 2 + 320, 290, 22, WHITE, 0.8 * b3, MONO, False)
        txt(c, '$90.01', W / 2 + 320, 400, 96, AMB, b3, MONO)
        b4 = ss(20.0, 20.4, t)
        txt(c, f'≈ {CAPT / 20:.0f} days of normal Hormuz flow, sitting still', W / 2, 560, 40, WHITE, b4, MONO, True, 'c')
        txt(c, 'Imagery: contains modified Copernicus Sentinel data', W / 2, H - 32, 16, WHITE, 0.45 * b4, MONO, False, 'c')
    surf.flush()
    o = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    a = o[..., 3:4].astype(np.uint16)
    return (bg.astype(np.uint16) * (255 - a) // 255 + o[..., :3]).astype(np.uint8)

def frame(t):
    cam = camera(t); bg = base(cam)
    if t >= 18.0:
        a = ss(18.0, 18.6, t)
        sm = cv2.GaussianBlur(cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 3)
        dark = (cv2.resize(sm, (W, H)).astype(np.float32) * 0.35).astype(np.uint8)
        bg = cv2.addWeighted(bg, 1 - a, dark, a, 0)
    return overlay(t, cam, bg)

if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        for t in map(float, sys.argv[2:]): cv2.imwrite(f'/tmp/hz_{t:05.2f}.jpg', frame(t))
    else:
        i0, i1 = int(sys.argv[2]), int(sys.argv[3])
        import subprocess
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(i0, i1): p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); p.wait()
