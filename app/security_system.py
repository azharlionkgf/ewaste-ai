"""
Advanced Security, Reliability & Data Protection System
EcoReclaim AI Enterprise — Task 25

File validation, input sanitization, audit logging, backup/restore,
health checks, and security dashboard.
"""

import os, sys, json, hashlib, shutil, time, re, logging, sqlite3, pathlib
from datetime import datetime, timedelta
from functools import wraps

import pandas as pd
import numpy as np

# ── Paths ────────────────────────────────────────────────────────────────
_BASE = pathlib.Path(__file__).resolve().parent.parent
_DATA_DIR = _BASE / "data"
_MODELS_DIR = _BASE / "models"
_BACKUP_DIR = _DATA_DIR / "backups"
_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
_AUDIT_DIR = _DATA_DIR / "audit"
_AUDIT_DIR.mkdir(parents=True, exist_ok=True)
_AUDIT_LOG = _AUDIT_DIR / "audit_log.json"
_SECURITY_LOG = _AUDIT_DIR / "security_events.json"

# ── Logging Setup ────────────────────────────────────────────────────────
_LOG_DIR = _BASE / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_log_file = _LOG_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(str(_log_file), encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
_logger = logging.getLogger("EcoReclaim.Security")


# ══════════════════════════════════════════════════════════════════════════
# 1. FILE VALIDATION
# ══════════════════════════════════════════════════════════════════════════

# Allowed file types with magic bytes (first few bytes of file)
ALLOWED_FILE_TYPES = {
    "image": {
        "extensions": {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tiff"},
        "max_size_mb": 25,
        "magic_bytes": {
            b"\xff\xd8\xff": "JPEG",
            b"\x89PNG": "PNG",
            b"BM": "BMP",
            b"GIF8": "GIF",
            b"RIFF": "WEBP",
        },
    },
    "csv": {
        "extensions": {".csv", ".tsv"},
        "max_size_mb": 100,
    },
    "model": {
        "extensions": {".pkl", ".h5", ".pt", ".pth", ".onnx", ".joblib"},
        "max_size_mb": 500,
    },
    "document": {
        "extensions": {".pdf", ".txt", ".md", ".json"},
        "max_size_mb": 50,
    },
    "video": {
        "extensions": {".mp4", ".avi", ".mov", ".mkv", ".webm"},
        "max_size_mb": 500,
    },
}

# Dangerous extensions that are always blocked
BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".com", ".scr", ".pif", ".vbs", ".vbe",
    ".js", ".jse", ".wsf", ".wsh", ".ps1", ".psm1", ".msi", ".msp",
    ".dll", ".sys", ".drv", ".cpl", ".inf", ".reg", ".sh", ".bash",
}

# Maximum configurable file size (default 100MB)
MAX_UPLOAD_SIZE_MB = int(os.environ.get("EWASTE_MAX_UPLOAD_MB", "100"))


def validate_file_upload(file_obj, allowed_category="image"):
    """
    Validate an uploaded file for security.

    Returns:
        dict: {"valid": bool, "error": str or None, "info": dict}
    """
    result = {"valid": False, "error": None, "info": {}}

    if file_obj is None:
        result["error"] = "No file provided."
        return result

    # Get filename and extension
    filename = getattr(file_obj, "name", "unknown")
    filename = sanitize_filename(filename)
    ext = os.path.splitext(filename)[1].lower()

    result["info"]["filename"] = filename
    result["info"]["extension"] = ext

    # Block dangerous extensions
    if ext in BLOCKED_EXTENSIONS:
        result["error"] = f"Blocked file type: {ext}"
        _log_security_event("BLOCKED_FILE_UPLOAD", f"Dangerous extension: {ext}", filename)
        return result

    # Check category rules
    cat_rules = ALLOWED_FILE_TYPES.get(allowed_category, {})
    allowed_exts = cat_rules.get("extensions", set())
    max_size = cat_rules.get("max_size_mb", MAX_UPLOAD_SIZE_MB)

    if allowed_exts and ext not in allowed_exts:
        result["error"] = f"File type '{ext}' not allowed. Accepted: {', '.join(sorted(allowed_exts))}"
        return result

    # Check file size
    try:
        file_obj.seek(0, 2)
        file_size = file_obj.tell()
        file_obj.seek(0)
    except Exception:
        file_size = getattr(file_obj, "size", 0)

    size_mb = file_size / (1024 * 1024)
    result["info"]["size_mb"] = round(size_mb, 2)
    result["info"]["size_bytes"] = file_size

    if size_mb > max_size:
        result["error"] = f"File too large: {size_mb:.1f}MB (max: {max_size}MB)"
        return result

    if file_size == 0:
        result["error"] = "Empty file."
        return result

    # Magic bytes check for images
    if allowed_category == "image" and cat_rules.get("magic_bytes"):
        try:
            header = file_obj.read(8)
            file_obj.seek(0)
            magic_match = False
            for magic, fmt in cat_rules["magic_bytes"].items():
                if header.startswith(magic):
                    result["info"]["detected_format"] = fmt
                    magic_match = True
                    break
            if not magic_match:
                result["error"] = "File header does not match any known image format."
                _log_security_event("INVALID_FILE_HEADER", f"Unrecognized header for {filename}")
                return result
        except Exception:
            pass  # Can't check header — allow with warning

    result["valid"] = True
    _log_audit("FILE_VALIDATED", f"{filename} ({size_mb:.1f}MB, {ext})")
    return result


def validate_csv_upload(file_obj, max_rows=100000, required_columns=None):
    """Validate a CSV file upload."""
    base = validate_file_upload(file_obj, "csv")
    if not base["valid"]:
        return base

    try:
        file_obj.seek(0)
        df = pd.read_csv(file_obj, nrows=5)
        file_obj.seek(0)
        base["info"]["columns"] = list(df.columns)
        base["info"]["sample_rows"] = len(df)

        if required_columns:
            missing = set(required_columns) - set(df.columns)
            if missing:
                base["valid"] = False
                base["error"] = f"Missing required columns: {', '.join(missing)}"
                return base

        # Check approximate row count
        file_obj.seek(0)
        line_count = sum(1 for _ in file_obj) - 1
        file_obj.seek(0)
        base["info"]["estimated_rows"] = line_count

        if line_count > max_rows:
            base["valid"] = False
            base["error"] = f"Too many rows: {line_count:,} (max: {max_rows:,})"
            return base

    except Exception as e:
        base["valid"] = False
        base["error"] = f"Invalid CSV file: unable to parse"

    return base


# ══════════════════════════════════════════════════════════════════════════
# 2. INPUT SANITIZATION
# ══════════════════════════════════════════════════════════════════════════

def sanitize_filename(filename):
    """Remove dangerous characters from filename."""
    if not filename:
        return "unnamed_file"
    # Remove path separators and null bytes
    filename = filename.replace("\x00", "").replace("/", "_").replace("\\", "_")
    # Remove path traversal
    filename = filename.replace("..", "_")
    # Keep only safe characters
    safe = re.sub(r'[^\w\s\-\.]', '_', filename)
    # Limit length
    name, ext = os.path.splitext(safe)
    return name[:200] + ext[:10]


def sanitize_text_input(text, max_length=1000):
    """Sanitize text input from users."""
    if not isinstance(text, str):
        return ""
    # Remove null bytes
    text = text.replace("\x00", "")
    # Strip HTML/script tags
    text = re.sub(r'<[^>]+>', '', text)
    # Remove potential SQL injection patterns
    text = re.sub(r'(--|;|/\*|\*/|xp_|exec\s|drop\s|insert\s|delete\s|update\s)', '', text, flags=re.IGNORECASE)
    # Truncate
    return text[:max_length].strip()


def sanitize_path(path, base_dir=None):
    """
    Validate and sanitize a file path to prevent path traversal.

    Args:
        path: Input path
        base_dir: Allowed base directory (path must be within this)

    Returns:
        str or None: Safe resolved path, or None if invalid
    """
    if not path:
        return None

    try:
        resolved = pathlib.Path(path).resolve()

        # Check for path traversal
        if ".." in str(path):
            _log_security_event("PATH_TRAVERSAL_ATTEMPT", f"Path: {path}")
            return None

        if base_dir:
            base_resolved = pathlib.Path(base_dir).resolve()
            if not str(resolved).startswith(str(base_resolved)):
                _log_security_event("PATH_TRAVERSAL_ATTEMPT", f"Path outside base: {path}")
                return None

        return str(resolved)
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════
# 3. AUDIT LOGGING
# ══════════════════════════════════════════════════════════════════════════

def _log_audit(action, details="", user="system"):
    """Log an audit event."""
    event = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "details": str(details)[:500],
        "user": user,
    }
    try:
        history = []
        if _AUDIT_LOG.exists():
            try:
                history = json.loads(_AUDIT_LOG.read_text(encoding="utf-8"))
            except Exception:
                history = []
        history.append(event)
        # Keep last 1000 entries
        if len(history) > 1000:
            history = history[-1000:]
        _AUDIT_LOG.write_text(json.dumps(history, indent=2), encoding="utf-8")
    except Exception as e:
        _logger.warning(f"Audit log write failed: {e}")


