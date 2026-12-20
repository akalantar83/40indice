# محله‌نما

نسخهٔ توسعه‌یافتهٔ `akalantar83/40indices` برای بررسی ۴۰ شاخص محله‌ای با React، TypeScript، TanStack Start، Leaflet و Drizzle روی Netlify Database.

با Node 24 و pnpm در پروژهٔ متصل به Netlify، `pnpm install` و سپس `netlify dev --port 8889` را اجرا کنید. برای بارگذاری داده‌های محلی در پایانهٔ دوم `env -u NETLIFY_DB_URL netlify db migrations apply` را اجرا کنید. پژوهش آنلاین برای یافتن و واکاوی منابع از Tavily و Firecrawl استفاده می‌کند و سپس داده‌ها را با سرویس سازگار با OpenAI در نشانی https://jarvisai.to/v1 و مدل gpt-6-astra استخراج می‌کند. کلیدها از متغیرهای محیطی TAVILY_API_KEY، FIRECRAWL_API_KEY و JARVIS_API_KEY خوانده می‌شوند.

داده‌ها از OpenStreetMap (Geofabrik، ۱۷ دسامبر ۲۰۲۶، ODbL)، WorldPop 2025 R2025A، FarhadMZ/iran-geo-database (MIT)، sajaddp/list-of-cities-in-Iran (GPLv3) و GeoNames (CC BY 4.0) استخراج شدند. مجوزهای تکمیلی در `public` هستند. فایل‌های خام حجیم در پروژه نیستند. ۱۲٬۰۶۸ رکورد مکانی نشان‌دهندهٔ تعداد محله‌های رسمی یا یکتا نیستند. شعاع تحلیلی ۶۰۰ متری مرز محله نیست و جمعیت مدل‌شده جایگزین سرشماری نیست.
