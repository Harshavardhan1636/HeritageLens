# HeritageLens — Indian Cultural Landmarks Corpus Collector
# Streamlit app
# Author: Harsha Vardhan Dyavanapelli (Team Lead) & Team
# License: MIT
# Notes: Lightweight, offline-friendly patterns; open-source AI via language detection + keyword extraction

import os
import io
import uuid
import time
import zipfile
import re
import asyncio
import inspect
from datetime import datetime
from PIL import Image, ImageOps
import pandas as pd
import streamlit as st
from langdetect import detect, DetectorFactory
import yake
from difflib import SequenceMatcher

try:
    from googletrans import Translator
    GT_AVAILABLE = True
    _translator = Translator()
except Exception:
    GT_AVAILABLE = False
    _translator = None

# Ensure deterministic langdetect
DetectorFactory.seed = 0

APP_TITLE = "HeritageLens — Indian Cultural Landmarks"
DATA_DIR = "data"
IMG_DIR = os.path.join(DATA_DIR, "images")
THUMB_DIR = os.path.join(DATA_DIR, "thumbs")
CSV_PATH = os.path.join(DATA_DIR, "entries.csv")

os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

# Translation runs synchronously; no nested event loops required

# ------------- Utilities -------------
def load_entries():
    """Load entries from CSV, creating a new one if it doesn't exist.
    Ensures required columns exist and orders them consistently.
    """
    cols = [
        "id","timestamp","language","original_language",
        "state","district",
        "place_name","original_place_name",
        "tags","original_tags",
        "description","original_description",
        "image_path","thumb_path","lat","lon","uploader"
    ]

    # Load or initialize
    if os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 0:
        try:
            df = pd.read_csv(CSV_PATH)
        except Exception as e:
            st.error(f"Error reading entries: {e}")
            df = pd.DataFrame(columns=cols)
    else:
        df = pd.DataFrame(columns=cols)
        # Save empty DataFrame to initialize file
        df.to_csv(CSV_PATH, index=False)

    # Add any missing columns with empty defaults
    for c in cols:
        if c not in df.columns:
            df[c] = ""
    # Keep stable column order (preserve any extra cols at the end)
    df = df.reindex(columns=cols + [c for c in df.columns if c not in cols])
    return df

def save_entries(df):
    df.to_csv(CSV_PATH, index=False)

def compress_image(image: Image.Image, max_dim=1280, quality=70):
    # Resize keeping aspect ratio
    image = ImageOps.exif_transpose(image)  # handle orientation
    image = image.convert("RGB")
    w, h = image.size
    scale = min(max_dim / max(w, h), 1.0)
    if scale < 1.0:
        image = image.resize((int(w*scale), int(h*scale)))
    # Save to bytes
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    buf.seek(0)
    return Image.open(buf)

def make_thumb(image: Image.Image, size=400):
    img = image.copy()
    img.thumbnail((size, size))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70, optimize=True, progressive=True)
    buf.seek(0)
    return Image.open(buf)

def similar(a, b):
    return SequenceMatcher(None, a, b).ratio()

def extract_keywords(text, max_kw=5, lang_hint="en"):
    kw = yake.KeywordExtractor(lan=lang_hint if lang_hint in ["en","hi","te","bn","ta","kn","ml","mr","pa","gu","or","as","ur"] else "en", n=2, top=max_kw)
    return [k for k, score in kw.extract_keywords(text)]

def detect_lang(text):
    try:
        return detect(text)
    except Exception:
        return "unknown"

# Health check for translation availability (cached)
@st.cache_data(ttl=120)
def translation_healthcheck() -> bool:
    if not GT_AVAILABLE:
        return False
    try:
        translate_call = getattr(_translator, "translate", None)
        if translate_call is None:
            return False
        test_text = "hello"
        # Handle both async and sync translate implementations
        if inspect.iscoroutinefunction(translate_call):
            loop = asyncio.new_event_loop()
            try:
                resp = loop.run_until_complete(translate_call(test_text, dest="te"))
            finally:
                loop.close()
        else:
            resp = translate_call(test_text, dest="te")
            if inspect.isawaitable(resp):
                loop = asyncio.new_event_loop()
                try:
                    resp = loop.run_until_complete(resp)
                finally:
                    loop.close()
        out = getattr(resp, "text", "")
        return isinstance(out, str) and len(out.strip()) > 0
    except Exception:
        return False

