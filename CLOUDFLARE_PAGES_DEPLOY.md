# نشر موقع التحميل `fawri-website` على **Cloudflare Pages** (`$0` مجاناً)

الموقع جاهز للنشر المباشر عبر **Cloudflare Pages + Functions** بدون بطاقة ائتمان، وبدون نوم (`Cold Start`)، ومع باندويث غير محدود، ومسموح به تجارياً.

## خطوات النشر (دقيقتان فقط)

1. افتح لوحة **Cloudflare**: <https://dash.cloudflare.com> (سجّل مجاناً بدون بطاقة دفع).
2. من القائمة الجانبية اختر **Compute (Workers & Pages)** ← **Create** ← **Pages** ← **Connect to Git**.
3. اختر مستودع **`madjedar/fawri-website`** واضغط **Begin setup**.
4. أدخل الإعدادات التالية حرفياً:
   - **Project name:** `fawri` *(يمنحك رابطاً مجانياً مثل `https://fawri.pages.dev`)*
   - **Production branch:** `main`
   - **Framework preset:** `None`
   - **Build command:** *(اتركه فارغاً)*
   - **Build output directory:** `public`
5. *(اختياري — افتراضي ومضبوط مسبقاً)* تحت **Environment variables**:
   - `FAWRI_CLOUD_URL` = `https://web-production-3257b4bf.up.railway.app`
6. اضغط **Save and Deploy**.

## كيف يعمل الموقع تلقائياً بعد النشر؟
- **الإصدارات والتحميلات:** تُجلب تلقائياً من **GitHub Releases** (`madjedar/fawri`) وتُخزَّن مؤقتاً لمدة 5 دقائق على Cloudflare (مع ملف احتياطي [releases.json](public/releases.json)).
- **ملف الـ `.exe`:** يُحمَّل مباشرةً من **GitHub Releases** مجاناً (`30.81 MB`).
- **قائمة الانتظار (`#beta`):** تُمرَّر بأمان عبر [functions/api/waitlist.js](functions/api/waitlist.js) إلى خادم **`fawri-cloud`** على Railway.
- **التحديث المستمر:** أي `git push` إلى `main` ينشر النسخة الجديدة تلقائياً خلال ثوانٍ.

## ربط دومين خاص لاحقاً
من داخل المشروع في Cloudflare: **Custom domains** ← **Set up a custom domain** (شهادة SSL تُصدر مجاناً وتلقائياً).
