"""Mesin video 2D "Figur": naskah -> suara, gerak mulut, kamera, latar, barang, efek, musik -> MP4 1080x1920.
Dipakai oleh daily_cartoon.py. Karakternya diatur lewat blok "character" di channel.json."""
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys

import cairocffi as cairo
import numpy as np

SINI = os.path.dirname(os.path.abspath(__file__))
if SINI not in sys.path:
    sys.path.insert(0, SINI)

import boneka
import produk
from bagian import putar, uraikan
from figur import ACTIONS, EXPRESSIONS, INK, WHITE, garis, karakter, poli, rapikan, rgb
from latar import (H, LANTAI, W, Pena, barang, campur, judul_adegan, latar, merek, pilih_tempat, subtitel)

FPS, SR = 30, 24000
PROPS = ('none', 'alarm', 'phone', 'wallet', 'coffee', 'laptop', 'food', 'money', 'clock', 'bed')
OTHERS = ('none', 'boss', 'friend', 'mom', 'cat', 'product')
FXS = ('none', 'impact', 'speed', 'sparkle', 'rain', 'idea', 'hearts', 'stars', 'fire')
MODEL_DIR = os.environ.get('BHL_MODEL_DIR', 'models')
LUFS = -14.0


def pasang_huruf():
    """Huruf ikut di repo (lisensi OFL). Disalin ke folder huruf pengguna supaya terbaca cairo."""
    tujuan = os.path.join(os.path.expanduser('~'), '.fonts'); os.makedirs(tujuan, exist_ok=True); baru = False
    for f in sorted(os.listdir(os.path.join(SINI, 'huruf'))):
        if f.endswith('.ttf') and not os.path.exists(os.path.join(tujuan, f)):
            shutil.copy(os.path.join(SINI, 'huruf', f), tujuan); baru = True
    if baru and shutil.which('fc-cache'):
        subprocess.run(['fc-cache', '-f', tujuan], check=False)


pasang_huruf()

# ------------------------------------------------------------ suara dan gerak mulut
BENTUK = {  # lebar, tinggi, gigi
    'A': (1.0, 1.0, True), 'E': (1.22, .6, True), 'O': (.66, .95, False), 'U': (.44, .55, False), 'L': (1.0, .62, True),
    'F': (.95, .32, True), 'M': (.8, .0, False), 'rest': (.8, .0, False)}
VIS = dict(a='A', i='E', e='E', y='E', o='O', u='U', w='U', q='U', m='M', b='M', p='M', f='F', v='F', l='L', t='L', d='L', n='L',
           s='E', z='E', c='E', k='E', g='E', j='E', r='O', h='A', x='E')


def waktu_kata(say, a, b):
    kata = str(say).split()
    bobot = [len(k) + (4 if k[-1] in '.!?' else 2 if k[-1] in ',;:' else 0) + 2 for k in kata]
    out, c = [], a
    for k, q in zip(kata, bobot):
        d = (b - a) * q / sum(bobot); out.append((k, c, c + d)); c += d
    return out


def kelompok(wt, maks=3):
    out, kini = [], []
    for q in wt:
        kini.append(q)
        if len(kini) >= maks or q[0][-1] in '.!?,;:':
            out.append(kini); kini = []
    return out + [kini] if kini else out


def jeda(a, hop, minimal=.11):
    """Daftar (mulai, akhir) bagian hening di tengah suara, dipakai supaya teks pas dengan ucapan."""
    e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, max(1, len(a) - hop), hop)])
    if not len(e):
        return []
    diam = e < max(.004, np.percentile(e, 92) * .07); out, m = [], None
    for i, d in enumerate(list(diam) + [False]):
        if d and m is None:
            m = i
        elif not d and m is not None:
            if (i - m) * hop / SR >= minimal and m > 0 and i < len(diam):
                out.append((m * hop / SR, i * hop / SR))
            m = None
    return out


