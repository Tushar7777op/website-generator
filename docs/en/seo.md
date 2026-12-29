# SEO

[فارسی](../fa/seo.md)

## What you get

With the `wg-seo` extension enabled (it is in every starter) each page gets
a title, a meta description, a canonical URL that includes `base_path`,
Open Graph and Twitter card tags, `og:locale` and `hreflang` alternates, and
JSON-LD: `WebSite` on the home page, `BlogPosting` for posts, `Product` with
an `Offer` (price in rial) when `wg-commerce` is on, and a `BreadcrumbList`.
The build also writes `robots.txt` pointing at the sitemap.

The meta description comes from the page's `description` or `summary`, or
otherwise from the first words of its body. Collection index pages and tag or
category pages are lists of links rather than prose, so they use their own
description when one is set (`content.collections.<name>.index.description`
for a collection index) and otherwise `seo.default_description` or
`site.description`.

## Site-wide settings

```yaml
seo:
  title_template: "{title} | {site}"
  default_description: Handmade gifts from small workshops.
  default_image: /assets/share.png
  twitter: {site: "@handle"}
  alternates: {en: "https://en.example.com"}
  robots: {disallow: ["/drafts/"]}
```

## Per-page settings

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

`noindex: true` adds a `robots` noindex tag and leaves the page out of the
sitemap.

## security.txt

`/.well-known/security.txt` ([RFC 9116](https://www.rfc-editor.org/rfc/rfc9116))
tells security researchers how to report a vulnerability. It is optional and
off by default, so existing builds do not change. Turn it on with a contact
and an expiry timestamp:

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

The build then writes `output/.well-known/security.txt`. `contact` and
`expires` are required when the option is on; a missing contact or expiry, an
expiry without a time zone, a value that is not a URI, or an unknown key stops
the build with a configuration error. Every field except `preferred_languages`
accepts one URI or a list of URIs. When `canonical` is not set, it is written
as `<site.base_url>/.well-known/security.txt` if `site.base_url` is set.
`wg check` reports a missing or malformed file as an error and an expiry in
the past as a warning.

## In your own theme

Print everything with one line in `base.html`:

```django
{% if seo_head %}{{ seo_head|safe }}{% else %}<title>{{ page.title }}</title>{% endif %}
```
