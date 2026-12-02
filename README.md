# TutorDesk Pro v0.1.0

Yakka repetitorlar uchun o‘zbek tilidagi, lokal ishlaydigan CRM. Python/FastAPI, Jinja2 va SQLite (standart `sqlite3`, ORM shart emas). AI kaliti, Node, Docker yoki hosting talab qilinmaydi. O‘rnatishda internet kerak; keyinchalik lokal rejim internetga bog‘liq emas.

## Termux

ZIPni telefonning Download katalogiga yuklang. Termuxda:

```sh
termux-setup-storage
pkg install python unzip -y
mkdir -p ~/projects
unzip -n ~/storage/downloads/TutorDesk_Pro_v0.1.0.zip -d ~/projects
cd ~/projects/tutordesk-pro
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Brauzer: http://127.0.0.1:8000. Agar port band bo‘lsa `--port 8085` va shu portni brauzerga kiriting. Termuxda paket o‘rnatilishi telefon konfiguratsiyasiga bog‘liq; xato chiqsa logni tekshiring. Serverni Ctrl+C bilan to‘xtating.

## Windows / Linux

Python 3.11+; ZIPni oching, `tutordesk-pro` katalogida `python -m venv .venv` (Windows CMD: `.venv\Scripts\activate`, Linux: `source .venv/bin/activate`). Keyingi pip, pytest va uvicorn buyruqlari yuqoridagidek.

## Demo

1. Lokal brauzerda birinchi marta kamida 12 belgili noyob parol yarating.
2. Namunaviy ma’lumotlar tugmasini bosing (bo‘sh baza uchun), yoki guruh va soxta ismli o‘quvchini qo‘shing.
3. Dars tanlang, davomat belgilang. Bir o‘quvchi va bir dars uchun bitta yozuv mavjud.
4. Oylik hisobni alohida belgilang. Masalan, 200 000 so‘m hisob va 75 000 so‘m to‘lov = 125 000 so‘m qarz. Bu hisob, haqiqiy pul o‘tkazmasi emas. Ortiqcha to‘lov avtomatik boshqa oyga o‘tmaydi.
5. CSV import uchun `name,group` sarlavhali matn kiriting. Guruh mavjud bo‘lishi kerak yoki bo‘sh qoldiring. Eksport faol o‘quvchilar bilan cheklangan; formula sifatida talqin qilinadigan matn apostrof bilan himoyalanadi.

## Backup / restore

Serverni to‘xtating. `python backup.py backup` zaxira yo‘lini chiqaradi. `python backup.py restore backups/FAYL.sqlite3 --confirm` bilan faqat ishonchli o‘zingiz yaratgan zaxirani tiklang. Dastur integritet, tashqi kalitlar, jadval va schema versiyasini tekshiradi, avvalgi bazani ham zaxiralaydi. Restore login hisobini ham qaytaradi va sessiya kalitini yangilaydi. Zaxira fayllar shifrlanmagan; ularni hech kimga yubormang. O‘quvchi o‘chirilsa, uning davomat va to‘lovlari asosiy bazadan o‘chadi, ammo oldingi zaxiralarda qolishi mumkin.

## Test va tuzilma

`python -m pytest -q` — 6 integratsion test, alohida vaqtinchalik bazada. `app.py` marshrutlar, autentifikatsiya, ma’lumotlar modeli; `templates/` HTML; `static/` CSS va CSV namunasi; `backup.py` zaxira; `tests/` testlar. `PRAGMA user_version=1` schema versiyasi; keyingi versiyada migratsiya yozish kerak. `.env.example` faqat muhit o‘zgaruvchisi namunasidir, `.env` avtomatik o‘qilmaydi.

## Xavfsizlik va cheklovlar

Bu localhost uchun demo/MVP. Faqat `127.0.0.1` da ishga tushiring; internetga yoki LANga ochmang. Scrypt parol xeshi, imzolangan HTTP-only cookie, SameSite=Strict va CSRF, parametrli SQL, HTML escaping bor. Lokal HTTP uchun Secure cookie yoqilmagan. Server darajasida sessiyani bekor qilish va login urinishlari cheklovi, HTTPS, ko‘p foydalanuvchi ruxsatlari, tashqi xavfsizlik auditi, tarixiy guruh a’zoligi, to‘lovni bekor qilish/tahrirlash va avtomatik tarif hisoblash hali yo‘q. Dars ro‘yxati oxirgi 200 ta dars bilan cheklangan. Telefon brauzerida real UX hali tekshirilmagan. Haqiqiy o‘quvchi ma’lumotlari, telefon raqami yoki moliyaviy ma’lumotlarni demo uchun kiritmang. Real foydalanishdan oldin maxfiylik, rozilik, qurilma himoyasi va zaxira siyosatini tekshiring.

## GitHub

Avval Termuxda testlar. Keyin `git init`, `git add .`, `git status --short` (data, .secret, backup yoki tokenlar yo‘qligini tekshiring), `git commit -m "Initial TutorDesk MVP"`. GitHub CLI sozlangan bo‘lsa `gh repo create tutordesk-pro --private --source=. --remote=origin --push`. CI yashil bo‘lgach `git tag v0.1.0 && git push origin v0.1.0`. Hozir hech qanday repo yaratilmagan yoki push qilinmagan.

Bozor va sinov rejalari: [docs/product.md](docs/product.md). MIT litsenziya.

## v1.0.0 yangilanishi

- Yangi mobil dizayn, light/dark, moliyaviy diagrammalar, yaqin darslar, imtihonlar.
- Hisobot / PDF tugmasi brauzerning chop etish dialogini ochadi; PDF sifatida saqlash brauzerga bog‘liq.
- PWA manifest va service worker. Brauzer qo‘llasa bosh ekranga o‘rnatish mumkin; lokal server doim kerak. Shaxsiy sahifalar cache qilinmaydi.
- Server to‘xtatilganida eski versiyada `python backup.py backup` bajaring. Keyin yangi kod bilan ishga tushirilganda SQLite schema 1 dan 2 ga o‘tadi; eski jadvallar saqlanadi. Eski versiyaga qaytish uchun yangilashdan oldingi zaxira kerak.
- `python scripts/start.py` bilan boshlansa, kuniga birinchi ishga tushirishda zaxira yaratiladi. Server doim ishlasa, yangi kun uchun avtomatik fon vazifasi yo‘q. Zaxira fayllarini xavfsiz saqlang.
- Faqat lokal foydalanish; ommaviy hosting uchun xavfsizlik auditi zarur.
