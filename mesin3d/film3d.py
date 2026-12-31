"""Mesin video 3D: suara, waktu, musik, dan teks dari film.py; gambarnya dirender Chrome lewat render.cjs."""
import copy
import io
import json
import os
import struct
import subprocess
import sys
import tempfile

import cairocffi as cairo
import numpy as np
from PIL import Image

SINI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(SINI), 'mesin2d'))
import film
from film import FPS, H, W, lembut, rgb, tulisan

KIRIM = ('setting', 'expression', 'action', 'prop', 'other', 'other_expression', 'fx', 'sign')


def pelukis(scenes, C, log=print):
    adegan, t0 = [], 0.0
    for sc in scenes:
        adegan.append(dict({k: sc.get(k) for k in KIRIM}, dur=sc['_dur'], nf=sc['_nf'], t0=t0, potong=[[float(a), float(b), bool(c)] for a, b, c in sc['_potong']],
                           mulut=[[round(float(a), 3), round(float(b), 3), bool(c)] for a, b, c in sc['_mulut']], _masuk=sc['_masuk'], _baru=sc['_baru'])); t0 += sc['_dur']
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'fps': FPS, 'gerak': 1 if os.environ.get('GERAK') == '30' else 2, 'karakter': C, 'adegan': adegan}, f); f.close()
    p = subprocess.Popen(['node', os.path.join(SINI, 'render.cjs'), f.name], stdout=subprocess.PIPE); wr = rgb(C['baju']); jumlah = sum(a['nf'] for a in adegan); n = 0

    def lukis(ctx, sc, si, t, gt, nama, awal=None):
        nonlocal n
        k = p.stdout.read(4)
        if len(k) < 4:
            p.kill()
            raise RuntimeError('perender 3D berhenti di gambar %d dari %d' % (n, jumlah))
        im = Image.open(io.BytesIO(p.stdout.read(struct.unpack('>I', k)[0]))).convert('RGB'); b = np.asarray(im)
        if n % 30 == 0 and b[::16, ::16].std() < 4:  # layar polos berarti perender gagal diam-diam
            p.kill()
            raise RuntimeError('perender 3D menghasilkan gambar kosong di adegan %d' % (si + 1))
        a = np.empty((H, W, 4), np.uint8); a[:, :, 2::-1] = b; a[:, :, 3] = 255
        s = cairo.ImageSurface.create_for_data(bytearray(a.tobytes()), cairo.FORMAT_RGB24, W, H); ctx.save()
        if awal is not None and t < .28 and sc['_masuk']:
            q = 1 - lembut(t / .28); ctx.set_source_surface(awal, -W * (1 - q), 0); ctx.paint(); ctx.translate(W * q, 0); ctx.rectangle(0, 0, W, H); ctx.clip()
        ctx.set_source_surface(s, 0, 0); ctx.paint(); tulisan(ctx, sc, C['gaya'], wr, t, nama); ctx.restore(); n += 1
        if n % 200 == 0:
            log(f'Gambar 3D {n} dari {jumlah}')
        if n == jumlah:
            p.stdout.close(); p.wait(); os.unlink(f.name)
    return lukis


def build(cfg, out_dir='out', log=print, tts=None):
    """Video 3D. Kalau perender 3D gagal, video yang sama dibuat versi 2D dengan suara yang sudah jadi."""
    simpan = {}

    def suara(x, v, s):
        if (x, v, s) not in simpan:
            simpan[x, v, s] = np.array((tts or bawaan())(x, v, s), np.float32)
        return simpan[x, v, s].copy()

    def bawaan():
        if 'k' not in kokoro:
            from kokoro_onnx import Kokoro
            kokoro['k'] = Kokoro(os.path.join(film.MODEL_DIR, 'kokoro-v1.0.onnx'), os.path.join(film.MODEL_DIR, 'voices-v1.0.bin'))
        return lambda x, v, s: kokoro['k'].create(x, voice=v, speed=s, lang='en-gb' if v.startswith('b') else 'en-us')[0]
    kokoro = {}; asli = copy.deepcopy(cfg)
    if not siap():
        log('Perender 3D belum terpasang, video dibuat versi 2D')
        return film.build(cfg, out_dir, log, suara)
    try:
        return film.build(cfg, out_dir, log, suara, pelukis)
    except (RuntimeError, OSError) as e:
        log('Render 3D gagal (%s). Video ini dibuat versi 2D.' % str(e)[:160])
        return film.build(asli, out_dir, log, suara)


def siap():
    return os.path.isdir(os.path.join(SINI, 'node_modules', 'three')) and os.path.isdir(os.path.join(SINI, 'node_modules', 'playwright-core'))


if __name__ == '__main__':
    build(json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2] if len(sys.argv) > 2 else 'out')
