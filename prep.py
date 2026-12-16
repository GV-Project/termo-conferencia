"""Tratamento de imagens: endireita e limpa comprovantes; reduz fotos dos itens."""
import numpy as np
from PIL import Image, ImageOps, ImageFilter
R = getattr(Image, "Resampling", Image)


def _angle(im):
    w = 500
    s = im.resize((w, max(1, int(im.height * w / im.width))), R.BILINEAR)
    a = np.array(s)
    bw = ((a < np.percentile(a, 15)) * 255).astype("uint8")
    base = Image.fromarray(bw)

    def score(g):
        return float(np.var(np.array(base.rotate(g, resample=R.BILINEAR)).sum(1)))
    best = max(np.arange(-6, 6.01, 0.5), key=score)
    return float(max(np.arange(best - 0.5, best + 0.51, 0.1), key=score))


def prep_scan(src, dst):
    """Comprovante: corrige inclinação, uniformiza iluminação, fundo branco, recorta."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("L")
    im.thumbnail((2000, 2000))
    im = im.rotate(_angle(im), resample=R.BICUBIC, expand=False, fillcolor=255)
    sm = im.resize((max(1, im.width // 4), max(1, im.height // 4)), R.BILINEAR)
    bg = sm.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(8)).resize(im.size, R.BILINEAR)
    a = np.array(im, float) / np.maximum(np.array(bg, float), 1)
    a = np.clip((a - 0.38) / (0.93 - 0.38), 0, 1) * 255
    m = 12
    a[:m] = a[-m:] = 255
    a[:, :m] = a[:, -m:] = 255
    ys, xs = np.where(a < 160)
    if len(ys):
        p = 28
        y0, y1 = max(ys.min() - p, 0), min(ys.max() + p, a.shape[0])
        x0, x1 = max(xs.min() - p, 0), min(xs.max() + p, a.shape[1])
        a = a[y0:y1, x0:x1]
    Image.fromarray(a.astype("uint8")).save(dst)
    return dst


def prep_photo(src, dst, maxside=1400):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((maxside, maxside))
    im.save(dst, "JPEG", quality=85)
    return dst
