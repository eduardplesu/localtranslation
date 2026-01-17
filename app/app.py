from __future__ import annotations

import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from services.formats import allowed_extensions
from services.translator_client import ping_container_ready, translate_document_sync_to_file
from utils.pdf_utils import is_probably_scanned_pdf
from utils.sessions import clear_all_sessions, clear_session_dir, get_session_dir, new_session_id

# Load .env when running locally (Docker injects env vars via compose)
load_dotenv(override=False)

st.set_page_config(
    page_title="Document Translator (Container)",
    page_icon="🌍",
    layout="wide",
)

# --- Styling (simple, modern) ---
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.0rem; }
      .stDownloadButton button { font-weight: 600; }
      .stButton button { font-weight: 600; }
      .muted { color: rgba(49, 51, 63, 0.65); }
      .card { padding: 1rem 1.2rem; border: 1px solid rgba(49, 51, 63, 0.15); border-radius: 14px; }
      .kpi { font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Config ---
TRANSLATOR_BASE_URL = os.getenv("TRANSLATOR_BASE_URL", "http://localhost:5000").rstrip("/")
LANGUAGE_BASE_URL = os.getenv("LANGUAGE_BASE_URL", "http://localhost:5001").rstrip("/")
READ_BASE_URL = os.getenv("READ_BASE_URL", "http://localhost:5002").rstrip("/")

LANGUAGES = {
    "English": "en",
    "Romanian": "ro",
    "Russian": "ru",
    "Chinese (Simplified)": "zh-Hans",
}

# --- Supported formats (static fallback only; no call to /formats endpoint) ---
# Keep this list conservative and stable. Translator container will still validate on submit.
EXT_TO_CT_FALLBACK = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".html": "text/html",
}
ext_to_ct = dict(EXT_TO_CT_FALLBACK)
allowed_exts = allowed_extensions(ext_to_ct)

# --- Session state ---
if "session_id" not in st.session_state:
    st.session_state.session_id = new_session_id()
if "last_output_path" not in st.session_state:
    st.session_state.last_output_path = None
if "last_output_name" not in st.session_state:
    st.session_state.last_output_name = None
if "last_error" not in st.session_state:
    st.session_state.last_error = None


def _reset_session():
    """Clear session folder + reset stored output/errors, then generate a new session id."""
    old = st.session_state.session_id
    clear_session_dir(old)
    st.session_state.session_id = new_session_id()
    st.session_state.last_output_path = None
    st.session_state.last_output_name = None
    st.session_state.last_error = None


# --- Header ---
colA, colB = st.columns([0.72, 0.28], vertical_alignment="top")
with colA:
    st.title("🌍 Document Translator")
    st.markdown(
        "Translate a single document using **Azure Translator in containers** "
        "(with optional **Language auto-detect** and **Read OCR** for scanned PDFs). "
        "No authentication, one file at a time, same file format output."
    )
with colB:
    st.markdown(
        f"""
        <div class="card">
          <div class="kpi"><b>Session</b></div>
          <div class="muted" style="font-size: 0.85rem; word-break: break-all;">{st.session_state.session_id}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# --- Status bar ---
st.markdown("---")
status_cols = st.columns(3)

with status_cols[0]:
    ok = ping_container_ready(TRANSLATOR_BASE_URL)
    st.metric("Translator", "Ready" if ok else "Not ready")

with status_cols[1]:
    ok2 = ping_container_ready(LANGUAGE_BASE_URL)
    st.metric("Language Detect", "Ready" if ok2 else "Not ready")

with status_cols[2]:
    ok3 = ping_container_ready(READ_BASE_URL)
    st.metric("Vision Read (OCR)", "Ready" if ok3 else "Not ready")

# --- Main layout ---
left, right = st.columns([0.55, 0.45], vertical_alignment="top")

with left:
    st.subheader("1) Upload")
    uploaded = st.file_uploader(
        "Choose a file",
        type=allowed_exts if allowed_exts else None,
        accept_multiple_files=False,
        help="Uploader allows a stable fallback set. Translator will validate the file type on submit.",
    )

    st.subheader("2) Translation settings")
    target_label = st.selectbox("Target language", list(LANGUAGES.keys()), index=1)
    target_lang = LANGUAGES[target_label]

    auto_detect = st.toggle("Auto-detect source language", value=True)
    source_lang = None
    if not auto_detect:
        source_label = st.selectbox("Source language", list(LANGUAGES.keys()), index=0)
        source_lang = LANGUAGES[source_label]

    st.subheader("3) Actions")
    action_cols = st.columns(3)
    with action_cols[0]:
        translate_clicked = st.button(
            "Translate",
            type="primary",
            use_container_width=True,
            disabled=uploaded is None,
        )
    with action_cols[1]:
        if st.button("Clear session", use_container_width=True):
            _reset_session()
            st.rerun()
    with action_cols[2]:
        if st.button("Clear ALL", use_container_width=True):
            clear_all_sessions()
            _reset_session()
            st.rerun()

    st.markdown(
        "<div class='muted'>Tip: scanned PDFs will use OCR via the Vision Read container and may take longer.</div>",
        unsafe_allow_html=True,
    )

with right:
    st.subheader("Result")

    if uploaded is None:
        st.markdown("<div class='card muted'>Upload a file to get started.</div>", unsafe_allow_html=True)

    if translate_clicked and uploaded is not None:
        st.session_state.last_error = None
        session_dir = get_session_dir(st.session_state.session_id)
        input_path = session_dir / uploaded.name

        # Save upload to disk
        input_path.write_bytes(uploaded.getvalue())

        # UX hint for scanned PDFs
        if input_path.suffix.lower() == ".pdf" and is_probably_scanned_pdf(input_path):
            st.warning("This PDF looks like a scanned document. OCR will be used (slower).")

        ext = input_path.suffix.lower()
        content_type = ext_to_ct.get(ext, "application/octet-stream")

        safe_stem = input_path.stem
        out_name = f"{safe_stem}__{target_lang}{ext if ext else ''}"
        output_path = session_dir / out_name

        with st.status("Translating…", expanded=True) as s:
            st.write("Sending document to Translator container…")
            st.write(f"Endpoint: `{TRANSLATOR_BASE_URL}`")
            st.write(f"Target: `{target_lang}`")
            if source_lang:
                st.write(f"Source: `{source_lang}`")
            else:
                st.write("Source: auto-detect")

            try:
                t0 = time.time()
                translate_document_sync_to_file(
                    base_url=TRANSLATOR_BASE_URL,
                    input_path=input_path,
                    output_path=output_path,
                    target_language=target_lang,
                    source_language=source_lang,
                    content_type=content_type,
                )
                dt = time.time() - t0
                s.update(label=f"Done in {dt:.1f}s", state="complete")

                st.session_state.last_output_path = str(output_path)
                st.session_state.last_output_name = out_name

            except Exception as e:
                st.session_state.last_error = str(e)
                s.update(label="Translation failed", state="error")

    # Render last result
    if st.session_state.last_error:
        st.error("Translation failed.")
        with st.expander("Details"):
            st.code(st.session_state.last_error)

    if st.session_state.last_output_path and Path(st.session_state.last_output_path).exists():
        op = Path(st.session_state.last_output_path)
        st.success("Translated file is ready.")
        st.download_button(
            label="Download translated file",
            data=op.read_bytes(),
            file_name=st.session_state.last_output_name or op.name,
            mime=ext_to_ct.get(op.suffix.lower(), "application/octet-stream"),
            use_container_width=True,
        )
        st.markdown(
            f"<div class='muted'>Saved under session folder: <code>{op}</code></div>",
            unsafe_allow_html=True,
        )