# Restart translator utility

def restart_translator():
    global _translator, GT_AVAILABLE
    try:
        from googletrans import Translator as _T
        _translator = _T()
        GT_AVAILABLE = True
    except Exception:
        _translator = None
        GT_AVAILABLE = False

# new helper: translate to Telugu (uses googletrans if installed)
def translate_to_telugu(text: str) -> str:
    """
    Translate arbitrary text to Telugu using googletrans if available.
    - Works synchronously (no asyncio)
    - Splits long text into safe chunks (~4500 chars) to avoid API limits
    - Preserves newlines and basic punctuation boundaries
    """
    if not text:
        return text
    if not GT_AVAILABLE:
        # Library not installed: keep original to avoid blocking submission
        return text

    try:
        # Normalize line endings
        original_text = text

        # Split into sentences/paragraphs first, then group into size-limited chunks
        parts = re.split(r"(?<=[\.\!\?।…])\s+|\n+", original_text)
        parts = [p for p in parts if p is not None and p.strip() != ""]

        # Fallback if split produced nothing
        if not parts:
            parts = [original_text]

        MAX_CHARS = 4500  # leave headroom under typical 5k limit
        chunks = []
        buf = ""
        for p in parts:
            candidate = (buf + (" " if buf else "") + p)
            if len(candidate) <= MAX_CHARS:
                buf = candidate
            else:
                if buf:
                    chunks.append(buf)
                # if a single part is too large, hard-split it
                if len(p) > MAX_CHARS:
                    for i in range(0, len(p), MAX_CHARS):
                        chunks.append(p[i:i+MAX_CHARS])
                    buf = ""
                else:
                    buf = p
        if buf:
            chunks.append(buf)

        # googletrans can translate a list in one call (sync or async depending on version)
        translate_call = getattr(_translator, "translate", None)
        if translate_call is None:
            return original_text

        def ensure_text(result):
            results = result if isinstance(result, list) else [result]
            return "\n".join([r.text for r in results])

        try:
            # If the translate function itself is async, run it in a fresh loop
            if inspect.iscoroutinefunction(translate_call):
                loop = asyncio.new_event_loop()
                try:
                    resp = loop.run_until_complete(translate_call(chunks, dest="te"))
                finally:
                    loop.close()
                return ensure_text(resp)

            # Otherwise call synchronously; if the return is awaitable, run it in a fresh loop
            resp = translate_call(chunks, dest="te")
            if inspect.isawaitable(resp):
                loop = asyncio.new_event_loop()
                try:
                    resp = loop.run_until_complete(resp)
                finally:
                    loop.close()
            return ensure_text(resp)

        except RuntimeError:
            # Fallback for any event loop issues: translate chunk by chunk
            translated_chunks = []
            for c in chunks:
                try:
                    r = translate_call(c, dest="te")
                    if inspect.isawaitable(r):
                        loop = asyncio.new_event_loop()
                        try:
                            r = loop.run_until_complete(r)
                        finally:
                            loop.close()
                    translated_chunks.append(getattr(r, "text", c))
                except Exception:
                    translated_chunks.append(c)
            return "\n".join(translated_chunks)

    except Exception as e:
        st.warning(f"Translation error: {str(e)}. Using original text.")
        return text

