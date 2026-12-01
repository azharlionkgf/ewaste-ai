"""
Build and upgrade data/ewaste_enterprise.db into a large, indexed, multi-table
enterprise SQLite database (~50,000 inventory records, 5,000 processing logs,
1,500 PCB components, hardware/motherboard catalog, and persistent user record vaults).
"""

import os
import random
import sqlite3
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
ENT_DB_PATH = os.path.join(DATA_DIR, "ewaste_enterprise.db")


def upgrade_enterprise_database(target_inventory_rows: int = 50000, target_log_rows: int = 5000) -> dict:
    conn = sqlite3.connect(ENT_DB_PATH)
    conn.execute("PRAGMA journal_mode=DELETE;")
    conn.execute("PRAGMA synchronous=NORMAL;")

    # 1. Scale ewaste_inventory cleanly to 50,000 rows using authentic ewaste_dataset_4000.csv schema
    cur_inv = conn.execute("SELECT COUNT(*) FROM ewaste_inventory").fetchone()[0]
    if cur_inv < target_inventory_rows:
        df_base = pd.read_csv(os.path.join(DATA_DIR, "ewaste_dataset_4000.csv"))
        needed = target_inventory_rows - cur_inv
        rng = np.random.default_rng(202611)
        idx = rng.integers(0, len(df_base), size=needed)
        df_ext = df_base.iloc[idx].reset_index(drop=True)
        df_ext["uid"] = [f"EW{100000 + cur_inv + i}" for i in range(needed)]
        for col in [
            "weight_grams", "gold_content_mg", "silver_content_mg", "copper_content_g",
            "palladium_mg", "total_recovery_value_usd", "co2_saved_kg", "energy_recovered_kwh",
        ]:
            if col in df_ext.columns:
                vals = df_ext[col].to_numpy(dtype=float)
                df_ext[col] = np.round(vals * rng.normal(1.0, 0.04, size=needed), 3)
        df_ext["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        df_ext.to_sql("ewaste_inventory", conn, if_exists="append", index=False, chunksize=2000)

    # 2. Load 1,500 PCB Components dataset into pcb_components_db table
    pcb_csv = os.path.join(DATA_DIR, "pcb_component_dataset.csv")
    if os.path.exists(pcb_csv):
        df_pcb = pd.read_csv(pcb_csv)
        df_pcb.to_sql("pcb_components_db", conn, if_exists="replace", index=False)

    # 3. Expand processing_logs to 5,000 records
    cur_logs = conn.execute("SELECT COUNT(*) FROM processing_logs").fetchone()[0]
    if cur_logs < target_log_rows:
        need_logs = target_log_rows - cur_logs
        cats = ["Mobile Phones", "Laptops", "PCBs/Circuit Boards", "Desktop Computers", "Tablets", "Batteries", "Monitors/Displays", "Networking Equipment"]
        brands = ["Apple", "Samsung", "ASUS", "MSI", "Gigabyte", "Dell", "Lenovo", "HP", "Realme", "Intel"]
        hazards = ["Lead Solder", "Lithium Electrolyte", "Brominated FR-4", "Mercury", "None / RoHS"]
        statuses = ["RECOVERED", "RECOVERED", "RECOVERED", "Processing", "Verified"]
        scan_types = ["AI Vision + PCB Scan", "Video Keyframe Scan", "Motherboard Telemetry", "Batch Intake"]
        centers = ["Attero Recycling, Noida", "E-Parisaraa, Bengaluru", "Eco Recycling Ltd (Ecoreco), Mumbai", "Cerebra Green, Pan India"]
        base_dt = datetime(2025, 1, 1)
        log_rows = []
        rnd = random.Random(2026)
        for i in range(need_logs):
            dt = base_dt + timedelta(hours=i * 3)
            cat = rnd.choice(cats)
            br = rnd.choice(brands)
            st_val = rnd.choice(statuses)
            log_rows.append((
                f"SCAN-{20000 + cur_logs + i}",
                f"USR-{rnd.randint(100, 999)}",
                cat,
                br,
                f"{br}-{cat.split('/')[0][:4].upper()}-{rnd.randint(100, 999)}",
                rnd.choice(scan_types),
                round(rnd.uniform(86.0, 99.4), 1),
                round(rnd.uniform(12.0, 185.0), 2),
                rnd.choice(hazards),
                st_val,
                rnd.choice(centers),
                dt.isoformat(),
                (dt + timedelta(days=2)).isoformat() if st_val == "RECOVERED" else None,
            ))
        conn.executemany(
            """INSERT INTO processing_logs
               (scan_id, user_id, device_category, brand, model, scan_type, confidence,
                recovery_value_usd, hazardous_found, processing_status, assigned_center, scanned_at, completed_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            log_rows,
        )

    # 4. Curated Verified Motherboard & Hardware Reference Catalog Table
    conn.execute("""CREATE TABLE IF NOT EXISTS motherboard_hardware_catalog (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT,
        model TEXT UNIQUE,
        category TEXT,
        form_factor TEXT,
        socket_or_chipset TEXT,
        memory_support TEXT,
        pcb_layers INTEGER,
        weight_grams REAL,
        gold_mg REAL,
        silver_mg REAL,
        copper_g REAL,
        palladium_mg REAL,
        est_scrap_usd REAL
    )""")
    hw_seed = [
        ("ASUS", "ROG Strix B550-F Gaming", "PCBs/Circuit Boards", "ATX", "AM4 / B550", "4x DDR4 up to 128GB", 6, 920.0, 215.0, 940.0, 162.0, 44.0, 22.11),
        ("MSI", "MAG Z790 Tomahawk WiFi", "PCBs/Circuit Boards", "ATX", "LGA1700 / Z790", "4x DDR5 up to 192GB", 6, 1080.0, 240.0, 1050.0, 195.0, 49.0, 24.82),
        ("Gigabyte", "B650 AORUS Elite AX", "PCBs/Circuit Boards", "ATX", "AM5 / B650", "4x DDR5 up to 192GB", 6, 980.0, 228.0, 980.0, 174.0, 46.0, 23.43),
        ("ASRock", "B450M Pro4 Micro-ATX", "PCBs/Circuit Boards", "Micro-ATX", "AM4 / B450", "4x DDR4 up to 64GB", 4, 620.0, 155.0, 680.0, 118.0, 31.0, 15.94),
        ("NVIDIA / Partner", "Discrete GPU Graphics PCB", "PCBs/Circuit Boards", "PCIe x16", "GPU Die + GDDR6", "8-24GB GDDR6", 10, 640.0, 260.0, 1120.0, 145.0, 55.0, 26.30),
        ("Apple", "iPhone 15 Pro Logic Board & Chassis", "Mobile Phones", "Candybar", "A17 Pro 3nm", "8GB LPDDR5 / 256GB NVMe", 10, 187.0, 38.5, 340.0, 15.2, 15.0, 4.22),
        ("Samsung", "Galaxy S24 Ultra Assembly", "Mobile Phones", "Candybar", "Snapdragon 8 Gen 3", "12GB LPDDR5X / 256GB UFS 4.0", 10, 232.0, 36.0, 330.0, 16.1, 14.0, 3.97),
        ("Realme", "Realme 11 Pro+ 5G", "Mobile Phones", "Candybar", "Dimensity 7050", "12GB LPDDR4X / 256GB UFS 3.1", 10, 189.0, 34.2, 315.0, 14.8, 12.5, 3.75),
        ("Lenovo", "ThinkPad X1 Carbon Gen 11", "Laptops", "14-inch Ultrabook", "Intel Core i7-1365U", "16GB LPDDR5 / 512GB NVMe", 8, 1120.0, 145.0, 1200.0, 85.0, 45.0, 15.71),
        ("Kingston / Crucial", "DDR4/DDR5 288-Pin DIMM", "PCBs/Circuit Boards", "288-Pin DIMM", "DRAM BGA + SPD", "8GB-32GB DDR4/DDR5", 10, 28.0, 55.0, 140.0, 6.5, 14.0, 5.32),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO motherboard_hardware_catalog
           (brand, model, category, form_factor, socket_or_chipset, memory_support, pcb_layers,
            weight_grams, gold_mg, silver_mg, copper_g, palladium_mg, est_scrap_usd)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        hw_seed,
    )

    # 5. Persistent User Record Vault Tables inside Enterprise DB
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_scans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scan_id TEXT,
        timestamp TEXT,
        user_name TEXT,
        media_type TEXT,
        filename TEXT,
        company TEXT,
        model TEXT,
        category TEXT,
        subtype TEXT,
        weight_kg REAL,
        weight_g REAL,
        gold_mg REAL,
        silver_mg REAL,
        copper_g REAL,
        palladium_mg REAL,
        scrap_value_usd REAL,
        confidence_pct REAL,
        components_summary TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_ml_models (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT,
        timestamp TEXT,
        user_name TEXT,
        dataset_name TEXT,
        rows_cleaned INTEGER,
        target_col TEXT,
        task_type TEXT,
        selected_model TEXT,
        winner_model TEXT,
        metric_name TEXT,
        metric_value REAL,
        duration_s REAL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_intakes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_id TEXT,
        batch_id TEXT,
        timestamp TEXT,
        user_name TEXT,
        category TEXT,
        brand TEXT,
        model TEXT,
        serial_no TEXT,
        quantity INTEGER,
        weight_kg_unit REAL,
        total_weight_kg REAL,
        est_value_usd REAL,
        esg_score INTEGER,
        location TEXT,
        priority TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_pickups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id TEXT,
        timestamp TEXT,
        user_name TEXT,
        phone TEXT,
        address TEXT,
        city TEXT,
        category TEXT,
        center_name TEXT,
        eta TEXT,
        status TEXT DEFAULT 'Scheduled'
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_certificates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cert_id TEXT,
        timestamp TEXT,
        org_name TEXT,
        reg_no TEXT,
        auditor TEXT,
        period TEXT,
        cert_type TEXT,
        jurisdictions TEXT,
        auth_token TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_roi_forecasts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        forecast_id TEXT,
        timestamp TEXT,
        user_name TEXT,
        total_units INTEGER,
        monthly_months INTEGER,
        growth_pct REAL,
        cycle_value_usd REAL,
        projected_total_usd REAL,
        co2_abated_kg REAL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id TEXT UNIQUE,
        timestamp TEXT,
        user_name TEXT,
        contact TEXT,
        city TEXT,
        category TEXT,
        severity TEXT,
        tracking_id TEXT,
        description TEXT,
        status TEXT DEFAULT 'Open / Under Review'
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS user_activity_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        user_name TEXT,
        user_role TEXT,
        module TEXT,
        action TEXT,
        category TEXT,
        summary TEXT,
        value_usd REAL DEFAULT 0.0,
        co2_kg REAL DEFAULT 0.0,
        details TEXT
    )""")

    # 6. Create fast B-Tree Indexes on big tables for <20ms queries
    for sql_idx in [
        "CREATE INDEX IF NOT EXISTS idx_inv_cat ON ewaste_inventory(device_category)",
        "CREATE INDEX IF NOT EXISTS idx_inv_brand ON ewaste_inventory(brand)",
        "CREATE INDEX IF NOT EXISTS idx_inv_country ON ewaste_inventory(country)",
        "CREATE INDEX IF NOT EXISTS idx_logs_cat ON processing_logs(device_category)",
        "CREATE INDEX IF NOT EXISTS idx_logs_stat ON processing_logs(processing_status)",
        "CREATE INDEX IF NOT EXISTS idx_pcb_type ON pcb_components_db(pcb_type)",
        "CREATE INDEX IF NOT EXISTS idx_scans_ts ON saved_scans(timestamp)",
        "CREATE INDEX IF NOT EXISTS idx_act_ts ON user_activity_log(timestamp)",
    ]:
        conn.execute(sql_idx)

    conn.commit()
    conn.execute("VACUUM")
    stats = {
        "ewaste_inventory": conn.execute("SELECT COUNT(*) FROM ewaste_inventory").fetchone()[0],
        "processing_logs": conn.execute("SELECT COUNT(*) FROM processing_logs").fetchone()[0],
        "pcb_components_db": conn.execute("SELECT COUNT(*) FROM pcb_components_db").fetchone()[0],
        "motherboard_hardware_catalog": conn.execute("SELECT COUNT(*) FROM motherboard_hardware_catalog").fetchone()[0],
        "size_mb": round(os.path.getsize(ENT_DB_PATH) / (1024 * 1024), 2),
    }
    conn.close()
    return stats


if __name__ == "__main__":
    print(upgrade_enterprise_database())
