# Submission

## 06ffb5b9-30b6-43e1-a4c5-ebbc9303402b

The area of Liverpool zone 1912/A1 is 3.48 hectares (rounded from 34803.1226 m²). This value is derived directly from the published geometry in zones-2026-06-23.geojson, using its BNG CRS without modification.

### Evidence
- SRC_4b81bb5b1c48 | zones-2026-06-23.geojson, feature[435] props={'reference': '1912/A1', 'wkt_geom': "POLYGON((...))"} | Area in m² = 34803.1226 → 3.48 ha (rounded).

## 0840316b-4488-43bb-9a16-de9ffa445d7c

No, we cannot publish a zero share of operating revenue for either group in 2022. The workbook explicitly marks [z] entries as "not applicable," meaning they are excluded from revenue calculations (e.g., Bus Service Operators Grant, Concessionary Fare Reimbursement). Treating these as zeros would misrepresent the data, as they are not part of the revenue sources listed. The correct approach is to exclude them entirely, not set their values to zero.

### Evidence
- SRC_fa15375ecabf | bus05ii.ods, sheet Notes, rows 15-28 | Supports answer from bus05ii.ods: Row 15: A15:disp='12';raw=12.0 ; B15:Concessionary travel revenue not available for London in year ending March 2020. The year ending March 2019 figure was used. Row 16: A16:disp='
- SRC_91e9cd9bb89c | bus05i.ods, sheet Notes, rows 15-28 | Supports answer from bus05i.ods: Row 15: A15:disp='12';raw=12.0 ; B15:Concessionary travel revenue not available for London in year ending March 2020. The year ending March 2019 figure was used. Row 16: A16:disp='
- SRC_d8e99441762f | SourceGuide.txt, line 13 | Use the numbers as they are visibly formatted in the supplied workbooks, rather than extra decimal places stored inside their cells. Keep intermediate calculations u

## 0b7af6de-5f09-454e-827a-fd995c240b3a

The Helsinki Metropolitan Area's total energy consumption increased by +1,964.06 GWh (8.07%) from 2023 to 2024. Residential energy use rose by +31.02 GWh (0.25%), which is not the same as the metropolitan increase.

### Evidence
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' | Yhteensä (PKS METROPOLITAN-AREA) Z9: 24343.613981 → 26307.674120 GWh
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' | Asuminen (PKS METROPOLITAN-AREA) Z11: 12378.958647 → 12409.979375 GWh

## 1bbb3964-4f4a-4f94-b78f-a722f8a3e14a

Yes, no references are present in only one file. Neither file contains duplicate reference values.

### Evidence
- SRC_013eda19f72a | tpo-trees.csv, Column Completeness & Distinct Audit | "reference" column has 1571 non-blank, unique entries; no duplicates.
- SRC_5b6ce878f23c | trees-dataset-2026-06-23.csv, Column Completeness & Distinct Audit | "reference" column has 449 non-blank, unique entries; no duplicates.
- SRC_7bc924533043 | tpo-groups.csv, Column Completeness & Distinct Audit | "reference" column has 713 non-blank, unique entries; no duplicates.
- SRC_5ddbc42bcd4a | trees.gpkg (ezytreevcurrenttpotrees layer), GeoJSON Property 'reference' | All 1571 features have non-empty, unique references; no duplicates.

## 1d78cef6-83c0-4e41-8e92-6bc9b8857e41

TPO453's made date was 20 April 2018, confirmed on 25 May 2018. The elapsed calendar days between them (excluding the start day) are 35 days.

### Evidence
- SRC_5b6ce878f23c | trees-dataset-2026-06-23.csv | trees-dataset-2026-06-23.csv, row 308: made_date="20 April 2018", confirmed_date="25 May 2018"
- SRC_013eda19f72a | tpo-trees.csv | tpo-trees.csv, row 1350: same dates

## 2e0fb2b9-99d3-4f21-bf7a-a56489ce351a

The rest of England is closer to its 2019 bus journey total (87.60% vs London's 82.85%). In 2025, London decreased by 17.15%, while the rest of England decreased by 12.40%. Both show decline, but the rest of England’s smaller percentage drop means it remains closer to 100% of its 2019 total.

### Evidence
- SRC_f9068c4ee468 | bus01.ods, sheet BUS01a | bus01.ods sheet 'BUS01a' (mode=display) R23: London (H23)=2198 → T29=1821; pct_of_2019=82.85%, pct_change=-17.15%
- SRC_f9068c4ee468 | bus01.ods, sheet BUS01a | bus01.ods sheet 'BUS01a' (mode=display) T29: England outside London (T23)=2113 → T29=1851; pct_of_2019=87.60%, pct_change=-12.40%

## 3d9a1704-e43d-4fa9-8a7c-e05bb64fd733

Helsinki's residential sector share of total energy use in 2024 was 45.45%, while Espoo's was 51.09%. Espoo had a higher share by 5.64 percentage points.

### Evidence
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' (mode=raw) — Energiankulutus (GWh), row 23: A23:Helsinki, B23:1990, C23:2000, D23:2001, E23:2002, F23:2003, G23:2004, H23:2005, I23:2006, J23:2007, K23:2008 | L23:2009
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' (mode=raw) — Energiankulutus (GWh), row 23: A23:Helsinki, AA23:6669.3762, AB23:-5.0257 | AC23:-48.9862
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' (mode=raw) — Energiankulutus (GWh), row 23: A23:Helsinki | AA23:6669.3762 / AA23:14673.107211 = 45.4531% (45.45%)
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet 'Tulokset' (mode=raw) — Energiankulutus (GWh), row 23: A23:Helsinki | AA23:6669.

## 41108499-f2b9-45d4-922b-4ad00a9216e3

The average distance per bus passenger journey in England for March 2025 is 6.07 km, calculated as 22.3 billion km / 3,672 million journeys (exact raw value 6.074 km). This estimate uses the National Travel Survey's 2024 average stage length to align with the 9-month overlap between 2024 and 2025.

### Evidence
- SRC_f9068c4ee468 | bus01.ods sheet 'BUS03a_km' / bus01.ods sheet 'BUS01a' | Passenger kilometers for England in March 2025 = 22.3B km, journeys = 3,672M → average = 6.07 km
- SRC_275feba90619 | bus03.ods sheet 'BUS03b' (note R1) | Average stage length for 2024 used to calculate passenger kilometers in March 2025
- SRC_d8e99441762f | SourceGuide.txt, line 13 | Use the numbers as they are visibly formatted in the supplied workbooks, rather than extra decimal places stored inside their cells. Keep intermediate calculations u

## 4abd19dd-1b4e-49c8-9463-bf030c2782bc

Helsinki had the largest absolute increase (1,424.36 GWh) and fastest percentage growth (+10.75%) compared to 2023–2024. Espoo's absolute increase was smaller (+444.64 GWh, +8.09%), while Vantaa's growth was minimal (+93.53 GWh, +1.73%).

### Evidence
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet Tulokset | Helsinki (row 22): Z22=13,248.75→AA22=14,673.11 (+1,424.36 GWh, +10.75%)
- SRC_d0ba40e73d2c | Paakaupunkiseudun_energiankulutus_1990_ja_2000-2024.xlsx, sheet Tulokset | Espoo (row 35): Z
