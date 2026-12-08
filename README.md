# Ingliz oboy

Har kuni qulf ekranida 5 ta yangi inglizcha ibora va o'zbekcha tarjimasi.
Pastida **Takrorlash** bo'limi: 1, 3, 7, 14 va 30 kun oldin o'rganilgan iboralar qaytib chiqadi (oraliqli takrorlash), shunda eskilari esdan chiqmaydi.

- `phrases.json` — iboralar banki (har bir kun = 5 ta ibora: `en` inglizcha, `talaffuz` o'zbek harflarida o'qilishi, `uz` tarjima). Claude har hafta yangi kunlarni qo'shib boradi.
- `render.py` — bugungi oboyni chizadi (`wallpaper.png`): 5 ta yangi ibora + 5 tagacha takrorlash.
- `.github/workflows/kunlik-oboy.yml` — har kecha 00:05 (Toshkent) yangi oboyni tayyorlaydi.

Oboy havolasi (iPhone Shortcuts shu rasmni har tong oladi):

```
https://raw.githubusercontent.com/shahzodradi/ingliz-oboy/main/wallpaper.png
```

Shriftlar: Inter (SIL Open Font License).
