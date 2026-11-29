# TASK 21 REPORT — Environmental Impact & Carbon Intelligence AI

**Project:** EcoReclaim AI Enterprise  
**Student:** Azhar Fareed Mulla | USN: 2SA25MC002  
**Guide:** Dr. Nisha S Amin  
**Date:** 2026-11-16  
**Status:** ✅ COMPLETE

---

## 1. Features Implemented

| # | Feature | Status |
|---|---------|--------|
| 1 | Environmental impact overview with dataset-sourced CO2, energy, waste metrics | ✅ |
| 2 | Per-device impact calculation by UID | ✅ |
| 3 | Batch impact aggregation (multiple devices) | ✅ |
| 4 | Category-wise environmental impact statistics (15 categories) | ✅ |
| 5 | Recovery strategy environmental comparison (5 strategies) | ✅ |
| 6 | Material recovery quantities per device | ✅ |
| 7 | Waste diverted calculation (weight × recyclable %) | ✅ |
| 8 | Environmental factors derived from dataset averages | ✅ |
| 9 | Custom factor override support (authorized users) | ✅ |
| 10 | Impact history storage (JSON) | ✅ |
| 11 | Calculation methodology documentation in UI | ✅ |
| 12 | Data source and confidence indicators | ✅ |
| 13 | CSV, JSON and Markdown report export | ✅ |
| 14 | 4-tab UI: Overview, Category Analysis, Strategy Comparison, Report | ✅ |
| 15 | Missing data handling (NOT ENOUGH DATA) | ✅ |
| 16 | Charts: CO2 by category, Energy by category, Recyclable %, Strategy comparison | ✅ |

---

## 2. Files Created / Modified

| File | Action | Lines | Description |
|------|--------|-------|-------------|
| `app/environmental_impact.py` | Created | ~480 | Environmental Impact Intelligence module |
| `app/streamlit_app.py` | Patched | 5026 → 5044 | Import, nav entries (×2), page route |
| `data/environmental/` | Created (dir) | — | Impact history and custom factors storage |

---

## 3. Calculation Methodology

### CO2 Saved
```
Source: ewaste_dataset_4000.csv → co2_saved_kg column
Type: Direct dataset value (NOT independently measured)
Range: 0.5 – 44.99 kg per device
```

### Energy Recovered
```
Source: ewaste_dataset_4000.csv → energy_recovered_kwh column
Type: Direct dataset value
Range: 1.01 – 85.0 kWh per device
```

### Waste Diverted
```
Formula: waste_diverted_grams = weight_grams × (recyclable_percentage / 100)
Source: Both values from ewaste_dataset_4000.csv
Type: Calculated from dataset values
```

### Material Recovery
```
Source: ewaste_dataset_4000.csv material columns
Metals: Gold (mg→g), Silver (mg→g), Copper (g), Palladium (mg→g),
        Lithium (g), Cobalt (g), Aluminium (g), Iron/Steel (g)
Type: Direct dataset values with unit conversion
```

### Recovery Strategy Comparison
```
Method: Baseline CO2 × Strategy Multiplier
Multipliers:
  - Repair & Reuse:    2.5× (waste hierarchy — highest benefit)
  - Refurbishment:     2.0× (partial reuse + component reuse)
  - Parts Harvesting:  1.5× (component-level reuse)
  - Material Recovery: 1.2× (raw material extraction)
  - Recycling:         1.0× (baseline — direct dataset value)

⚠️ Multipliers are documented assumptions based on EPA waste hierarchy
   principles. They are NOT independently measured values.
```

---

## 4. Data Sources and Factors

| Source | Records | Used For |
|--------|---------|----------|
| `ewaste_dataset_4000.csv` | 4,200 | CO2, energy, weight, recyclable %, material content, conditions |
| `material_recovery_pricing.csv` | 800 | Recovery rates (referenced) |
| EPA Waste Hierarchy | — | Strategy multiplier assumptions (documented) |

### Dataset-Derived Factors (per category)
- Average CO2 saved per device
- Average energy recovered per device
- Average weight
- Average recyclable percentage
- Sample count per category

