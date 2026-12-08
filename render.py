"""Har kuni 5 ta inglizcha ibora yozilgan qulf ekrani oboyini chizadi.

Pastida "Takrorlash" bo'limi: oldingi kunlardagi iboralar oraliqli takrorlash
tartibida (1, 3, 7, 14, 30 kun oldin o'rganilganlar) qayta chiqadi.

Ishlatish:
  python render.py               # bugungi (Toshkent vaqti) oboy -> wallpaper.png
  python render.py 2026-12-10    # ma'lum bir kun uchun
"""
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).parent
W, H = 1290, 2796  # iPhone Pro Max o'lchami; boshqa iPhone'larda iOS o'zi moslaydi
TASHKENT = timezone(timedelta(hours=5))

OYLAR = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
         "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]

# Har kuni rang almashadi (hafta kuniga qarab): (yuqori, past, urg'u)
PALITRALAR = [
    ((11, 16, 38), (27, 20, 70), (143, 179, 255)),
    ((7, 26, 23), (15, 46, 42), (111, 227, 181)),
    ((26, 11, 31), (58, 18, 64), (244, 154, 193)),
    ((14, 14, 16), (30, 30, 38), (245, 194, 107)),
    ((4, 21, 31), (11, 46, 69), (103, 211, 240)),
    ((28, 10, 6), (58, 26, 14), (255, 178, 122)),
    ((16, 20, 26), (34, 43, 54), (185, 198, 255)),
]


def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / f"Inter-{name}.otf"), size)


def uz_typo(s):
    """o' g' -> oʻ gʻ, boshqa tutuq belgilari -> ʼ"""
    s = re.sub(r"([oOgG])'", "\\1\u02bb", s)
    return s.replace("'", "\u02bc")


