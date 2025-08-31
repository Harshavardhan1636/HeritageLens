# Changelog

## 0.2.0 — 2025-08-30
- Fixed Telugu translation for description: removed incorrect async usage, added robust synchronous chunked translation
- Store original fields and detected language (original_place_name, original_tags, original_description, original_language)
- Search now matches across both translated and original text
- Added `googletrans` to requirements and updated docs to reflect translation needs internet
- Minor About page wording tweaks

## 0.1.3 — 2025-08-29
- Dataset ZIP export (CSV + thumbnails)
- About page improvements

## 0.1.2 — 2025-08-29
- Duplicate text warning for near-identical descriptions

## 0.1.1 — 2025-08-29
- Stronger JPEG compression (quality 70), max dim 1280px
- Thumbnails-only gallery for faster browsing

## 0.1.0 — 2025-08-29
- Initial MVP: upload photo + local-language description
- Language detection (langdetect), keyword extraction (YAKE)
- CSV storage + consent flow
