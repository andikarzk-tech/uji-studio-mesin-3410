"""Latar, barang, dan tulisan. Digambar mesin sendiri dan ikut gaya karakter, jadi tidak butuh kunci gambar AI."""
import math
import random

import cairocffi as cairo

from figur import INK, WHITE, Lapis, garis, poli, rgb, rrect

W, H, LANTAI = 1080, 1920, 1400
KREM = (.965, .945, .894)
HURUF = {'mini': 'Lilita One', 'datar': 'Poppins ExtraBold', 'kertas': 'Paytone One', 'coret': 'Patrick Hand'}
TEMPAT = {
    'kamar': ('bedroom', 'kamar', 'bed', 'tidur', 'kos'), 'dapur': ('kitchen', 'dapur', 'cook', 'masak', 'restaurant', 'warung', 'makan'),
    'kantor': ('office', 'kantor', 'work', 'kerja', 'meeting', 'desk'), 'sekolah': ('school', 'sekolah', 'class', 'kelas', 'campus', 'kampus', 'library'),
    'toko': ('shop', 'store', 'toko', 'mall', 'market', 'pasar', 'minimarket', 'supermarket'),
    'taman': ('park', 'taman', 'garden', 'kebun', 'beach', 'pantai', 'forest', 'field'),
    'jalan': ('street', 'jalan', 'road', 'city', 'kota', 'bus', 'station', 'traffic', 'outdoor'), 'tamu': ()}
MALAM = ('night', 'malam', 'midnight', 'late', 'dark', 'gelap')


def pilih_tempat(teks):
    t = str(teks or '').lower()
    return next((k for k, v in TEMPAT.items() if any(a in t for a in v)), 'tamu'), any(a in t for a in MALAM)


def campur(a, b, k):
    return tuple(x * (1 - k) + y * k for x, y in zip(a, b))


class Pena:
    """Pembantu gambar: warna otomatis disesuaikan dengan gaya dan siang atau malam."""

    def __init__(self, ctx, gaya, malam):
        self.g, self.malam, self.ctx = gaya, malam, ctx
        self.L = Lapis(ctx, {'coret': 3.5}.get(gaya, 0), gaya == 'kertas')
        self.L.putih = 7

    def w(self, h):
        c = rgb(h) if isinstance(h, str) else h
        c = {'mini': campur(c, WHITE, .22), 'datar': c, 'kertas': campur(c, WHITE, .06), 'coret': campur(c, KREM, .72)}[self.g]
        return campur(c, (.11, .13, .32), .5) if self.malam else c

    def kotak(self, x, y, w, h, c, r=0, tepi=True):
        r = min(r if self.g != 'mini' else r * 1.7 + 6, w / 2, h / 2)
        self.L.isi((lambda k: rrect(k, x, y, w, h, r)) if r else (lambda k: k.rectangle(x, y, w, h)), self.w(c), tepi)

    def bulat(self, x, y, a, b, c, tepi=True):
        self.L.bulat(x, y, a, b, self.w(c), tepi)

    def tali(self, x0, y0, x1, y1, t, c, lx=0, ly=0):
        self.L.tali(garis(x0, y0, x1, y1, lx, ly), self.w(c), t)

    def poli(self, c, *t):
        self.L.isi(poli(*t), self.w(c))

    def dasar(self, atas, bawah, y=1240, plin=None):
        c = self.ctx
        c.set_source_rgb(*self.w(atas)); c.paint()
        c.rectangle(-20, y, W + 40, H - y + 20); c.set_source_rgb(*self.w(bawah)); c.fill()
        if plin:
            c.rectangle(-20, y - 26, W + 40, 26); c.set_source_rgb(*self.w(plin)); c.fill()
        if self.g == 'coret':
            c.set_source_rgb(*(INK if not self.malam else (.05, .05, .12))); c.set_line_width(4); c.move_to(-20, y); c.curve_to(300, y - 6, 700, y + 7, W + 20, y - 2); c.stroke()