---

## 5. Test Results

```
  PASS  1. Module compiles
  PASS  2. Module imports
  PASS  3. App compiles
  PASS  4. Overall stats (4200 devices, CO2=94737.85kg)
  PASS  5. Category stats (15 categories)
  PASS  6. Device impact (EW002931: CO2=42.71kg)
  PASS  7. Invalid UID handled gracefully
  PASS  8. Waste diverted = 974.87g (verified formula)
  PASS  9. Material recovery (7 metals in device)
  PASS  10. Strategy comparison (Reuse CO2=106.775 > Recycling=42.71)
  PASS  11. Calculation notes and data source present
  PASS  12. Batch impact (5 devices, CO2=135.88kg)
  PASS  13. Environmental factors (15 categories)
  PASS  14. CSV and JSON export

  RESULTS: 14/14 PASS, 0/14 FAIL
```

---

## 6. Verified Test Data

| Metric | Value | Source |
|--------|-------|--------|
| Total Devices | 4,200 | Dataset |
| Total CO2 Saved | 94,737.85 kg | Dataset sum |
| Device EW002931 CO2 | 42.71 kg | Dataset record |
| Device EW002931 Waste Diverted | 974.87 g | Calculated: 1100.3g × 88.6% |
| Device EW002931 Materials | 7 metals | Dataset columns |
| Reuse vs Recycling CO2 | 106.775 > 42.71 | Multiplier: 2.5× vs 1.0× |
| Batch (5 devices) CO2 | 135.88 kg | Aggregated |
| Categories | 15 | Dataset unique |

---

## 7. API Functions

| Function | Arguments | Returns |
|----------|-----------|---------|
| `get_overall_stats()` | — | Aggregate stats for entire dataset |
| `get_category_impact_stats()` | — | Per-category environmental stats |
| `calculate_device_impact(uid)` | Device UID | Device impact with confidence & notes |
| `calculate_batch_impact(uids)` | List of UIDs | Aggregated batch impact |
| `compare_recovery_strategies(uid)` | Device UID | 5-strategy comparison with multipliers |
| `get_environmental_factors()` | — | Dataset-derived + custom factors |
| `save_custom_factors(dict)` | Factors dict | Saves custom overrides |
| `save_impact_record(record)` | Impact dict | Saves to history, returns ID |
| `get_impact_history()` | — | All saved impact records |
| `export_impact_data(fmt)` | "csv" or "json" | Category stats export |
| `render_environmental_impact()` | — | Streamlit 4-tab UI |

---

## 8. Known Limitations

| Limitation | Mitigation |
|------------|------------|
| CO2 and energy values from dataset, not independently measured | Clearly labeled with source in UI |
| Strategy multipliers are assumptions, not measured | Documented as assumptions with EPA reference |
| No water consumption data in dataset | Field displays "NOT ENOUGH DATA" |
| No real-time emission tracking | Historical records from dataset |
| No certified environmental claims | Disclaimer in report output |
| Processing costs not included in environmental analysis | Separate from Market Intelligence module |

---

## 9. Pending Dependencies

| Dependency | Status | Impact |
|------------|--------|--------|
| Independent CO2 measurement data | Not available | Using dataset values |
| Water consumption dataset | Not available | Feature ready, needs data |
| Certified emission factors (EPA/IPCC) | Not integrated | Would improve accuracy |
| Real-time sensor integration | Not implemented | Future enhancement |

---

## 10. Integration Points

- **Material DNA Intelligence** → Material composition data
- **Recovery Optimization** → Strategy recommendations
- **Recycling Analytics** → Processing data
- **Supply Chain** → Device tracking by UID
- **Market Intelligence** → Material value context
- **Facility Optimization** → Batch processing data

---

## 11. Navigation

- **Admin Sidebar:** 🌍 Eco Impact
- **User Sidebar:** 🌍 Eco Impact
- **Page Route:** `env_impact`
- **Import Guard:** `_ENV_IMPACT_OK`

---

*Report generated: 2026-11-16 | EcoReclaim AI Enterprise v7.5*
