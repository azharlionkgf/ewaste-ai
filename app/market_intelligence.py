"""
+============================================================================+
|         E-WASTE MARKET INTELLIGENCE & RECOVERY VALUE PREDICTION AI          |
|                    EcoReclaim AI Enterprise v7.5                             |
|                                                                             |
|  Market prices · Recovery value · Historical trends · Transparent calcs     |
|  Student: Azhar Fareed Mulla | USN: 2SA25MC002 | Guide: Dr. Nisha S Amin   |
+============================================================================+
"""

import streamlit as st
import json, os, csv
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

# --- Paths --------------------------------------------------------------------

_BASE = Path(os.path.dirname(os.path.abspath(__file__))).parent
_PRICING_PATH = _BASE / "data" / "material_recovery_pricing.csv"
_DEVICE_PATH = _BASE / "data" / "ewaste_dataset_4000.csv"

# --- Data Loading -------------------------------------------------------------

_cache = {}

def _load_pricing():
    if "pricing" not in _cache:
        if _PRICING_PATH.exists():
            try:
                _cache["pricing"] = pd.read_csv(_PRICING_PATH)
            except Exception:
                _cache["pricing"] = None
        else:
            _cache["pricing"] = None
    return _cache["pricing"]


def _load_devices():
    if "devices" not in _cache:
        if _DEVICE_PATH.exists():
            try:
                _cache["devices"] = pd.read_csv(_DEVICE_PATH)
            except Exception:
                _cache["devices"] = None
        else:
            _cache["devices"] = None
    return _cache["devices"]


# --- Market Price Analysis ----------------------------------------------------

def get_available_metals():
    """Get list of metals with pricing data."""
    df = _load_pricing()
    if df is None:
        return []
    return sorted(df["metal"].dropna().unique().tolist())


def get_metal_price_stats(metal):
    """Get price statistics for a specific metal from dataset."""
    df = _load_pricing()
    if df is None:
        return None
    filtered = df[df["metal"] == metal]
    if len(filtered) == 0:
        return None

    prices = filtered["market_price_usd_per_kg"]
    dates = pd.to_datetime(filtered["date"])

    # Get most recent price record
    latest_idx = dates.idxmax()
    latest_row = filtered.loc[latest_idx]

    return {
        "metal": metal,
        "latest_price_usd_per_kg": round(float(latest_row["market_price_usd_per_kg"]), 2),
        "latest_date": str(latest_row["date"]),
        "avg_price": round(float(prices.mean()), 2),
        "min_price": round(float(prices.min()), 2),
        "max_price": round(float(prices.max()), 2),
        "median_price": round(float(prices.median()), 2),
        "std_dev": round(float(prices.std()), 2),
        "record_count": len(filtered),
        "date_range": f"{dates.min().strftime('%Y-%m-%d')} to {dates.max().strftime('%Y-%m-%d')}",
        "avg_recovery_rate_pct": round(float(filtered["recovery_rate_pct"].mean()), 1),
        "recovery_methods": filtered["recovery_method"].unique().tolist(),
        "avg_content_grams": round(float(filtered["content_grams"].mean()), 4),
        "source": "material_recovery_pricing.csv",
    }


def get_all_metal_prices():
    """Get latest price stats for all metals."""
    metals = get_available_metals()
    results = []
    for m in metals:
        stats = get_metal_price_stats(m)
        if stats:
            results.append(stats)
    return results


def get_price_history(metal):
    """Get historical price data for trend display."""
    df = _load_pricing()
    if df is None:
        return None
    filtered = df[df["metal"] == metal][["date", "market_price_usd_per_kg"]].copy()
    if len(filtered) == 0:
        return None
    filtered["date"] = pd.to_datetime(filtered["date"])
    filtered = filtered.sort_values("date")
    return filtered


# --- Recovery Value Calculation -----------------------------------------------