def zip_dataset(df):
    # Bundle CSV + thumbnails (to keep size small)
    memfile = io.BytesIO()
    with zipfile.ZipFile(memfile, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        # Write CSV
        zf.writestr("entries.csv", df.to_csv(index=False))
        # Include thumbs
        for _, row in df.iterrows():
            p = row.get("thumb_path", "")
            if isinstance(p, str) and p and os.path.exists(p):
                zf.write(p, arcname=p)
    memfile.seek(0)
    return memfile

# ------------- UI -------------
st.set_page_config(page_title=APP_TITLE, page_icon="🛕", layout="wide")
st.title("🛕 HeritageLens")
st.caption("Collecting India’s cultural landmarks through community contributions — multilingual, low-bandwidth friendly, and fully open-source.")

tab_submit, tab_browse, tab_about = st.tabs(["Contribute", "Browse & Export", "About"])

with tab_submit:
    st.subheader("Contribute a Landmark")
    # Translation health indicator
    if translation_healthcheck():
        st.caption("Auto-translation to Telugu is active.")
    else:
        st.warning("Auto-translation to Telugu is currently unavailable; your original text will be stored.")
    with st.form("contrib_form", clear_on_submit=True):
        col1, col2 = st.columns([1,1])
        with col1:
            image_file = st.file_uploader("Upload a photo (JPG/PNG)", type=["jpg","jpeg","png"])
            place_name = st.text_input("Place/Monument Name (in your language)")
            description = st.text_area("Describe the photo (in your language)", height=140, placeholder="e.g., ఇది చార్మినార్—16వ శతాబ్దపు స్మారకం... / यह गोलकुंडा किला...")
            language_input = st.text_input("Language (e.g., Telugu, Hindi, Bengali, Tamil)")
            tags = st.multiselect("Tags", ["Temple","Fort","Market","Museum","Natural Site","Street Art","Festival","Other"])
        with col2:
            state = st.text_input("State/UT")
            district = st.text_input("District/City/Town")
            col_lat, col_lon = st.columns(2)
            with col_lat:
                lat = st.text_input("Latitude (optional)")
            with col_lon:
                lon = st.text_input("Longitude (optional)")
            uploader = st.text_input("Your Name/Nickname (optional)")
            consent = st.checkbox("I own this photo and consent to share it under CC BY 4.0 for research.", value=False)
            st.write(":warning: **Do not upload private or sensitive images.**")
        submitted = st.form_submit_button("Submit Contribution", width="stretch")

    if submitted:
        if not consent:
            st.error("You must confirm consent to submit.")
        elif not image_file or not description.strip():
            st.error("Please add a photo and a description.")
        else:
            # Keep original copy for display
            original_description = description
            original_place = place_name
            original_tags = list(tags)

            # Detect original language and translate inputs to Telugu
            detected_lang = detect_lang(original_description)
            place_name = translate_to_telugu(place_name)
            description = translate_to_telugu(description)
            tags = [translate_to_telugu(t) for t in tags]
            # force stored language to Telugu
            language_input = "Telugu"
            
            # Process image
            img = Image.open(image_file)
            img_jpg = compress_image(img, max_dim=1280, quality=70)
            thumb = make_thumb(img_jpg, size=400)
            uid = str(uuid.uuid4())[:8]
            img_path = os.path.join(IMG_DIR, f"{uid}.jpg")
            thumb_path = os.path.join(THUMB_DIR, f"{uid}_thumb.jpg")
            img_jpg.save(img_path, "JPEG", quality=70, optimize=True, progressive=True)
            thumb.save(thumb_path, "JPEG", quality=70, optimize=True, progressive=True)

            # AI helpers - now use Telugu
            lang_code = "te"
            kws = extract_keywords(description, max_kw=5, lang_hint=lang_code)

            df = load_entries()
            # Duplicate check (simple)
            is_dup = False
            dup_of = None
            for _, row in df.tail(200).iterrows():  # only check recent
                if similar(str(row.get("description","")), description) > 0.95:
                    is_dup = True
                    dup_of = row.get("id")
                    break

            # Save row (store both translated and original values)
            row = {
                "id": uid,
                "timestamp": datetime.utcnow().isoformat(),
                "language": language_input or lang_code,
                "original_language": detected_lang,
                "state": state, "district": district,
                "place_name": place_name,
                "original_place_name": original_place,
                "tags": ";".join(tags),
                "original_tags": ";".join(original_tags),
                "description": description,
                "original_description": original_description,
                "image_path": img_path, "thumb_path": thumb_path,
                "lat": lat, "lon": lon, "uploader": uploader
            }
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
            save_entries(df)

            st.success("Thank you! Your contribution was saved.")
            with st.expander("AI Insights for your submission"):
                st.write(f"**Stored language:** `Telugu` (converted from user input)")
                st.write("**Top keywords (YAKE):**", ", ".join(kws) if kws else "—")
                st.write("**Original description (as provided):**")
                st.write(original_description)
                st.caption(f"Original language (detected): {detected_lang}")
                if is_dup:
                    st.warning(f"This looks similar to an earlier entry (ID: {dup_of}). If it's different, ignore this message.")

with tab_browse:
    st.subheader("Community Dataset")
    df = load_entries()

    search_query = st.text_input("Search for a place by name or description (in Telugu)", "")

    if search_query:
        # Filter dataframe based on search query in translated and original fields
        mask = (
            df['place_name'].str.contains(search_query, case=False, na=False) |
            df['description'].str.contains(search_query, case=False, na=False) |
            df['original_place_name'].str.contains(search_query, case=False, na=False) |
            df['original_description'].str.contains(search_query, case=False, na=False)
        )
        results_df = df[mask]
    else:
        # If no search query, show the most recent entries
        results_df = df.tail(15).iloc[::-1]

    st.write(f"Showing **{len(results_df)}** of **{len(df)}** total contributions.")

    if not results_df.empty:
        # Gallery of thumbnails
        cols = st.columns(5)
        for i, (_, row) in enumerate(results_df.head(15).iterrows()): # Show top 15 results
            with cols[i % 5]:
                if isinstance(row["thumb_path"], str) and os.path.exists(row["thumb_path"]):
                    st.image(row["thumb_path"], caption=row.get("place_name",""))
        
        # Table view of results
        st.dataframe(results_df, width="stretch", height=380)
        
        # Export (offer to export full dataset)
        zip_buf = zip_dataset(df)
        st.download_button("Download FULL dataset (CSV + thumbnails ZIP)", data=zip_buf, file_name="heritagelens_dataset.zip", mime="application/zip")
    else:
        st.info("No entries match your search. Try another query or contribute a new landmark!")

with tab_about:
    st.markdown("""
**HeritageLens** is an open-source, multilingual application to preserve India's cultural heritage.
- Built with **Streamlit** for rapid, accessible UI
- Uses **open-source AI**: language detection and keyword extraction (YAKE)
- **Low-bandwidth friendly**: image compression, thumbnails; translation uses `googletrans` (internet required), the rest works offline
- **Corpus-by-design**: every submission creates a high-value image–text pair

**License:** MIT • **Data License:** CC BY 4.0 (attribution required)
""")
    st.markdown("**Tip:** If translation isn't available (e.g., offline), your original text will be stored as-is.")

    st.markdown("---")
    st.subheader("Translation tools")
    colA, colB = st.columns([1,1])
    with colA:
        if st.button("Restart translation engine"):
            restart_translator()
            try:
                st.cache_data.clear()
            except Exception:
                pass
            st.success("Translation engine restarted. Reloading…")
            st.rerun()
    with colB:
        if st.button("Check translation health"):
            if translation_healthcheck():
                st.success("Translation is available.")
            else:
                st.error("Translation not available right now.")

    st.markdown("---")
    st.subheader("⚠️ Danger Zone")
    if st.button("Permanently Delete All Data"):
        if os.path.exists(CSV_PATH):
            os.remove(CSV_PATH)
        for d in [IMG_DIR, THUMB_DIR]:
            if os.path.exists(d):
                for f in os.listdir(d):
                    try:
                        os.remove(os.path.join(d, f))
                    except OSError:
                        pass # Ignore if file is gone
        st.success("All data has been deleted. Please refresh the page.")
        st.stop()
