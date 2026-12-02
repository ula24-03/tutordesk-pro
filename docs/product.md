# Product brief — TutorDesk

Mijoz: yakka repetitor; muammo gipotezasi: jadval, davomat va oylik hisob bir nechta daftar yoki jadvallarda yuritilishi. Qiymat gipotezasi: o‘zbekcha, lokal, sodda ish jarayoni. Demo faqat sun’iy ma’lumotda. Talab tekshirilmagan.

## Bozor (2026-12-02)

| Segment | Ehtimoliy muammo | Mavjud yechim | MVP murakkabligi | To‘lash gipotezasi |
|---|---|---|---|---|
| Repetitor | Davomat va oylik hisob | https://safeer.uz/repetitorlar-uchun-crm | past | vaqt tejalishi isbotlansa |
| O‘quv markaz | Guruh va xodim nazorati | https://educationcrm.uz/ | yuqori | ko‘p xodimga foydali bo‘lsa |
| Ustaxona | Buyurtma va ta’mir holati | https://ususoft.uz/uz/programma_dlya_avtoservisa.php | o‘rtacha | buyurtma yo‘qolishi kamaysa |
| Do‘kon | Ombor va savdo hisobi | https://awards.gov.uz/en/ecosystem/startups-directory/31 | yuqori | hisobdagi xatolar kamaysa |
| Talaba | Jadval va topshiriqlar | https://hemis.uz/ | o‘rtacha | bepul muqobillar sabab noma’lum |

Murakkablik va to‘lash shartlari tahliliy taxmin. Lokal MVP uchun hosting va pullik API xarajati talab qilinmaydi; qurilma, internet (o‘rnatish) va mehnat xarajati mavjud. Ishlatish, sotish va tarqatish uchun qonuniy talablarni alohida tekshirish kerak.

## Oqim va qabul mezonlari

Login → guruh → o‘quvchi → dars → davomat → oylik hisob → to‘lov → qarzdorlik → backup. O‘quvchi ma’lumotlari restartdan keyin saqlanishi; takror davomat bitta yozuvni yangilashi; qarz hisoblanishi; CSRF rad etilishi; CSV xatosida hamma import bekor bo‘lishi; buzilgan zaxira qabul qilinmasligi; mobil ekranda ish oqimi tekshirilishi. Oxirgi mezon telefon sinovini talab qiladi.

Ma’lumotlar modeli: account (1), groups (1:N students va lessons), lessons + students (N:M attendance), students (1:N payments va charges); charges kaliti student_id + period. Arxivlash soft-delete, o‘chirish cascade. Schema v1.

## Besh repetitor bilan sinov (hali o‘tkazilmagan)

Har biridan ruxsat bilan so‘rang: 1) Hozir davomatni qanday yuritasiz? 2) Oy oxiridagi hisobda qaysi ish eng ko‘p vaqt oladi? 3) Oxirgi marta qaysi xatoga duch keldingiz? 4) Namuna ma’lumotlar bilan dars va to‘lovni qayd eta olasizmi? 5) Qaysi imkoniyat uchun pul to‘lashni o‘ylab ko‘rardingiz va nima sababdan?

Demo mezoni: 5 kishidan kamida 3 kishi yordamsiz o‘quvchi qo‘shish, davomat va to‘lovni qayd etishni yakunlashi; kamida 2 kishi qayta ishlatishni istashi. Bu kichik tanlama, bozor isboti emas. Narxni hozir belgilamang; to‘lovga tayyorlik haqidagi javoblarni yozib oling, real shartnomadan oldin qonuniy talablar va zarur kattalar yordamini hisobga oling.

## O‘rganish vazifasi

`app.py` dagi `charges` va `payments` so‘rovlarini toping. Nega 200000 − 75000 = 125000 bo‘lishini tushuntiring; keyin soxta bazada boshqa qiymat bilan sinang. Keyingi versiya faqat sinov fikrlariga ko‘ra tanlanadi.