def selaraskan(say, a, lead):
    """Bagi teks per kalimat ke bagian suara di antara jeda. Kalau jumlahnya tidak cocok, pakai perkiraan panjang kata."""
    dur = len(a) / SR
    frasa = [f for f in re.findall(r'[^.!?,;:]+[.!?,;:]*', str(say)) if re.search(r'\w', f)]
    kasar = waktu_kata(say, lead, lead + dur)
    if len(frasa) < 2:
        return kasar
    j = jeda(a, SR // 100)
    # pilih jeda yang paling dekat dengan perkiraan akhir tiap frasa, berurutan
    # kalau di sekitar koma tidak ada jeda (dibaca menyambung), frasanya digabung dengan yang berikutnya
    n, batas, sisa, gabung, kini = 0, [], list(j), [], ''
    for f in frasa[:-1]:
        n += len(f.split()); kira = kasar[min(n, len(kasar)) - 1][2] - lead; kini += f
        dekat = [z for z in sisa if abs((z[0] + z[1]) / 2 - kira) < max(.6, .14 * dur) and z[0] - (batas[-1][1] if batas else 0) >= .06 * len(kini.split())]
        if dekat:
            q = min(dekat, key=lambda z: abs((z[0] + z[1]) / 2 - kira) - .6 * (z[1] - z[0]))
            batas.append(q); gabung.append(kini); kini = ''; sisa = [z for z in sisa if z[0] > q[0]]
    frasa, out, m = gabung + [kini + frasa[-1]], [], 0.0
    for f, q in zip(frasa, batas + [(dur, dur)]):
        if q[0] - m < .06 * len(f.split()):
            return kasar
        out += waktu_kata(f, lead + m, lead + q[0]); m = q[1]
    return out if len(out) == len(kasar) else kasar


def mulut_dari_suara(wt, a, n):
    hop = SR // FPS
    rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(a) else 0 for i in range(n)])
    env = np.clip(rms / (np.percentile(rms[rms > 0], 90) + 1e-9), 0, 1) if np.any(rms > 0) else rms
    jejak = ['rest'] * n
    for k, x, y in wt:
        v = [VIS.get(c, 'E') for c in re.sub(r'[^a-z]', '', k.lower())] or ['A']
        v = [q for i, q in enumerate(v) if not i or q != v[i - 1]]
        for f in range(int(x * FPS), min(n, int(y * FPS) + 1)):
            jejak[f] = v[min(len(v) - 1, int((f / FPS - x) / max(y - x, 1e-3) * len(v)))]
    out, l, t = [], .8, 0.0
    for f in range(n):
        b = BENTUK[jejak[f]] if env[f] > .1 else BENTUK['rest']
        tt = b[1] * (.45 + .6 * env[f])
        l += (b[0] - l) * .55; t += (tt - t) * (.65 if tt > t else .5)
        out.append((l, t, b[2]))
    return out


# ------------------------------------------------------------ musik dan bunyi
def musik(dur, seed, suasana='ceria'):
    if suasana == 'tanpa':
        return np.zeros(int(dur * SR), np.float32)
    r = np.random.default_rng(seed); bpm = {'ceria': 104, 'santai': 84}.get(suasana, 104); k = 60 / bpm / 2
    n = int(dur * SR); out = np.zeros(n + SR * 2, np.float32); dasar = 196 * 2 ** (int(r.integers(0, 6)) / 12)
    akor = [[(0, 4, 7), (9, 12, 16), (5, 9, 12), (7, 11, 14)], [(0, 4, 7), (5, 9, 12), (9, 12, 16), (7, 11, 14)]][int(r.integers(0, 2))]
    pola = [0, 2, 1, 2, 0, 2, 1, 2]

    def taruh(i, x):
        out[i:i + len(x)] += x[:max(0, len(out) - i)]
    for s in range(int(dur / k) + 1):
        i, a = int(s * k * SR), akor[(s // 8) % 4]
        f = dasar * 2 ** (a[pola[s % 8]] / 12) * (2 if s % 8 in (3, 7) else 1)
        t = np.arange(int(SR * .5)) / SR
        taruh(i, ((np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 8) * .1).astype(np.float32))
        if s % 8 == 0:
            t = np.arange(int(SR * 8 * k)) / SR; e = np.minimum(1, t * 6) * np.minimum(1, (t[-1] - t) * 6)
            taruh(i, (sum(np.sin(2 * np.pi * dasar / 2 * 2 ** (q / 12) * t) for q in a) * e * .035).astype(np.float32))
        if s % 4 == 0:
            t = np.arange(int(SR * .14)) / SR; taruh(i, (np.sin(2 * np.pi * (82 - 200 * t) * t) * np.exp(-t * 26) * .2).astype(np.float32))
        if s % 2:
            t = np.arange(int(SR * .05)) / SR; taruh(i, (r.standard_normal(len(t)) * np.exp(-t * 90) * .022).astype(np.float32))
    out = out[:n]; q = int(SR * .6); out[-q:] *= np.linspace(1, 0, q)
    return out


def bunyi(j):
    r = np.random.default_rng(7); w = lambda d: np.arange(int(SR * d)) / SR; e = lambda t, a, d: np.minimum(1, t / a) * np.exp(-t * d)
    if j == 'geser':
        t = w(.32); x = np.convolve(r.standard_normal(len(t)), np.ones(9) / 9, 'same') * np.sin(np.pi * t / t[-1]) ** 2 * .5
    elif j == 'pantul':
        t = w(.32); x = np.sin(np.cumsum(2 * np.pi * (220 + 380 * np.exp(-t * 7)) / SR)) * e(t, .004, 8) * .26
    elif j == 'jatuh':
        t = w(.35); x = (np.sin(2 * np.pi * (70 - 40 * t) * t) + .3 * r.standard_normal(len(t)) * np.exp(-t * 40)) * e(t, .002, 10) * .6
    elif j == 'ting':
        t = w(.7); x = (np.sin(2 * np.pi * 1175 * t) + .5 * np.sin(2 * np.pi * 1760 * t)) * e(t, .002, 6) * .17
    elif j == 'kaget':
        t = w(.7); x = sum(np.sin(2 * np.pi * f * t) for f in (98, 147, 208)) * e(t, .004, 5) * .2
    else:
        t = w(.1); x = np.sin(2 * np.pi * (520 + 1900 * t) * t) * np.exp(-t * 38) * .3
    return x.astype(np.float32)


def daftar_bunyi(sc):
    ev = [(0, 'geser' if sc['_masuk'] else 'pop')]
    if sc['expression'] in ('shock', 'panic') or sc['fx'] == 'impact':
        ev.append((.12, 'kaget'))
    if sc['action'] == 'fall':
        ev.append((.6, 'jatuh'))
    if sc['action'] == 'jump':
        ev += [(x, 'pantul') for x in np.arange(.05, sc['_dur'] - .3, math.pi / 3.4)]
    if sc['fx'] in ('sparkle', 'idea', 'hearts', 'stars'):
        ev.append((.25, 'ting'))
    return ev


def ukur_lufs(p):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', e); q = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)
    return (float(i[-1]) if i else -70.0), (float(q[-1]) if q else 0.0)


def setel_volume(masuk, keluar, target=LUFS, log=print):
    """Samakan volume ke standar aplikasi video pendek, puncak ditahan di -1,5 dB."""
    ukur, _ = ukur_lufs(masuk)
    if ukur < -60:  # nyaris hening, jangan diperkeras
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', masuk, '-ar', '48000', keluar], check=True); return ukur
    g = target - ukur
    for _ in range(4):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', masuk, '-af', f'volume={g:.2f}dB,aresample=96000,alimiter=limit=0.8:attack=4:release=60:level=false',
                        '-ar', '48000', keluar], check=True)
        i, p = ukur_lufs(keluar)
        if abs(i - target) < .4:
            break
        g += target - i
    log(f'Volume {ukur:.1f} -> {i:.1f} LUFS, puncak {p:.1f} dB')
    return i


