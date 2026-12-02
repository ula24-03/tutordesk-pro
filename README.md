# TutorDesk Pro v4.0.0

Yakka repetitorlar uchun o‘zbek tilidagi bepul, lokal CRM. Python/FastAPI, Jinja2 va SQLite. Pullik AI, hosting yoki Node talab qilinmaydi. Internet faqat dastlabki yuklash va o‘rnatishda kerak. Har bir repetitor dasturni o‘z qurilmasiga o‘rnatadi; ma’lumotlar boshqa foydalanuvchilar bilan ulashilmaydi.

## O‘rnatish

GitHub Releases bo‘limidan `TutorDesk_Pro_v4.0.0.zip` faylini yuklab, oching. Python 3.11 yoki yangiroq versiya kerak.

### Android / Termux

```sh
termux-setup-storage
pkg install python unzip -y
mkdir -p ~/projects
unzip -n ~/storage/downloads/TutorDesk_Pro_v4.0.0.zip -d ~/projects
cd ~/projects/tutordesk-pro
python scripts/install.py
.venv/bin/python scripts/start.py
```

### Windows (CMD)

ZIPni ochib, `tutordesk-pro` ichida CMD oching:

```bat
py -3 scripts\install.py
.venv\Scripts\python.exe scripts\start.py --open
```

### Linux / macOS

```sh
python3 scripts/install.py
.venv/bin/python scripts/start.py --open
```

Linuxda venv/pip uchun tizim paketlari kerak bo‘lishi mumkin. O‘rnatishda xato chiqsa terminal logini tekshiring. Brauzerda http://127.0.0.1:8000 ni oching. Port band bo‘lsa `scripts/start.py --port 8085` (o‘z virtual muhitingizdagi Python bilan) va http://127.0.0.1:8085 ni ishlating. To‘xtatish: Ctrl+C. PWA bosh ekranga o‘rnatilishi brauzerga bog‘liq; server ishlab turishi kerak.

## Birinchi foydalanish

1. Kamida 12 belgili noyob parol yarating. Uni boshqa dasturdagi parol bilan takrorlamang.
2. Bo‘sh bazaga namunaviy ma’lumotlar yuklab funksiyalarni sinang yoki guruh va soxta ismli o‘quvchi yarating.
3. Dars jadvalida dars yarating, davomat belgilang, Hisob bo‘limida oylik hisob va to‘lovni alohida qayd eting.
4. Hisobot / PDF tugmasi brauzerning chop etish oynasini ochadi; PDF saqlash brauzer imkoniyatlariga bog‘liq.
5. CSV import sarlavhasi `name,group`. Guruh mavjud bo‘lishi yoki bo‘sh qoldirilishi kerak. Faol o‘quvchilar eksport qilinadi. Imtihon natijalari 0–100 ball.

Qarzdorlik = hisob − to‘lov (kamida 0). Tarif faqat ma’lumot uchun; hisobni qo‘lda belgilang. Ortiqcha to‘lov keyingi oyga avtomatik o‘tmaydi. To‘lov tizimi emas, faqat hisob yuritish vositasi. To‘lovlarni tahrirlash va bekor qilish mavjud emas. Oxirgi 200 ta dars va imtihon ko‘rsatiladi. Arxiv va guruhni almashtirishda tarixiy a’zolik to‘liq yuritilmaydi.

## v0.1.0 / v1.0.0 dan yangilash

Serverni to‘xtating. Eski versiya katalogida virtual muhit Python'i bilan `python backup.py backup` ni bajaring. Zaxira muvaffaqiyatli yaratilganini tekshiring. ZIPni aynan mavjud `tutordesk-pro` katalogining ota katalogiga oching (`unzip -o ... -d ~/projects`). `data/`, `backups/`, `.venv/`, `.git/` kataloglarini o‘chirmang. Yangi kodni ishga tushiring. Schema 1 yoki 2 dan 3 ga avtomatik o‘tadi. Login qayta talab qilinadi, eski parol saqlanadi. Orqaga qaytish uchun eski kod va yangilashdan oldingi zaxira kerak.

## Backup va maxfiylik

Serverni to‘xtatib, virtual muhitdagi Python bilan `python backup.py backup` bajaring. `python backup.py restore backups/FAYL.sqlite3 --confirm` faqat ishonchli o‘zingiz yaratgan zaxira uchun. Tiklash avvalgi bazani zaxiralaydi, sessiyalarni bekor qiladi. `scripts/start.py` kunning birinchi ishga tushishida zaxira yaratadi; uzluksiz ishlaydigan server uchun fon jadvali yo‘q. Zaxiralar shifrlanmagan, shaxsiy ma’lumotlar saqlashi mumkin. O‘quvchi o‘chirilganda eski zaxiralarda ma’lumot qolishi mumkin. Ularni qurilmada himoyalang; hech qachon GitHubga yuklamang. Namoyish va xato hisobotlarida faqat soxta ma’lumot ishlating.

## Xavfsizlik va foydalanish chegarasi

v4.0.0 mavjud funksiyalarni saqlaydi, server tomonida sessiyalarni bekor qilish, 5 noto‘g‘ri login urinishidan keyingi vaqtinchalik cheklov, CSRF, forma hajmi cheklovi, lokal host tekshiruvi va brauzer xavfsizlik sarlavhalarini kuchaytiradi. SQL parametrli; parol scrypt orqali xeshlanadi. Faqat `127.0.0.1` da ishlating. Internet yoki LANga ochmang; HTTPS, ko‘p foydalanuvchili ruxsatlar va mustaqil xavfsizlik auditi yo‘q. Telefon/kompyuterning ekran qulfini yoqing. Real o‘quvchi ma’lumotlarini kiritishdan avval tegishli maxfiylik, rozilik va qonuniy talablarni tekshiring. Lokal dastur bo‘lsa ham, qurilma yoki zaxira yo‘qolishi xavfi bor.

## Dasturchilar uchun

`python scripts/install.py --dev`, so‘ng virtual muhit Python'i bilan `python -m pytest -q`. Testlar vaqtinchalik bazada ishlaydi. `app.py` — backend; `templates/` — interfeys; `static/` — CSS/JS; `backup.py` — zaxiralash; `scripts/` — o‘rnatish va ishga tushirish. `.env.example` faqat namuna, avtomatik yuklanmaydi. `TUTORDESK_DATA` orqali data katalogini belgilash mumkin. GitHub Actions Python 3.11 va 3.13 da test qiladi. Versiyalar: v0.1.0, v1.0.0, v4.0.0 (tarqatish va barqarorlik; v2/v3 alohida chiqarilmagan).

MIT litsenziya. Xato yoki takliflar uchun GitHub Issues; parol, baza, zaxira va shaxsiy ma’lumotlarni joylamang.
