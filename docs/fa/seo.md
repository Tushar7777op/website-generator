# سئو

[English](../en/seo.md)

## چه چیزهایی ساخته می‌شود

با فعال بودن افزونهٔ `wg-seo` (در همهٔ پروژه‌های آغازین فعال است) هر صفحه
عنوان، توضیح متا، نشانی canonical همراه با `base_path`، تگ‌های Open Graph و
کارت توییتر، `og:locale` و جایگزین‌های `hreflang` و JSON-LD می‌گیرد:
`WebSite` در صفحهٔ اصلی، `BlogPosting` برای نوشته‌ها، `Product` با `Offer`
(قیمت به ریال) وقتی `wg-commerce` فعال است، و `BreadcrumbList`. بیلد همچنین
`robots.txt` را با اشاره به نقشهٔ سایت می‌نویسد.

توضیح متا از `description` یا `summary` صفحه گرفته می‌شود و اگر هیچ‌کدام
نباشد، از نخستین واژه‌های متن صفحه. صفحه‌های فهرست مجموعه و صفحه‌های برچسب یا
دسته به جای متن، فهرستی از پیوندها هستند؛ بنابراین اگر توضیح خودشان تعیین شده
باشد (برای فهرست مجموعه `content.collections.<name>.index.description`) از آن
استفاده می‌کنند و در غیر این صورت از `seo.default_description` یا
`site.description`.

## تنظیمات کل سایت

```yaml
seo:
  title_template: "{title} | {site}"
  default_description: Handmade gifts from small workshops.
  default_image: /assets/share.png
  twitter: {site: "@handle"}
  alternates: {en: "https://en.example.com"}
  robots: {disallow: ["/drafts/"]}
```

## تنظیمات هر صفحه

```yaml
---
title: Saffron gift box
description: Pure Qaenat saffron in a hand-painted box.
image: /assets/saffron.jpg
translations: {en: /en/saffron-gift-box/}
seo: {title: Saffron gift box, type: product}
noindex: false
---
```

`noindex: true` تگ noindex را اضافه می‌کند و صفحه را از نقشهٔ سایت بیرون می‌گذارد.

## فایل security.txt

فایل `/.well-known/security.txt` ([RFC 9116](https://www.rfc-editor.org/rfc/rfc9116))
به پژوهشگران امنیتی می‌گوید چگونه یک آسیب‌پذیری را گزارش کنند. این خروجی اختیاری
و به‌طور پیش‌فرض خاموش است، پس بیلدهای موجود تغییری نمی‌کنند. آن را با یک راه
تماس و یک زمان انقضا روشن کنید:

```yaml
security_txt:
  enabled: true
  contact: mailto:security@example.com   # or a list of URIs
  expires: "2027-12-31T23:59:59Z"         # ISO 8601, with a time zone
  encryption: https://example.com/pgp-key.txt
  acknowledgments: https://example.com/hall-of-fame
  preferred_languages: [en, fa]
  policy: https://example.com/security-policy
  hiring: https://example.com/jobs
```

بیلد آنگاه `output/.well-known/security.txt` را می‌نویسد. وقتی این گزینه روشن
است، `contact` و `expires` الزامی‌اند؛ نبودن راه تماس یا زمان انقضا، زمان
انقضای بدون منطقهٔ زمانی، مقداری که URI نیست، یا کلیدی ناشناخته بیلد را با خطای
پیکربندی متوقف می‌کند. همهٔ فیلدها به جز `preferred_languages` یک URI یا فهرستی
از URIها را می‌پذیرند. اگر `canonical` تعیین نشده باشد و `site.base_url` مقدار
داشته باشد، به شکل `<site.base_url>/.well-known/security.txt` نوشته می‌شود.
`wg check` فایل نبوده یا نادرست را خطا و زمان انقضای گذشته را هشدار گزارش می‌کند.

## در قالب خودتان

همه‌چیز را با یک خط در `base.html` چاپ کنید:

```django
{% if seo_head %}{{ seo_head|safe }}{% else %}<title>{{ page.title }}</title>{% endif %}
```