def calculate_recovery_value(materials):
    """
    Calculate recovery value for a list of materials.

    Args:
        materials: list of dicts with keys:
            - metal: str
            - quantity_grams: float
            - price_usd_per_kg: float (optional, uses dataset price if missing)
            - price_source: str (optional)
            - recovery_rate_pct: float (optional)

    Returns:
        dict with material_breakdown, gross_value, notes
    """
    breakdown = []
    gross_total = 0
    has_missing = False

    for mat in materials:
        metal = mat.get("metal", "Unknown")
        qty_g = mat.get("quantity_grams", 0)

        # Get price
        price_per_kg = mat.get("price_usd_per_kg")
        price_source = mat.get("price_source", "Manual Entry")

        if price_per_kg is None or price_per_kg <= 0:
            # Try to get from dataset
            stats = get_metal_price_stats(metal)
            if stats:
                price_per_kg = stats["latest_price_usd_per_kg"]
                price_source = f"Dataset ({stats['latest_date']})"
            else:
                price_per_kg = None
                price_source = "NOT AVAILABLE"
                has_missing = True

        # Recovery rate
        recovery_rate = mat.get("recovery_rate_pct")
        if recovery_rate is None:
            stats = get_metal_price_stats(metal) if "stats" not in dir() else stats
            if stats:
                recovery_rate = stats.get("avg_recovery_rate_pct", 100)
            else:
                recovery_rate = 100  # Assume 100% if unknown

        # Calculate
        if price_per_kg and qty_g > 0:
            qty_kg = qty_g / 1000.0
            gross_value = qty_kg * price_per_kg
            recoverable_value = gross_value * (recovery_rate / 100.0)
        else:
            gross_value = None
            recoverable_value = None

        if recoverable_value:
            gross_total += recoverable_value

        breakdown.append({
            "metal": metal,
            "quantity_grams": round(qty_g, 4),
            "quantity_kg": round(qty_g / 1000.0, 6) if qty_g else 0,
            "price_usd_per_kg": price_per_kg,
            "price_source": price_source,
            "recovery_rate_pct": round(recovery_rate, 1),
            "gross_value_usd": round(gross_value, 4) if gross_value else None,
            "recoverable_value_usd": round(recoverable_value, 4) if recoverable_value else None,
            "status": "CALCULATED" if recoverable_value else "NOT ENOUGH DATA",
        })

    return {
        "breakdown": breakdown,
        "gross_total_usd": round(gross_total, 4),
        "has_missing_data": has_missing,
        "calculation_method": "Recoverable Value = (Quantity_kg x Price_USD_per_kg) x Recovery_Rate_%",
        "disclaimer": ("Values are estimates based on dataset prices, not live market rates. "
                       "Actual recovery depends on processing method, purity and market conditions."),
        "calculated_at": datetime.now().isoformat(),
    }


def get_device_materials(uid):
    """Get material quantities from a device record."""
    df = _load_devices()
    if df is None:
        return None
    matches = df[df["uid"] == uid]
    if len(matches) == 0:
        return None
    row = matches.iloc[0]
    materials = []
    field_map = {
        "gold_content_mg": ("Gold", 0.001),    # mg to g
        "silver_content_mg": ("Silver", 0.001),
        "copper_content_g": ("Copper", 1.0),
        "palladium_mg": ("Palladium", 0.001),
        "lithium_g": ("Lithium", 1.0),
        "cobalt_g": ("Cobalt", 1.0),
        "aluminum_g": ("Aluminium", 1.0),
        "steel_g": ("Iron/Steel", 1.0),
    }
    for field, (name, factor) in field_map.items():
        val = row.get(field)
        if val is not None and not pd.isna(val) and val > 0:
            materials.append({
                "metal": name,
                "quantity_grams": round(float(val) * factor, 4),
            })
    return materials, row.to_dict()


# --- CSS ----------------------------------------------------------------------