# ------------------------------------------------------------ adegan
def teman(C, siapa):
    """Tokoh kedua: segaya dengan tokoh utama, tapi beda orang dan beda warna."""
    if C.get('gambar'):  # teman tetap tokoh bawaan, karena gambarnya hanya untuk tokoh utama
        C = rapikan({'gaya': C['gaya'], 'baju': C['baju']})
    o = dict(C, bagian=[], kotak=0, motif='polos'); hewan = C['tokoh'] != 'orang'
    warna = [w for w in ('#d85a30', '#378add', '#7f77dd', '#d4537e', '#1d9e75', '#ba7517') if sum(abs(a - b) for a, b in zip(rgb(w), rgb(C['baju']))) > .45]
    if siapa == 'cat':
        o.update(tokoh='kucing', kulit='#ef9f27' if C['tokoh'] != 'kucing' else '#878787', baju=warna[1])
    elif siapa == 'boss':
        o.update(tokoh='beruang' if hewan and C['tokoh'] != 'beruang' else 'kelinci' if hewan else 'orang', rambut='botak', baju='#444441', celana='#2c2c2a', lebar=min(40, C['lebar'] * 1.18))
        o['kulit'] = '#ba7517' if hewan else '#f0c39c'
    elif siapa == 'mom':
        o.update(tokoh='kelinci' if hewan and C['tokoh'] != 'kelinci' else 'kucing' if hewan else 'orang', rambut='panjang' if C['rambut'] != 'panjang' else 'hijab', baju=warna[3 % len(warna)], helai='#633806')
        o['kulit'] = '#f4c0d1' if hewan else '#e8b48c'
    else:
        o.update(tokoh='kelinci' if hewan and C['tokoh'] != 'kelinci' else 'beruang' if hewan else 'orang', rambut='topi' if C['rambut'] != 'topi' else 'pendek', baju=warna[0], helai=warna[1], celana='#185fa5')
        o['kulit'] = '#d3d1c7' if hewan else '#c98d62'
    return rapikan(o)


def tinggi_tokoh(C):
    """Tinggi untuk menentukan ukuran di layar. Topi atau tanduk yang sangat tinggi ikut dihitung supaya tidak menabrak judul."""
    if C.get('gambar'):
        return boneka.T
    puncak = 1.35
    for z in uraikan(C.get('bagian') or [], '#ffffff'):
        if z['di'] == 'kepala':
            r = [math.radians(v) for v in z['r']]; ujung = putar((0, z['u'][1], 0), r)[1] if z['b'] in ('kerucut', 'silinder', 'pil', 'daun', 'lengkung') else max(z['u'][:2])
            puncak = max(puncak, z['p'][1] + ujung)
    return C['tinggi'] * 1.75 + C['kepala'] * (1.85 + (puncak - 1.35) * .8)


