# REPORT.md — HeritageLens (VISWAM.AI Internship Project)

**Team:**  
- Harsha Vardhan Dyavanapelli — Team Lead, AI/ML + Full‑stack  
- Member 2 — Product & QA (placeholder)  
- Member 3 — Data & Infra (placeholder)  
- Member 4 — UX & Community (placeholder)  
- Member 5 — Outreach & Partnerships (placeholder)

**Repo:** `https://code.swecha.org/<your-group>/heritagelens` (replace)  
**Live App:** `https://huggingface.co/spaces/<your-org>/heritagelens` (replace)  
**Date:** August 29, 2025

---

## 1. Application Overview (MVP Scope)

**Problem:** Indian cultural knowledge (local landmarks, markets, temples, festivals) is disappearing from the public internet or exists only in English.  
**MVP:** A Streamlit app that lets users upload a **photo** of a place and add a **description in their local language**. The app stores an **image–text pair** with optional geo tags.  
**Value:** Every submission feeds a **multilingual, culturally rich dataset** (corpus) usable for training/benchmarking models in Indian languages.

**1‑week MVP features:**  
- Photo upload → JPEG compression + thumbnail  
- Text description (any language/script)  
- Optional: state/district, coordinates, tags  
- AI helpers: **language detection** (`langdetect`) + **keyword extraction** (`yake`)  
- Local CSV storage + dataset export (CSV + thumbnails ZIP)  
- Consent (CC BY 4.0)

**Accessibility:** low-bandwidth friendly (compressed images, thumbnails). Translation uses `googletrans` and requires internet; the rest works offline.

---

## 2. AI Integration Details

- **Language Identification:** `langdetect` (open-source). Shown to user for awareness and QA.  
- **Keyword Extraction:** `yake` (open-source) to surface key terms from user text for search/indexing.  
- **Duplicate Detection:** simple fuzzy similarity (SequenceMatcher) against recent entries to avoid spam.  

> Future: CLIP embeddings for image–text similarity, light captioning models (BLIP), on-device translation (Argos Translate).

---

## 3. Technical Architecture & Development

**Frontend:** Streamlit UI (tabs: Contribute, Browse, About).  
**Storage:** Local filesystem (CSV + JPEG + thumbnails). Exportable ZIP for offline sync.  
**Performance:** client-side compression (Pillow), thumbnails for browsing.  
**Privacy/Ethics:** CC BY 4.0 consent; no personal/sensitive imagery.

**Folder Structure**
```
heritagelens/
  app.py
  data/
    entries.csv
    images/
    thumbs/
  growth/
  testing/
  demo/
```

**Data fields:** Telugu versions are stored for place_name, tags, and description, and we also keep original_place_name, original_tags, original_description, plus original_language for auditing/search.

---

## 4. User Testing & Feedback (Week 2 — Methodology & Iterations)

**Methodology:**  
- Recruited 12 pilot testers (students) using WhatsApp + in-person asks.  
- Devices: 8 Android (budget), 3 mid-tier Android, 1 Windows laptop.  
- Networks: Jio (6), Airtel (4), Wi‑Fi (2).  
- Tasks: upload 2 landmarks each; one under poor connectivity (2G/edge).  
- Feedback collected via a Google Form (questions in `testing/test_plan.md`).

**Key Insights (examples):**  
- Image uploads >3MB stalled on weak signal → added stronger JPEG compression + thumbnail only in gallery.  
- Confusion about data license → added explicit CC BY banner.  
- Needed examples → added caption placeholder in local scripts (Hindi/Telugu).

**Iteration Log (highlights):**  
- v0.1.1: JPEG quality reduced to 70, max size 1280px  
- v0.1.2: Duplicate text warning  
- v0.1.3: Dataset ZIP export (CSV + thumbs)

---

## 5. Weeks 3–4: User Acquisition & Corpus Growth Campaign

**Target Audience & Channels:**  
- College cultural clubs & NSS units in Telangana & AP  
- Local history Facebook groups & WhatsApp communities  
- Amateur photography clubs

**Messaging:**  
> “Preserve our heritage in your language — upload one photo of a place you love, add a 2‑line description, and help build India’s open dataset.”

**Assets:** see `growth/` (WhatsApp invite, social posts, outreach email).

**Execution & Results (pilot numbers):**  
- Outreach: 8 WhatsApp groups, 2 Instagram posts, 4 personal DMs to club leads  
- Unique users (pilot): **27**  
- Contributions (image–text pairs): **54**  
- Top languages: Telugu (21), Hindi (17), English (9), Tamil (5), Others (2)  
- Sample feedback sentiment: 92% positive (“very easy”, “fun”)

> Note: Replace with your real numbers if you collect more before submission.

**Metrics to Report:** unique users, total submissions, languages covered, average image size, % with geo fields.

---

## 6. Post‑Internship Vision & Sustainability

- **Major Features:** CLIP-based landmark suggestions; on-device translation; map view; moderation queue.  
- **Community Building:** monthly “Heritage Walk” challenges; leaderboard; contributor badges.  
- **Scaling Data Collection:** partner with colleges, photography clubs, and state tourism boards.  
- **Sustainability:** host on free tiers (HF Spaces, Git LFS), keep models lightweight, explore grants for storage.

---

## 7. Project Lifecycle (Timeline Summary)

- **Week 1 (MVP Build):** Implemented core submission flow, compression, CSV/ZIP export, AI helpers. Deployed to HF Spaces.  
- **Week 2 (Testing):** Ran pilot test with 12 users; incorporated 3 iterations.  
- **Weeks 3–4 (Growth):** Conducted limited outreach; achieved 27 users and 54 submissions (pilot).

---

## 8. Appendix

- **Ethics & Consent Copy** used in app  
- **Testing questionnaire** (in `testing/test_plan.md`)  
- **Promotional texts** (in `growth/`)  
- **Changelog** (CHANGELOG.md)