_CSS = """
<style>
.mi-card{background:linear-gradient(135deg,#0a0a0a 0%,#1a1a2e 50%,#0a0a0a 100%);
 border:1px solid rgba(0,255,136,.15);border-radius:12px;padding:24px;margin:12px 0;
 box-shadow:0 4px 24px rgba(0,255,136,.06)}
.mi-stat{text-align:center;padding:16px}
.mi-stat .num{font-size:2.2rem;font-weight:800;background:linear-gradient(135deg,#00ff88,#00ccff);
 -webkit-background-clip:text;-webkit-text-fill-color:transparent;font-family:'Courier New',monospace}
.mi-stat .lbl{font-size:.7rem;letter-spacing:2px;color:#888;margin-top:4px;text-transform:uppercase}
.mi-header{font-size:1.1rem;font-weight:700;color:#00ff88;letter-spacing:1.5px;
 border-bottom:1px solid rgba(0,255,136,.2);padding-bottom:8px;margin-bottom:16px}
.mi-price-row{display:flex;justify-content:space-between;padding:10px 16px;
 border-bottom:1px solid rgba(255,255,255,.05);font-size:.85rem;align-items:center}
.mi-price-row:hover{background:rgba(0,255,136,.03)}
.mi-calc{font-family:'Courier New',monospace;font-size:.78rem;color:#aaa;
 background:#0d0d0d;padding:10px 14px;border-left:3px solid #00ff88;margin:6px 0;border-radius:4px}
</style>
"""


# --- Streamlit UI -------------------------------------------------------------

