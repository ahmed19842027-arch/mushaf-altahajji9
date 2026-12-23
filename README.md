# مصحف التهجي — حزمة المبرمج / Developer handoff

ابدأ بقراءة DEVELOPER_GUIDE.md ثم DECISIONS.md.
Start with DEVELOPER_GUIDE.md (Arabic), then DECISIONS.md.

Quick start:
    python3 set_root.py
    cd app && python3 -m http.server 8000   # open http://localhost:8000
Rebuild all data from the Quran text:
    pip install -r requirements.txt && sh rebuild_all.sh

## النشر على Cloudflare / Deploy on Cloudflare
الملف wrangler.jsonc ينشر مجلد app كما هو (موقع ثابت). مجلد app/build مستثنى عبر app/.assetsignore.
Build command: (leave empty)   Deploy command: npx wrangler deploy
ملاحظة: app/index.html الحالي فيه وسوم PWA وسكربت sw.js؛ عند إعادة البناء من build/ أعد إضافتها.