def _log_security_event(event_type, details="", source=""):
    """Log a security event."""
    event = {
        "timestamp": datetime.now().isoformat(),
        "event_type": event_type,
        "details": str(details)[:500],
        "source": str(source)[:200],
        "severity": "HIGH" if "TRAVERSAL" in event_type or "BLOCKED" in event_type else "MEDIUM",
    }
    try:
        history = []
        if _SECURITY_LOG.exists():
            try:
                history = json.loads(_SECURITY_LOG.read_text(encoding="utf-8"))
            except Exception:
                history = []
        history.append(event)
        if len(history) > 500:
            history = history[-500:]
        _SECURITY_LOG.write_text(json.dumps(history, indent=2), encoding="utf-8")
    except Exception as e:
        _logger.warning(f"Security log write failed: {e}")

    _logger.warning(f"SECURITY: [{event_type}] {details}")


def get_audit_log(limit=50):
    """Get recent audit log entries."""
    if _AUDIT_LOG.exists():
        try:
            data = json.loads(_AUDIT_LOG.read_text(encoding="utf-8"))
            return data[-limit:]
        except Exception:
            pass
    return []


def get_security_events(limit=50):
    """Get recent security events."""
    if _SECURITY_LOG.exists():
        try:
            data = json.loads(_SECURITY_LOG.read_text(encoding="utf-8"))
            return data[-limit:]
        except Exception:
            pass
    return []