def en_typo(s):
    return s.replace("'", "\u2019")


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=fnt) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def tracked(draw, xy, text, fnt, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing


TAKROR_ORALIQ = [1, 3, 7, 14, 30]  # necha kun oldingi iboralar qaytariladi
TAKROR_SONI = 5


def bugungi_iboralar(kun):
    data = json.loads((ROOT / "phrases.json").read_text(encoding="utf-8"))
    start = date.fromisoformat(data["start_date"])
    days = data["days"]
    n = (kun - start).days
    idx = n % len(days)
    return idx, len(days), days[idx], takror_iboralar(days, n)


def takror_iboralar(days, n):
    """Oraliqli takrorlash: 1, 3, 7, 14, 30 kun oldingi kunlardan bittadan ibora.

    Ibora raqami n % 5 bo'lgani uchun har bir kunning 5 ta iborasi shu 5 ta
    oraliqda navbatma-navbat (har biri bir marta) qaytadi. Boshlanishda o'tgan
    kunlar kam bo'lsa, bo'sh joylar oldingi kunlardagi boshqa iboralar bilan
    to'ldiriladi.
    """
    L = len(days)
    bugun = {p["en"].lower() for p in days[n % L]} if n >= 0 else set()
    tanlov, korilgan = [], set(bugun)

    def qosh(m, j):
        kun_iboralari = days[m % L]
        p = kun_iboralari[j % len(kun_iboralari)]
        if p["en"].lower() not in korilgan:
            korilgan.add(p["en"].lower())
            tanlov.append(p)

    for k in TAKROR_ORALIQ:
        if n - k >= 0:
            qosh(n - k, n)
    for m in range(n - 1, max(-1, n - 31), -1):
        for j in range(5):
            if len(tanlov) >= TAKROR_SONI:
                return tanlov
            qosh(m, n + j)
    return tanlov[:TAKROR_SONI]


def chiz(kun):
    idx, jami, iboralar, takror = bugungi_iboralar(kun)
    top, bottom, accent = PALITRALAR[kun.weekday()]

    # Fon: vertikal gradient
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))

    # Yumshoq nur (matn orqasida)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-300, 1150, W + 300, 2450), fill=accent + (38,))
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    img = Image.alpha_composite(img.convert("RGBA"), glow)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Tarjima: deyarli oq, to'liq yorqin; talaffuz esa urg'u rangida
    uz_rang = (236, 238, 245, 255)

    f_head = font("SemiBold", 34)
    f_num = font("SemiBold", 36)
    left, num_w, right = 110, 92, 100
    text_x = left + num_w
    max_w = W - text_x - right
    head_h = 120
    band_top, band_bottom = 960, 2470  # soat/vidjetlar ostidan, pastki tugmalargacha

    # Matn sig'maguncha shriftni biroz kichraytiramiz; baribir sig'masa,
    # takrorlash qatorlari sonini kamaytiramiz
    ks = [1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.66, 0.63, 0.6]
    variantlar = [(k, len(takror)) for k in ks] + [(ks[-1], m) for m in range(len(takror) - 1, -1, -1)]
    for k, r_soni in variantlar:
        s_en, s_pr, s_uz = int(76 * k), int(46 * k), int(56 * k)
        l_en, l_pr, l_uz = int(s_en * 1.2), int(s_pr * 1.3), int(s_uz * 1.28)
        f_en, f_pr, f_uz = font("Bold", s_en), font("Regular", s_pr), font("Medium", s_uz)
        gap = int(70 * k) if not takror else int(52 * k)
        bloklar = []
        for p in iboralar:
            en = wrap(d, en_typo(p["en"]), f_en, max_w)
            pr = wrap(d, f"[{p['talaffuz']}]", f_pr, max_w) if p.get("talaffuz") else []
            uz = wrap(d, uz_typo(p["uz"]), f_uz, max_w)
            h = len(en) * l_en + (len(pr) * l_pr + 6 if pr else 0) + 12 + len(uz) * l_uz
            bloklar.append((en, pr, uz, h))
        total = head_h + sum(b[3] for b in bloklar) + gap * (len(bloklar) - 1)

        # Takrorlash: har biri bir qator — inglizchasi va yonida tarjimasi
        s_ren, s_ruz = max(int(48 * k), 40), max(int(42 * k), 35)
        l_r = int(s_ren * 1.25)
        f_ren, f_ruz = font("SemiBold", s_ren), font("Regular", s_ruz)
        r_gap = max(int(22 * k), 14)
        r_bloklar = []
        for p in takror[:r_soni]:
            en_t, uz_t = en_typo(p["en"]), uz_typo(p["uz"])
            bir = d.textlength(en_t + "   " + uz_t, font=f_ren)
            if bir <= max_w:
                qatorlar = [(en_t, uz_t)]
            else:
                qatorlar = [(l, None) for l in wrap(d, en_t, f_ren, max_w)]
                qatorlar += [(None, l) for l in wrap(d, uz_t, f_ruz, max_w)]
            r_bloklar.append(qatorlar)
        r_head = int(80 * k) + 100 if r_bloklar else 0
        r_total = r_head + sum(len(q) * l_r for q in r_bloklar) + r_gap * max(0, len(r_bloklar) - 1)
        total += r_total
        if total <= band_bottom - band_top:
            break
    takror = takror[:r_soni]
    print(f"  shrift: {k}, takrorlash: {r_soni} ta, balandlik: {total}/{band_bottom - band_top}")

    y = band_top + max(0, (band_bottom - band_top - total) // 2)

    sarlavha = f"{kun.day}-{OYLAR[kun.month - 1]}  ·  bugungi 5 ibora".upper()
    tracked(d, (left, y), sarlavha, f_head, accent + (255,), 5)
    d.line([(left, y + 66), (left + 90, y + 66)], fill=accent + (255,), width=4)
    y += head_h

    for i, (en, pr, uz, h) in enumerate(bloklar, 1):
        d.text((left, y + int(l_en * 0.2)), f"{i:02d}", font=f_num, fill=accent + (230,))
        yy = y
        for line in en:
            d.text((text_x, yy), line, font=f_en, fill=(255, 255, 255, 255))
            yy += l_en
        if pr:
            yy += 6
            for line in pr:
                d.text((text_x, yy), line, font=f_pr, fill=accent + (255,))
                yy += l_pr
        yy += 12
        for line in uz:
            d.text((text_x, yy), line, font=f_uz, fill=uz_rang)
            yy += l_uz
        y += h + gap

    if r_bloklar:
        y += int(80 * k) - gap
        tracked(d, (left, y), "TAKRORLASH", f_head, accent + (200,), 5)
        d.line([(left, y + 60), (left + 90, y + 60)], fill=accent + (200,), width=4)
        y += 100
        r_uz_rang = (236, 238, 245, 175)
        for qatorlar in r_bloklar:
            nuqta_y = y + l_r // 2
            d.ellipse((left + 4, nuqta_y - 7, left + 18, nuqta_y + 7), fill=accent + (200,))
            for en_t, uz_t in qatorlar:
                x = text_x
                if en_t:
                    d.text((x, y), en_t, font=f_ren, fill=(255, 255, 255, 235))
                    x += d.textlength(en_t + "   ", font=f_ren)
                if uz_t:
                    # tarjima asosiy chiziqqa tekislanadi
                    dy = f_ren.getmetrics()[0] - f_ruz.getmetrics()[0] if en_t else 0
                    d.text((x, y + dy), uz_t, font=f_ruz, fill=r_uz_rang)
                y += l_r
            y += r_gap

    img = Image.alpha_composite(img, layer).convert("RGB")
    return img, idx, jami, iboralar, takror


def main():
    if len(sys.argv) > 1:
        kun = date.fromisoformat(sys.argv[1])
    else:
        kun = datetime.now(TASHKENT).date()
    img, idx, jami, iboralar, takror = chiz(kun)
    out = ROOT / "wallpaper.png"
    img.save(out, optimize=True)
    (ROOT / "today.json").write_text(json.dumps(
        {"date": kun.isoformat(), "day_index": idx + 1, "total_days": jami, "phrases": iboralar,
         "review": takror},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{kun}: {idx + 1}/{jami}-kun -> {out}")


if __name__ == "__main__":
    main()
