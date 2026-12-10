# -*- coding: utf-8 -*-
"""生成小程序静态图形资源（纯 Python 标准库，无第三方依赖）

输出：
  static/img/food-*.png   分类插画（盘装/碗装）
  static/img/banner-*.png 首页轮播
  static/img/avatar.png   头像占位
  static/tabbar/*.png     tabBar 图标
"""
import os
import math
import zlib
import struct

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE, 'static', 'img')
TAB_DIR = os.path.join(BASE, 'static', 'tabbar')
SS = 2  # 超采样倍数


# ---------------- PNG 编码 ----------------
def save_png(path, w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for px in row:
            raw.extend(px)

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


# ---------------- 几何 ----------------
def sdf_rect(x, y, cx, cy, hw, hh, r=0.0):
    dx = abs(x - cx) - (hw - r)
    dy = abs(y - cy) - (hh - r)
    ax, ay = max(dx, 0.0), max(dy, 0.0)
    return math.hypot(ax, ay) - r + min(max(dx, dy), 0.0)


def sdf_ellipse(x, y, cx, cy, rx, ry):
    return math.hypot((x - cx) / rx, (y - cy) / ry) - 1.0


def sdf_circle(x, y, cx, cy, r):
    return math.hypot(x - cx, y - cy) - r


def line_sdf(x, y, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    t = ((x - x1) * dx + (y - y1) * dy) / max(dx * dx + dy * dy, 1e-6)
    t = max(0.0, min(1.0, t))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def hex2rgb(s):
    s = s.lstrip('#')
    return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


# ---------------- 渲染 ----------------
def render(path, w, h, layers):
    W, H = w * SS, h * SS
    n = W * H
    R = [0.0] * n
    G = [0.0] * n
    B = [0.0] * n
    A = [0.0] * n

    for box, fn in layers:
        x0, y0, x1, y1 = box
        px0 = max(0, int(x0 * SS)); px1 = min(W, int(math.ceil(x1 * SS)))
        py0 = max(0, int(y0 * SS)); py1 = min(H, int(math.ceil(y1 * SS)))
        for py in range(py0, py1):
            yy = (py + 0.5) / SS
            base = py * W
            for px in range(px0, px1):
                c = fn((px + 0.5) / SS, yy)
                if c is None:
                    continue
                a = c[3]
                if a <= 0.002:
                    continue
                i = base + px
                da = A[i]
                oa = a + da * (1.0 - a)
                if oa <= 0.0005:
                    continue
                w1 = a / oa
                w2 = da * (1.0 - a) / oa
                R[i] = c[0] * w1 + R[i] * w2
                G[i] = c[1] * w1 + G[i] * w2
                B[i] = c[2] * w1 + B[i] * w2
                A[i] = oa

    out = []
    k = SS * SS
    for y in range(h):
        row = []
        for x in range(w):
            r = g = b = a = 0.0
            for sy in range(SS):
                base = (y * SS + sy) * W + x * SS
                for sx in range(SS):
                    i = base + sx
                    ai = A[i]
                    r += R[i] * ai
                    g += G[i] * ai
                    b += B[i] * ai
                    a += ai
            if a <= 1e-6:
                row.append((0, 0, 0, 0))
            else:
                def cl(v):
                    return max(0, min(255, int(round(v))))
                row.append((cl(r / a * 255), cl(g / a * 255), cl(b / a * 255), cl(a / k * 255)))
        out.append(row)
    save_png(path, w, h, out)


def grad_bg(w, h, c1, c2):
    a, b = hex2rgb(c1), hex2rgb(c2)

    def fn(x, y):
        col = lerp(a, b, y / h)
        return (col[0], col[1], col[2], 1.0)
    return ((0, 0, w, h), fn)


# ---------------- 分类插画 ----------------
PALETTES = {
    'meat':      dict(bg=('#FFF2E9', '#FFD8C2'), food='#B4562F', food2='#D98A5B', garnish='#E9C46A', bowl=False),
    'veg':       dict(bg=('#EFF9EC', '#D2EFC5'), food='#4E9A51', food2='#82C47A', garnish='#E4572E', bowl=False),
    'fish':      dict(bg=('#EAF4FB', '#CDE5F4'), food='#5B8FA8', food2='#93BACD', garnish='#F2B84B', bowl=False),
    'soup':      dict(bg=('#FFF8E5', '#FFE8B5'), food='#E0A63A', food2='#F3CE7C', garnish='#6BAE5A', bowl=True),
    'staple':    dict(bg=('#FBF4E8', '#EEDFC4'), food='#E3C08A', food2='#C99B5C', garnish='#7EA85B', bowl=True),
    'breakfast': dict(bg=('#FFF4EA', '#FFDDC0'), food='#F0C05A', food2='#FFE29A', garnish='#E2603C', bowl=False),
    'dessert':   dict(bg=('#FFF1F5', '#FFD5E1'), food='#E8698D', food2='#FFA9BF', garnish='#FFF2F6', bowl=False),
}

BLOBS = [(-52, 10, 40), (16, -14, 44), (58, 16, 34), (-16, 30, 36), (30, 32, 28)]
DOTS = [(-70, -12, 6), (74, -6, 5), (-30, -34, 4), (52, 38, 5), (-58, 36, 4)]


def draw_food(kind, name, w=300, h=300):
    p = PALETTES[kind]
    layers = [grad_bg(w, h, p['bg'][0], p['bg'][1])]

    def decor(x, y):
        if sdf_circle(x, y, 252, 56, 86) <= 0:
            return (1.0, 1.0, 1.0, 0.40)
        if sdf_circle(x, y, 40, 250, 62) <= 0:
            return (1.0, 1.0, 1.0, 0.20)
        return None
    layers.append(((140, 0, 300, 300), decor))

    f1, f2 = hex2rgb(p['food']), hex2rgb(p['food2'])
    ga = hex2rgb(p['garnish'])

    if p['bowl']:
        cx, rim_y, bottom = 150, 118, 236
        rx, ry = 96, 22

        def bowl(x, y):
            if rim_y <= y <= bottom:
                bw = 96 * math.sqrt(max(0.0, 1 - ((y - rim_y) / (bottom - rim_y)) ** 2))
                if abs(x - cx) <= max(bw, 1.2):
                    return (1.0, 1.0, 1.0, 0.96)
            return None
        layers.append(((cx - 100, rim_y - 4, cx + 100, bottom + 4), bowl))

        def liquid(x, y):
            if sdf_ellipse(x, y, cx, rim_y + 4, rx - 13, ry - 7) <= 0:
                col = lerp(f2, f1, min(1.0, max(0.0, (y - rim_y) / 40.0)))
                return (col[0], col[1], col[2], 1.0)
            return None
        layers.append(((cx - 90, rim_y - 10, cx + 90, rim_y + 30), liquid))

        def tops(x, y):
            for (dx, dy, r) in [(-40, 2, 13), (10, -2, 15), (48, 4, 10), (-8, 8, 9)]:
                if sdf_circle(x, y, cx + dx, rim_y + dy, r) <= 0:
                    return (ga[0], ga[1], ga[2], 0.95)
            return None
        layers.append(((cx - 70, rim_y - 16, cx + 70, rim_y + 24), tops))

        def rim(x, y):
            d = sdf_ellipse(x, y, cx, rim_y, rx, ry)
            if -0.075 <= d <= 0:
                return (1.0, 1.0, 1.0, 1.0)
            return None
        layers.append(((cx - 100, rim_y - 26, cx + 100, rim_y + 26), rim))

        def sticks(x, y):
            if line_sdf(x, y, 196, 62, 248, 106) <= 4.5:
                return (0.86, 0.66, 0.42, 1.0)
            if line_sdf(x, y, 210, 54, 256, 94) <= 4.5:
                return (0.90, 0.72, 0.48, 1.0)
            return None
        layers.append(((190, 45, 262, 112), sticks))

        def steam(x, y):
            for (sx, sy) in [(112, 66), (150, 52), (188, 64)]:
                if line_sdf(x, y, sx, sy + 30, sx - 6, sy) <= 2.6:
                    return (1.0, 1.0, 1.0, 0.50)
            return None
        layers.append(((95, 44, 205, 100), steam))
    else:
        cx, cy = 150, 168
        prx, pry = 104, 76

        def shadow(x, y):
            if sdf_ellipse(x, y, cx, cy + 12, prx + 2, pry + 2) <= 0:
                return (0.35, 0.28, 0.22, 0.10)
            return None
        layers.append(((30, 70, 270, 275), shadow))

        def plate(x, y):
            if sdf_ellipse(x, y, cx, cy, prx, pry) <= 0:
                if sdf_ellipse(x, y, cx, cy, prx - 17, pry - 13) > 0:
                    return (0.93, 0.94, 0.95, 1.0)
                return (1.0, 1.0, 1.0, 1.0)
            return None
        layers.append(((30, 70, 270, 270), plate))

        def food(x, y):
            for (dx, dy, r) in BLOBS:
                if sdf_circle(x, y, cx + dx, cy + dy - 6, r) <= 0:
                    t = 0.5 + 0.5 * math.sin((dx + dy) / 26.0)
                    col = lerp(f1, f2, t)
                    return (col[0], col[1], col[2], 1.0)
            return None
        layers.append(((30, 60, 270, 235), food))

        def dots(x, y):
            for (dx, dy, r) in DOTS:
                if sdf_circle(x, y, cx + dx, cy + dy - 6, r) <= 0:
                    return (ga[0], ga[1], ga[2], 0.95)
            return None
        layers.append(((30, 80, 270, 245), dots))

    render(os.path.join(IMG_DIR, name + '.png'), w, h, layers)


# ---------------- banner ----------------
def draw_banner(name, c1, c2, accent, seed):
    w, h = 750, 340
    a, b = hex2rgb(c1), hex2rgb(c2)
    acc = hex2rgb(accent)

    def back(x, y):
        col = lerp(lerp(a, b, x / w), (1, 1, 1), 0.05 * math.sin(y / 70.0 + seed))
        return (col[0], col[1], col[2], 1.0)
    layers = [((0, 0, w, h), back)]

    def blobs(x, y):
        if sdf_circle(x, y, 610 + seed * 10, 70, 150) <= 0:
            return (1.0, 1.0, 1.0, 0.13)
        if sdf_circle(x, y, 700, 310, 120) <= 0:
            return (1.0, 1.0, 1.0, 0.10)
        if sdf_circle(x, y, 340, 310, 90) <= 0:
            return (acc[0], acc[1], acc[2], 0.16)
        return None
    layers.append(((0, 0, w, h), blobs))

    def plate(x, y):
        if sdf_ellipse(x, y, 600, 180, 96, 70) <= 0:
            if sdf_ellipse(x, y, 600, 180, 78, 56) > 0:
                return (1.0, 1.0, 1.0, 0.26)
            return (1.0, 1.0, 1.0, 0.14)
        return None
    layers.append(((490, 100, 710, 260), plate))

    def mound(x, y):
        for (dx, dy, r) in [(-28, 4, 34), (16, -8, 36), (44, 10, 26), (-4, 20, 28)]:
            if sdf_circle(x, y, 600 + dx, 178 + dy, r) <= 0:
                return (1.0, 1.0, 1.0, 0.34)
        return None
    layers.append(((520, 140, 680, 240), mound))

    render(os.path.join(IMG_DIR, name + '.png'), w, h, layers)


# ---------------- tabBar 图标 ----------------
def draw_tab(fname, color):
    s = 81
    name = fname.replace('-active', '')
    col = hex2rgb(color)

    def f(x, y):
        c = (col[0], col[1], col[2], 1.0)
        if name == 'home':
            inside = False
            if 14 < y <= 40 and abs(x - 40.5) <= (y - 12) / 28.0 * 23:
                inside = True
            elif 36 <= y <= 68 and abs(x - 40.5) <= 21:
                inside = True
            if inside and 50 <= y <= 68 and abs(x - 40.5) <= 6.5:
                inside = False
            return c if inside else None

        if name == 'order':
            # 小票：圆角外框 + 三条横线（线是挖空）
            inside = sdf_rect(x, y, 40.5, 41, 16.5, 25, 4) <= 0
            if inside:
                for ly in (30, 41, 52):
                    if abs(y - ly) <= 2.6 and abs(x - 40.5) <= 10:
                        return None
                return c
            return None

        if name == 'bowl':
            if sdf_ellipse(x, y, 40.5, 36, 27, 7) <= 0:
                return c
            if 36 <= y <= 66:
                bw = 27 * math.sqrt(max(0.0, 1 - ((y - 36) / 30.0) ** 2))
                if abs(x - 40.5) <= max(bw, 1.2):
                    return c
            return None

        if sdf_circle(x, y, 40.5, 28, 13) <= 0:
            return c
        if sdf_circle(x, y, 40.5, 76, 26) <= 0 and y <= 66:
            return c
        return None

    render(os.path.join(TAB_DIR, fname + '.png'), s, s, [((0, 0, s, s), f)])


def draw_avatar():
    w = h = 160
    a, b = hex2rgb('#19A38C'), hex2rgb('#0B7C6E')

    def back(x, y):
        col = lerp(a, b, y / h)
        return (col[0], col[1], col[2], 1.0)

    def glyph(x, y):
        if sdf_circle(x, y, 80, 62, 26) <= 0:
            return (1.0, 1.0, 1.0, 0.95)
        if sdf_circle(x, y, 80, 150, 50) <= 0 and y <= 132:
            return (1.0, 1.0, 1.0, 0.95)
        return None

    render(os.path.join(IMG_DIR, 'avatar.png'), w, h, [((0, 0, w, h), back), ((0, 0, w, h), glyph)])


def main():
    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    for kind in PALETTES:
        draw_food(kind, 'food-' + kind)
        print('ok food-' + kind)

    draw_banner('banner-cook-1', '#0B7C6E', '#19A38C', '#FFC46B', 0)
    draw_banner('banner-cook-2', '#7A4A2B', '#C4763C', '#FFE0A3', 2)
    print('ok banner')

    for nm in ('home', 'bowl', 'order', 'mine'):
        draw_tab(nm, '#9C9189')
        draw_tab(nm + '-active', '#E2603A')
        print('ok tab', nm)

    draw_avatar()
    print('ok avatar')


if __name__ == '__main__':
    main()