def render_market_intelligence():
    """Main render function."""
    st.markdown(_CSS, unsafe_allow_html=True)

    st.markdown("""
    <div class="mi-card">
        <div style="text-align:center">
            <div style="font-size:2.6rem;font-weight:900;
                 background:linear-gradient(135deg,#eccc68,#00ff88,#00ccff);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                 letter-spacing:3px">&#128176; MARKET INTELLIGENCE AI</div>
            <div style="color:#888;font-size:.78rem;letter-spacing:2px;margin-top:6px">
                MATERIAL PRICES &middot; RECOVERY VALUE &middot; HISTORICAL TRENDS
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pricing_df = _load_pricing()
    if pricing_df is None:
        st.error("Pricing dataset not found: data/material_recovery_pricing.csv")
        return

    # Summary stats
    metals = get_available_metals()
    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1:
        st.markdown(f'<div class="mi-card"><div class="mi-stat">'
                    f'<div class="num">{len(metals)}</div>'
                    f'<div class="lbl">Metals Tracked</div></div></div>',
                    unsafe_allow_html=True)
    with sc2:
        st.markdown(f'<div class="mi-card"><div class="mi-stat">'
                    f'<div class="num">{len(pricing_df)}</div>'
                    f'<div class="lbl">Price Records</div></div></div>',
                    unsafe_allow_html=True)
    with sc3:
        date_range = f"{pd.to_datetime(pricing_df['date']).min().strftime('%b %y')}-{pd.to_datetime(pricing_df['date']).max().strftime('%b %y')}"
        st.markdown(f'<div class="mi-card"><div class="mi-stat">'
                    f'<div class="num" style="font-size:1.4rem">{date_range}</div>'
                    f'<div class="lbl">Date Range</div></div></div>',
                    unsafe_allow_html=True)
    with sc4:
        st.markdown(f'<div class="mi-card"><div class="mi-stat">'
                    f'<div class="num">6</div>'
                    f'<div class="lbl">Recovery Methods</div></div></div>',
                    unsafe_allow_html=True)

    tabs = st.tabs([
        "&#128176; Market Prices",
        "&#128200; Recovery Calculator",
        "&#128202; Price Trends",
        "&#128203; Report",
    ])

    with tabs[0]:
        _render_prices()
    with tabs[1]:
        _render_calculator()
    with tabs[2]:
        _render_trends()
    with tabs[3]:
        _render_report()


def _render_prices():
    """Material market prices dashboard."""
    st.markdown('<div class="mi-header">&#128176; MATERIAL MARKET PRICES</div>',
                unsafe_allow_html=True)

    st.info("Prices from `material_recovery_pricing.csv` (800 records). "
            "These are **dataset reference prices**, NOT live market rates.")

    all_prices = get_all_metal_prices()

    # Price table
    rows = []
    for p in all_prices:
        rows.append({
            "Metal": p["metal"],
            "Latest ($/kg)": f"${p['latest_price_usd_per_kg']:,.2f}",
            "Avg ($/kg)": f"${p['avg_price']:,.2f}",
            "Min": f"${p['min_price']:,.2f}",
            "Max": f"${p['max_price']:,.2f}",
            "Recovery %": f"{p['avg_recovery_rate_pct']}%",
            "Records": p["record_count"],
            "Latest Date": p["latest_date"],
        })

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # Detailed view
    st.markdown("---")
    sel_metal = st.selectbox("Select metal for details", [p["metal"] for p in all_prices])
    stats = get_metal_price_stats(sel_metal)
    if stats:
        dc1, dc2, dc3 = st.columns(3)
        with dc1:
            st.metric("Latest Price", f"${stats['latest_price_usd_per_kg']:,.2f}/kg",
                      help=f"Date: {stats['latest_date']}")
            st.metric("Avg Content", f"{stats['avg_content_grams']:.4f} g")
        with dc2:
            st.metric("Average Price", f"${stats['avg_price']:,.2f}/kg")
            st.metric("Std Deviation", f"${stats['std_dev']:,.2f}")
        with dc3:
            st.metric("Avg Recovery Rate", f"{stats['avg_recovery_rate_pct']}%")
            st.metric("Methods", ", ".join(stats["recovery_methods"][:3]))

        st.caption(f"Source: {stats['source']} | Range: {stats['date_range']} | "
                   f"Records: {stats['record_count']}")


def _render_calculator():
    """Recovery value calculator."""
    st.markdown('<div class="mi-header">&#128200; RECOVERY VALUE CALCULATOR</div>',
                unsafe_allow_html=True)

    mode = st.radio("Input Mode", ["Select from Dataset", "Manual Entry"], horizontal=True)

    materials = []

    if mode == "Select from Dataset":
        df = _load_devices()
        if df is None:
            st.error("Device dataset not found.")
            return

        categories = sorted(df["device_category"].dropna().unique().tolist())
        col1, col2 = st.columns(2)
        with col1:
            cat = st.selectbox("Device Category", categories, key="calc_cat")
        with col2:
            devices = df[df["device_category"] == cat].head(30)
            options = {f"{r['uid']} - {r['brand']} {r['model']}": r["uid"]
                       for _, r in devices.iterrows()}
            sel = st.selectbox("Select Device", list(options.keys()))
            uid = options[sel] if sel else None

        if uid:
            result = get_device_materials(uid)
            if result:
                materials, device_row = result
                st.success(f"Loaded {len(materials)} materials from device {uid}")
            else:
                st.warning("No material data for this device.")

    else:
        st.info("Enter material quantities. Prices will be looked up from dataset or enter manually.")
        metals = get_available_metals()
        n_rows = st.number_input("Number of materials", 1, 15, 3)

        for i in range(n_rows):
            mc1, mc2, mc3 = st.columns([3, 2, 2])
            with mc1:
                metal = st.selectbox("Metal", metals, key=f"met_{i}")
            with mc2:
                qty = st.number_input("Quantity (grams)", 0.0, 100000.0, 1.0, key=f"qty_{i}")
            with mc3:
                price = st.number_input("Price ($/kg, 0=auto)", 0.0, 999999.0, 0.0,
                                        key=f"price_{i}",
                                        help="Leave 0 to use dataset price")
            materials.append({
                "metal": metal,
                "quantity_grams": qty,
                "price_usd_per_kg": price if price > 0 else None,
                "price_source": "Manual Entry" if price > 0 else None,
            })

    if materials and st.button("&#128176; Calculate Recovery Value", use_container_width=True):
        result = calculate_recovery_value(materials)
        st.session_state["mi_calc_result"] = result

    # Display results
    result = st.session_state.get("mi_calc_result")
    if result is None:
        return

    st.markdown("---")

    # Total value
    st.markdown(f"""
    <div class="mi-card" style="text-align:center">
        <div style="font-size:.7rem;letter-spacing:3px;color:#888">ESTIMATED GROSS RECOVERY VALUE</div>
        <div style="font-size:2.8rem;font-weight:900;
             background:linear-gradient(135deg,#eccc68,#00ff88);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent;
             margin:8px 0">${result['gross_total_usd']:,.4f}</div>
        <div style="color:#666;font-size:.72rem">Calculated: {result['calculated_at'][:16]}</div>
    </div>
    """, unsafe_allow_html=True)

    if result["has_missing_data"]:
        st.warning("Some materials have missing price data. Total may be incomplete.")

    # Breakdown table
    st.markdown('<div class="mi-header">&#128200; MATERIAL-WISE BREAKDOWN</div>',
                unsafe_allow_html=True)

    for item in result["breakdown"]:
        status_color = "#00ff88" if item["status"] == "CALCULATED" else "#ff4757"
        val_str = f"${item['recoverable_value_usd']:,.4f}" if item["recoverable_value_usd"] else "N/A"
        price_str = f"${item['price_usd_per_kg']:,.2f}/kg" if item["price_usd_per_kg"] else "N/A"

        st.markdown(f"""
        <div class="mi-price-row">
            <span style="color:#00ccff;font-weight:700;width:120px">{item['metal']}</span>
            <span style="color:#ccc;width:100px">{item['quantity_grams']:.4f} g</span>
            <span style="color:#aaa;width:140px">{price_str}</span>
            <span style="color:#888;width:60px">{item['recovery_rate_pct']}%</span>
            <span style="color:{status_color};font-weight:700;width:100px">{val_str}</span>
            <span style="color:#666;font-size:.68rem;width:140px">{item['price_source']}</span>
        </div>
        """, unsafe_allow_html=True)

    # Calculation method
    st.markdown("---")
    st.markdown('<div class="mi-calc">'
                f'Formula: {result["calculation_method"]}</div>',
                unsafe_allow_html=True)
    st.caption(result["disclaimer"])


def _render_trends():
    """Historical price trends."""
    st.markdown('<div class="mi-header">&#128202; HISTORICAL PRICE TRENDS</div>',
                unsafe_allow_html=True)

    metals = get_available_metals()
    sel_metals = st.multiselect("Select Metals to Compare", metals,
                                default=metals[:3] if len(metals) >= 3 else metals)

    if not sel_metals:
        return

    for metal in sel_metals:
        history = get_price_history(metal)
        if history is not None and len(history) > 1:
            st.subheader(f"{metal} Price History")
            chart_data = history.set_index("date")["market_price_usd_per_kg"]
            st.line_chart(chart_data)

            stats = get_metal_price_stats(metal)
            if stats:
                tc1, tc2, tc3, tc4 = st.columns(4)
                tc1.metric("Latest", f"${stats['latest_price_usd_per_kg']:,.2f}")
                tc2.metric("Average", f"${stats['avg_price']:,.2f}")
                tc3.metric("Min", f"${stats['min_price']:,.2f}")
                tc4.metric("Max", f"${stats['max_price']:,.2f}")
        else:
            st.info(f"Not enough data points for {metal} trend chart.")

    # Cross-metal comparison
    st.markdown("---")
    st.subheader("Average Price Comparison (all metals)")
    all_prices = get_all_metal_prices()
    comp_df = pd.DataFrame([
        {"Metal": p["metal"], "Avg Price ($/kg)": p["avg_price"]}
        for p in all_prices
    ]).sort_values("Avg Price ($/kg)", ascending=False)
    st.bar_chart(comp_df.set_index("Metal"))

    st.caption("*All prices from material_recovery_pricing.csv dataset records.*")


def _render_report():
    """Market intelligence report."""
    st.markdown('<div class="mi-header">&#128203; MARKET INTELLIGENCE REPORT</div>',
                unsafe_allow_html=True)

    calc_result = st.session_state.get("mi_calc_result")
    all_prices = get_all_metal_prices()

    report = {
        "generated_at": datetime.now().isoformat(),
        "market_prices": all_prices,
        "recovery_calculation": calc_result,
        "data_source": "material_recovery_pricing.csv (800 records)",
        "metals_tracked": len(all_prices),
        "disclaimer": ("Prices are from dataset records, NOT live market data. "
                       "No guaranteed profit is claimed. Actual values depend on "
                       "processing method, purity, market conditions and facility costs."),
    }

    # Summary
    st.markdown(f"""
    <div class="mi-card" style="text-align:center">
        <div style="font-size:.7rem;letter-spacing:3px;color:#888">MARKET INTELLIGENCE REPORT</div>
        <div style="font-size:1.3rem;font-weight:800;color:#00ff88;margin:8px 0">
            {len(all_prices)} Metals &middot; 800 Price Records &middot;
            6 Recovery Methods</div>
        <div style="color:#aaa;font-size:.78rem">
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Price summary table
    st.subheader("Market Price Summary")
    price_rows = [{
        "Metal": p["metal"],
        "Latest ($/kg)": p["latest_price_usd_per_kg"],
        "Average ($/kg)": p["avg_price"],
        "Recovery %": p["avg_recovery_rate_pct"],
        "Records": p["record_count"],
    } for p in all_prices]
    st.dataframe(pd.DataFrame(price_rows), use_container_width=True, hide_index=True)

    # Recovery calculation if available
    if calc_result:
        st.subheader("Recovery Value Calculation")
        st.metric("Estimated Gross Recovery", f"${calc_result['gross_total_usd']:,.4f}")
        calc_rows = [{
            "Metal": b["metal"],
            "Qty (g)": b["quantity_grams"],
            "Price ($/kg)": b["price_usd_per_kg"],
            "Recovery %": b["recovery_rate_pct"],
            "Value ($)": b["recoverable_value_usd"],
            "Status": b["status"],
        } for b in calc_result["breakdown"]]
        st.dataframe(pd.DataFrame(calc_rows), use_container_width=True, hide_index=True)

    st.warning(report["disclaimer"])

    # Export
    st.markdown("---")
    ec1, ec2 = st.columns(2)
    with ec1:
        report_json = json.dumps(report, indent=2, ensure_ascii=False, default=str)
        st.download_button("Download JSON Report", report_json,
                           file_name=f"market_report_{datetime.now().strftime('%Y%m%d')}.json",
                           mime="application/json", use_container_width=True)
    with ec2:
        # CSV export of prices
        csv_rows = []
        for p in all_prices:
            csv_rows.append({
                "metal": p["metal"], "latest_price_usd_per_kg": p["latest_price_usd_per_kg"],
                "avg_price": p["avg_price"], "min_price": p["min_price"],
                "max_price": p["max_price"], "avg_recovery_rate_pct": p["avg_recovery_rate_pct"],
                "record_count": p["record_count"], "latest_date": p["latest_date"],
            })
        csv_df = pd.DataFrame(csv_rows)
        st.download_button("Download Price CSV", csv_df.to_csv(index=False),
                           file_name=f"metal_prices_{datetime.now().strftime('%Y%m%d')}.csv",
                           mime="text/csv", use_container_width=True)