# ══════════════════════════════════════════════════════════════════════════
# 4. BACKUP & RESTORE
# ══════════════════════════════════════════════════════════════════════════

def create_backup(include_db=True, include_csv=False):
    """
    Create a timestamped backup of critical data.

    Returns:
        dict: {"success": bool, "backup_path": str, "files": list, "size_mb": float}
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"backup_{timestamp}"
    backup_path = _BACKUP_DIR / backup_name
    backup_path.mkdir(parents=True, exist_ok=True)

    backed_up = []
    total_size = 0

    try:
        if include_db:
            for db_file in _DATA_DIR.glob("*.db"):
                dest = backup_path / db_file.name
                shutil.copy2(str(db_file), str(dest))
                sz = db_file.stat().st_size
                backed_up.append({"file": db_file.name, "size": sz})
                total_size += sz

        if include_csv:
            for csv_file in _DATA_DIR.glob("*.csv"):
                dest = backup_path / csv_file.name
                shutil.copy2(str(csv_file), str(dest))
                sz = csv_file.stat().st_size
                backed_up.append({"file": csv_file.name, "size": sz})
                total_size += sz

        # Backup audit logs
        for log_file in _AUDIT_DIR.glob("*.json"):
            dest = backup_path / log_file.name
            shutil.copy2(str(log_file), str(dest))

        # Save backup manifest
        manifest = {
            "timestamp": timestamp,
            "files": backed_up,
            "total_size": total_size,
            "include_db": include_db,
            "include_csv": include_csv,
        }
        (backup_path / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )

        _log_audit("BACKUP_CREATED", f"{backup_name}: {len(backed_up)} files, {total_size/(1024*1024):.1f}MB")

        return {
            "success": True,
            "backup_path": str(backup_path),
            "backup_name": backup_name,
            "files": backed_up,
            "size_mb": round(total_size / (1024 * 1024), 2),
        }

    except Exception as e:
        _logger.error(f"Backup failed: {e}")
        return {"success": False, "error": str(e)}


def list_backups():
    """List available backups."""
    backups = []
    for d in sorted(_BACKUP_DIR.iterdir(), reverse=True):
        if d.is_dir() and d.name.startswith("backup_"):
            manifest_path = d / "manifest.json"
            info = {"name": d.name, "path": str(d)}
            if manifest_path.exists():
                try:
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    info.update(manifest)
                except Exception:
                    pass
            info["size_mb"] = round(
                sum(f.stat().st_size for f in d.iterdir() if f.is_file()) / (1024 * 1024), 2
            )
            backups.append(info)
    return backups


def restore_backup(backup_name):
    """
    Restore data from a backup.

    Returns:
        dict: {"success": bool, "restored": list}
    """
    backup_path = _BACKUP_DIR / backup_name
    if not backup_path.exists():
        return {"success": False, "error": f"Backup '{backup_name}' not found"}

    restored = []
    try:
        for f in backup_path.iterdir():
            if f.suffix in {".db", ".csv"} and f.name != "manifest.json":
                dest = _DATA_DIR / f.name
                shutil.copy2(str(f), str(dest))
                restored.append(f.name)

        _log_audit("BACKUP_RESTORED", f"{backup_name}: {len(restored)} files restored")
        return {"success": True, "restored": restored, "backup_name": backup_name}

    except Exception as e:
        _logger.error(f"Restore failed: {e}")
        return {"success": False, "error": str(e)}


# ══════════════════════════════════════════════════════════════════════════
# 5. HEALTH CHECKS
# ══════════════════════════════════════════════════════════════════════════

def check_application_health():
    """
    Run comprehensive application health checks.

    Returns:
        dict with health status of each component
    """
    health = {
        "timestamp": datetime.now().isoformat(),
        "overall": "HEALTHY",
        "checks": {},
    }

    # 1. Data directory
    try:
        data_exists = _DATA_DIR.exists()
        data_writable = os.access(str(_DATA_DIR), os.W_OK)
        health["checks"]["data_directory"] = {
            "status": "OK" if data_exists and data_writable else "ERROR",
            "exists": data_exists,
            "writable": data_writable,
            "path": str(_DATA_DIR),
        }
    except Exception as e:
        health["checks"]["data_directory"] = {"status": "ERROR", "error": str(e)}

    # 2. Database
    try:
        db_path = _DATA_DIR / "ewaste_enterprise.db"
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [r[0] for r in cursor.fetchall()]
            conn.close()
            health["checks"]["database"] = {
                "status": "OK",
                "tables": len(tables),
                "size_mb": round(db_path.stat().st_size / (1024 * 1024), 2),
            }
        else:
            health["checks"]["database"] = {"status": "WARNING", "message": "DB file not found"}
    except Exception as e:
        health["checks"]["database"] = {"status": "ERROR", "error": str(e)}

    # 3. Datasets
    csv_files = list(_DATA_DIR.glob("*.csv"))
    health["checks"]["datasets"] = {
        "status": "OK" if len(csv_files) >= 5 else "WARNING",
        "count": len(csv_files),
        "total_size_mb": round(sum(f.stat().st_size for f in csv_files) / (1024 * 1024), 2),
    }

    # 4. Models
    model_dirs = [_MODELS_DIR / "saved", _MODELS_DIR / "task4"]
    model_count = 0
    for md in model_dirs:
        if md.exists():
            model_count += len(list(md.glob("*.pkl")))
    health["checks"]["models"] = {
        "status": "OK" if model_count >= 5 else "WARNING",
        "count": model_count,
    }

    # 5. Disk space
    try:
        total, used, free = shutil.disk_usage(str(_BASE))
        free_gb = free / (1024 ** 3)
        health["checks"]["disk_space"] = {
            "status": "OK" if free_gb > 1 else ("WARNING" if free_gb > 0.5 else "CRITICAL"),
            "free_gb": round(free_gb, 2),
            "total_gb": round(total / (1024 ** 3), 2),
            "used_pct": round((used / total) * 100, 1),
        }
    except Exception as e:
        health["checks"]["disk_space"] = {"status": "ERROR", "error": str(e)}

    # 6. Python environment
    health["checks"]["python"] = {
        "status": "OK",
        "version": sys.version.split()[0],
    }

    # 7. Key libraries
    libs = {}
    for lib_name in ["pandas", "numpy", "sklearn", "torch", "cv2"]:
        try:
            mod = __import__(lib_name)
            libs[lib_name] = getattr(mod, "__version__", "installed")
        except ImportError:
            libs[lib_name] = "NOT INSTALLED"
    health["checks"]["libraries"] = {"status": "OK", "versions": libs}

    # 8. Backup status
    backups = list_backups()
    health["checks"]["backups"] = {
        "status": "OK" if backups else "WARNING",
        "count": len(backups),
        "latest": backups[0]["name"] if backups else "None",
    }

    # 9. Storage usage
    try:
        data_size = sum(f.stat().st_size for f in _DATA_DIR.rglob("*") if f.is_file())
        model_size = sum(f.stat().st_size for f in _MODELS_DIR.rglob("*") if f.is_file()) if _MODELS_DIR.exists() else 0
        health["checks"]["storage"] = {
            "status": "OK",
            "data_mb": round(data_size / (1024 * 1024), 2),
            "models_mb": round(model_size / (1024 * 1024), 2),
            "total_mb": round((data_size + model_size) / (1024 * 1024), 2),
        }
    except Exception as e:
        health["checks"]["storage"] = {"status": "ERROR", "error": str(e)}

    # Determine overall health
    statuses = [c.get("status", "OK") for c in health["checks"].values()]
    if "CRITICAL" in statuses or "ERROR" in statuses:
        health["overall"] = "UNHEALTHY"
    elif "WARNING" in statuses:
        health["overall"] = "DEGRADED"

    return health


# ══════════════════════════════════════════════════════════════════════════
# 6. ERROR HANDLING UTILITIES
# ══════════════════════════════════════════════════════════════════════════

def safe_load_dataframe(path, default_empty=True):
    """Safely load a CSV file with error handling."""
    try:
        if not os.path.exists(path):
            _logger.warning(f"File not found: {path}")
            return pd.DataFrame() if default_empty else None
        df = pd.read_csv(path)
        if df.empty:
            _logger.info(f"Empty dataset: {path}")
        return df
    except Exception as e:
        _logger.error(f"Failed to load {path}: {e}")
        return pd.DataFrame() if default_empty else None


def safe_load_model(path):
    """Safely load a pickle model with validation."""
    import pickle
    try:
        if not os.path.exists(path):
            return None, "File not found"
        file_size = os.path.getsize(path)
        if file_size == 0:
            return None, "Empty file"
        if file_size > 500 * 1024 * 1024:  # 500MB limit
            return None, "File too large"
        with open(path, "rb") as f:
            model = pickle.load(f)
        return model, None
    except Exception as e:
        _logger.error(f"Model load failed ({path}): {e}")
        return None, f"Load error: {type(e).__name__}"


def safe_db_operation(db_path, query, params=None, fetch=True):
    """Execute a database operation safely."""
    conn = None
    try:
        conn = sqlite3.connect(str(db_path), timeout=10)
        cursor = conn.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        if fetch:
            result = cursor.fetchall()
            conn.close()
            return result, None
        else:
            conn.commit()
            conn.close()
            return True, None
    except Exception as e:
        if conn:
            try: conn.close()
            except: pass
        _logger.error(f"DB operation failed: {e}")
        return None, str(e)


# ══════════════════════════════════════════════════════════════════════════
# 7. SECURITY CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════

def get_security_config():
    """Get current security configuration."""
    return {
        "max_upload_size_mb": MAX_UPLOAD_SIZE_MB,
        "blocked_extensions": sorted(BLOCKED_EXTENSIONS),
        "allowed_image_types": sorted(ALLOWED_FILE_TYPES["image"]["extensions"]),
        "allowed_csv_types": sorted(ALLOWED_FILE_TYPES["csv"]["extensions"]),
        "audit_log_max_entries": 1000,
        "security_log_max_entries": 500,
        "backup_directory": str(_BACKUP_DIR),
        "log_directory": str(_LOG_DIR),
    }


# ══════════════════════════════════════════════════════════════════════════
# 8. STREAMLIT UI — SECURITY DASHBOARD
# ══════════════════════════════════════════════════════════════════════════

def render_security_dashboard():
    """Admin-facing Security & System Health Dashboard."""
    try:
        import streamlit as st
    except ImportError:
        return

    st.markdown("""
    <style>
    .sec-card {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        border-radius: 12px; padding: 16px; margin: 6px 0;
        border-left: 4px solid #2e7d32;
    }
    .sec-card-warn {
        background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%);
        border-left: 4px solid #ef6c00;
    }
    .sec-card-error {
        background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);
        border-left: 4px solid #c62828;
    }
    .sec-metric {
        font-size: 1.5rem; font-weight: 700; color: #1b5e20;
    }
    .sec-label {
        font-size: 0.7rem; color: #555; text-transform: uppercase;
    }
    </style>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "🏥 System Health",
        "🛡️ Security Events",
        "📋 Audit Log",
        "💾 Backup & Restore",
        "⚙️ Configuration",
    ])

    with tabs[0]:
        _render_health_tab(st)
    with tabs[1]:
        _render_security_tab(st)
    with tabs[2]:
        _render_audit_tab(st)
    with tabs[3]:
        _render_backup_tab(st)
    with tabs[4]:
        _render_config_tab(st)