def lembut(x):
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def pantul(x, s=1.6):
    x = min(1, max(0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2


def hati(L, x, y, z, c):
    def j(k):
        k.move_to(x, y + z * .8); k.curve_to(x - z * 1.5, y - z * .3, x - z * .6, y - z * 1.2, x, y - z * .35)
        k.curve_to(x + z * .6, y - z * 1.2, x + z * 1.5, y - z * .3, x, y + z * .8)
    L.isi(j, c)


def bintang(L, x, y, z, c, n=5, dalam=.45, putar=0.0):
    L.isi(poli(*[(x + z * (1 if i % 2 == 0 else dalam) * math.sin(putar + i * math.pi / n), y - z * (1 if i % 2 == 0 else dalam) * math.cos(putar + i * math.pi / n)) for i in range(2 * n)]), c)


def efek(p, jenis, x, y, r, t, depan, seed=1):
    """x, y = tengah kepala, r = jari-jari kepala."""
    L, R, w = p.L, random.Random(seed), (lambda h: rgb(h) if p.g != 'coret' else campur(rgb(h), WHITE, .35))
    if jenis == 'impact' and not depan and t < 1.5:
        r *= (1 if t < 1.1 else 1 + (t - 1.1) * 6) * pantul(t / .18)
        for i in range(18):
            a = i * math.tau / 18 + .1; u = 1.5 + .12 * math.sin(t * 22 + i * 2); v = 3.4 if i % 2 else 2.6
            L.isi(poli((x + r * u * math.cos(a), y + r * u * math.sin(a)), (x + r * v * math.cos(a - .07), y + r * v * math.sin(a - .07)), (x + r * v * math.cos(a + .07), y + r * v * math.sin(a + .07))), w('#fac775' if i % 2 else '#e24b4a'), p.g != 'coret')
    elif jenis == 'speed' and not depan:
        for i in range(11):
            yy, q = R.uniform(620, 1360), (t * R.uniform(1.6, 2.6) + R.random()) % 1
            L.tali(garis(1200 - q * 1700, yy, 1200 - q * 1700 + R.uniform(120, 300), yy), WHITE, R.uniform(7, 13), False)
    elif jenis == 'rain':
        for i in range(34 if not depan else 14):
            q = (t * R.uniform(.9, 1.3) + R.random()) % 1; xx, yy = R.uniform(-20, W + 60) - 60 * q, 430 + q * (LANTAI - 380)
            L.tali(garis(xx, yy, xx - 9, yy + 44), w('#85b7eb'), 6, False)
    elif jenis == 'fire' and not depan:
        for i in range(9):
            a = x + (i - 4) * r * .52; z = r * (.75 + .22 * math.sin(t * 9 + i * 1.9)) * (1.15 - abs(i - 4) * .1); yy = LANTAI - 8
            for k, c in ((1, '#d85a30'), (.58, '#fac775')):
                def j(q, a=a, z=z * k, yy=yy, s=9 * math.sin(t * 7 + i)):
                    q.move_to(a - z * .42, yy); q.curve_to(a - z * .75, yy - z * .8, a - z * .1, yy - z, a + s, yy - z * 1.75)
                    q.curve_to(a + z * .25, yy - z, a + z * .75, yy - z * .7, a + z * .42, yy); q.close_path()
                L.isi(j, w(c), k == 1)
    elif jenis == 'idea' and depan:
        s = r * .3 * pantul((t - .15) / .35)
        if s > 1:
            xx, yy = x + r * .95, y - r * 1.2 + 5 * math.sin(t * 3)
            for i in range(7):
                a = -math.pi + i * math.pi / 6; q = 1.45 + .1 * math.sin(t * 8); L.tali(garis(xx + s * q * math.cos(a), yy + s * q * math.sin(a), xx + s * (q + .4) * math.cos(a), yy + s * (q + .4) * math.sin(a)), w('#ef9f27'), 7, False)
            L.bulat(xx, yy, s, s, w('#fac775')); L.isi(poli((xx - s * .42, yy + s * .85), (xx + s * .42, yy + s * .85), (xx + s * .34, yy + s * 1.4), (xx - s * .34, yy + s * 1.4)), w('#878787'))
    elif jenis in ('hearts', 'sparkle', 'stars') and depan:
        for i in range(9):
            q = (t * R.uniform(.35, .55) + i / 9) % 1; s = 1 if i % 2 else -1; xx = x + s * r * R.uniform(1.15, 2.0) + 12 * math.sin(t * 3 + i)
            z = r * R.uniform(.12, .2) * math.sin(math.pi * q) ** .6
            if jenis == 'hearts':
                hati(L, xx, y + r * (1.2 - 2.6 * q), max(.1, z), w('#e24b4a' if i % 3 else '#ed93b1'))
            else:
                yy = y + r * R.uniform(-1.5, 1.3); bintang(L, xx, yy, max(.1, z * (1.25 if jenis == 'sparkle' else 1.4)), w('#fac775' if i % 3 else '#ffffff'), 4 if jenis == 'sparkle' else 5, .28 if jenis == 'sparkle' else .46, t * .6)


def meja(p, x, w, h, c='#ba7517'):
    p.tali(x - w * .38, LANTAI - h, x - w * .4, LANTAI - 6, 20, '#854f0b'); p.tali(x + w * .38, LANTAI - h, x + w * .4, LANTAI - 6, 20, '#854f0b')
    p.kotak(x - w / 2, LANTAI - h - 14, w, 34, c, 10)


def kamera(sc, t):
    """Potongan gambar: lebar -> dekat, dengan dorongan pelan. Hasil: (zoom, x tengah, y tengah)."""
    s = sc['_potong']; i = max(k for k in range(len(s)) if s[k][0] <= t); a, z, dekat = s[i]; b = s[i + 1][0] if i + 1 < len(s) else sc['_dur']
    q = (t - a) / max(.1, b - a); return z * (1 + .045 * q), (sc['_x'] if dekat else W / 2), (sc['_yk'] + 130 if dekat else 1080)


def rancang(sc, si, C):
    d = sc['_dur']; dua = sc['other'] != 'none'; benda = sc['prop'] in ('food', 'laptop', 'alarm') and sc['action'] not in ('type', 'sleep')
    sc['_C'], sc['_T'] = C, teman(C, sc['other']) if dua and sc['other'] != 'product' else None
    sc['_sk'] = (530 if dua else 680) / tinggi_tokoh(C)
    sc['_x'] = 285 if dua else 420 if benda else 540 if sc['prop'] != 'clock' else 440
    if sc['action'] == 'sleep':
        sc['_sk'] = min(sc['_sk'] * .8, 620 / (C['tinggi'] * 1.75 + C['kepala'] * 1.82)); sc['_x'] = 540 + sc['_sk'] * (C['tinggi'] * 1.75 + C['kepala'] * .82) / 2
    # berjalan: tokoh tampak samping. Di luar ruangan latarnya yang bergeser, di dalam ruangan tokohnya menyeberang.
    sc['_arah'], sc['_laju'], sc['_datang'] = 1, 0, 0
    if sc['action'] in ('walk', 'run'):
        if benda:
            sc['action'] = 'idle'
        elif dua:
            sc['_datang'] = min(1.5, d * .45)
        else:
            sc['_arah'] = -1 if si % 2 else 1
            if sc['_luar'] and sc['prop'] != 'clock':
                a, f = (1.0, 13) if sc['action'] == 'run' else (.72, 7)
                sc['_laju'] = min(760, C['tinggi'] * .75 * a * sc['_sk'] * f * 2 / math.pi)
    sc['_yk'] = LANTAI - sc['_sk'] * (C['tinggi'] * 1.75 + C['kepala'] * .82)
    wt = sc['_wt']; g = sc['_grup']; pot = [(0, 1.0, False)]
    bisa = sc['action'] not in ('walk', 'run', 'fall', 'sleep', 'jump', 'celebrate') and not benda and not dua
    if d > 2.6 and len(g) > 1 and (dua or sc['action'] not in ('walk', 'run')):
        c = min((k[0][1] for k in g[1:]), key=lambda q: abs(q - d * .48)); pot.append((max(.8, c - .04), 1.24 if bisa else 1.1, bisa))
        if d > 5.4:
            c = min((k[0][1] for k in g[1:]), key=lambda q: abs(q - d * .76)); pot.append((c - .04, 1.06, False)) if c - .04 > pot[-1][0] + 1 else None
    sc['_potong'] = pot


def gambar(ctx, sc, si, t, gt, nama, awal=None):
    C, gaya, wr = sc['_C'], sc['_C']['gaya'], rgb(sc['_C']['baju']); d = sc['_dur']
    z, cx, cy = kamera(sc, t); gx = gy = 0
    if sc['fx'] == 'impact' and t < .7:
        q = (1 - t / .7) * 16; gx, gy = q * math.sin(t * 70), q * math.cos(t * 83)
    if awal is not None and t < .28 and sc['_masuk']:  # adegan baru mendorong adegan lama
        q = 1 - lembut(t / .28); ctx.save(); ctx.set_source_surface(awal, -W * (1 - q), 0); ctx.paint(); ctx.translate(W * q, 0); ctx.rectangle(0, 0, W, H); ctx.clip()
    else:
        ctx.save()
    ctx.save()
    jalan = sc['action'] in ('walk', 'run'); x = sc['_x']
    arah, aksi, geser = sc['_arah'], sc['action'], sc['_laju'] * t * sc['_arah']
    if sc['_datang']:  # datang menghampiri tokoh kedua, lalu berhenti dan bicara
        if t < sc['_datang']:
            x -= 520 * (1 - t / sc['_datang'])
        else:
            aksi = 'talk'
    elif jalan:
        x = W / 2 + arah * ((-70 + 140 * t / d) if sc['_laju'] else (-260 + 440 * t / d))
    zz = 1 + (z - 1) * .72; sw, sh = W / zz, H / zz  # latar bergerak lebih pelan daripada tokoh
    ox, oy = min(max(cx - sw / 2, 0), W - sw), min(max(cy - sh / 2, 0), H - sh)
    ctx.save(); ctx.translate(gx, gy); ctx.scale(zz, zz); ctx.translate(-ox, -oy); ctx.set_source_surface(sc['_latar'], -geser, 0); ctx.get_source().set_extend(cairo.EXTEND_REFLECT if geser else cairo.EXTEND_PAD); ctx.paint(); ctx.restore()
    sw, sh = W / z, H / z; ox, oy = min(max(cx - sw / 2, 0), W - sw), min(max(cy - sh / 2, 0), H - sh)
    ctx.translate(gx, gy); ctx.scale(z, z); ctx.translate(-ox, -oy)
    r, yk = C['kepala'] * sc['_sk'], sc['_yk']
    p = Pena(ctx, gaya, sc['_malam'])
    if sc['prop'] == 'clock':
        barang(p.L, 'clock', 850, 800, 5.4, t, gaya == 'coret')
    if sc['fx'] == 'speed' and arah < 0:
        ctx.save(); ctx.translate(W, 0); ctx.scale(-1, 1)
    efek(p, sc['fx'], x, yk, r, t, False, si + 1); p.L.gambar()
    if sc['fx'] == 'speed' and arah < 0:
        ctx.restore()
    meja_ada = sc['prop'] in ('food', 'laptop', 'alarm') and sc['action'] not in ('type', 'sleep')
    for xx, rr in ([] if sc['action'] == 'sleep' else [(x, r if not C.get('gambar') else C['lebar'] * 1.5 * sc['_sk'])]) + ([(800, r * .95)] if sc['_T'] else []):
        ctx.save(); ctx.translate(xx, LANTAI); ctx.scale(1, .15); ctx.arc(0, 0, rr * .95, 0, 6.29); ctx.restore(); ctx.set_source_rgba(0, 0, 0, .14); ctx.fill()
    m = sc['_mulut'][min(len(sc['_mulut']) - 1, int(t * FPS))]
    masuk = .86 + .14 * pantul(t / .3) if t < .3 and not sc['_masuk'] else 1
    if sc['_T']:
        T = sc['_T']; kecil = .74 if sc['other'] == 'cat' else 1; ex = sc['other_expression']
        a = {'confused': 'shrug', 'angry': 'point', 'happy': 'idle', 'shock': 'idle', 'panic': 'shiver'}.get(ex, 'idle') if sc['other'] != 'cat' else 'idle'
        muncul = pantul((t - .15) / .35) if sc['_baru'] else 1
        if muncul > .02:
            karakter(ctx, 800 + (1 - min(1, muncul)) * 420, LANTAI, 530 / tinggi_tokoh(T) * kecil, T, ex, 0, gt + 1.3, a, balik=True)
    produk.gambar(ctx, sc, gaya, wr, t)  # di sini supaya ikut gerak kamera dan berada di belakang tangan tokoh
    papan, tidur = sc.get('sign') or '', sc['action'] == 'sleep'; alas = LANTAI - (150 if tidur else 0)
    if tidur:
        p.kotak(110, alas - 270, 60, 400, '#854f0b', 18); p.kotak(165, alas - 118, 270, 130, '#ffffff', 50); p.L.gambar(); masuk = 1; p = Pena(ctx, gaya, sc['_malam'])
    karakter(ctx, x, alas, sc['_sk'] * masuk, C, sc['expression'], 0, t if sc['action'] == 'fall' else gt, 'idle' if papan and aksi not in ('jump', 'shiver') else aksi, balik=arah < 0,
             bawa=sc['prop'], mulut=None if tidur else m, papan=papan, kasur=False)
    p = Pena(ctx, gaya, sc['_malam'])
    if tidur:  # selimut dan sisi kasur di depan tokoh
        k = 6 * math.sin(gt * 2); ki = x - sc['_sk'] * C['tinggi'] * 1.45; tb = sc['_sk'] * C['kepala'] * .95
        def selimut(q):
            q.move_to(ki, alas + 40); q.curve_to(ki - 20, alas - tb - k, ki + 50, alas - tb * 1.12 - k, ki + 130, alas - tb * 1.05 - k); q.curve_to(ki + 330, alas - tb * .9 - k, 900, alas - tb * .7, 945, alas + 40); q.close_path()
        p.L.isi(selimut, p.w('#378add')); p.kotak(120, alas, 840, 84, '#ffffff', 22); p.kotak(120, alas + 66, 840, 62, '#ba7517', 12); p.kotak(150, alas + 126, 34, 30, '#854f0b', 4); p.kotak(896, alas + 126, 34, 30, '#854f0b', 4)
    if meja_ada:
        a, tm = (800, 210) if sc['other'] == 'none' else (545, 150)
        meja(p, a, 330 if sc['other'] == 'none' else 200, tm); barang(p.L, sc['prop'], a, LANTAI - tm - 16 - (10 if sc['prop'] == 'food' else 4), 5.0 if sc['other'] == 'none' else 3.3, t, gaya == 'coret')
        if sc['prop'] == 'food' and sc['expression'] != 'cry':
            for i in (-1, 1):
                q = LANTAI - tm - 120; p.L.tali(garis(a + i * 22, q, a + i * 22 + 4, q - 60, 14 * math.sin(t * 3 + i), 0), campur(p.w('#ffffff'), WHITE, .5), 7, False)
    efek(p, sc['fx'], x, yk, r, t, True, si + 1); p.L.gambar()
    ctx.restore()
    tulisan(ctx, sc, gaya, wr, t, nama, foto=False)
    ctx.restore()


def tulisan(ctx, sc, gaya, wr, t, nama, foto=True):
    """Foto produk, nama channel, judul adegan, dan subtitel. Dipakai versi 2D, 3D, dan klip Google Flow."""
    if foto:
        produk.gambar(ctx, sc, gaya, wr, t, kecil='_judul' in sc)
    merek(ctx, gaya, nama)
    if t < sc.get('_judul', 1e9):  # di klip Google Flow judul hanya tampil sebentar, supaya tidak menutupi wajah
        judul_adegan(ctx, gaya, sc.get('caption'), wr, muncul=pantul((t - .08) / .3) if t < sc.get('_judul', 1e9) - .2 else (sc['_judul'] - t) / .2)
    for g in sc['_grup']:
        if g[0][1] - .04 <= t < g[-1][2] + .05:
            subtitel(ctx, gaya, [k for k, _, _ in g], next((i for i, (_, a, b) in enumerate(g) if a <= t < b), len(g) - 1), wr); break


def siapkan(scenes):
    lalu, tm = None, 'none'
    for si, sc in enumerate(scenes):
        for k, boleh, bawaan in (('expression', EXPRESSIONS, 'happy'), ('prop', PROPS, 'none'), ('action', ACTIONS, 'idle'), ('other', OTHERS, 'none'), ('fx', FXS, 'none'), ('other_expression', EXPRESSIONS, 'smug')):
            v = str(sc.get(k) or bawaan).lower().strip(); sc[k] = v if v in boleh else bawaan
        sc['sign'] = re.sub(r'\s+', ' ', str(sc.get('sign') or '')).strip()[:40] if sc['prop'] == 'none' and sc['action'] not in ('sleep', 'fall') else ''
        if sc['prop'] == 'bed':
            sc['action'] = 'sleep'
        if sc['action'] == 'sleep':
            sc['other'] = 'none'
        s = str(sc.get('setting') or '').lower().strip(); sc['_masuk'] = si == 0 or s != lalu; sc['_baru'] = sc['_masuk'] or sc['other'] != tm; lalu, tm = s, sc['other']


def buat_latar(sc, gaya, simpan):
    tempat, malam = pilih_tempat(sc.get('setting')); sc['_malam'], sc['_luar'] = malam, tempat in ('jalan', 'taman', 'toko'); tidur = sc['action'] == 'sleep'; geser = sc['_luar'] and sc['action'] in ('walk', 'run'); k = (tempat, malam, tidur, geser)
    if k not in simpan:
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); latar(cairo.Context(s), gaya, tempat, malam, int(hashlib.md5(str(k[:2]).encode()).hexdigest()[:4], 16), kasur=not tidur, matahari=not geser); simpan[k] = s
    sc['_latar'] = simpan[k]


def bacakan(scenes, tts, suara, cepat, log=print):
    """Suara semua adegan. Kalau modelnya berganti di tengah (jatah habis), adegan awal dibacakan ulang supaya nadanya sama."""
    versi = getattr(tts, 'versi', lambda: 0); hasil, model = [], []
    for sc in scenes:
        hasil.append(tts(str(sc['say']).strip(), suara, cepat)); model.append(versi())
    h, m = list(hasil), list(model)
    while any(x != m[-1] for x in m):
        k = next(k for k, x in enumerate(m) if x != m[-1])
        try:
            h[k] = tts(str(scenes[k]['say']).strip(), suara, cepat); m[k] = versi()
            if m[k] != m[-1]:  # berganti lagi: semuanya disamakan dengan model terbaru
                h[-1] = tts(str(scenes[-1]['say']).strip(), suara, cepat); m[-1] = versi()
        except RuntimeError as e:
            log(f'Bacaan ulang gagal, memakai suara yang ada: {str(e)[:60]}'); return hasil
    if m != model:
        log('Model suara sempat berganti, adegan awal sudah dibacakan ulang')
    return h


def build(cfg, out_dir='out', log=print, tts=None, pelukis=None, suara_klip=None):
    """tts(teks, suara, kecepatan) -> float32 24 kHz. Bawaan: Kokoro (Inggris)."""
    os.makedirs(out_dir, exist_ok=True)
    nama = re.sub(r'[^a-z0-9]+', '_', str(cfg.get('title', 'video')).lower()).strip('_')[:60] or 'video'
    scenes = [s for s in cfg.get('scenes', []) if isinstance(s, dict) and re.search(r'\w', str(s.get('say') or ''))]
    if not scenes:
        raise ValueError('naskah tidak punya adegan')
    produk.pasang(scenes, cfg.get('product'), log); siapkan(scenes); C = rapikan(cfg.get('character')); merk = str(cfg.get('brand') or 'My Channel')
    if tts is None:
        from kokoro_onnx import Kokoro
        k = Kokoro(os.path.join(MODEL_DIR, 'kokoro-v1.0.onnx'), os.path.join(MODEL_DIR, 'voices-v1.0.bin'))
        tts = lambda x, v, s: np.asarray(k.create(x, voice=v, speed=s, lang='en-gb' if v.startswith('b') else 'en-us')[0], np.float32)
    suara = str(cfg.get('voice') or 'am_puck'); cepat = float(cfg.get('speed') or 1.05)
    log(f'{len(scenes)} adegan, suara {suara}, gaya {C["gaya"]}'); seg, simpan = [], {}
    ucapan = bacakan(scenes, tts, suara, cepat, log)
    for si, sc in enumerate(scenes):
        a = ucapan[si]; i = np.where(np.abs(a) > .01)[0]
        a = a[max(0, i[0] - 480):i[-1] + 960] if len(i) else a
        depan, ekor = .22, (.3 if si < len(scenes) - 1 else .9)
        sc['_wt'] = selaraskan(sc['say'], a, depan); sc['_grup'] = kelompok(sc['_wt'])
        a = np.concatenate([np.zeros(int(SR * depan)), a, np.zeros(int(SR * ekor))]).astype(np.float32)
        nf = math.ceil(len(a) * FPS / SR); a = np.pad(a, (0, int(nf * SR / FPS) - len(a)))  # suara dan gambar sama panjang
        sc['_dur'], sc['_nf'], sc['_mulut'] = nf / FPS, nf, mulut_dari_suara(sc['_wt'], a, nf); seg.append(a)
        buat_latar(sc, C['gaya'], simpan); rancang(sc, si, C)
    v = np.concatenate(seg); n = len(v); total = n / SR; log(f'Panjang {total:.1f} detik')
    hop = SR // 50; e = np.repeat([np.abs(v[i:i + hop]).max() for i in range(0, n, hop)], hop)[:n]
    e = np.convolve(np.pad(e, (0, n - len(e))) > .03, np.ones(SR // 4) / (SR // 4), 'same')
    m = musik(total, int(hashlib.md5(nama.encode()).hexdigest()[:4], 16), cfg.get('mood') or 'ceria'); m = np.pad(m, (0, max(0, n - len(m))))[:n]
    if len(m) < n:
        m = np.pad(m, (0, n - len(m)))
    mix = v / (np.percentile(np.abs(v[np.abs(v) > .02]), 95) if np.any(np.abs(v) > .02) else 1) * .42 + m * (.75 - .4 * e); c = 0.0
    for si, sc in enumerate(scenes):
        if suara_klip and si in suara_klip:  # suara asli klip di latar, mengecil saat narasi bicara
            x, i0 = suara_klip[si][:int(sc['_dur'] * SR)], int(c * SR); q = len(mix[i0:i0 + len(x)]); mix[i0:i0 + q] += x[:q] * (.3 - .18 * e[i0:i0 + q])
        for s, j in daftar_bunyi(sc):
            x, i0 = bunyi(j) * .55, int((c + s) * SR); mix[i0:i0 + len(x)] += x[:max(0, n - i0)]
        c += sc['_dur']
    import soundfile as sf
    w0, w1 = (os.path.join(out_dir, f'{nama}{q}.wav') for q in ('_a', '_b')); sf.write(w0, (mix / max(1, np.abs(mix).max() / .97)).astype(np.float32), SR); setel_volume(w0, w1, log=log)
    out = os.path.join(out_dir, nama + '.mp4')
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr0', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', w1, '-c:v', 'libx264',
                           '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(s); awal = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ac = cairo.Context(awal); t0 = 0.0
    lukis = pelukis(scenes, C, log) if pelukis else gambar  # pelukis = pembuat gambar pengganti, dipakai versi 3D
    try:
        for si, sc in enumerate(scenes):
            for f in range(sc['_nf']):
                lukis(ctx, sc, si, f / FPS, t0 + f / FPS, merk, awal if si else None); s.flush(); pr.stdin.write(bytes(s.get_data()))
            t0 += sc['_dur']; ac.set_source_surface(s, 0, 0); ac.paint()
    finally:
        pr.stdin.close(); gagal = pr.wait()
    if gagal:
        raise RuntimeError('ffmpeg gagal')
    for q in (w0, w1):
        os.remove(q)
    log('Video:', out); return out


if __name__ == '__main__':
    import sys
    build(json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2] if len(sys.argv) > 2 else 'out')
