"""
Global Runtime UI Localization Engine for EcoReclaim AI Enterprise.
Translates 100% of Streamlit widgets, HTML cards, tabs, buttons, options,
DataFrame headers, and Plotly titles cleanly into any of the 12 supported languages
at O(1) dictionary speed with zero impact on internal application logic.
"""

from __future__ import annotations

import html as _html
import json
import os
import re
import threading
from functools import lru_cache
from typing import Any, Callable, Dict, List, Optional

_BUNDLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n_bundle.json")

_STYLE_SCRIPT_RE = re.compile(r"<(style|script)\b[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
_CODE_BLOCK_RE = re.compile(r"```.*?```|`[^`\n]+`", re.DOTALL)
_HTML_TAG_RE = re.compile(r"(<[^>]+>)")
_EMOJI_PFX_RE = re.compile(r"^([^\w\s.,:;!?()\[\]{}'\"/\-\\]+(?:\s+[^\w\s.,:;!?()\[\]{}'\"/\-\\]+)*\s+)(.+)$")
_CODE_SFX_RE = re.compile(r"^(.+?)(\s*\([A-Z]{2,6}(?:\s*·[^)]+)?\)|\s*\*|\s*:\s*)$")
_SHOWING_RE = re.compile(r"^(?:\*\*)?Showing\s+([\d,]+)\s+of\s+([\d,]+)\s+(records?|entries)(?:\*\*)?$", re.IGNORECASE)
_TABLE_STORED_RE = re.compile(r"^(?:\*\*)?Table\s+(.+?)\s+[—-]\s+([\d,]+)\s+total records stored permanently.*$", re.IGNORECASE)
_FOUND_CENTERS_RE = re.compile(r"^(?:###\s*)?(?:🏢\s*)?Found\s+\*\*?([\d,]+)\*\*?\s+Certified E-Waste Facilities in your proximity:?$", re.IGNORECASE)
_DB_TABLES_LBL_RE = re.compile(r"^SQLite DB\s*\((\d+)\s*Tables\)$", re.IGNORECASE)
_ENT_DB_SIZE_RE = re.compile(r"^Enterprise DB Size\s*\((\d+)\s*Tables\)$", re.IGNORECASE)
_PREP_BACKUP_RE = re.compile(r"^📦\s*Prepare Full DB Backup\s*\(([^)]+)\)$", re.IGNORECASE)
_DS_CNT_LINE_RE = re.compile(r"^([\d,]+)\s+(Dataset Rows|Processing Logs)$", re.IGNORECASE)
_REL_TBLS_LINE_RE = re.compile(r"^(\d+)\s+Relational Tables\s*·\s*(.+)$", re.IGNORECASE)
_DB_SB_CONN_RE = re.compile(r"^●\s*SQLITE DB\s*(CONNECTED|READY)\s*·\s*(\d+)\s*TABLES$", re.IGNORECASE)
_CLEANED_ROWS_RE = re.compile(r"^Cleaned Rows\s*\(([^)]+)\)$", re.IGNORECASE)
_NULLS_FIXED_RE = re.compile(r"^Nulls Fixed\s*\(([^)]+)\)$", re.IGNORECASE)
_FORECAST_M_RE = re.compile(r"^(\d+)M Forecast\s*\(([^)]+)\)$", re.IGNORECASE)
_TOTAL_M_REV_RE = re.compile(r"^Total\s+(\d+)M Revenue$", re.IGNORECASE)
_STEP1_CONV_RE = re.compile(
    r"^🔄\s*Step 1 Complete\s*[—-]\s*Format Normalized into Standard CSV &(?:amp;)? ZIP Bundle in\s*([\d.]+)\s*ms\s*\((.+)\)$",
    re.IGNORECASE,
)
_METAL_SCHED_RE = re.compile(
    r"^💎\s*View Complete Dataset Metal Schedule &(?:amp;)? Revenue Statement\s*\((.+)\)$",
    re.IGNORECASE,
)
_METAL_RATES_HDR_RE = re.compile(
    r"^📊\s*PRESENT METAL RATES\s*\(([^)]+)\)$",
    re.IGNORECASE,
)

# Widgets whose raw option strings are SQL names, language/country/currency keys, or pre-translated labels
_SKIP_OPTION_FORMAT_KEYS = {
    "nav_radio_selection",
    "sb_country_picker",
    "sb_language_picker",
    "sb_currency_picker",
    "dash_db_tbl_picker",
    "sql_tbl_picker",
    "db_page_tbl_picker",
    "db_page_row_lim",
    "db_page_sql_preset",
    "vault_tbl_picker",
    "auto_ds_db_tbl",
    "preset_sql",
    "astra_voice_persona",
    "rc_city_picker",
    "plog_cat",
    "plog_stat",
    "plog_scan",
    "aud_act",
    "aud_role",
}

_PROTECTED_TERMS = (
    "ECORECLAIM AI", "EcoReclaim AI", "Azhar", "Dr. Nisha S Amin",
    "Astra-GPT", "SQLite", "CPCB", "WEEE", "RoHS", "ISO 14001",
)

_ORIG_ST: Dict[str, Any] = {}
_ORIG_DG: Dict[str, Any] = {}
_TLS = threading.local()


@lru_cache(maxsize=1)
def _load_bundle() -> Dict[str, Dict[str, str]]:
    if not os.path.exists(_BUNDLE_PATH):
        return {}
    try:
        with open(_BUNDLE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


@lru_cache(maxsize=16)
def _get_lang_lookup(lang: str) -> Dict[str, Any]:
    bundle = _load_bundle()
    raw_map = dict(bundle.get(lang, {}))

    # Merge explicit UI_TEXT + TRANSLATIONS + NAV_LABELS from src.i18n
    try:
        from src.i18n import NAV_LABELS, TRANSLATIONS, UI_TEXT
        raw_map.update(TRANSLATIONS.get(lang, {}))
        raw_map.update(NAV_LABELS.get(lang, {}))
        en_ui = UI_TEXT.get("en", {})
        lg_ui = UI_TEXT.get(lang, {})
        for k, en_v in en_ui.items():
            if k in lg_ui and en_v and en_v not in raw_map:
                raw_map[en_v] = lg_ui[k]
    except Exception:
        pass

    ci_map: Dict[str, str] = {}
    core_map: Dict[str, str] = {}
    phrase_pairs: List[tuple] = []
    for k, v in raw_map.items():
        if not isinstance(k, str) or not isinstance(v, str) or not k.strip() or not v.strip():
            continue
        ks = k.strip()
        vs = v.strip()
        ci_map[ks.lower()] = vs
        # Emoji-stripped core mapping
        em = _EMOJI_PFX_RE.match(ks)
        if em:
            core_k = em.group(2).strip()
            vm = _EMOJI_PFX_RE.match(vs)
            core_v = vm.group(2).strip() if vm else vs
            core_map.setdefault(core_k.lower(), core_v)
        else:
            core_map.setdefault(ks.lower(), vs)
        # Only multi-word or >= 8 char distinct phrases + critical single-word UI labels
        if (len(ks) >= 8 and " " in ks) or ks in (
            "Inventory Rows in DB", "Saved Vault Records", "Logs & PCB Specs DB",
            "Developed by", "PROJECT GUIDE", "Total Devices", "Total Revenue",
            "CO₂ Abated", "Growth Rate", "Trees Equivalent", "Revenue/Device",
            "One-Cycle Value", "Net Profit", "Gross Value", "Processing Cost",
            "Classifications", "ML Models", "Dataset Rows", "Accuracy",
            "DEVICES", "LOGS", "CENTERS", "Database", "Tables", "Active",
            "Language", "Currency", "Classification", "Regression", "Auto-Detect",
            "Full", "Medium", "High", "Low", "Median", "Mean", "Zero", "Mode",
            "Models", "Engine", "GitHub", "rows", "UPTIME SLA", "Penalty", "Updated",
        ):
            phrase_pairs.append((ks, vs))

    phrase_pairs.sort(key=lambda kv: len(kv[0]), reverse=True)
    sub_re = None
    if phrase_pairs:
        sub_map = {k.lower(): v for k, v in phrase_pairs}
        pattern = "|".join(re.escape(k) for k, _ in phrase_pairs[:350])
        try:
            sub_re = (re.compile(r"(?<![A-Za-z0-9_])(" + pattern + r")(?![A-Za-z0-9_])", re.IGNORECASE), sub_map)
        except Exception:
            sub_re = None

    return {"exact": raw_map, "ci": ci_map, "core": core_map, "sub": sub_re}


def _lookup_exact(txt: str, tbl: Dict[str, Any]) -> Optional[str]:
    if not txt:
        return None
    s = txt.strip()
    if s in tbl["exact"]:
        return tbl["exact"][s]
    sl = s.lower()
    if sl in tbl["ci"]:
        return tbl["ci"][sl]
    if sl in tbl["core"]:
        return tbl["core"][sl]
    return None


def tr_phrase(text: Any, lang: str = "en") -> Any:
    """Translate a plain UI label/sentence quickly using exact + pattern + phrase matching."""
    if not isinstance(text, str) or not text or (lang or "en").lower() == "en":
        return text
    lang = lang.lower()
    stripped = _html.unescape(text).strip()
    if len(stripped) < 2 or not any("a" <= c.lower() <= "z" for c in stripped):
        return text
    if any(stripped.startswith(p) for p in ("http://", "https://", "data:", "SELECT ", "INSERT ", "CREATE ", "PRAGMA ")):
        return text
    if stripped in ("ECORECLAIM AI", "EcoReclaim AI", "Azhar", "Dr. Nisha S Amin", "ECORECLAIM AI ENTERPRISE"):
        return text

    tbl = _get_lang_lookup(lang)

    # 1. Exact / Case-insensitive hit
    hit = _lookup_exact(stripped, tbl)
    if hit:
        return hit

    # 2. Explicit dynamic template patterns with live numbers/units
    m_step1 = _STEP1_CONV_RE.match(stripped)
    if m_step1:
        ms_v, meta_v = m_step1.group(1), m_step1.group(2)
        pref = _lookup_exact("Step 1 Complete — Format Normalized into Standard CSV & ZIP Bundle in", tbl) or "Step 1 Complete — CSV/ZIP"
        return f"🔄 {pref} {ms_v} ms ({meta_v})"

    m_ms = _METAL_SCHED_RE.match(stripped)
    if m_ms:
        pref = _lookup_exact("View Complete Dataset Metal Schedule & Revenue Statement", tbl) or "Dataset Metal Schedule & Revenue"
        return f"💎 {pref} ({m_ms.group(1)})"

    m_mr = _METAL_RATES_HDR_RE.match(stripped)
    if m_mr:
        pref = _lookup_exact("PRESENT METAL RATES", tbl) or "PRESENT METAL RATES"
        return f"📊 {pref} ({m_mr.group(1)})"

    m_sb = _DB_SB_CONN_RE.match(stripped)
    if m_sb:
        n_t = m_sb.group(2)
        w_t = _lookup_exact("Tables", tbl) or "TABLES"
        return f"● SQLITE DB · {n_t} {w_t}"

    m_show = _SHOWING_RE.match(stripped)
    if m_show:
        a, b = m_show.group(1), m_show.group(2)
        w_show = _lookup_exact("Showing", tbl) or "Showing"
        w_rec = _lookup_exact("records", tbl) or "records"
        return f"**{w_show} {a} / {b} {w_rec}**"

    m_tbl = _TABLE_STORED_RE.match(stripped)
    if m_tbl:
        tname, cnt = m_tbl.group(1), m_tbl.group(2)
        w_rec = _lookup_exact("records", tbl) or "records"
        w_t = _lookup_exact("Tables", tbl) or "Table"
        return f"**{w_t} `{tname}`** — `{cnt}` {w_rec}"

    m_fc = _FOUND_CENTERS_RE.match(stripped)
    if m_fc:
        cnt = m_fc.group(1)
        w_c = _lookup_exact("Authorized Recycling Centers", tbl) or "Recycling Centers"
        return f"### 🏢 {w_c}: **{cnt}**"

    m_db = _DB_TABLES_LBL_RE.match(stripped)
    if m_db:
        n_t = m_db.group(1)
        w_t = _lookup_exact("Tables", tbl) or "Tables"
        return f"SQLite DB ({n_t} {w_t})"

    m_edb = _ENT_DB_SIZE_RE.match(stripped)
    if m_edb:
        n_t = m_edb.group(1)
        w_sz = _lookup_exact("Enterprise DB Size", tbl) or "Enterprise DB Size"
        w_t = _lookup_exact("Tables", tbl) or "Tables"
        return f"{w_sz} ({n_t} {w_t})"

    m_pb = _PREP_BACKUP_RE.match(stripped)
    if m_pb:
        w_pb = _lookup_exact("Prepare Full DB Backup", tbl) or "Prepare Full DB Backup"
        return f"📦 {w_pb} ({m_pb.group(1)})"

    m_dc = _DS_CNT_LINE_RE.match(stripped)
    if m_dc:
        w_lbl = _lookup_exact(m_dc.group(2), tbl) or m_dc.group(2)
        return f"{m_dc.group(1)} {w_lbl}"

    m_rt = _REL_TBLS_LINE_RE.match(stripped)
    if m_rt:
        w_rel = _lookup_exact("Relational Tables", tbl) or "Relational Tables"
        return f"{m_rt.group(1)} {w_rel} · {m_rt.group(2)}"

    m_cr = _CLEANED_ROWS_RE.match(stripped)
    if m_cr:
        base = _lookup_exact("Cleaned Rows", tbl) or "Cleaned Rows"
        return f"{base} ({m_cr.group(1)})"

    m_nf = _NULLS_FIXED_RE.match(stripped)
    if m_nf:
        base = _lookup_exact("Nulls Fixed", tbl) or "Nulls Fixed"
        return f"{base} ({m_nf.group(1)})"

    m_fm = _FORECAST_M_RE.match(stripped)
    if m_fm:
        w_fc = _lookup_exact("Forecast", tbl) or "Forecast"
        return f"{m_fm.group(1)}M {w_fc} ({m_fm.group(2)})"

    m_tm = _TOTAL_M_REV_RE.match(stripped)
    if m_tm:
        w_tr = _lookup_exact("Total Revenue", tbl) or "Total Revenue"
        return f"{m_tm.group(1)}M {w_tr}"

    m_act = re.match(r"^📊\s*Active:\s*\*\*([\d,]+)\*\*\s*rows$", stripped, re.IGNORECASE)
    if m_act:
        w_a = _lookup_exact("Active", tbl) or "Active"
        w_r = _lookup_exact("rows", tbl) or "rows"
        return f"📊 {w_a}: **{m_act.group(1)}** {w_r}"

    m_emp = re.match(r"^(?:📭\s*)?Table\s+([^\s]+)\s+(?:is currently empty|has no saved user records yet)\s*[—-]\s*(.+)$", stripped, re.IGNORECASE)
    if m_emp:
        w_t = _lookup_exact("Tables", tbl) or "Table"
        w_rest = _lookup_exact("Table is currently empty — once you use this feature, records are permanently saved here!", tbl) or m_emp.group(2)
        return f"📭 {w_t} {m_emp.group(1)}: {w_rest}"

    # 3. Handle prefix emoji, bold wrapper (**...**), numbered-list prefix ("1. "), outer parens, and suffixes like " (INR)" or ":"
    pfx = ""
    work = stripped
    em = _EMOJI_PFX_RE.match(work)
    if em:
        pfx = em.group(1)
        work = em.group(2).strip()
        hit_e = _lookup_exact(work, tbl)
        if hit_e:
            return f"{pfx}{hit_e}"

    if work.startswith("**") and work.endswith("**") and len(work) > 5:
        inner_b = work[2:-2].strip()
        hit_b = _lookup_exact(inner_b, tbl)
        if hit_b:
            return f"{pfx}**{hit_b}**"

    m_num = re.match(r"^(\d+\.\s+)(.+)$", work)
    if m_num:
        pfx = f"{pfx}{m_num.group(1)}"
        work = m_num.group(2).strip()
        hit_n = _lookup_exact(work, tbl)
        if hit_n:
            return f"{pfx}{hit_n}"

    if work.startswith("(") and work.endswith(")") and len(work) > 3:
        inner_p = work[1:-1].strip()
        hit_p = _lookup_exact(inner_p, tbl)
        if hit_p:
            return f"{pfx}({hit_p})"

    sfx = ""
    sm = _CODE_SFX_RE.match(work)
    if sm:
        core_w, sfx_w = sm.group(1).strip(), sm.group(2)
        hit_s = _lookup_exact(core_w, tbl)
        if hit_s:
            return f"{pfx}{hit_s}{sfx_w}"

    # 4. Split multi-part phrases joined by " • " or " | " or " — "
    for sep in (" • ", " | ", " — ", " · "):
        if sep in work:
            parts = [tr_phrase(pt, lang) for pt in work.split(sep)]
            return pfx + sep.join(parts)

    # 4B. Translate "Label: DynamicValue" segments cleanly (e.g. "Total Gross Value: $33,463.64")
    if ": " in work and "://" not in work:
        _lk, _rv = work.split(": ", 1)
        _lk_clean = _lk.strip().strip("*").strip()
        _hit_l = _lookup_exact(_lk_clean, tbl)
        if _hit_l:
            _rv_tr = tr_phrase(_rv, lang)
            _bold_w = "**" if (_lk.strip().startswith("**") or _lk.strip().endswith("**")) else ""
            return f"{pfx}{_bold_w}{_hit_l}:{_bold_w} {_rv_tr}"

    # 5. Sub-phrase substitution across longer text sentences (safe longest-first)
    sub_info = tbl.get("sub")
    if sub_info:
        sub_re, sub_map = sub_info
        replaced = sub_re.sub(lambda m: sub_map.get(m.group(1).lower(), m.group(1)), work)
        if replaced != work:
            return f"{pfx}{replaced}"

    return text


def tr_markup(text: Any, lang: str = "en") -> Any:
    """Safely translate Markdown or HTML strings while leaving CSS, <style>, <script>, URLs & tags untouched."""
    if not isinstance(text, str) or not text or (lang or "en").lower() == "en":
        return text
    lang = lang.lower()

    # Protect <style>...</style> and <script>...</script> blocks
    stash: List[str] = []

    def _stash_fn(m):
        idx = len(stash)
        stash.append(m.group(0))
        return f"\x00STASH_{idx}\x00"

    safe = _STYLE_SCRIPT_RE.sub(_stash_fn, text)
    safe = _CODE_BLOCK_RE.sub(_stash_fn, safe)

    # Pure CSS or whitespace-only -> skip immediately
    no_stash = re.sub(r"\x00STASH_\d+\x00", "", safe).strip()
    if not no_stash or not any("a" <= c.lower() <= "z" for c in no_stash):
        return text

    if "<" in safe and ">" in safe:
        tokens = _HTML_TAG_RE.split(safe)
        out_tokens = []
        for tk in tokens:
            if not tk:
                continue
            if tk.startswith("<") and tk.endswith(">"):
                out_tokens.append(tk)
            elif "\x00STASH_" in tk:
                # Translate text around stash placeholders
                sub_parts = re.split(r"(\x00STASH_\d+\x00)", tk)
                out_tokens.append("".join(
                    sp if (sp.startswith("\x00STASH_") or not sp.strip())
                    else _preserve_edges(sp, tr_phrase(sp.strip(), lang))
                    for sp in sub_parts
                ))
            else:
                if tk.strip():
                    out_tokens.append(_preserve_edges(tk, tr_phrase(tk.strip(), lang)))
                else:
                    out_tokens.append(tk)
        translated = "".join(out_tokens)
    else:
        # Plain Markdown line by line (keeping #, -, >, ** prefixes cleanly)
        out_lines = []
        for line in safe.splitlines():
            ls = line.strip()
            if not ls or ls.startswith("\x00STASH_") or ls.startswith("---"):
                out_lines.append(line)
                continue
            # Direct phrase lookup first (catches entire titles/sentences cleanly)
            direct = tr_phrase(ls, lang)
            if direct != ls:
                out_lines.append(_preserve_edges(line, direct))
                continue
            # Strip leading markdown markers (#, -, *, 1.) & translate content
            mm = re.match(r"^(\s*(?:#{1,6}\s+|[-*>]\s+|\d+\.\s+))(.+)$", line)
            if mm:
                lead, body_part = mm.group(1), mm.group(2)
                out_lines.append(lead + tr_phrase(body_part, lang))
            else:
                out_lines.append(_preserve_edges(line, tr_phrase(ls, lang)))
        translated = "\n".join(out_lines)

    for idx, orig in enumerate(stash):
        translated = translated.replace(f"\x00STASH_{idx}\x00", orig)
    return translated


def _preserve_edges(orig_raw: str, translated_core: str) -> str:
    lead = orig_raw[: len(orig_raw) - len(orig_raw.lstrip())]
    trail = orig_raw[len(orig_raw.rstrip()) :]
    return f"{lead}{translated_core}{trail}"


def _translate_opt(val: Any, lang: str) -> str:
    s = str(val)
    if lang == "en":
        return s
    return str(tr_phrase(s, lang))


def apply_rtl_if_needed(st_mod: Any, lang: str) -> None:
    """Inject lightweight RTL styling automatically when Arabic or Urdu is active."""
    if (lang or "en").lower() in ("ar", "ur"):
        orig_md = _ORIG_ST.get("markdown") or getattr(st_mod, "markdown", None)
        if orig_md is not None:
            orig_md(
                "<style>"
                "section.main, [data-testid='stSidebar'] { direction: rtl; text-align: right; }"
                "code, pre, [data-testid='stDataFrame'] { direction: ltr; text-align: left; }"
                "</style>",
                unsafe_allow_html=True,
            )


def patch_streamlit_for_i18n(st_mod: Any, get_lang_fn: Callable[[], str]) -> None:
    """Wrap st & DeltaGenerator methods idempotently with a thread-local re-entrancy guard."""
    try:
        from streamlit.delta_generator import DeltaGenerator as _DG
    except Exception:
        _DG = None

    _ALL_METHODS = (
        "markdown", "title", "header", "subheader", "caption",
        "info", "success", "warning", "error", "spinner",
        "button", "download_button", "checkbox", "toggle",
        "text_input", "text_area", "number_input", "slider",
        "file_uploader", "audio_input", "chat_input", "expander", "metric",
        "tabs", "selectbox", "multiselect", "radio",
        "dataframe", "plotly_chart",
    )
    if not _ORIG_ST:
        for name in _ALL_METHODS:
            if hasattr(st_mod, name):
                _ORIG_ST[name] = getattr(st_mod, name)
    if _DG is not None and not _ORIG_DG:
        for name in _ALL_METHODS:
            if hasattr(_DG, name):
                _ORIG_DG[name] = getattr(_DG, name)

    def _cur_lang() -> str:
        try:
            return (get_lang_fn() or "en").lower()
        except Exception:
            return "en"

    def _run_guarded(fn, *args, **kwargs):
        _TLS.active = True
        try:
            return fn(*args, **kwargs)
        finally:
            _TLS.active = False

    def _wrap_markup(fn, is_method: bool = False):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            args_l = list(args)
            idx = 1 if is_method else 0
            if lg != "en" and len(args_l) > idx and isinstance(args_l[idx], str):
                args_l[idx] = tr_markup(args_l[idx], lg)
            elif lg != "en" and isinstance(kwargs.get("body"), str):
                kwargs["body"] = tr_markup(kwargs["body"], lg)
            return _run_guarded(fn, *args_l, **kwargs)
        return _inner

    def _wrap_first_str(fn, is_method: bool = False, translate_help: bool = True, translate_placeholder: bool = True):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            args_l = list(args)
            idx = 1 if is_method else 0
            if lg != "en":
                if len(args_l) > idx and isinstance(args_l[idx], str):
                    args_l[idx] = tr_phrase(args_l[idx], lg)
                elif isinstance(kwargs.get("label"), str):
                    kwargs["label"] = tr_phrase(kwargs["label"], lg)
                if translate_help and isinstance(kwargs.get("help"), str):
                    kwargs["help"] = tr_phrase(kwargs["help"], lg)
                if translate_placeholder and isinstance(kwargs.get("placeholder"), str):
                    kwargs["placeholder"] = tr_phrase(kwargs["placeholder"], lg)
            return _run_guarded(fn, *args_l, **kwargs)
        return _inner

    def _wrap_tabs(fn, is_method: bool = False):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            args_l = list(args)
            idx = 1 if is_method else 0
            if lg != "en":
                if len(args_l) > idx and isinstance(args_l[idx], (list, tuple)):
                    args_l[idx] = [tr_phrase(t, lg) if isinstance(t, str) else t for t in args_l[idx]]
                elif isinstance(kwargs.get("tabs"), (list, tuple)):
                    kwargs["tabs"] = [tr_phrase(t, lg) if isinstance(t, str) else t for t in kwargs["tabs"]]
            return _run_guarded(fn, *args_l, **kwargs)
        return _inner

    def _wrap_select_or_radio(fn, is_method: bool = False):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            k = str(kwargs.get("key") or "")
            args_l = list(args)
            idx = 1 if is_method else 0
            if lg != "en":
                if len(args_l) > idx and isinstance(args_l[idx], str):
                    args_l[idx] = tr_phrase(args_l[idx], lg)
                elif isinstance(kwargs.get("label"), str):
                    kwargs["label"] = tr_phrase(kwargs["label"], lg)
                if isinstance(kwargs.get("help"), str):
                    kwargs["help"] = tr_phrase(kwargs["help"], lg)
                if k not in _SKIP_OPTION_FORMAT_KEYS and "_target_" not in k:
                    if "format_func" not in kwargs:
                        kwargs["format_func"] = lambda v, _l=lg: _translate_opt(v, _l)
                    elif k in ("vault_tbl_picker", "db_page_vault_sel"):
                        orig_ff = kwargs["format_func"]
                        kwargs["format_func"] = lambda v, _l=lg, _of=orig_ff: _translate_opt(_of(v), _l)
            return _run_guarded(fn, *args_l, **kwargs)
        return _inner

    def _wrap_dataframe(fn, is_method: bool = False):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            args_l = list(args)
            idx = 1 if is_method else 0
            if lg != "en":
                data_obj = args_l[idx] if len(args_l) > idx else kwargs.get("data")
                if data_obj is not None:
                    try:
                        import pandas as _pd
                        if isinstance(data_obj, _pd.DataFrame) and not data_obj.empty:
                            tbl = _get_lang_lookup(lg)
                            new_cols = {}
                            for c in data_obj.columns:
                                cs = str(c)
                                if " " in cs or "(" in cs or _lookup_exact(cs, tbl):
                                    new_cols[c] = tr_phrase(cs, lg)
                            if new_cols:
                                renamed = data_obj.rename(columns=new_cols)
                                if len(args_l) > idx:
                                    args_l[idx] = renamed
                                else:
                                    kwargs["data"] = renamed
                    except Exception:
                        pass
            return _run_guarded(fn, *args_l, **kwargs)
        return _inner

    def _wrap_plotly(fn, is_method: bool = False):
        def _inner(*args, **kwargs):
            if getattr(_TLS, "active", False):
                return fn(*args, **kwargs)
            lg = _cur_lang()
            idx = 1 if is_method else 0
            fig = args[idx] if len(args) > idx else kwargs.get("figure_or_data")
            if lg != "en" and fig is not None:
                try:
                    lay = getattr(fig, "layout", None)
                    if lay is not None:
                        t_txt = getattr(getattr(lay, "title", None), "text", None)
                        if isinstance(t_txt, str) and t_txt:
                            fig.update_layout(title_text=tr_phrase(t_txt, lg))
                        for ax in ("xaxis", "yaxis"):
                            ax_obj = getattr(lay, ax, None)
                            ax_t = getattr(getattr(ax_obj, "title", None), "text", None)
                            if isinstance(ax_t, str) and ax_t:
                                fig.update_layout(**{f"{ax}_title_text": tr_phrase(ax_t, lg)})
                except Exception:
                    pass
            return _run_guarded(fn, *args, **kwargs)
        return _inner

    def _apply_wraps(target: Any, orig_map: Dict[str, Any], is_method: bool) -> None:
        for nm in ("markdown", "title", "header", "subheader", "caption", "info", "success", "warning", "error"):
            if nm in orig_map:
                setattr(target, nm, _wrap_markup(orig_map[nm], is_method=is_method))
        for nm in ("spinner", "button", "download_button", "checkbox", "toggle", "text_input", "text_area", "number_input", "slider", "file_uploader", "audio_input", "chat_input", "expander", "metric"):
            if nm in orig_map:
                setattr(target, nm, _wrap_first_str(orig_map[nm], is_method=is_method))
        if "tabs" in orig_map:
            target.tabs = _wrap_tabs(orig_map["tabs"], is_method=is_method)
        for nm in ("selectbox", "multiselect", "radio"):
            if nm in orig_map:
                setattr(target, nm, _wrap_select_or_radio(orig_map[nm], is_method=is_method))
        if "dataframe" in orig_map:
            target.dataframe = _wrap_dataframe(orig_map["dataframe"], is_method=is_method)
        if "plotly_chart" in orig_map:
            target.plotly_chart = _wrap_plotly(orig_map["plotly_chart"], is_method=is_method)

    _apply_wraps(st_mod, _ORIG_ST, is_method=False)
    if _DG is not None and _ORIG_DG:
        _apply_wraps(_DG, _ORIG_DG, is_method=True)