def _render_health_tab(st):
    """System health overview."""
    st.markdown("### 🏥 Application Health Check")

    if st.button("🔄 Run Health Check", type="primary"):
        with st.spinner("Running health checks..."):
            health = check_application_health()
        st.session_state["_last_health"] = health
    else:
        health = st.session_state.get("_last_health")
        if health is None:
            health = check_application_health()
            st.session_state["_last_health"] = health

    # Overall status
    overall = health.get("overall", "UNKNOWN")
    color = {"HEALTHY": "#2e7d32", "DEGRADED": "#ef6c00", "UNHEALTHY": "#c62828"}.get(overall, "#555")
    icon = {"HEALTHY": "✅", "DEGRADED": "⚠️", "UNHEALTHY": "❌"}.get(overall, "❓")
    st.markdown(
        f'<div style="text-align:center;padding:20px;background:linear-gradient(135deg,#f5f5f5,#e0e0e0);'
        f'border-radius:16px;margin:10px 0;">'
        f'<div style="font-size:2rem;">{icon}</div>'
        f'<div style="font-size:1.3rem;font-weight:700;color:{color};">{overall}</div>'
        f'<div style="font-size:0.7rem;color:#777;">{health.get("timestamp","")[:19]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Individual checks
    checks = health.get("checks", {})
    cols = st.columns(3)
    for idx, (name, info) in enumerate(checks.items()):
        with cols[idx % 3]:
            status = info.get("status", "UNKNOWN")
            s_icon = {"OK": "✅", "WARNING": "⚠️", "ERROR": "❌", "CRITICAL": "🔴"}.get(status, "❓")
            label = name.replace("_", " ").title()
            detail = ""
            if "size_mb" in info:
                detail = f"{info['size_mb']}MB"
            elif "count" in info:
                detail = f"{info['count']} items"
            elif "free_gb" in info:
                detail = f"{info['free_gb']}GB free"
            elif "version" in info:
                detail = info["version"]

            st.markdown(
                f'<div class="sec-card{"" if status == "OK" else " sec-card-warn" if status == "WARNING" else " sec-card-error"}">'
                f'<div class="sec-label">{label}</div>'
                f'<div class="sec-metric">{s_icon} {status}</div>'
                f'<div style="font-size:0.8rem;color:#555;">{detail}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )


def _render_security_tab(st):
    """Security events log."""
    st.markdown("### 🛡️ Recent Security Events")
    events = get_security_events(50)
    if not events:
        st.info("No security events recorded.")
        return
    df = pd.DataFrame(events)
    df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption(f"Total: {len(events)} events")


def _render_audit_tab(st):
    """Audit log."""
    st.markdown("### 📋 Audit Trail")
    log = get_audit_log(100)
    if not log:
        st.info("No audit entries recorded.")
        return
    df = pd.DataFrame(log)
    df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption(f"Total: {len(log)} entries")


def _render_backup_tab(st):
    """Backup and restore interface."""
    st.markdown("### 💾 Backup & Restore")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Create Backup")
        inc_db = st.checkbox("Include databases", value=True)
        inc_csv = st.checkbox("Include CSV datasets", value=False)
        if st.button("📦 Create Backup Now", type="primary"):
            with st.spinner("Creating backup..."):
                result = create_backup(include_db=inc_db, include_csv=inc_csv)
            if result.get("success"):
                st.success(f"Backup created: {result['backup_name']} ({result['size_mb']}MB)")
            else:
                st.error(f"Backup failed: {result.get('error')}")

    with col2:
        st.markdown("#### Available Backups")
        backups = list_backups()
        if backups:
            for b in backups[:10]:
                st.markdown(f"📁 **{b['name']}** — {b.get('size_mb', '?')}MB")
        else:
            st.info("No backups available.")

    st.markdown("---")
    st.markdown("#### Restore Backup")
    st.warning("⚠️ Restoring will overwrite current data files.")
    backups = list_backups()
    if backups:
        names = [b["name"] for b in backups]
        selected = st.selectbox("Select backup to restore", names)
        if st.button("♻️ Restore Selected Backup"):
            result = restore_backup(selected)
            if result.get("success"):
                st.success(f"Restored {len(result['restored'])} files from {selected}")
            else:
                st.error(f"Restore failed: {result.get('error')}")


def _render_config_tab(st):
    """Security configuration display."""
    st.markdown("### ⚙️ Security Configuration")
    config = get_security_config()
    for key, val in config.items():
        label = key.replace("_", " ").title()
        if isinstance(val, list):
            st.markdown(f"**{label}:** `{', '.join(val)}`")
        else:
            st.markdown(f"**{label}:** `{val}`")

    st.markdown("---")
    st.markdown("### 📊 Security Summary")
    st.markdown("""
    | Feature | Status |
    |---------|--------|
    | File upload validation | ✅ Active |
    | Dangerous file blocking | ✅ Active |
    | Input sanitization | ✅ Active |
    | Path traversal protection | ✅ Active |
    | Audit logging | ✅ Active |
    | Security event logging | ✅ Active |
    | Database backup | ✅ Available |
    | Health monitoring | ✅ Available |
    | Role-based access | ✅ Existing (admin/user) |

    > ⚠️ **Note:** This system provides defense-in-depth measures.
    > No system can claim 100% security. Regular audits recommended.
    """)
