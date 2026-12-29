---
title: Giving generated listing pages a real meta description
slug: listing-page-meta-descriptions
summary: An audit of what the built themes expose to crawlers and LLMs found one gap, generated listing pages whose descriptions were scraped from their lists of links, and how commit 599025d fixed it.
authors:
  - Artin Mobasher
date: 2026-12-29
description: How Website Generator stopped collection indexes, tag and category pages, and paginated listings from using scraped link lists as their meta, Open Graph and Twitter descriptions.
type: blog
layout: document
tags:
  - static-site-generators
  - seo
  - python
---

# Giving generated listing pages a real meta description

In my [previous post](/blog/url-sanitizer-fast-path/) I wrote about making the URL sanitizer in [Website Generator](https://github.com/artart222/website-generator) skip pages that cannot be dangerous. This one is about a smaller fix from the same round of work: the meta description of generated listing pages.

## The audit

I built the demo site with each of the five bundled themes and looked at what a crawler or an LLM would read: the `<title>` and meta description, canonical URLs, Open Graph and Twitter tags, JSON-LD, `sitemap.xml`, `robots.txt` and the optional `llms.txt`. Most of it was solid. Canonicals were absolute and included `base_path`, JSON-LD described the home page, posts and products, `robots.txt` pointed at the sitemap, and `llms.txt` listed the searchable pages with their summaries.

The gap was in descriptions, and only on pages the generator creates itself: collection index pages, tag and category pages, and the extra pages of a paginated listing.

## Where the description came from

`wg-seo` picks a description in this order: a page's `seo.description` override, its `description`, its `summary`, then the first words of the rendered body, and finally `seo.default_description` or `site.description`.

For a post, falling back to the body is reasonable, because the body is prose. A generated listing page has no prose of its own. Its body is a list of links: post titles, summaries, "View details" labels and pagination text. None of the listing pages had a description, summary or override, so all of them fell through to that list.

On this site, the blog index at `/blog/` described itself like this before the fix:

```html
<meta name="description" content="Bilingual defaults, path safety, and shared alt-text checks in Website Generator How Website Generator keeps Persian and English in parity, rejects escaping…">
```

The same text went into `og:description` and `twitter:description`, so it was also what a shared link showed.

On the generated 1,000-post blog used for the build benchmark, the blog index started with "Hello World Your first generated post. View details Post 111 Summary of post 111. View details …". Comparing that build before and after the fix, 403 pages changed their description: 101 blog listing pages (the index and 100 paginated pages), 201 tag pages and 101 category pages, counting pagination and the tag and category overview pages.

## The fix

Commit `599025d` marks generated listing pages, the ones flagged as a collection index or a taxonomy page, and skips the body text for them. Their description now comes from:

1. the page's own description, when one is configured, for example `content.collections.<name>.index.description` for a collection index;
2. otherwise `seo.default_description`;
3. otherwise `site.description`.

Posts and normal pages are unchanged and still fall back to their body text. This site sets `site.description: Portfolio and blog.`, so the blog index now reads:

```html
<meta name="description" content="Portfolio and blog.">
```

A site that wants a different description for its listings can set `seo.default_description`, or give a collection index its own `description`. The English and Persian SEO guides describe the new fallback.

## Try it

```bash
git clone https://github.com/artart222/website-generator.git
cd website-generator
python -m venv .venv
source .venv/bin/activate
python scripts/install_editable.py

wg init my-site --starter blog
cd my-site
wg build
wg check
```

The repository is MIT-licensed: [github.com/artart222/website-generator](https://github.com/artart222/website-generator), with documentation in [English](https://github.com/artart222/website-generator/tree/main/docs/en) and [فارسی](https://github.com/artart222/website-generator/tree/main/docs/fa).
