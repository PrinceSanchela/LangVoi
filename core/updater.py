"""
Edition-Aware Opt-In Update Checker for LangVoi Voice Studio Pro v2.3.0.0.
Checks Microsoft Store for Store editions (Online / AllRounder) and falls back
to GitHub Releases API for standalone / Linux editions.
"""

import os
import re
import json
import sys
import urllib.request

RELEASES_API_URL = "https://api.github.com/repos/PrinceSanchela/LangVoi/releases/latest"
RELEASES_PAGE_URL = "https://github.com/PrinceSanchela/LangVoi/releases"
DISPLAY_CATALOG_URL = (
    "https://displaycatalog.mp.microsoft.com/v7.0/products"
    "?bigIds={product_id}&market=US&languages=en-US"
)

_EDITION_STORE_IDS = {
    "online": ("9NPJ4TT5MRV1", "LangVoi Voice Studio (Online Edition)"),
    "allround": ("9NM774D2CC9W", "LangVoi Voice Studio Pro (AllRounder Edition)"),
}


def parse_version(ver_str: str) -> tuple:
    """Parses 'v2.3.0.0' or '2.3.0' into a comparable integer tuple."""
    clean = str(ver_str or "0").strip().lstrip("vV")
    parts = []
    for p in clean.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts[:4])


def get_edition_update_target() -> dict:
    """Resolves the active edition's Microsoft Store Product ID and display metadata."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base_dir, "config", "app_config.json")
    cfg = {}
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}

    edition = "online"
    try:
        from core.store_setup import get_edition_tag
        edition = get_edition_tag()
    except Exception:
        name_l = str(cfg.get("software_name", "")).lower()
        if "allround" in name_l:
            edition = "allround"
        elif "linux" in name_l or sys.platform.startswith("linux"):
            edition = "linux"

    default_pid, default_name = _EDITION_STORE_IDS.get(
        edition, ("9NM774D2CC9W", "LangVoi Voice Studio Pro")
    )
    product_id = str(cfg.get("microsoft_store_product_id") or default_pid).strip()
    edition_name = str(cfg.get("software_name") or default_name).strip()
    store_url = str(cfg.get("microsoft_store_url") or f"https://apps.microsoft.com/detail/{product_id}").strip()
    is_store = edition in ("online", "allround") and sys.platform == "win32"

    return {
        "edition": edition,
        "edition_name": edition_name,
        "product_id": product_id,
        "store_url": store_url,
        "store_protocol_url": f"ms-windows-store://pdp/?ProductId={product_id}",
        "is_store_edition": is_store,
        "config_version": str(cfg.get("version") or "2.3.0.0").strip(),
    }


def _decode_store_version_value(ver) -> str:
    """Converts a Microsoft Store DisplayCatalog version (dotted string or packed 64-bit int) to 'A.B.C.D'."""
    if ver is None:
        return ""
    if isinstance(ver, int) or (isinstance(ver, str) and ver.strip().isdigit()):
        v_int = int(ver)
        if v_int > 65535:
            major = (v_int >> 48) & 0xFFFF
            minor = (v_int >> 32) & 0xFFFF
            build = (v_int >> 16) & 0xFFFF
            rev = v_int & 0xFFFF
            return f"{major}.{minor}.{build}.{rev}"
    return str(ver).strip()


def _extract_store_version(catalog_data: dict) -> str:
    """Extracts a semantic/quad version string from Microsoft DisplayCatalog JSON if present."""
    products = catalog_data.get("Products") or []
    if not products:
        return ""
    for sku_avail in products[0].get("DisplaySkuAvailabilities") or []:
        props = (sku_avail.get("Sku") or {}).get("Properties") or {}
        for pkg in props.get("Packages") or []:
            ver = pkg.get("Version")
            if ver:
                decoded = _decode_store_version_value(ver)
                if decoded:
                    return decoded
            full_name = str(pkg.get("PackageFullName") or "")
            m = re.search(r"_(\d+\.\d+\.\d+\.\d+)_", full_name)
            if m:
                return m.group(1)
    return ""


def _query_microsoft_store(product_id: str, current_version: str, timeout: float) -> str:
    """Queries Microsoft Store DisplayCatalog for the published version of product_id."""
    url = DISPLAY_CATALOG_URL.format(product_id=product_id)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"LangVoiStudio/{current_version}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return _extract_store_version(data)


def check_for_updates(current_version: str = None, timeout: float = 5.0) -> dict:
    """Checks Microsoft Store (for Store editions) and GitHub Releases for newer versions."""
    target = get_edition_update_target()
    cur_ver = current_version or target["config_version"] or "2.3.0.0"
    current_tuple = parse_version(cur_ver)

    store_error = None
    if target["is_store_edition"] and target["product_id"]:
        try:
            store_ver = _query_microsoft_store(target["product_id"], cur_ver, timeout)
            if store_ver:
                latest_tuple = parse_version(store_ver)
                return {
                    "success": True,
                    "update_available": latest_tuple > current_tuple,
                    "current_version": cur_ver,
                    "latest_version": store_ver,
                    "edition": target["edition"],
                    "edition_name": target["edition_name"],
                    "source": "Microsoft Store",
                    "store_product_id": target["product_id"],
                    "store_url": target["store_url"],
                    "store_protocol_url": target["store_protocol_url"],
                    "release_url": target["store_url"],
                    "notes": f"Verified against Microsoft Store ({target['product_id']}).",
                }
        except Exception as exc:
            store_error = str(exc)

    # Fallback / Standalone / Linux: GitHub Releases API
    try:
        req = urllib.request.Request(
            RELEASES_API_URL,
            headers={"User-Agent": f"LangVoiStudio/{cur_ver}", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        latest_tag = data.get("tag_name") or data.get("name") or cur_ver
        latest_tuple = parse_version(latest_tag)
        release_url = target["store_url"] if target["is_store_edition"] else (data.get("html_url") or RELEASES_PAGE_URL)

        return {
            "success": True,
            "update_available": latest_tuple > current_tuple,
            "current_version": cur_ver,
            "latest_version": latest_tag.lstrip("vV"),
            "edition": target["edition"],
            "edition_name": target["edition_name"],
            "source": "Microsoft Store" if target["is_store_edition"] else "GitHub Releases",
            "store_product_id": target["product_id"],
            "store_url": target["store_url"],
            "store_protocol_url": target["store_protocol_url"],
            "release_url": release_url,
            "notes": (data.get("body") or "")[:600],
        }
    except Exception as e:
        return {
            "success": False,
            "update_available": False,
            "current_version": cur_ver,
            "edition": target["edition"],
            "edition_name": target["edition_name"],
            "source": "Microsoft Store" if target["is_store_edition"] else "GitHub Releases",
            "store_product_id": target["product_id"],
            "store_url": target["store_url"],
            "store_protocol_url": target["store_protocol_url"],
            "error": store_error or str(e),
            "release_url": target["store_url"] if target["is_store_edition"] else RELEASES_PAGE_URL,
        }