def jendela(p, x, y, w=250, h=310):
    p.kotak(x, y, w, h, '#ffffff', 10)
    p.kotak(x + 16, y + 16, w - 32, h - 32, '#85b7eb' if not p.malam else '#26215c', 6, False)
    if p.malam:
        p.L.bulat(x + w * .68, y + h * .3, 26, 26, (.98, .93, .72), False)
    else:
        p.bulat(x + w * .35, y + h * .62, 46, 22, '#ffffff', False); p.bulat(x + w * .55, y + h * .56, 40, 26, '#ffffff', False)
    p.kotak(x + w / 2 - 6, y + 10, 12, h - 20, '#ffffff', 0, False); p.kotak(x + 10, y + h / 2 - 6, w - 20, 12, '#ffffff', 0, False)


def pot(p, x, y, s=1):
    for a, b in ((-60, -150), (0, -200), (60, -150), (-30, -110), (34, -112)):
        p.bulat(x + a * s, y + (b - 60) * s, 42 * s, 62 * s, '#639922' if a else '#3b6d11')
    p.poli('#d85a30', (x - 58 * s, y - 130 * s), (x + 58 * s, y - 130 * s), (x + 42 * s, y), (x - 42 * s, y))


def pigura(p, x, y, w, h, c):
    p.kotak(x, y, w, h, '#854f0b', 8); p.kotak(x + 14, y + 14, w - 28, h - 28, c, 4, False); p.bulat(x + w / 2, y + h * .6, w * .2, h * .16, '#ffffff', False)


def pohon(p, x, y, s=1, c='#639922'):
    p.kotak(x - 20 * s, y - 190 * s, 40 * s, 190 * s, '#854f0b', 6)
    for a, b, r in ((-70, -230, 90), (70, -230, 90), (0, -310, 110)):
        p.bulat(x + a * s, y + b * s, r * s, r * s, c, p.g == 'coret')


def awan(p, x, y, s=1):
    for a, b, r in ((-60, 0, 44), (0, -24, 60), (64, 0, 46)):
        p.bulat(x + a * s, y + b * s, r * s * 1.1, r * s * .8, '#ffffff', False)


def rak(p, x, y, w, baris, seed, tinggi=150, dagang=False):
    r = random.Random(seed)
    p.kotak(x, y, w, tinggi * baris + 24, '#ba7517', 8)
    for b in range(baris):
        yy = y + 22 + b * tinggi
        p.kotak(x + 18, yy, w - 36, tinggi - 24, '#faeeda', 4, False)
        q = x + 30
        while q < x + w - 74:
            a, h = r.randint(26, 46), r.randint(int(tinggi * .42), int(tinggi * .74))
            c, alas = r.choice(('#d85a30', '#1d9e75', '#378add', '#7f77dd', '#d4537e', '#ef9f27')), yy + tinggi - 24
            if not dagang:
                p.kotak(q, alas - h, a, h, c, 5, False); q += a + r.randint(4, 14)
                continue
            jenis = r.randint(0, 2)
            if jenis == 0:  # botol
                p.kotak(q, alas - 84, 40, 84, c, 10, False); p.kotak(q + 12, alas - 108, 16, 28, c, 3, False); p.kotak(q, alas - 58, 40, 28, '#ffffff', 0, False); q += 54
            elif jenis == 1:  # kaleng
                p.kotak(q, alas - 62, 52, 62, c, 5, False); p.kotak(q, alas - 44, 52, 22, '#ffffff', 0, False); q += 64
            else:  # kardus
                p.kotak(q, alas - 74, 66, 74, c, 3, False); p.bulat(q + 33, alas - 38, 17, 17, '#ffffff', False); q += 78


