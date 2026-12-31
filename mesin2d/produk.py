"""Foto produk asli di video iklan. Digambar di atas adegan, jadi sama untuk 2D, 3D, dan klip Google Flow.
Fotonya tidak pernah diubah oleh AI: bentuk, warna, dan labelnya persis seperti yang diunggah."""
import math
import os

import cairocffi as cairo
import numpy as np

from latar import LANTAI, WHITE, huruf, rrect

FOLDER = os.environ.get('PRODUK_DIR') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'produk')
X, LEBAR, TINGGI = 800, 440, 600  # titik tengah dan ruang paling besar


def muat(produk, log=print):
    """[{s, w, h, potong}] dari folder produk. Foto yang rusak dilewati."""
    from PIL import Image
    hasil = []
    for q in ((produk or {}).get('photos') or [])[:3]:
        try:
            g = Image.open(os.path.join(FOLDER, os.path.basename(str(q['file'])))).convert('RGBA'); a = np.asarray(g).astype(np.float32); a[..., :3] *= a[..., 3:] / 255
            b = bytearray(np.ascontiguousarray(a[..., [2, 1, 0, 3]].round().astype(np.uint8)).tobytes())
            hasil.append({'s': cairo.ImageSurface.create_for_data(b, cairo.FORMAT_ARGB32, g.width, g.height), 'w': g.width, 'h': g.height, 'potong': bool(q.get('potong')), '_b': b})
        except Exception as e:
            log('foto produk dilewati:', type(e).__name__)
    return hasil


def pilih(scenes, boleh=True):
    """Tentukan adegan yang menampilkan produk. Aman dipanggil dua kali (saat paket Flow dibuat dan saat dirakit)."""
    ada = [s for s in scenes if str(s.get('other') or '').lower().strip() == 'product']
    if not boleh or not scenes:
        for s in ada:
            s['other'] = 'none'
        return []
    if not ada:  # penulis naskah lupa: pakai paruh kedua cerita
        ada = scenes[len(scenes) // 2:]
    if scenes[-1] not in ada:
        ada.append(scenes[-1])
    ada = [s for s in scenes if any(s is a for a in ada)]
    for i, s in enumerate(ada):
        s['other'], s['sign'] = 'product', ''
        if str(s.get('prop')).lower() in ('food', 'laptop', 'alarm', 'bed', 'clock'):
            s['prop'] = 'none'
        if str(s.get('action')).lower() in ('sleep', 'type', 'fall', 'walk', 'run', 'sit'):
            s['action'] = 'point' if i % 2 == 0 else 'talk'
    if len({str(s.get('setting') or '').replace(' at night', '').strip() for s in scenes}) == 1 and len(ada) < len(scenes):
        for s in ada:  # semua adegan di satu tempat: produknya dikenalkan di toko, supaya gambarnya berganti
            s['setting'] = 'shop' if 'shop' not in str(s.get('setting')) else 'living room'
    return ada


def pasang(scenes, produk, log=print):
    """Bagi foto bergantian ke adegan produk. Dipanggil sebelum adegan disiapkan."""
    foto = muat(produk, log); ada = pilih(scenes, bool(foto)); urut = [id(s) for s in scenes]
    for i, s in enumerate(ada):
        s['_foto'] = foto[i % len(foto)]; k = urut.index(id(s))
        s['_fotobaru'] = k == 0 or scenes[k - 1].get('_foto') is not s['_foto']
    if ada:
        ada[-1]['_harga'] = str((produk or {}).get('price') or '').strip()[:24]


def gambar(ctx, sc, gaya, wr, t, kecil=False):
    """kecil: di klip Google Flow posisi tokohnya tidak pasti, jadi fotonya lebih kecil dan lebih ke tepi."""
    f = sc.get('_foto')
    if not f:
        return
    m = pantul((t - .2) / .4) if sc.get('_fotobaru') else 1
    if m < .02:
        return
    k = min(LEBAR / f['w'], TINGGI / f['h']); w, h = f['w'] * k, f['h'] * k; alas = LANTAI - 46; z = .74 if kecil else 1; ayun = 7 * math.sin(t * 2.2)
    ctx.save(); ctx.translate(X + (70 if kecil else 0), alas); ctx.scale(m * z, m * z)
    r = cairo.RadialGradient(0, -h / 2, 30, 0, -h / 2, 390); r.add_color_stop_rgba(0, 1, 1, 1, .75); r.add_color_stop_rgba(1, 1, 1, 1, 0); ctx.set_source(r); ctx.arc(0, -h / 2, 390, 0, 2 * math.pi); ctx.fill()
    # panggung kecil dengan warna baju tokoh
    for y, c in ((26, tuple(v * .72 for v in wr)), (0, wr)):
        ctx.save(); ctx.translate(0, y); ctx.scale(1, .17); ctx.arc(0, 0, 225, 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgb(*c); ctx.fill()
    ctx.save(); ctx.scale(1, .15); ctx.arc(0, 0, min(200, w * .46), 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgba(0, 0, 0, .28); ctx.fill()
    ctx.translate(0, -14 + min(0, ayun))
    if not f['potong']:  # foto dengan latarnya: dibingkai putih
        ctx.rotate(-.03); rrect(ctx, -w / 2 - 16, -h - 16, w + 32, h + 32, 30); ctx.set_source_rgb(*WHITE); ctx.fill(); rrect(ctx, -w / 2, -h, w, h, 18); ctx.clip()
    ctx.translate(-w / 2, -h); ctx.scale(k, k); ctx.set_source_surface(f['s'], 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST if k < 1 else cairo.FILTER_GOOD); ctx.paint(); ctx.restore()
    if sc.get('_harga'):
        q = pantul((t - .7) / .35)
        if q > .02:
            u = 50; huruf(ctx, gaya, u); e = ctx.text_extents(sc['_harga'])
            while e[2] > 330 and u > 24:
                u -= 3; huruf(ctx, gaya, u); e = ctx.text_extents(sc['_harga'])
            ctx.save(); ctx.translate(X + 40, alas - h * z - 34); ctx.scale(q, q); ctx.rotate(-.05); b = e[2] + 64; rrect(ctx, -b / 2, -46, b, 92, 46); ctx.set_source_rgb(*WHITE); ctx.fill_preserve(); ctx.set_source_rgb(*wr); ctx.set_line_width(7); ctx.stroke()
            ctx.move_to(-e[2] / 2 - e[0], -e[1] - e[3] / 2); ctx.set_source_rgb(.17, .17, .16); ctx.show_text(sc['_harga']); ctx.restore()


def pantul(x, s=1.6):
    x = min(1, max(0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