def latar(ctx, gaya, tempat='tamu', malam=False, seed=1, kasur=True, matahari=True):
    p = Pena(ctx, gaya, malam)
    if tempat == 'tamu':
        p.dasar('#f4c0d1' if gaya == 'mini' else '#9fe1cb', '#d9a066', plin='#ffffff')
        jendela(p, 90, 560); pigura(p, 760, 600, 210, 170, '#85b7eb'); pigura(p, 820, 800, 130, 130, '#ef9f27')
        p.bulat(540, 1420, 520, 90, '#ced7f0'); p.kotak(560, 1010, 480, 170, '#534ab7', 40); p.kotak(520, 1130, 560, 150, '#7f77dd', 34)
        p.kotak(620, 1070, 110, 90, '#efb04a', 18); p.tali(560, 1282, 560, 1306, 20, '#854f0b'); p.tali(1040, 1282, 1040, 1306, 20, '#854f0b'); pot(p, 110, 1300, 1.05)
    elif tempat == 'kamar':
        p.dasar('#cecbf6', '#b98a63', plin='#ffffff'); jendela(p, 700, 560, 270, 300); pigura(p, 120, 610, 170, 210, '#5dcaa5')
        p.bulat(380, 1430, 420, 80, '#f0997b')
        if kasur:
            p.kotak(470, 960, 620, 210, '#854f0b', 26); p.kotak(450, 1120, 660, 170, '#ffffff', 26); p.kotak(620, 1090, 500, 180, '#378add', 34)
            p.kotak(490, 1040, 170, 90, '#ffffff', 34)
        p.kotak(60, 1120, 170, 170, '#ba7517', 12); p.bulat(145, 1200, 11, 11, '#faeeda', False)
        p.tali(145, 1110, 145, 1050, 14, '#5e5e5e'); p.poli('#ef9f27', (100, 1050), (190, 1050), (165, 970), (125, 970))
    elif tempat == 'dapur':
        p.dasar('#faeeda', '#c9b8a4', plin=None)
        for i in range(9):
            for j in range(2):
                p.kotak(i * 124 - 10, 900 + j * 84, 112, 72, '#9fe1cb' if (i + j) % 2 else '#ffffff', 4, False)
        for x in (60, 330, 760):
            p.kotak(x, 560, 250, 230, '#1d9e75', 10); p.bulat(x + 215, 740, 11, 11, '#faeeda', False)
        p.kotak(-20, 1066, 1120, 40, '#ffffff', 0); p.kotak(-20, 1106, 1120, 190, '#0f6e56', 0)
        for x in (40, 300, 780):
            p.kotak(x, 1130, 220, 150, '#1d9e75', 8); p.kotak(x + 80, 1148, 60, 12, '#faeeda', 5, False)
        p.kotak(550, 1106, 210, 190, '#878787', 8); p.kotak(576, 1160, 158, 100, '#444444', 10, False); p.kotak(600, 1000, 140, 64, '#d85a30', 14); p.tali(590, 1016, 748, 1016, 12, '#993c1d')
        p.bulat(170, 1030, 60, 34, '#ef9f27'); p.bulat(150, 1000, 26, 26, '#e24b4a'); p.bulat(200, 1002, 26, 26, '#97c459')
    elif tempat == 'kantor':
        p.dasar('#d5e3f2', '#9aa5b8', plin='#ffffff'); jendela(p, 70, 540, 380, 330); rak(p, 740, 560, 270, 3, seed)
        p.kotak(520, 600, 160, 190, '#ffffff', 8)
        for i in range(4):
            p.kotak(544, 634 + i * 34, 112 - 18 * (i % 2), 12, '#b3b3b3', 4, False)
        p.kotak(560, 1090, 560, 34, '#ba7517', 8); p.kotak(600, 1124, 40, 180, '#854f0b', 4); p.kotak(1010, 1124, 40, 180, '#854f0b', 4); p.kotak(700, 910, 260, 160, '#444444', 12)
        p.kotak(716, 926, 228, 128, '#85b7eb', 6, False); p.kotak(806, 1070, 48, 22, '#5e5e5e', 2); pot(p, 110, 1310, .95)
    elif tempat == 'sekolah':
        p.dasar('#f7e3b5', '#c99763', plin='#ffffff'); p.kotak(140, 560, 800, 380, '#854f0b', 12); p.kotak(162, 582, 756, 336, '#0f6e56', 4, False)
        for i, (x, y, w) in enumerate(((210, 650, 300), (210, 710, 230), (210, 770, 270))):
            p.kotak(x, y, w, 12, '#e1f5ee', 6, False)
        p.bulat(740, 730, 80, 80, '#e1f5ee', False); p.bulat(740, 730, 68, 68, '#0f6e56', False); p.kotak(200, 926, 130, 18, '#ffffff', 4, False)
        for x in (30, 760):
            p.kotak(x, 1120, 290, 34, '#ef9f27', 8); p.tali(x + 34, 1156, x + 24, 1320, 18, '#5e5e5e'); p.tali(x + 256, 1156, x + 266, 1320, 18, '#5e5e5e')
        p.kotak(70, 1070, 110, 48, '#d4537e', 6); p.kotak(86, 1036, 96, 36, '#378add', 6)
    elif tempat == 'toko':
        p.dasar('#fbeaf0', '#cbbfb4', plin='#ed93b1')
        for i in range(8):
            p.kotak(i * 140 - 20, 520, 140, 130, '#e24b4a' if i % 2 else '#ffffff', 0, False); p.bulat(i * 140 + 50, 650, 70, 44, '#e24b4a' if i % 2 else '#ffffff', False)
        rak(p, 50, 740, 420, 3, seed + 3, 180, True); rak(p, 610, 740, 420, 3, seed + 8, 180, True)
    elif tempat == 'taman':
        p.dasar('#a9d6f5', '#8cbf5a', 1200)
        if matahari:
            p.L.bulat(880, 620, 74, 74, p.w('#fac775') if not malam else (.98, .93, .72), gaya == 'coret')
        awan(p, 250, 640, 1.2); awan(p, 610, 760, .9)
        p.bulat(200, 1230, 420, 130, '#7fb04c', False); p.bulat(900, 1240, 420, 110, '#74a644', False); pohon(p, 150, 1260, 1.35); pohon(p, 960, 1230, 1.1, '#3b6d11')
        p.kotak(600, 1090, 300, 28, '#ba7517', 8); p.kotak(600, 1150, 300, 30, '#ba7517', 8); p.tali(630, 1180, 630, 1240, 18, '#5e5e5e'); p.tali(870, 1180, 870, 1240, 18, '#5e5e5e')
        r = random.Random(seed)
        for _ in range(9):
            x, y = r.randint(30, 1050), r.randint(1450, 1800); p.tali(x, y, x, y + 34, 6, '#3b6d11'); p.bulat(x, y, 15, 15, r.choice(('#ffffff', '#ed93b1', '#fac775')))
    else:
        p.dasar('#bfe0f7', '#8b8f98', 1250); awan(p, 240, 600, 1.1); awan(p, 800, 660, 1)
        r = random.Random(seed)
        for x, w, h, c in ((-20, 260, 560, '#d85a30'), (250, 230, 420, '#ef9f27'), (490, 260, 610, '#7f77dd'), (760, 340, 480, '#1d9e75')):
            p.kotak(x, 1230 - h, w, h, c, 4)
            for i in range(int(w // 74)):
                for j in range(int((h - 150) // 96)):
                    p.kotak(x + 26 + i * 74, 1230 - h + 34 + j * 96, 44, 58, '#fac775' if (malam and r.random() < .6) else '#e6f1fb', 4, False)
            p.kotak(x + w / 2 - 34, 1130, 68, 100, '#444444', 6, False)
        p.kotak(-20, 1230, 1120, 74, '#d1d1d1', 0)
        for x in range(0, 1100, 240):
            p.kotak(x + 30, 1660, 140, 20, '#ffffff', 4, False)
        p.tali(980, 1290, 980, 800, 16, '#444444'); p.bulat(980, 790, 34, 34, '#fac775')
    p.L.gambar()
    if gaya == 'kertas':  # serat kertas tipis
        r = random.Random(seed); ctx.set_line_width(1.2)
        for _ in range(420):
            x, y, a = r.random() * W, r.random() * H, r.random() * 6.3
            ctx.set_source_rgba(1, 1, 1, .16) if r.random() < .5 else ctx.set_source_rgba(0, 0, 0, .045)
            ctx.move_to(x, y); ctx.line_to(x + 16 * math.cos(a), y + 16 * math.sin(a)); ctx.stroke()


def barang(L, jenis, x, y, s, t=0.0, coret=False):
    """Barang kecil, titik (x, y) = bagian yang dipegang atau alasnya. s = ukuran dasar."""
    k = lambda h: campur(rgb(h), WHITE, .55) if coret else rgb(h)
    kotak = lambda a, b, w, h, c, r=0, e=True: L.isi(lambda q: rrect(q, x + a * s, y + b * s, w * s, h * s, max(.3, r * s)), k(c), e)
    if jenis == 'phone':
        kotak(-7, -26, 15, 28, '#2c2c2a', 3); kotak(-5, -23, 11, 21, '#85b7eb', 1.5, False)
    elif jenis == 'coffee':
        kotak(-8, -14, 17, 18, '#ffffff', 3); kotak(-8, -7, 17, 7, '#ba7517', .5, False)
        for i in (-2, 4):
            L.tali(garis(x + i * s, y - 18 * s, x + i * s, y - 28 * s, 3 * s * math.sin(t * 3 + i), 0), k('#b3b3b3'), 1.6 * s, False)
    elif jenis == 'wallet':
        kotak(-13, -14, 27, 19, '#854f0b', 3); kotak(5, -8, 11, 7, '#633806', 2, False)
    elif jenis == 'money':
        for i in range(3):
            c = ('#e58a94', '#85b7eb', '#e58a94')[i]
            kotak(-14 + i * 2, -18 - i * 5, 30, 14, c, 1.5); kotak(-10 + i * 2, -14 - i * 5, 13, 6, '#ffffff', 1, False); L.bulat(x + (10 + i * 2) * s, y - (11 + i * 5) * s, 3.4 * s, 3.4 * s, campur(k(c), INK, .3), False)
    elif jenis == 'food':
        L.bulat(x, y - 2 * s, 24 * s, 5 * s, k('#ffffff')); L.isi(lambda q: (q.save(), q.translate(x, y - 4 * s), q.scale(17 * s, 13 * s), q.arc(0, 0, 1, math.pi, 0), q.close_path(), q.restore()), k('#faeeda'))
        L.bulat(x - 7 * s, y - 13 * s, 4 * s, 3 * s, k('#d85a30'), False); L.bulat(x + 6 * s, y - 12 * s, 5 * s, 3 * s, k('#639922'), False)
    elif jenis in ('clock', 'alarm'):
        g = 1.5 * math.sin(t * 40) if jenis == 'alarm' else 0; r = 20 if jenis == 'clock' else 15
        if jenis == 'alarm':
            for i in (-1, 1):
                L.bulat(x + (i * 10 + g) * s, y - 32 * s, 6 * s, 5 * s, k('#e24b4a')); L.tali(garis(x + (i * 7 + g) * s, y - 6 * s, x + (i * 10 + g) * s, y), k('#444444'), 3 * s)
        L.bulat(x + g * s, y - 18 * s, r * s, r * s, k('#e24b4a' if jenis == 'alarm' else '#444444')); L.bulat(x + g * s, y - 18 * s, r * .8 * s, r * .8 * s, WHITE, False)
        for a, l in ((t * 1.5, .6), (t * .3 + 2, .42)):
            L.tali(garis(x + g * s, y - 18 * s, x + (g + r * l * math.sin(a)) * s, y - (18 + r * l * math.cos(a)) * s), INK, 2 * s, False)
    elif jenis == 'laptop':
        kotak(-20, -27, 40, 26, '#5e5e5e', 3); kotak(-17, -24, 34, 20, '#85b7eb', 1, False); kotak(-25, -2, 50, 5, '#878787', 2)


def huruf(ctx, gaya, ukuran):
    n = HURUF[gaya]
    ctx.select_font_face(n.replace(' ExtraBold', ''), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    if gaya == 'datar':
        ctx.select_font_face('Poppins ExtraBold', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(ukuran)


def baris(ctx, teks, lebar):
    out, kini = [], ''
    for k in teks.split():
        if kini and ctx.text_extents(kini + ' ' + k)[2] > lebar:
            out.append(kini); kini = k
        else:
            kini = (kini + ' ' + k).strip()
    out += [kini] if kini else []
    if len(out) == 2:  # bagi rata, supaya tidak ada satu kata sendirian
        k = teks.split()
        calon = [(' '.join(k[:i]), ' '.join(k[i:])) for i in range(1, len(k))]
        out = list(min(calon, key=lambda q: max(ctx.text_extents(z)[2] for z in q)))
    return out


def judul_adegan(ctx, gaya, teks, warna, y=330, muncul=1.0):
    """Judul di atas. Bentuk kotaknya beda tiap gaya."""
    teks = str(teks or '').strip()
    if not teks:
        return
    if gaya != 'coret':
        teks = teks.upper() if gaya in ('kertas', 'datar') else teks[:1].upper() + teks[1:]
    uk = {'mini': 84, 'datar': 68, 'kertas': 74, 'coret': 108}[gaya]
    while True:
        huruf(ctx, gaya, uk); b = baris(ctx, teks, 860)
        if (len(b) <= 2 and max(ctx.text_extents(x)[2] for x in b) <= 880) or uk < 40:
            break
        uk -= 4
    t = uk * 1.12
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(.7 + .3 * muncul, .7 + .3 * muncul)
    for i, x in enumerate(b):
        e = ctx.text_extents(x); w, yy = e[2], (i - (len(b) - 1) / 2) * (t + (26 if gaya in ('kertas', 'datar') else 4))
        x0, yb = -w / 2 - e[0], yy + uk * .35
        if gaya == 'kertas':
            r = random.Random(x); ctx.save(); ctx.rotate((-1) ** i * .018); l, h = w / 2 + 34, t / 2 + 6
            P = [(-l + r.uniform(-7, 7), -h), (l + r.uniform(-7, 7), -h + r.uniform(-5, 5)), (l + r.uniform(-9, 9), h), (-l + r.uniform(-9, 9), h + r.uniform(-5, 5))]
            for d, c in ((8, (0, 0, 0, .16)), (0, (1, 1, 1, 1))):
                ctx.new_path(); [ctx.line_to(a + d, q + yy + d) for a, q in P]; ctx.close_path(); ctx.set_source_rgba(*c); ctx.fill()
            ctx.move_to(x0, yb); ctx.set_source_rgb(*INK); ctx.show_text(x); ctx.restore()
        elif gaya == 'datar':
            ctx.set_source_rgb(*warna); ctx.rectangle(-w / 2 - 30, yy - t / 2 - 8, w + 60, t + 16); ctx.fill()
            ctx.move_to(x0, yb); ctx.set_source_rgb(*(WHITE if sum(warna) < 1.9 else INK)); ctx.show_text(x)
        elif gaya == 'mini':
            ctx.move_to(x0, yb); ctx.text_path(x); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_source_rgb(*WHITE); ctx.set_line_width(26); ctx.stroke_preserve(); ctx.set_source_rgb(*campur(warna, INK, .35)); ctx.fill()
        else:
            ctx.move_to(x0, yb); ctx.text_path(x); ctx.set_source_rgb(*KREM); ctx.set_line_width(16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve(); ctx.set_source_rgb(*INK); ctx.fill()
            if i == len(b) - 1:
                ctx.set_source_rgb(*warna); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.move_to(-w / 2, yy + uk * .56); ctx.curve_to(-w / 6, yy + uk * .46, w / 6, yy + uk * .68, w / 2, yy + uk * .52); ctx.stroke()
    ctx.restore()


def subtitel(ctx, gaya, kata, aktif, warna, y=1500):
    """Teks ucapan. Kata yang sedang diucapkan diberi warna."""
    if not kata:
        return
    uk = {'mini': 76, 'datar': 66, 'kertas': 70, 'coret': 98}[gaya]
    s = ' '.join(kata)
    huruf(ctx, gaya, uk)
    while ctx.text_extents(s)[2] > 900 and uk > 36:
        uk -= 4; huruf(ctx, gaya, uk)
    sp = ctx.text_extents('a a')[4] - ctx.text_extents('aa')[4]
    lebar = [ctx.text_extents(k)[4] for k in kata]; x = (W - sum(lebar) - sp * (len(kata) - 1)) / 2
    for i, (k, l) in enumerate(zip(kata, lebar)):
        ctx.move_to(x, y); ctx.text_path(k); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(*(WHITE if gaya in ('mini', 'kertas') else KREM if gaya == 'coret' else INK)); ctx.set_line_width(20 if gaya != 'datar' else 14); ctx.stroke_preserve()
        dasar = WHITE if gaya == 'datar' else INK
        ctx.set_source_rgb(*((campur(warna, INK, .1) if gaya != 'datar' else (1, .82, .25)) if i == aktif else dasar)); ctx.fill(); x += l + sp


def merek(ctx, gaya, nama, y=150):
    huruf(ctx, gaya, 40 if gaya == 'coret' else 32); e = ctx.text_extents(nama); w = e[2] + 52
    rrect(ctx, W / 2 - w / 2, y - 32, w, 58, 29 if gaya in ('mini', 'coret') else 6); ctx.set_source_rgba(*INK, .72); ctx.fill()
    ctx.move_to(W / 2 - e[2] / 2 - e[0], y + 10); ctx.set_source_rgb(*WHITE); ctx.show_text(nama)
