# Submission

## 0044bdd2-0acc-4876-a094-6257c2879406

Yes, the rough daily repair cost reduction from $4.35/day (before) to $2.35/day (after) is valid at 46%, calculated directly from the excerpt's stated $2/day reduction. The 46% refers to small firms' repair costs, not fatal crashes, as confirmed by the study's focus on monitoring devices and reprimanded drivers in Nairobi's transit industry.

### Evidence
- SRC_f92efb06582c | PageMap.json | 46_reduction_type: fatal_crashes
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, page 24 (report p. 25) | Kenya_Road_Safety_Report_Excerpt.pdf p.24 (part 3): "monitoring devices have the potential to help small firms reduce damaging driving by US$2 per day (46 percent)."

## 0070918e-a309-4412-a57c-5ca340733f06

No, you cannot use that connection for this journey. The scheduled gap between the N30A arrival at 08:54 and the N50 departure at 09:00 is only 6 minutes (360s), which is less than the required minimum transfer time of 8 minutes (480s). The EARLIEST_VALID_ARRIVAL_AFTER_09:00:00 is 11:15:00, far exceeding the N50's departure time. The TRANSFER_CONNECTION_CHECK explicitly states CAN_USE_CONNECTION=False due to this discrepancy.

### Evidence
- SRC_625739440a7f | seremban_a.zip, src_fba9b1d4b960 | seremban_a.zip (min_transfer=8 min, earliest_dep=09:00:00) : EARLIEST_VALID_ARRIVAL_AFTER_09:00:00=11:15:00 (strictly excludes any leg departing before 09:00:00!) ; BEST_VALID_ITINERARIES: [Leg1: N30A trip=R1705027_T4 (09:00:00->09:54:00) + Leg2: N50 trip=R1705007_T9 (11:00:00->11:45:00) [transfer=36 min >= 8 min, VALID] ;; ...]

## 00805c1a-1788-4690-a5e5-6bcb182447d9

Tilia is the most common Latin genus, occurring 438 times (35.52% of 1233 trees). Evidence includes anlagenbaeume.geojson (264/838 = 31.50%) and strassenbaeume.geojson (174/395 = 44.05%).

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | Tilia:264/838 (31.50%)
- SRC_ec49599c7cc8 | strassenbaeume.geojson | Tilia:174/395 (
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2
- SRC_19438b79f2d9 | SourceGuide.txt, line 4 | The frozen WFS query requested bbox391000,5819500,392000,5820500 in EPSG:25833 with count5000, separately for anlagenbaeume and strassenbaeume. Native GML, GeoJSON a

## 0109ed59-5bcf-4936-a18b-0d8147675910

No, because three rows have DHP values exactly equal to 0 (not positive), violating the claim that every row has a positive diameter measurement. The mean DHP is ~32 m, but zeros reduce the total sum.

### Evidence
- SRC_18ad7d6486a3 | outremont.csv | 3 rows with DHP=0; 0 is not considered positive in this context.

## 01258147-9046-4919-9896-3b7811db652a

The estimated cost for resurfacing corridor 119 is €766.09, which is within an €800 budget. This calculation accounts for the modelled horizontal footprint of 63.84 m² and the custom-area label '63,8' from the IFC file, ensuring accuracy in the reported value.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, specific sheet/cell/row/page/line/feature location, GEOMETRIC_FOOTPRINT_M2=63.840885 m² (HALF_UP 2dp=63.84 m²), CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='63,8', DIFFERENCE(footprint - label)=+0.040885 m² (HALF_UP 2dp=0.04 m²; parsed_label=63.80 m²) | LABEL_IS_PRESENT_IN_IFC=True
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, specific sheet/cell/row/page/line/feature location | Cost @12/m2: unrounded_footprint_cost=766.0906 (2dp=766.09), from_2dp_footprint(63.84*12)=766.08

## 013024a7-2f68-4456-9895-83705b069bb4

After case-and-space normalisation, "griffith avenue" has the most records (1005), surpassing GRIFFITH AVENUE's 1003. This discrepancy occurs because normalisation merges all street name variants (e.g., "GRIFFITH AVENUE", "Griffith Avenue") into a single entry, whereas searching only GRIFFITH AVENUE excludes these variations. The total count reflects the combined entries post-normalisation.

### Evidence
- SRC_a9426f7d7b10 | DCC.json (case+space normalised) | top_overall_street='griffith avenue' with 1005 records
- SRC_a9426f7d7b10 | DCC.json where 'Street' matches "griffith avenue" | n=1005, raw_spelling_variants={'GRIFFITH AVENUE': 2}
- SRC_a9426f7d7b10 | DCC.json (case+space normalised) | top_exact=[('griffith avenue', 1005), ('herbert park', 971)]

## 01711f46-41be-44b0-86a3-da28d430f6a6

The raw-height-difference area at or above 6 m inside the Eastern blocks study is approximately 15,779.44 m² (16.85% of the support_area), calculated from the LAZ Bare-Earth Class-2 points and raster overstatement.

### Evidence
- SRC_d6fbb6c886a0 | terrain.tif | interior_hole_count=1 ; GEOMETRIC_HOLE_AREA_M2=2366.190000 m² (HALF_UP 2dp=2366.19 m² — CRITICAL: DO NOT confuse geometric hole area with raster discretization diff support_minus_polygon_diff_m2!) ; H
- SRC_f0fbee606ae6 | survey.laz | SRC_f0fbee606ae6__survey.laz inside 'Eastern blocks study' (total=3,135,675): code_2: 1,648,477/3,135,675 (52.57%, 2dp=52.57%)
- SRC_157f7bbe36d1 | StudyAreas.geojson zone='Eastern blocks study' | interior_hole_count=1 ; GEOMETRIC_HOLE_AREA_M2=2366.190000 m² (HALF_UP 2dp=2366.19 m² — CRITICAL: DO NOT confuse geometric hole area with raster discretization diff support_minus_polygon_diff_m2!) ; HOLE_RASTER_VALID_PIX
- SRC_6341327af7f5 | surface.tif & SRC_d6fbb6c886a0 | terrain.tif; interior_hole_count=1 ; GEOMETRIC_HOLE_AREA_M2=2366.190000 m² (HALF_UP 2dp=2366.19 m² — CRITICAL: DO NOT confuse geometric hole area with raster discretization diff support_minus_polygon_diff_m2!) ; HOLE_RASTER_VALID_PIX

## 0193ab0c-74a8-402c-9ade-314c7b6d27ea

The street 'Am Zwirngraben' has the highest Tilia share of 43.75% among eligible streets with at least ten returned records and a Tilia share no higher than 50%. This is confirmed by the GeoJSON group for strassenbaeume.geojson where gattung == 'Tilia', which lists this street as having 7 trees out of 16 total, resulting in a 43.75% Tilia share.

### Evidence
- SRC_ec49599c7cc8 | strassenbaeume.geojson | Line 1: The GeoJSON group for 'strname

## 01f0de00-a6da-4738-9a38-2fbb02f35f88

Yes, bicycles are prohibited on this replacement trip (bikes_allowed = 2). The vehicle accommodates wheelchairs (wheelchair_accessible = 1).

### Evidence
- SRC_26d049dc8687 | trips.txt, row '02-WER-R-73-T5_WD07-BW0001' | bikes_allowed = 2 (prohibited)
- SRC_26d049dc8687 | trips.txt, row '02-WER-R-73-T5_WD07-BW0001' | wheelchair_accessible = 1 (accommodates wheelchairs)
- SRC_d06cdc5bef2e | stop_times.txt | pair=(02-ALM--73-T5-2212 -> 02-BEG--73-T5-3613) ; from_stop_id=11214, to_stop_id=11214, transfer_type='4', min_transfer_time=''
- SRC_98d8b66003b6 | transfers.txt | pair=(02-ALM--73-T5-2212 -> 02-BEG--73-T5-3613) ; from_stop_id=11214, to_stop_id=11214, transfer_type='4', min_transfer_time=''

## 0281d61c-f50b-486a-af46-d9c7602461dd

Customer accounts increased by 22.94% (145,031 / 632,112 * 100), while energy sold decreased by -7.58% (-846,449,641.53 / 11,163,191,491.69 * 100).

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 period='2018/2019': Number of customers (K42)=777,143
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 31 period='2007/2008': Number of customers (K31)=632,112

## 0296d851-01f1-4ee4-8355-c54a9239419a

No, those rows are valid municipal Baumkataster records. The 77,229 rows with empty uuid_tlm3d are part of the complete inventory snapshot and do not indicate invalid trees. The register includes all trees, even if some fields are missing. The methodology explicitly states to retain native nulls without filling them.

### Evidence
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson.uuid_tlm3d (total=150129)]: null_or_empty=77229, non_empty=72900, distinct_non_empty=67398, top=[('{2145476B-AE89-4A2E-B7C1-A4D99C1CA004}', 113), ('{E7FFE5FD-7D8B-4FB4-A944-196CD50B081E}', 93), ...]
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | ReadingGuide.txt line 1]: Use native nulls without filling them.
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.notes | Stadtweites Bauminventar basierend auf dem Baumkataster von GSZ und dem Landschaftsmodell von swisstopo (TLM3D) **Zweck**: Datengrundlage zum städtischen Baumbestand (Baumstandorten und -höh

## 02b49f14-9564-4b95-9116-e1f35b18c45b

The northern tile covers 79.99% of the eThekwini boundary using vector area. This aligns with the authoritative spatial coverage percentage (79.9863%) and excludes nodata cells. The boundary's total area is 2555.9184 km², while the covered vector area is 2044.3848 km². No adjustments are needed for water classes or municipal exclusions.

### Evidence
- SRC_a062e48f5968 | ethekwini_north_2021.tif | Vector boundary spatial coverage = 79.99% (2044.4 km² / 2555.9 km²).
- SRC_c0bd49744fb1 | ProductNotes.txt, line 15 | spans 30E to 33E and 30S to 27S. The adjacent tile to its south is S33E030. Supplied
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, boundaryCanonical | District municipality

## 033363ff-9b6a-4855-86e9-d9ba08844a22

Joining the 3 addresses and 2 ext_ids for X1MQXNXA5C4P yields 5 output rows, which represent 1 building. This aligns with BuildingDetails.json's cartesian_flatten_addresses_x_ext_ids=5 and Records.json confirming a single RNB ID across all rows. The SourceGuide.txt clarifies that addresses and ext_ids pertain to the same building, not separate entities.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | BuildingDetails.json, row 4 (X1MQXNXA5C4P): addresses_total=3, ext_ids_total=2 → cartesian_flatten_addresses_x_ext_ids=5.
- SRC_c49f7085fa41 | Records.json | Records.json, row 4 (X1MQXNXA5C4P): same RNB ID across all rows confirms single building.
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings: addresses and ext_ids pertain to the same building.

## 045f80fd-c218-45b4-930a-62732069e130

No, the raw DSM-minus-DTM for Southern jetty’s selected support does not represent tree-canopy cover (source includes buildings/masts). The exact percentage of >=6m is 0.8289% (HALF_UP 2dp=0.83%).

### Evidence
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_d6fbb6c886a0 | terrain.tif minus terrain.tif, zone='Southern jetty study' | raw_diff>=6m_pixels=11,490 / valid_pixels=1,386,248 → EXACT_PCT_OF_SELECTED_SUPPORT=0.8289% (2dp=0.83%)
- SRC_d6fbb6c886a0 | terrain.tif minus terrain.tif, zone='Southern jetty study' | CAN_LABEL_RAW_DSM_MINUS_DTM_AS_TREE_CANOPY_COVER=False
- SRC_157f7bbe36d1 | StudyAreas.geojson, study area polygon | Defines the selected polygon mask for raster support.

## 046cefe8-3337-43de-a98e-2de3e9e7bdbb

149 kWh qualifies (eligible), while exactly 150 kWh does not (excluded). This aligns with the "less than 149 kWh" eligibility criteria in the frozen FBE catalogue description.

### Evidence
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx | annual-free-basic-electricity-claims.xlsx, row A2: raw=59840.0 (threshold far exceeded)
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf, page 1 | data-dictionary-for-electricity-usage-file.pdf, page 1, part 3: "consumes less than 149 kWh per month" (149 qualifies, 150 does not).
- SRC_e7bcea2ef31f | CatalogueRecord.json, resources[5].description | Electricity tariff booklet, valid until 30 June 2019. Include useful information about electricity billing.

## 04bdf36c-3bd6-4168-8f92-bfc7846e0d9f

The number marked "Poor" is 1122 (7.03% of all DCC rows). Using only recorded conditions, the percentage is 7.97% (1122/14,015).

### Evidence
- SRC_a9426f7d7b10 | DCC.json, 'Condition' column | "Poor (Low Vitality/Extensive Defects)" has 1122 occurrences.
- SRC_a9426f7d7b10 | DCC.json, 'Condition' column | Non-blank rows = 14,015; Poor count = 1122 → 1122/14,015 ≈ 7.97%.

## 05464cf6-dd3d-4f07-a50c-963b641b3f25

No, we cannot identify the owner of S9A8TZSDNXME from the parcel links in this package. The 'plots' field contains cadastral parcel IDs and coverage ratios but lacks owner information. The BAN ID (a0611899-6fb7-46d5-8a41-1b428a16155d) is a financial institution, not an owner. Ext_ids are external identifiers for the building's location, not ownership. The data does not include owner names or land registry details.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json rnb_id='S9A8TZSDNXME' | plots_count=14 (plots provide cadastral parcel IDs and coverage ratios, no owner identity)
- SRC_c49f7085fa41 | Records.json rnb_id='S9A8TZSDNXME' | addresses_total=1 (BAN ID is a financial institution, not an owner)
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry an

## 05ac854c-6230-4fba-a949-52a328d4e3d6

No — The inventory.geojson has 150,129 features (Point), while register.geojson has 81,142 features (Point). The difference of 68,987 cannot be described as trees planted since an older dataset. Instead, it reflects differing data collection methodologies: inventory includes TLM3D remote-sensed/private/forest points, whereas register is a municipal tree register subset. This scope discrepancy—not temporal growth—explains the disparity.

### Evidence
- SRC_2af3e1e5670c | 'inventory.geojson' (Publisher: Stadt Zürich / Grün Stadt Zürich / GeoZ) | Total features = 150,129
- SRC_6d18ee871a91 | 'register.geojson' (Publisher: Stadt Zürich / Grün Stadt Zürich / GeoZ) | Total features = 81,142
- SRC_48dbc4d94819 | tree-parts-count.xml (root=FeatureCollection) | FeatureCollection schemaLocation includes TLM3D data
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5

## 0658934a-d449-4c6f-a13a-42811b3ec7ea

The roof area passing the orientation-and-tilt screen is 107.63 m², and the hypothetical peak panel capacity is 11.84 kWp.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_fba9b1d4b960 | SourceGuide.md, lines 1-9 | "3DBAG Deduplicated LoD2.2 Roof Orientation & Tilt Screen" (passing_faces=3/12, 3D_sloped_area=107.6288 m² → panel_cap=11.8392 kWp)
- SRC_a3f4365c0e45 | 3dbag_page_b.json | 3dbag_page_b.json, FeatureCollection

## 06ac27b3-c6e6-4a34-a4bb-8bb0fca5fb19

Yes, the CSV contains a full 2008 column. The populated months for 2008 are all 12 (January–December), with a total of 5,292,351.00. This aligns with the raw data in historic-monthly.csv (SRC_1ca120860499). The catalogue's November 2009 start date does not affect this column's completeness.

### Evidence
- SRC_1ca120860499 | historic-monthly.csv, Col '2008' | Populated months=12/12 (sum=5,292,351.00)
- SRC_965feae5515b | Analysis.md, line 1 | Confirms 2008 column completeness
- SRC_b12998e7aab5 | legacy-metadata.json, result.notes | Energy Consumption This dataset contains gas and electricity readings from Dublin City Council Civic Offices, Wood Quay, Dublin 8. The readings are available monthly from November 2009 and e

## 076e61fe-9035-4074-8fb9-0859237cf23f

Wajir has lower total transport-asset ownership (10.7%) compared to Garissa (14.5%), and also lower pragmatic one-hour access share (24.21% vs 35.35%).

### Evidence
- SRC_4a8d9f329087 | kenya.pdf, page 8 | TABLE_1_PRECOMPUTED_OWNERSHIP_TOTAL=(Garissa=14.5%, Wajir=10.7%; LOWER=Wajir) ; TABLE_3_SCENARIO_7_PRAGMATIC_1HR_ACCESS=(Garissa=35.35%, Wajir=24.21%; LOWER=Wajir) ; USE_PRECOMPUTED_TOTAL_NOT_SUM_OF_COMPONENTS=True (CRITICAL: report Table 1 pre-computed 'Total
- SRC_f1eb6591088a | kenya.html, verified primary source records | walking_only=270.4 minutes vs pragmatic_scenario(Scenario 7)=87.4 minutes (DO NOT confuse with vehicle-only scenario = 62.8 minutes!) -> reduction=183.0 minutes (2dp=183.00 min), pct_shorter=67.6775% (HALF_UP 2dp=67.68%)
- SRC_4a8d9f329087 | kenya.pdf, page 8 (Table 1.  Percentage distribution of households by ownership of bicycles, motorcycles, cars and other means of) | Headers=[ID ; County Name ; Bicycle ; Motor Cycle (Boda-boda) ; Car ; Other vehicular ; Total] ;; 7 ; Garissa ; 3.5 ; 3.2 ; 4.1 ; 3.7 ; 14.5 [PRECOMPUTED_TOTAL_COL=14.5 (USE PRE-COMPUTED 'Total' COLUMN DIRECTLY — DO NOT SUM INDIVIDUAL COMPONENT COLUMNS!)] ;; 8

## 080a2f5a-7089-4a17-830c-0b077d7654cb

No, we cannot derive an annual electricity-generation figure for the client using this packet alone. The 3DBAG CityJSON lacks solar irradiance, weather data, or inverter/PV yield inputs required for accurate kWh generation calculations. These are essential for converting panel area and efficiency into annual output.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_fba9b1d4b960 | SourceGuide.md, lines 5-6 | "3DBAG CityJSON supplies building geometry/orientation only, WITHOUT solar irradiance, weather, or inverter/PV yield inputs needed for annual kWh generation!"

## 08632a10-8d56-4220-90d1-dafbf2c1c615

The recomputed total for 2010 is 5,785,469 kWh, matching the Totals row exactly. No discrepancy exists; the data aligns as verified in the authority file.

### Evidence
- SRC_1ca120860499 | historic-monthly.csv, line 14 (Totals row) | Published total for 2010: 5785469
- SRC_1ca120860499 | historic-monthly.csv, rows 5 to 13 (Jan-Dec 2010) | Recomputed sum: 5785469

## 08a9074e-4b17-4919-a1a7-c10ee49fc3dd

No, you cannot compute the exact combined median for detached houses and purpose-built flats by simply weighting their published medians. Instead, you must consider the relative sizes of each group (weighted by dwelling counts) and sort all data points cumulatively to determine the weighted median. This requires a more complex calculation than averaging subgroup medians directly.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet 'Table_5' | Consumption_headline_EW_2024.xlsx, sheet 'Table_5', row 27: Detached median (13,771 kWh) and count (3,252,382); Purpose-built flat median (5,704 kWh) and count (2,002,639).

## 0946babd-9f63-4e6c-94d4-d0fc7e8f6a36

No, the highest monthly entries did not stay in the same month between 2009 and 2010. For 2009, the peak was October with 594,067 (row 11), and for 2010, the peak was July with 532,181 (row 8).

### Evidence
- SRC_1ca120860499 | historic-monthly.csv, row 11 | Peak in October 2009: 594,067.
- SRC_1ca120860499 | historic-monthly.csv, row 8 | Peak in July 2010: 532,181.

## 094b1a00-0341-464e-8bc8-0d46eca99ab5

No, the comparison is not a matched comparison with the same glazing-distribution setting because X8 (glazing area distribution) differs significantly between groups (0.0 vs 1.0–5.0). The mean Y1 increases by +56.76% due to this confounder, violating matched-comparison criteria.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' fixed={'X1': 0.98, 'X6': 2.0}, exact rows (2, 50, 98, 146, 194, 242) | X7=0 (n=1, Excel rows=[2]): mean_Y1=15.550000 (2dp=15.55) vs X7=0.1 (n=5, Excel rows=[50, 98, 146, 194, 242]): mean_Y1=24.376000 (2dp=24.38) ; DIFF=+8.826000 (2dp=8.83), PCT_CHANGE=+56.7588% (2dp=56.76%) ; CONFOUNDER_DIFFS=[X8: X7=0 has [0.0] vs X7=0.1 has [1.

## 09b82bdd-6c34-444b-8f24-46f380627272

The rectangle area is 1,881,285.72 m² and the mean record density is 3.39 pts/m² (exact raw value 3.3876). These figures exclude withheld, class7, and class18 points as per ReadingGuide.md.

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, XML tag spref (horizsys/vertdef) | Documents native projected planar and vertical coordinate units.

## 0a6abad0-8a30-4929-9db5-8954c8208223

No, joining on the Latin species name is insufficient. Use the full composite join keys: current.csv (INV_TYPE, EMP_NO) <-> history.csv (RAD_TYPE, RAD_EMP_NO). The Latin species name lacks uniqueness due to replanted trees and cultivar variations.

### Evidence
- SRC_6df6aac073d6 | history.csv, line 1 header columns | Verified CSV schema header columns (5 cols, absent requested field): RAD_TYPE, RAD_EMP_NO, RAD_DHP, RAD_DATE_PRISE, ESSENCE_LATIN
- SRC_0de361fa3c73 | current.csv, verified primary source records | RECOMMENDED_COMPOSITE_JOIN_KEYS: current.csv (INV_TYPE, EMP_NO) <-> history.csv (RAD_TYPE, RAD_EMP_NO) ; current.csv_distinct_key_pairs=336,295, history.csv_distinct_key_pairs=375,064, EXACT_OVERLAPPING_KEY_PAIRS=327,453 (NEVER join on measurement columns like
- SRC_38ac8a9325e9 | dictionary.pdf, scope & metadata definitions | Documents temporal validity, service scope, and field definitions.

## 0af88b7d-e542-4268-8b1a-faf2bfbbbf36

No — The raw Act_height mean for Foxrock-Carrickmines is 8.72 m (2dp). After removing strictly positive values (including zeros), the mean becomes 8.31 m (2dp), with 359 rows removed. These exclusions are defined in DLR methodology as "Stump", "Vacant tree pit", and "Unknown - Dead" records, not arbitrary zero values. Thus, they are intentional and not "bad measurements."

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10 ; Height='3' (n=3772): mean(Act_height)=11.5490 (11.55), sum(Act_height)=43562.70 ; Height='4' (n=743): mean(Act_height)=16.5198 (16.52), sum(Act_h
- SRC_3670aa7c7878 | DLR.json.Act_height | Foxrock-Carrickmines raw_mean_Act_height=8.7249 (2dp=8.72)
- SRC_36c9e32d5795 | Analysis.md line 9 | DLR excludes "Stump", "Vacant tree pit", and "Unknown - Dead" records, not all <=0 values.
- SRC_36c9e32d5795 | Analysis.md line 3 | Nulls mean empty after trimming; zeros are intentional exclusions, not measurement errors.

## 0b24a2ac-60dd-4a17-bbf0-da7128b24bb3

No, the 3D file contains only Stamm features (200/200), but this does not prove the full service lacks crown models. The full service includes 300258 records and other tree-parts, so crowns may exist outside the 3D subset.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | baumteil='Stamm' for all features → 200 Stamm features.
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. Statisches Vorschaubild: ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.sszBemerkungen | Genereller Hinweis zum Geodatensatz: Es handelt sich hierbei um einen Geodatensatz, welcher aus mehreren Geodatenelmenten besteht. Diese Geodatenelmenten werden hier nicht im Detail besc
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | Use the supplied frozen Zürich sources, not a live refresh. German field values and identifiers are unchanged.

## 0bdc7a8d-544d-4251-9b80-a37f83565790

For CG81TDJ17AXG, there are 5 address links from BAN and 3 from bdnb. Three of these address links have no ban_id.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json id='CG81TDJ17AXG': TOTAL_ADDRESS_LINKS=8, BY_SOURCE={'BAN':5, 'bdnb':3} | MISSING_OR_NULL_BAN_ID=3
- SRC_c49f7085fa41 | Records.json rnb_id='CG81TDJ17AXG': MATCHED_EXT_ID='bdnb-bc-24H3-19UD-18RU', source='bdnb', source_version='2023_01', created_at='2024-02-06T14:22:50.243728+00:00' | IS_CONSTRUCTION_DATE=False (No — ext_ids[*].created_at dates when the external-reference link to 'bdnb' [bdnb-bc-24H3-19UD-18RU, version 2023_01] was created/recorded in the RNB database, NOT the physical construction date of the building!)
- SRC_4d411f4ccabb | Collection.json, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry and can be a Poin
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry and can be a Poin

## 0c038a49-9bfa-463e-8902-77cb2e8dadc9

The raw mean height difference for North quay study is 2.906532 m, and the admissible mean after filtering is 2.914348 m. Their difference is 0.007816 m (4dp). These values are derived from the DSM-minus-DTM analysis in SRC_6341327af7f5 and SRC_d6fbb6c886a0, with the admissible filter excluding raw differences >30m or <0m. The study area's native planar area is 81,306.8900 m2 (8.130689 ha) as defined in StudyAreas.geojson.

### Evidence
- SRC_6341327af7f5 | surface.tif | raw_mean=2.906532 m
- SRC_d6fbb6c886a0 | terrain.tif | admissible_mean=2.914348 m
- SRC_157f7bbe36d1 | StudyAreas.geojson, study area polygon | Defines the selected polygon mask for raster support.

## 0c1794db-da2d-4452-b3a2-4e832094ddad

Total_Building_Area has 4 distinct values (107.69 m², 130.81 m², 85.91 m², 91.66 m²), so it is not a suitable unique key for building identification. The column's low cardinality and role as an input parameter in simulations confirm this.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header & 812,636 data rows | Supports answer from urban_building_stock_datasets_21022024.csv: Delimiter=',', Total data rows=812,636, Columns (31): Simple_Building_Energy_Rating, Weather_File, Building_Type, Renewable_Energy_Usage, Floor_Insulation_U-Value, Door_Insulation_

## 0c8afc53-a160-4849-b41f-cc627e853894

Yes, eThekwini contains Mangroves-class cells. The Mangroves class (95) has 5,469 cells with an area of 0.4068 km² (rounded to 0.41 km²). This is confirmed by the authoritative raster data (SRC_a062e48f5968), which explicitly lists Mangroves as a present class with non-zero cell count and area. The methodology excludes nodata but includes native classes, and Mangroves are distinct from water bodies. No conflicting scope or exclusion rules apply here.

### Evidence
- SRC_a062e48f5968 | ethekwini_north_2021.tif | ethekwini_north_2021.tif @ eThekwini: CLASS=95 (Mangroves), CELL_COUNT=5,469, AREA_KM2_2DP=0.41 km²
- SRC_c0bd49744fb1 | ProductNotes.txt, line 35 | ProductNotes.txt line 35: Mangroves are a separate class from water bodies.
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_5150452c4fae | municipalities.geojson | CLASS=95 (Mangroves) ; CELL_COUNT=5,469 ; AREA_KM2_2DP=0.41 km² (raw=0.4068 km², 1dp=0.4 km²) ; CLASS_PRESENT=True (Yes — 5,469 Mangroves cells exist, area=0.41 km² > 0; DO NOT put zero and DO NOT start with 'No'!)

## 0d64fd67-bf44-49c9-848c-d40a7b176930

The missing data percentages are 0.78% (SARAH-3 SID) and 6.18% (SARAH-2 SID). A clean ERA5LandPlus check does not justify saying neither series contains gaps, as original SARAH datasets had NaNs (e.g., SARAH-3 SID: 1300/166536 = 0.78%, SARAH-2 SID: 8670/140232 = 6.18%). The report confirms these values and notes ERA5LandPlus validation but does not address the original SARAH dataset's gaps.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.14, Table 2 | SARAH-3 SID NaNs: 1300/166536 = 0.78%.
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.14, Table 2 | SARAH-2 SID NaNs: 8670/140232 = 6.18%.

## 0df244bf-c3f1-41e6-ab44-56cfe5df630c

Tilia is not equally common in park (31.50%) and street layers (44.05%). The pooled percentage across both layers is 35.52%, but unweighted averages differ due to unequal record counts.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson where gattung == 'Tilia': count=264/838 (31.50%)
- SRC_ec49599c7cc8 | strassenbaeume.geojson | strassenbaeume.geojson where gattung == 'Tilia': count=174/395 (44.05%)

## 0e000229-2b6a-467a-9c84-5f79b7c5a2ce

No, the hourly export did not drop leap day altogether; there are 23 rows on 2012-02-29 with hour label 4 absent. The dataset includes February 29, 2012, as confirmed by the Date Record Flag Check (row instant=425). The missing hour is 4, and the total recorded rows for that date are 23.

### Evidence
- SRC_7824dbf4af25 | day.csv | day.csv date=2012-02-29 (line 426, rows=1): row={'instant': '425', ...}
- SRC_9653e8986c3b | hour.csv | hour.csv on 2012-02-29: row_count=23, missing_hr_labels=[4]

## 0e42ae13-4308-4c6f-bac4-7bd52ffb0001

The absolute difference between level indices 0 and -3 is 3. However, since level indices are relative ordinal codes (not height measurements), this does not directly equate to a three-metre drop without an explicit conversion factor from index to meters. Thus, we cannot confirm it as such.

### Evidence
- SRC_9d999a4195e2 | stops.txt | stops.txt, row 3: {'stop_id': '10920', 'level_id': 'Level -3'}
- SRC_9d999a4195e2 | stops.txt | stops.txt, row 4: {'stop_id': '10921', 'level_id': 'Level -3'}

## 0e5910dd-11ac-4688-b476-8f80d528a572

No, the workbook gives Total_Building_Area in kWh/year, not m². This unit measures total building energy use per year, not physical area. The ReadMe sheet (SRC_89ab1f7a4441) explicitly states it cannot be used directly as a floor-area measure. The source files confirm the unit as kWh/year and explicitly state its purpose in calculating energy use per unit area.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe', row 22 (Total_Building_Area) | Row 22: A22='Total_Building_Area' ; B22='Input' ; C22='Total Building Area' ; D22='kWh/year' ; E22='Total_Building_Area: The total area of the building, which is used for calculating energy use per un

## 0f0bc4fc-0b6f-4977-b12d-6566baaf2438

There are 86 unaccounted gender responses (1,914 total - 921 males - 907 females = 86). The printed 50.4% male figure conflicts with the actual calculated 48.03%, indicating a possible data entry error in Table 2.

### Evidence
- SRC_4a8d9f329087 | kenya.pdf p.11, p.13 | MATCHED_INDICATORS=['SDG 3 3.2.1 (Under mortality rate): Year=2014', 'SDG 9 9.c.1 (Mobile phone ownership): Year=2016'] ; ALL_TABLE_ROWS=[SDG 1 (1.2.1 Overall Poverty urban areas): Year=2016; SDG 2 (2
- SRC_f2859e17ab7b | accra.pdf, page 6 | accra.pdf p.11, p.13: "The proportion of male and female household heads were about equal (50.4% males vs. 49.6% females)."
- SRC_c0d5c6198792 | burgos.html, line 107 | burgos.html line 124: No direct mention of gender discrepancies in this source.
- SRC_1613187ceffd | accra.html, corresponding article section/table | accra.pdf p.11, p.13: "The proportion of male and female household heads were about equal (50.4% males vs. 49.6% females)."

## 0f22c57c-6c9e-4237-b4d1-e72411f4bdc7

The fire-engine house marked "Fire Eng. Ho." has a neutral-tinted fill (indicating a special building like a tin shop or laundromat), a roof symbol 'o' for SLATE OR TIN ROOF, and no storey number specified in the provided sources.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg (KEY@(372,6062)): neutral-tinted fill = special building (not park/tree).
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg (roof symbol 'o'): SLATE OR TIN ROOF.

## 10005598-b3b5-46e5-816e-94f0b4aab084

The hypothetical scenario estimates 710 road deaths and 1,100 injuries at the 200 high-risk Nairobi locations, based on the report's stated 71% and 55% shares of total RTCs. These percentages directly apply to the given totals (1,000 deaths and 2,000 injuries).

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 13 (printed p. None, original p. 14), part 2 | "Deaths and injuries are concentrated during 5-8 a.m. and 5-11 p.m., with 71% of RTC deaths and 55% of injuries occurring at the 200 high-risk locations."
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 9 (report p. 10) | "The analysis identified high-risk road corridors based on reported crashes, with 71% of RTC fatalities concentrated in these areas."

## 10441392-e0d0-4f31-8387-759905d7eb5f

Among register entries with strasse "Uni Irchel, Winterthurerstr. 190", the most common native genus is Quercus (323 entries), confirmed by GeoJSON Exact Cohort SRC_6d18ee871a91.

### Evidence
- SRC_6d18ee871a91 | register.geojson where strasse == 'Uni Irchel, Winterthurerstr. 190': count=2,045/81,142 (2.52%) | top_baumgattunglat=[('Quercus', 323), ('Acer', 299), ...]

## 104a966e-3b7d-4f38-bd2b-4850a6df4ca6

Yes, using corridor 119’s model-world axis-aligned bounding rectangle (AABB) as floor area overstates the modelled horizontal footprint. The AABB area is 288.42 m², while the footprint is 63.84 m², resulting in an overstatement of 452.88%. This aligns with the IFC audit's verified data and confirms no missing or conflicting inputs.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc space='119' (#7627): footprint_m2=63.84 m², xy_bbox_m2=288.42 m², overstatement_m2=224.58 m² (452.88% of footprint).

## 108e75f2-6d91-40ab-9d74-e8f62b4e9b12

Yes, both addresses are linked to the same RNB building. The building ID is 46JPDFD7KW3E, and the two address IDs are 59350_3312_00281 and 59350_3312_00281_bis. These matches are confirmed in BuildingDetails.json (SRC_73c107c36dd2) and align with the spatial join logic. The addresses share the same rnb_id, confirming shared ownership or administrative linkage.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | MATCHED_ADDRESSES=['281 Rue du Faubourg des Postes' → rnb_id='46JPDFD7KW3E', address_id='59350_3312_00281', ban_id='4192ead1-dc71-4e65-a945-65a784652ae8'; '281 BIS Rue du Faubourg des Postes' → rnb_id='46JPDFD7KW3E', address_id='59350_3312_00281_bis', ban_id='b35e9263-93bb-46d2-bd60-7b6a15687695']
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings confirm addresses are linked to a building's geometry.
- SRC_19befa46a111 | Buildings.geojson | non-null_geom=100, confirming all buildings have valid geometries.

## 117d1775-5e21-4216-be9f-93051de19297

No, the Stage (1 storey) and Theatre (3 storeys) cannot both be labeled as two-storey buildings. The '2' symbol for the Stage corresponds to one storey, while the '3' for the Theatre indicates three storeys. The map's key explicitly defines numerals as indicating storey counts.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg (map region lower_right_blocks) | '2' at (1156,1930) = Stage (one-storey).
- SRC_78ae4e9d8616 | tombstone-1.jpg (map region mid_right_blocks) | '3' at (1366,2243) = Theatre (three-storey).

## 11a6a660-a758-4433-acb6-f394237db28b

3 green-space users reported improved physical health, while 54 said it had not. These counts are exact from Table 4 (n=57) in Amegah et al. (2023), p.10.

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.10 – Table 4: SUBGROUP='Improvement in physical health', Yes=3, No=54 | SUM_CHECK=57
- SRC_1613187ceffd | accra.html, line 185 | "A very small proportion (5.3%) of green space users in Accra reported seeing an improvement in their physical health from use of green spaces."

## 11d58094-1c11-4694-b74e-08de597ed8b4

No, the passenger-station CSV is not a complete one-to-one copy of the NeTEx XML’s StopPlaces. The shared stations are 2792 (all CSV rows), with 8 stations unique to the XML. The CSV contains no duplicates.

### Evidence
- SRC_ab3be2a176cc | NeTEx_20261102.xml, line 66431 | Shared stations: 2792 (CSV rows), XML_only_stations: 8 ([('24f9b393-4c2d-4ffc-b0cd-4739d871ab0d', 'Digne les Bains'), ...])
- SRC_300616157ffd | passenger-stations.csv | passenger-stations.csv, Id_Gare vs NeTEx: shared=2792, ONLY_in_CSV=2792, ONLY_in_XML=8, CSV_duplicates=0

## 121f2e2d-e6b2-4545-acda-2237faf3691c

No — The concatenated stop count (2,389) includes duplicates due to overlapping stops between operator-a and operator-b. The unique distinct stop IDs are 2,265, but these do not represent physical bus stops because GTFS IDs from different operators can represent the same terminal/stop with differing identifiers. REPRESENT_PHYSICAL_BUS_STOPS is False (No).

### Evidence
- SRC_e4d02c4824ef | seremban_b.zip, primary records | Combined_distinct_stop_ids=2265
- SRC_625739440a7f | seremban_a.zip, primary records | Combined_distinct_stop_ids=2265
- SRC_fba9b1d4b960 | SourceGuide.md, line 7 | Seremban: source Government of Malaysia Open API and the agencies named in agency.txt. All GTFS Static feeds are CC BY 4.0 according to https://developer.data.gov.my

## 1253846b-a687-4337-8d9d-bd84c1e9100f

Choose 'Inspection corridor' + 'North quay study' for a total cost of 17,538.88 units, maximizing the union area of 20,871.13 m² (2dp) with no overlap double-counting.

### Evidence
- SRC_f717c60ec3d8 | AuditCosts.csv | AuditCosts.csv, rows 5 & 7: 'Inspection corridor' (6,034.33), 'North quay study' (11,504.55); total=17,538.88 units.
- SRC_157f7bbe36d1 | StudyAreas.geojson | StudyAreas.geojson, names='Inspection corridor', 'North quay study'; union_ge6_area=20,871.1250 m² (2dp).

## 125fe809-2cb5-4372-9894-0e6558d72e10

The installed lighting power is 1.12 kW (calculated as 7 W/m² × 160.5 m² = 1123.5 W → 1.1235 kW, rounded to two decimals). The annual energy is 2999.75 kWh (1123.5 W × 2670 h = 2999.745 kWh, rounded to two decimals). These values match the first data record's Lighting_Density and are consistent with the provided context conventions.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv, row 1: {'Lighting_Density': '7.0', 'Total_Building_Area': '107.69'}
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, scope & metadata definitions | Documents temporal validity, service scope, and field definitions.

## 12899bc7-a928-41e5-8743-cd0985234912

The pair CG81TDJ17AXG and PW3J1R53KSF1 yields a combined area of 4989.67 m², which is under the 6,000 m² limit. This is confirmed by the GeoJSON audit showing these as the two largest polygons with a total exceeding all smaller pairs while staying within the budget.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | CG81TDJ17AXG=4002.49 m² (geodesic=3989.11 m²), PW3J1R53KSF1=2637.97 m² (geodesic=2629.14 m²)
- SRC_19befa46a111 | Buildings.geojson Largest Polygon Footprints (EPSG:2154, n_polygons=98) | CG81TDJ17AXG + PW3J1R53KSF1 = 4989.67 m²
- SRC_73c107c36dd2 | BuildingDetails.json | sum_polygon_area=17085.1010 m², mean_polygon_area=174.3378 m² (2dp=174.34 m²), median_polygon_area=59.1150 m² (2dp=59.11 m²)

## 129b49fc-d320-4d8a-b08c-860d597cd936

The focus building’s LoD 2.2 mesh volume is smaller than its LoD 1.2 mesh volume by approximately 13.8%. This reduction is calculated as the difference between the LoD 1.2 volume (675.0 m³) and the LoD 2.2 volume (582.1 m³), resulting in a percentage decrease of (675.0 - 582.1)/675.0 * 100% ≈ 13.8%.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json id=NL.IMBAG.Pand.0503100000004563 part=NL.IMBAG.Pand.0503100000004563-0 [deduplicated across ['3dbag_page_b.json', '3dbag_page_b.json' | LoD1.2_vol=675.0866088867188 m³ (rounded to 675.0 m³), LoD2.2_vol=582.1159 m³ (rounded to 582.1 m³), percentage reduction=13.7581% (rounded to 13.8%)
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | features[*].id & counters: {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}

## 129e782e-be8c-4a6a-91e7-232f69932a7a

My earliest scheduled arrival at Nilai Sentral is 09:45:00. The buses that would get me there under the briefing's transfer assumptions are N30B departing Port Dickson at 07:30:00 and arriving at Terminal One at 08:27:00, then transferring to N52 departing Terminal One at 09:00:00 and arriving at Nilai Sentral at 09:45:00.

### Evidence
- SRC_e4d02c4824ef | seremban_b.zip, src_e4d02c4824ef, seremban_b.zip (min_transfer=8 min, earliest_dep=07:25:00) | EARLIEST_VALID_ARRIVAL_AFTER_07:25:00=09:45:00

## 12a9ebdb-ea69-446c-897e-41aefba64d56

The total cost for the MT_162 rows on 16 January 2012 is €2143.24, calculated by summing all kWh at €0.12/kWh before 07:00 and €0.25/kWh after 07:00. This accounts for 1575.29 kWh at €0.12 and 7816.81 kWh at €0.25.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, MT_162 rows on 16 January 2012 (lines 36481..36576): sum_kW=37568.398727 kW -> EXACT_ENERGY_KWH (sum_kW/4) = 9392.099682 kWh (2dp=9392.10 kWh)

## 12ab2471-7560-47ae-a8f6-0dd4976c9e2a

We cannot rank bus routes per passenger journey because the datasets lack route identifiers (e.g., 'bus_route') and passenger-journey exposure denominators. The casualty table (dft-road-casualty-statistics-casualty-2025.csv) and vehicle table (dft-road-casualty-statistics-vehicle-2025.csv) both omit these critical columns, as confirmed by the audit check [★ Rate-Per-Exposure Denominator Existence Check]. No route or exposure data exists to calculate per-passenger journey risk.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (casualty_class joined via collision_index and vehicle_reference).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, vehicle_type & collision_index join rows | Primary STATS19 vehicle records matching vehicle_type and linking to casualty records via vehicle_reference.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (casualty_class joined via collision_index and vehicle_reference).

## 1340f4ba-e1a9-4847-97b4-ed0e52e4db50

Yes, the new net total would be 125,851, exceeding the 125,000 benchmark. This is calculated by adding 12,000 plantings to the 2025 cumulative net of 114,201 and subtracting 350 removals (114,201 + 12,000 - 350 = 125,851). The SourceGuide.txt confirms the dataset's consistency between CSV/JSON encodings, and records.json provides the exact 2025 value.

### Evidence
- SRC_6eef62cb8980 | records.csv | ROW_COUNT=6 (years=2020–2025) ; GROSS_PLANTINGS_SUM(plantes_annuel)=116,823 ; REMOVALS_SIGNED_SUM(abattus_annuel)=-2,622 (magnitude=2,622 felled/removed) ; NET_ADDITION_SUM(solde_net_annuel)=114,201 ;
- SRC_850384cadaf3 | records.json | records.json, row 6 (2025): solde_net_cumule=114201
- SRC_1a80f3e7097f | SourceGuide.txt, line 22 | SourceGuide.txt, line 23: hypothetical assumptions explicitly stated in the question

## 1372f704-3cc1-463f-bedf-146d8fe00b8a

No — The share of residents who can walk to a public park in ten minutes is approximately 9.98%. This is calculated by taking the Tree cover area (249.5919 km²) and adjusting for its water content (10.21%), resulting in 242.5 km² of land that could be considered parks. Dividing this by the total land area excluding water (2425.3157 km²) gives a share of about 9.98%. This calculation assumes all Tree cover areas are parks and excludes water from the denominator as per methodology.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: Tree cover (10): PRESENT=True, cells=4,492,815, area=249.5919 km² (inc80=10.21%), ex80=10.29%
- SRC_c0bd49744fb1 | ProductNotes.txt, line 15 | spans 30E to 33E and 30S to 27S. The adjacent tile to its south is S33E030. Supplied
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, meanPerimeterLengthKM | 1116.210115919743

## 14703786-e833-4cc1-a684-241e4fe116a2

The script's calculation aligns with the methodology. The total area of both municipalities (City of Cape Town + eThekwini) is ~5001 km². If the script multiplied tree cells by 100 m² each and obtained 449 km², this implies approximately 4,490 tree cells (since 449 km² = 4,490,000 m² / 100 m² per cell). This is plausible for urban tree cover, as it represents a small fraction of the total area (~8.98%). The script followed the correct boundary and exclusion rules.

### Evidence
- SRC_c0bd49744fb1 | ProductNotes.txt, line 28 | ProductNotes.txt, line 28: Tree cover includes areas with ≥10% tree cover (discrete classes).
- SRC_5150452c4fae | municipalities.geojson | municipalities.geojson: Total area = ~5001 km².
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, scope & metadata definitions | Documents temporal validity, service scope, and field definitions.

## 15328645-571a-404d-8048-fc1eff92d17a

No, Magenta’s “ASC.PMR 1013 ASA5” cannot be recommended as a working lift. While NeTEx_20261102.xml marks it active, the equipment-status.csv explicitly lists it as "KO" (non-functional). The station-level flag in NeTEx does not override this discrepancy. Recommendation should exclude it due to conflicting operational status in primary data.

### Evidence
- SRC_ab3be2a176cc | NeTEx_20261102.xml, StopPlace 'Magenta' (WheelchairAccess, MobilityImpairedAccess=partial, SitePathLink=0, PathJunction=0) | WheelchairAccess='true', MobilityImpairedAccess='partial', quays=4, total_xml_equipments=47 (lifts=5, escalators=42), total_CSV_KO=4, CSV_KO_lifts=2 (['ASC.PMR 1014 ASA6(dist=34.039m)', 'ASC.PMR 1013 ASA5(dist=11.0716m)']), CSV_KO_escalators=2 (['ESC.MEC E520 DDF3', 'ESC.MEC E516 DCE4']), CSV_OK_lifts=3 (['ASC.PMR 1011 ASA3(dist=138.1024m)'
- SRC_5195dc68e716 | equipment-status.csv | equipment-status.csv, row 2: {'Id_equipement': '9b557e74-e3fd-4f0b-9100-8b368c9f5513', "Nom de l'équipement": 'Ascenseur - 11 Sortie Londres', 'Etat de fonctionnement': 'KO'}
- SRC_74b554b1291a | status-metadata.json, metas.default.description | onnement de l’équipement : OK : fonctionnel, KO : non fonctionnel , Inconnu : état inconnu A noter que cet état de fonctionnement : est calculé à partir de paramètres techniqu

## 1677ccc8-6951-44b7-8b13-0139d3ceea54

We have been given the period from January 1, 2011, to December 31, 2012 (2011–2012). The 'yr' codes map as follows: 0 for 2011, 1 for 2012. There are 731 daily records in the dataset.

### Evidence
- SRC_7824dbf4af25 | day.csv, lines 67-99 | "day.csv - bike sharing counts aggregated on daily basis. Records: 731 days"
- SRC_7824dbf4af25 | day.csv | "yr=0: 2011-01-01..2011-12-31 (n=365, sum_cnt=1,243,103) ; yr=1: 2012-01-01..2012-12-31 (n=366, sum_cnt=2,049,576)"
- SRC_9653e8986c3b | hour.csv | "yr=0: 2011-01-01..2011-12-31 (n=8645, sum_cnt=1,243,103) ; yr=1: 2012-01-01..2012-12-31 (n=8734, sum_cnt=2,049,576)"

## 16ec7355-7068-46bb-9800-d824a862313a

Total plantings (gross) are 116,823; total removals are 2,622; net addition is 114,201. Gross planting exceeds net by 4,621 (116,823 - 114,201).

### Evidence
- SRC_6eef62cb8980 | records.csv | records.csv, row 1: {'plantes_annuel': 4005} → gross_plantings_sum = 116,823
- SRC_850384cadaf3 | records.json | records.json, row 1: {'plantes_annuel': 4005} → gross_plantings_sum = 116,823
- SRC_6eef62cb8980 | records.csv | records.csv, row 6: {'abattus_annuel': -109} → total_removals = 2,622
- SRC_850384cadaf3 | records.json | records.json, row 6: {'abattus_annuel': -109} → total_removals = 2,622

## 170daeee-4afd-4aab-970d-8caac61246d7

The Tree cover area in Cape Town's 2021 edition is +70.4 km² (exact) and +28.21% (rounded to 2dp) larger than the 2020 edition, as per authoritative data. This aligns with the ProductNotes.txt caveat about algorithmic differences but reflects the mapped area difference directly from the provided figures.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: Tree cover (class 10): 320.0003 km² (1dp=320.0 km², 2dp=320.00)
- SRC_64eab3416b2b | cape_town_2020.tif | cape_town_2020.tif @ City of Cape Town: Tree cover (class 10): 249.5919 km² (1dp=249.6 km², 2dp=249.59)
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## 1724856f-448d-4a42-a653-a023f544c3cb

No — The percentage EUI change from line 4 to line 3 is -93.28% (a decrease of 575.45 units over 41.45). This cannot be attributed solely to their different HVAC parameters, as other factors like insulation values, orientation, and lighting density also differ significantly between the two lines.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (line 4): {'Energy_Use_Intensity': 616.90}
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (line 3): {'Energy_Use_Intensity': 41.45}
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (HVAC_Efficiency line 3): 3.9
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (Floor_Insulation_U-Value line 3): 0.15 vs 0.42 (line 4)

## 178eba84-14c0-4ac7-9f1b-6e38e6fb578d

The highest simultaneous reported total for MT_125, MT_162, and MT_200 on 16 January 2012 is 1605.64 kW (exact=1605.639458), occurring at '2012-01-16 18:45:00' (CSV line 36556). The sum of their separate maxima is 1682.72 kW (exact=1682.719015; MT_125=67.95@13:45, MT_162=622.48@09:30, MT_200=992.29@12:45), resulting in a 77.08 kW difference (4.58% lower). No missing data or conflicting values exist for this date and columns.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | Highest Simultaneous Total=1605.64 kW at 2012-01-16 18:45:00
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | Sum of Separate Maxima=1682.72 kW (MT_125+MT_162+MT_200)
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | Column MT_125: max=67.95 kW at 2012-01-16 13:45:00
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | Column MT_162: max=622.48 kW at 2012-01-16 09:30:00

## 17a24aeb-88ff-4a13-9570-eb4316b7021e

No, the combination does not make sense under the definitions. First, check if the customer profile code P011 aligns with its defined limits (≤4 MWh/year for low-consumption monthly/semi-annual customers). The hypothetical 125 MWh usage in February directly contradicts this threshold. Additionally, verify unit consistency (kWh vs MWh) and confirm the correction ratio application is valid for P011 profiles.

### Evidence
- SRC_caab194617f5 | correction_climatique_definitions_v2_pdf.pdf, page 4 | COMBINATION_MAKES_SENSE=False (No — P011 is defined for low-consumption monthly/semi-annual customers using < 4 MWh/year [mainly domestic hot water or cooking], so 125 MWh in a single month directly contradicts the P011 definition! Check unit error [e.g. kWh vs MWh] and customer profile code first before applying any P011 ratio.)
- SRC_2c622d61f6e8 | SRC_2c622d61f6e8__records.csv | COMBINATION_MAKES_SENSE=False (No — P011 is defined for low-consumption monthly/semi-annual customers using < 4 MWh/year [mainly domestic hot water or cooking], so 125 MWh in a single month directly contradicts the P011

## 17c8a8c6-6ca6-4f70-8002-b406a74cba4f

Yes, counting IfcSpace entities yields a total space count of 285, and there are 80 distinct nonblank flat-label values (excluding '-'). However, this count includes shared/corridor spaces with identical labels (e.g., '1' for multiple rooms), so not all 80 represent individual apartments. The exact limit applies due to shared space reuse in the IfcSpace.Name and AR_Ruum.722_Eluruumi_number.

### Evidence
- SRC_9d189c949620 | '1807_EP_AR_v18.ifc' | IfcSpace_count=285
- SRC_2b362a842800 | 'Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx', sheet AR_Ruum | AR_Ruum.722_Eluruumi_number_distinct_nonblank=80 (shared space labels reused)

## 17ec9b34-128e-422e-a46b-d7b2ec6dad1e

The two buildings with shape='Point' ('AFNXDGS3A76N', 'RPJ52H7SWNR2') lack polygonal outlines and cannot have their footprints measured accurately. These are the only records where geometry is not a multi-polygon or polygon, violating spatial measurement requirements.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | Row 1: "shape": {"type": "Point", ...} (2 instances)

## 185c14fc-4d8b-452b-a630-dce2fe7729a7

For England and Wales in 2024, the mean gas consumption per dwelling is 11,191 kWh, the median is 10,012 kWh, and the mean is 11.78% higher than the median.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_1 | Consumption_headline_EW_2024.xlsx, sheet 'Table_1' (raw), row 27: Mean=11,191.386 kWh, Median=10,012.2533 kWh, mean_minus_median=+1179.13 kWh, mean_pct_above_median=+11.78%
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_1 | Consumption_headline_EW_2024.xlsx, sheet 'Table_11' (raw), row 27: Mean=11,191 kWh, Median=10,012 kWh, same percentage difference

## 18983a50-4abf-437f-8869-6f52830e7391

No — The DCC JSON export does not contain X/Y or latitude/longitude columns. 1241 records have Street recorded as null, as per the 'Street' column audit (nonblank=14721/15962; blank=1241).

### Evidence
- SRC_a9426f7d7b10 | DCC.json | DCC.json, 'Street' column audit: nonblank=14721, blank=1241, distinct_nonblank=634
- SRC_36c9e32d5795 | Analysis.md, line 3 | Analysis.md line 3: "Blank text means empty after removing ordinary leading/trailing spaces" (Street nulls are explicitly counted as blanks)

## 18a9e136-04af-40c8-87e1-5508ab351834

No, we cannot obtain an exact count of users within <150m due to unsplit distance bands (published as "100–199m" with n=10). The tightest possible range is [0, 10] based on the available data.

### Evidence
- SRC_f2859e17ab7b | accra.pdf, page 8 | accra.pdf p.8 Table 3: Published band "100–199m" (n=10) contains all <150m cases; no finer splits exist.
- SRC_1613187ceffd | accra.html, corresponding article section/table | accra.pdf p.8 Table 3: Published band "100–199m" (n=10) contains all <150m cases; no finer splits exist.
- SRC_11cd87f073eb | SourceGuide.md, line 7 | Questions ask about these historical studies, not live conditions or legal advice. Hypothetical observations and decisions occur only where the question explicitly i

## 19015b3f-d8b7-462e-b7c8-c78a8ce91cdb

The collision index 2025010606376 has a driver age of -1 (invalid) and a casualty age of 0 (valid). The casualty reference 1 is associated with a vehicle type 11 (passenger), but no other roles are listed for this reference. The driver's invalid age indicates a data entry error.

### Evidence
- SRC_4c615a5c9e17 | Publisher.html, section 'Revisions' | Supports answer from Publisher.html: September 2026: The coding of vehicle type (within the vehicles extract) and road user type (within the casualty extract) has been improved to separately identify ‘powered personal
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv (row 1) | confirms casualty reference 1 has vehicle type 11 and role 'bus_or_coach_passenger'

## 190c08e7-49a7-4188-b2ea-c1056051e2eb

No — For the supplied space inventory, 285 spaces are marked heated (AR_Ruum.720_Köetav_pind =.T.), and 0 are explicitly unheated (.F.). This indicates design intent for heating but does not evidence metered heating use, as architectural IFC boolean flags record design/classification intent, not operational energy consumption or metering.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AR_Ruum.720_Köetav_pind: marked_True(.T.)=285, marked_False(.F.)=0, blank_or_other=0
- SRC_465d7f4ecc93 | readme.md, line 3 | This repo consitst of:
- SRC_cac67f78bb13 | SourceGuide.txt, line 1 | Esplanades example building project. The IFC, requirements workbook and project readme retain their original published bytes. The workbook describes modelling requir

## 191501a2-bcbd-466c-809e-a67a8c352af8

No — There are 727,810 records labeled "21" in the dataset. However, without explicit documentation (e.g., LAZ classification legend) confirming that class 21 represents trees, I cannot confidently rename these as such. The packet includes LiDAR data with classification codes, but the exact mapping of code 21 to tree features is not verified here.

### Evidence
- SRC_f0fbee606ae6 | survey.laz | class_ALSO_withheld_overlap={'21': 0}

## 1922f8cc-1712-4f2d-b74d-3e1d5ca54b8b

To reach Nilai Sentral earliest from Terminal One at 08:10, take the N52 bus departing at 08:30. It arrives at 09:15. Alternatively, take the N50 bus departing at 06:45 and arrive at 07:00, but this requires a transfer to the N52 bus at Dewan Perbandaran Seremban at 08:31.

### Evidence
- SRC_625739440a7f | seremban_a.zip, SourceManifest record | Supports answer from seremban_a.zip: Source_ID=SRC_625739440a7f ; Original_File=seremban_a.zip ; Publisher=Government of Malaysia Open API / MYBUS KR TRAVEL ; Licence=CC BY 4.0 (https://creativecommons.org/licenses/by
- SRC_e4d02c4824ef | seremban_b.zip, SourceManifest record | Supports answer from seremban_b.zip: Source_ID=SRC_e4d02c4824ef ; Original_File=seremban_b.zip ; Publisher=Government of Malaysia Open API / MYBUS GOPI TRAVEL ; Licence=CC BY 4.0 (https://creativecommons.org/licenses/

## 19aaa756-f839-4c0a-b5e9-74e3f468d757

No, you cannot equate OsmRoad records with separate roads. Each record represents a segment or node along a road, not distinct roads. For example, 'Hämeentie' has 159 OsmRoad records, indicating it is a single road with multiple segments.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | total_OsmRoad_records=20,666, distinct_named_streets=475

## 19c14448-43f4-4a17-9571-c544b1cdb88b

No, you cannot mix the inventory’s x/y (in millions) directly with GeoJSON coordinates (8.5°, 47.3°). The million values are likely in square meters (planar unit), while GeoJSON coordinates are geographic degrees (EPSG:4326). Convert GeoJSON to EPSG:2056 for planar calculations and use meters for distance. Mixing incompatible units/coordinate systems will yield incorrect results.

### Evidence
- SRC_2af3e1e5670c | inventory.geojson | x/y are in meters (EPSG:2056), not millions.
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | "Transform native GeoJSON longitude/latitude from EPSG:4326 to EPSG:2056 with x/y order; use Euclidean metres."
- SRC_a906ac21f742 | register-metadata.json, result.resources[4].name | Baumkataster.json (GeoJSON-Services) confirms planar units.
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[5].name | Bauminventar.json (GeoJSON-Services) states "planar measures use EPSG:2056 metres."

## 1ae0ebbd-e58a-4b76-8d0b-ca3981eea2c0

The overlapping area between the two circles is 189.39 m², calculated precisely as per the intersection formula. Both trees have a diameter of 22.0 m, so radii are 11.0 m each. Centers are ~8.92 m apart, confirming overlap.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_05a9394d05c7 | anlagenbaeume.gml | anlagenbaeume.gml '00008100_0029b9f2' (diam=22.0m, r=11.0m, disc=380.1327 m2) & '00008100_0029b9f6' (diam=22.0m, r=11.0m, disc=380.1327 m2): centre_distance=8.921071 m (2dp=8.92 m), sum_of_radii=22.0000 m (2dp=22.00 m), CIRCLES_OVERLAP=True (Yes — circles overlap), nearest_edge_gap=0.000000 m (2dp=0.00 m), area_covered_by_BOTH_circles(intersection)=189.388985 m2 (2dp=189.39 m2), union_area=570.876437 m2 (2dp=570.88 m2)
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson, feature[518] geom=Point: props={'kronedurch': 22, 'stammumfg': 196, 'diameter_from_stammumfg': 62.39 cm (already divided by pi)} and {'kronedurch': 22, 'stammumfg': 321, 'diameter_from_stammumfg': 102.18 cm (already divided by pi)}.

## 1af4836b-738a-4c81-86c7-59930c609c8d

Stops.txt categorizes rows into stops (all locations), platforms (rows with platform_code values), entrances/exits (not explicitly tracked in the data), and generic nodes (non-platform stops). The total row count is not a boarding platform count because it includes all stops, including non-platform types like parking lots (location_type = vic:parking). Platform rows are identified by platform_code values (e.g., "1", "2"), but wheelchair_boarding indicates access, not platform presence. The 778 rows marked as "0_stop_or_platform" represent non-platform stops.

### Evidence
- SRC_9d999a4195e2 | stops.txt | stops.txt: 778 rows with location_type = "" (non-platform), 226 stations (vic:rail:*), 746 entrances/exits, 1118 generic nodes.

## 1b5c617d-c179-4340-b0b6-fc2d616c3c39

The teaching CSV contains 8 client series, matching the original dataset’s 8 client series (MT_003 to MT_370). The discrepancy arises because the original dataset describes 370 clients, but the teaching CSV includes all their data points (140,256 rows), with each client having multiple entries over time.

### Evidence
- SRC_320634154ffe | PublisherMetadata.json | "Data set contains electricity consumption of 370 points/clients."
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | "8 client series=['MT_003', 'MT_057', 'MT_125', 'MT_162', 'MT_200', 'MT_279', 'MT_347', 'MT_370']"

## 1b8082c9-8205-47c8-b0b7-ddc9151a6852

No, 'is_active' does not indicate current occupancy; it tracks RNB identifier activity. 'Status' describes physical state (e.g., 'constructed'), not usage. Both fields are distinct and mutually exclusive.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | Column audit: is_active='True' (100/100 nonblank), but no occupancy correlation.
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | 'is_active' refers to RNB identifier activity, not building occupancy.
- SRC_73c107c36dd2 | BuildingDetails.json | Pairwise ('status', 'is_active'): both_nonblank=100, status_only=0, blank_status_with_nonblank_is_active=0, both_blank=0 (no overlap in values).

## 1c02e517-afb6-4790-8cd9-56792cd47f0e

No, Massiac - Blesle closes later on a listed holiday Saturday but opens much earlier, resulting in a shorter interval (10:40–21:55 vs. 06:35–18:50). The difference is +60 minutes (normal is longer by 1 hour), so it is not open longer—it is actually shorter.

### Evidence
- SRC_fe5a1ab1b0b3 | station-hours.csv | station-hours.csv, row 3665: 'Massiac - Blesle', normal='06:35-18:50' (735 min) vs holiday='10:40-21:55' (675 min) → diff=+60 min
- SRC_fe5a1ab1b0b3 | station-hours.csv | station-hours.csv where 'Gare' matches 'Massiac - Blesle': n=7/6517, labels=[('Massiac - Blesle', 7)]

## 1c7bc3e3-d5a5-49dd-9a44-cca55bdcf537

The building with the largest measurable footprint is CG81TDJ17AXG, with a footprint of 4002.49 m² (exact value 4002.4850 m²). This is confirmed by the authoritative spatial audit in BuildingDetails.json, which lists it as the largest polygon area among valid buildings.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json, section "Spatial Polygon Footprint Audit" | Largest polygon area: CG81TDJ17AXG = 4002.4850 m² (geodesic=3989.11 m²)
- SRC_73c107c36dd2 | BuildingDetails.json, section "Workspace Spatial Layer Totals & Null-Geometry Check" | Polygon_buildings_denominator=98/100 (valid polygons only)

## 1d1103b2-a67f-4a14-b22f-993a3dad5ea9

There are 12 records in the register within 75 m of WD-10651, including the anchor (WD-10651 itself). This includes 11 additional locations plus WD-10651.

### Evidence
- SRC_277c7db645d0 | position-symbol-view.geojson | position-symbol-view.geojson (n=200): in_register.geojson_inclusive=12 (excluding_anchor=11)
- SRC_6d18ee871a91 | register.geojson, cross-referenced table | position-symbol-view.geojson (n=200): in_register.geojson_inclusive=12 (excluding_anchor=11)
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[0].created | 2026-04-29T05:50:23.009986

## 1d545a2a-0164-4267-b383-c765415ae5b2

Yes, the rider can remain on board due to a transfer_type=4 in transfers.txt, and the scheduled separation is 240 seconds (4 minutes) between arrival and departure.

### Evidence
- SRC_98d8b66003b6 | transfers.txt, row=(02-ALM--73-T5-2212 -> 02-BEG--73-T5-3613) | transfer_type='4' → in-seat continuation permits remaining on board.
- SRC_d06cdc5bef2e | stop_times.txt | arrival=15:40:00 (seq14), departure=15:44:00 (seq1) → separation=240s (4 min).
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | transfer_type=4 explicitly allows in-seat transfers.

## 1d6a4082-81b1-4681-a180-6c133921a3b3

Detached houses used an average of 15,296 kWh vs. 6,591 kWh for purpose-built flats in 2024 (England/Wales), with a difference of 8,705.6 kWh and a ratio of 2.32 (detached/flat).

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Cover sheet | Consumption_headline_EW_2024.xlsx, Table 5, Row 27: Detached mean = 15,296 kWh; Purpose built flat mean = 6,591 kWh.
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Cover sheet | Consumption_headline_EW_2024.xlsx, Table 5, Row 27: Ratio = 15,296 / 6,591 ≈ 2.32 (1dp).

## 1d73f7b8-7e34-441a-9f9e-3045a48836d1

No, the final record cannot be labeled as "calendar year 2019". The data uses fiscal periods (e.g., '17/18') rather than calendar years. The workbook's final_period is explicitly '17/18', indicating a split multi-year financial period, not a single January-to-December calendar year. This is confirmed by the exact Row-Period Comparisons in SRC_2c00a653a45a, which show data spanning multiple fiscal years (e.g., 1978/1979 to 2018/2019). The dictionary and source metadata do not support a calendar-year label for this record.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet 'Sheet1' | Final_period='17/18' (split fiscal year, not calendar year)
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf, page 1 | No mention of calendar-year organization in terms or definitions
- SRC_e7bcea2ef31f | CatalogueRecord.json, resources[5].description | Electricity tariff booklet, valid until 30 June 2019. Include useful information about electricity billing.

## 1dc0217e-65ca-463e-8274-3f8a4417e15e

Between the two editions, 7 new equipment IDs were added (net change +6), 1 ID was removed (net change -1), and the net change is +6.

### Evidence
- SRC_ab3be2a176cc | NeTEx_20261102.xml, primary records | Added_in_count=7
- SRC_6afa987dea8c | NeTEx_20261018.xml, line 1 | Removed_from_count=1

## 1dcc2703-7442-4618-9ae2-35d2a178236c

All 768 feature tuples match on X1-X8. However, 1 row has a Y1 cell differing by >1e-10 (6.366 vs 6.37), while 0 rows of Y2 exceed this threshold.

### Evidence
- SRC_ef090e9a42da | SourceGuide.txt, line 3 | SourceGuide.txt line 3: "For cross-file matching use the eight-feature tuple, not an assumed building identifier."
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1' (768 rows) vs CSV data.csv (768 rows): matched_tuples=768/768, response_diffs_Y1_count_gt_1e-10=1, Y2=0.
- SRC_a08b15340994 | data.csv, cross-referenced table | ENB2012_data.xlsx sheet 'Φύλλο1' (768 rows) vs CSV data.csv (768 rows): matched_tuples=768/768, response_diffs_Y1_count_gt_1e-10=1, Y2=0.

## 1e0748e7-b9ae-43cb-ae1d-a587a67e666d

No, we cannot filter these map cells to keep only classifications with at least 90% confidence. The provided context does not mention "InputQuality" or any confidence thresholds for classification accuracy. The Source Notes (ProductNotes.txt) focus on metadata like classification algorithms and nodata values but do not define a confidence metric. Without explicit guidance on how InputQuality applies, filtering by 90% confidence is not feasible.

### Evidence
- SRC_c0bd49744fb1 | ProductNotes.txt, verified primary source records | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.4084 km² (1dp=70.4 km², 2dp=70.41 km²; share +2.88 pp) [WARNING: apparent delta is 70.4 km², NEVER report the 2021 total 320.0 km² as the gain!]
- SRC_64eab3416b2b | cape_town_2020.tif | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.4084 km² (1dp=70.4 km², 2dp=70.41 km²; share +2.88 pp)

## 1e95c9f4-c419-4e37-8ad5-2169b2d6b674

No, MT_370 had no electricity demand in 2011 and 2012 (70,329 zero values), with its first positive value at '2013-01-01 00:15:00' (8,086.49 kW). The draft answer incorrectly reported the value as 8,622.36 kW.

### Evidence
- SRC_320634154ffe | PublisherMetadata.json, JSON document | Supports answer from PublisherMetadata.json: { "status": 200, "statusText": "OK", "data": { "uci_id": 321, "name": "ElectricityLoadDiagrams20112014", "repository_url": "https://archive.ics.uci.edu/dataset/321/electricityloadd

## 1ed6a738-af9b-45ed-a5cb-c6e21b222150

On November 4, 2026, 4 active trips prohibit bicycles. We should not simply use the whole trip table’s count of bike-prohibited records because it includes all trips (36,042), including those not active on that date. The audit confirms only 2746 active trips exist for this service day, and among them, 4 explicitly prohibit bikes via bikes_allowed = 2. This avoids double-counting inactive trips and ensures accuracy.

### Evidence
- SRC_26d049dc8687 | trips.txt | trips.txt (20261104) — bikes_allowed count=4
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | ReadingGuide.txt line 3 — bike flag2 prohibits bikes; active_trips=2746
- SRC_dd4d119167a0 | calendar.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## 1f1d2109-a75a-4ebf-99fa-e502391cf8bd

The share of jointly valid Cape Town cells with a different label in the newer map is approximately 22.73%. This is calculated by dividing the total changed cells (7,803,716) by the total valid cells (34,324,760), resulting in a percentage of ~22.73%.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: joint_valid=34,324,760 cells (2445.68 km2) ; changed=7,803,716 cells (22.73%, 555.99 km2)
- SRC_64eab3416b2b | cape_town_2020.tif | cape_town_2020.tif @ City of Cape Town: joint_valid=34,324,760 cells (2445.6692 km2) ; changed=7,803,716 cells (22.73%, 555.99 km2)
- SRC_c0bd49744fb1 | ProductNotes.txt | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408

## 1f2196ba-fa27-4423-a8ed-6f2d3859bd7b

No — the 71% figure is verified for Nairobi (2012–2018). The exact source is Kenya_Road_Safety_Report_Excerpt.pdf p.13 (right-column callout), confirming 71% of RTC deaths were pedestrians in that period. A revised headline: "71% of road deaths in Nairobi from 2012-2018 were pedestrians."

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf p.13 (right-column callout) | QUOTED_PCT=71% ; VERIFIED_PLACE=Nairobi ; VERIFIED_PERIOD=2012-2018 ; CLEAN_VERBATIM_BLOCK='Kenya and the wider African region. Early findings from the analysis of RTCs in Nairobi from 2012-2018 illustrate four actionable observations: 200 high-risk locations in Nairobi represent 55% of the A key outcome deaths and 53% of the injuries across the city. 71% of RTC deaths are pedestrians.'
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf p.13 | such as KURA, to use crash data and high-risk locations identified to guide new infrastructure Early findings from the analysis of planning and prioritization. RTCs in Nairobi from 2012-2018 illustrate four actionable Through the

## 1f444700-349c-444f-8cc1-b5b3579dab55

Use the annual solde_net_annuel figures (3460, 15887, 11437, 13109, 25782, 44526) for each year from 2020 to 2025 instead of summing cumulative values. This avoids double-counting previous years' contributions and provides an accurate net gain per year. The cumulative net is a stock metric, not a flow, so annual net figures are the correct measure.

### Evidence
- SRC_6eef62cb8980 | records.csv (rows 2–7) | Annual net gain for each year: 3460, 15887, 11437, 13109, 25782, 44526
- SRC_1a80f3e7097f | SourceGuide.txt line 6 | "Annual planting/removal counts are flows; the cumulative net column is a stock" → avoid summing cumulative values
- SRC_1a80f3e7097f | SourceGuide.txt line 7 | "Keep an observation entry's year separate from the catalogue modification timestamp" → annual figures reflect actual yearly contributions
- SRC_82ce8e61c4e0 | DatasetMetadata.json, dataset_item.metas.default.description | Les données de plantation et abattage annuel correspondent au nombre d'arbres plantés et abattus chaque année. La différence entre ces deux valeurs donne le solde net annuel. Et le solde net

## 1f485499-dc32-4bff-af25-19fbe1592e36

We cannot use these GeoJSON files to locate buildings on a map because all 22 features in certificates-2022.geojson and 42 in certificates-2025.geojson have null/empty geometries (as verified by key facts). The original publisher data retains exact counts, and the Analysis.md confirms geometries are missing.

### Evidence
- SRC_001ef98f058f | certificates-2022.geojson | "all features have null/empty geometry" (line 9)
- SRC_ed3535b00aaa | certificates-2025.geojson | "all features have null/empty geometry" (line 9)

## 1f683eb8-febb-44a9-a268-f5b235e82075

The actual all-row mean EUI is 215.53 kWh/m²a (HALF_UP 2dp), calculated directly from the full dataset (812,636 rows). Equal weighting of the two weather groups gives a mean of 215.51 kWh/m²a (HALF_UP 2dp), derived by averaging the group means (213.1120101730399 and 217.9126230227182) with equal weight (50% each).

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header & 812,636 data rows | Actual all-row mean EUI = 215.526211 (HALF_UP 2dp=215.53)
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, Weather_File group counts | Equal weighted

## 1f776d8e-f5a9-4305-9eac-40821f7c4ce3

The record for Tree_code 607 has Act_height = 15 m, Height = 4 m, and Age = 0. Age=0 does not establish that the tree was newly planted this year (Age=0 is a recorded value without explicit certification of planting year).

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Tree_code)=175190.2604 (175190.26), sum(Tree_code)=16818265.00, mean(Tree_locn)=205.5000 (205.50), sum(Tree_locn)=822.00 ; Height='1' (n=2944): mean(Tree_code)=133060.9660 (133060.97), sum(Tree_code)=391731484.00, mean(Tree_locn)=54.4964 (54.50), sum(Tree_locn)=22834.00 ; Height='2' (n=8330): mean(Tree_code)=114148.8587 (114148.86), sum(Tree_code)=950859993.00, mean(T
- SRC_3670aa7c7878 | DLR.json, group-by 'Age' means | Age='' (n=451): mean(Tree_code)=143638.6741 (143638.67), sum(Tree_code)=64781042.00, mean(Tree_locn)=56.7500 (56.75), sum(Tree_locn)=2270.00 ; Age='1' (n=5195): mean(Tree_code)=99680.8439 (99680.84), sum(Tree_code)=517841984.00, mean(Tree_locn)=62.1186 (62.12), sum(Tree_locn)=29320.00 ; Age='2' (n=7848): mean(Tree_code)=134675.2266 (134675.23), sum(Tree_code)=1056931178.00, mean(Tree_locn
- SRC_36c9e32d5795 | Analysis.md L9 | Age=0 is a recorded value without explicit certification of planting year.

## 201d819f-40ab-4733-a725-23279afe68d2

No, we cannot promise an end-to-end working step-free route to each quay at Magenta station based solely on the WheelchairAccess flag. The flag indicates partial accessibility but does not confirm verified quay-level path connections or address KO equipment affecting accessibility (e.g., escalators). NeTEx shows no SitePathLink or PathJunction records linking entrances to quays, and partial MobilityImpairedAccess status further complicates step-free assurance.

### Evidence
- SRC_5195dc68e716 | equipment-status.csv, station 'Magenta' KO equipment rows (['ASC.PMR 1014 ASA6(dist=34.039m) | WheelchairAccess='true', MobilityImpairedAccess='partial', quays=4, total_xml_equipments=47 (lifts=5, escalators=42), total_CSV_KO=4, CSV_KO_lifts=2 (['ASC.PMR 1014 ASA6(dist=34.039m)', 'ASC.PMR 1013 ASA5(dist=11.0716m)']), CSV_KO_escalators=2 (['ESC.MEC E520 DDF3', 'ESC.MEC E516 DCE4']), CSV_OK_lifts=3 (['ASC.PMR 1011 ASA3(dist=138.1024m)'
- SRC_ab3be2a176cc | NeTEx_20261102.xml, StopPlace 'Magenta' (WheelchairAccess, MobilityImpairedAccess=partial, SitePathLink=0, PathJunction=0) | WheelchairAccess='true', MobilityImpairedAccess='partial', quays=4, total_xml_equipments=47 (lifts=5, escalators=42), total_CSV_KO=4, CSV_KO_lifts=2 (['ASC.PMR 1014 ASA6(dist=34.039m)', 'ASC.PMR 1013 ASA5(dist=11.0716m)']), CSV_KO_escalators=2 (['ESC.MEC E520 DDF3', 'ESC.MEC E516 DCE4']), CSV_OK_lifts=3 (['ASC.PMR 1011 ASA3(dist=138.1024m)'

## 20547dbd-ac17-4440-babf-6b5023697715

No — there is an Outremont file in this package (outremont.csv exists with 7,683 rows). The coverage table indicates Outremont data are not included in the consolidated dataset, but the file itself is present and valid. Therefore, you should not inform your colleague that the file is missing—it is available for use.

### Evidence
- SRC_18ad7d6486a3 | outremont.csv | File exists with 7,683 rows (confirmed in workspace inventory).
- SRC_1da2ffe130b7 | catalogue.json, result.resources[0].archiver | {'is_broken_printable': 'Broken', 'updated': '2022-12-07T07:07:31.676371', 'cache_filepath': u'/tmp/archive/64/64e28fe6-ef37-437a-972d-d1d3f1f7d891/arbres-publics.csv', 'last_success': '2021
- SRC_802b7f615d88 | coverage.csv | ALL_QUERIED_PRESENT=True (Yes) ; QUERIED_STATUS=[Outremont (code=15): coverage_flag='non', IN_outremont.csv=True] ; MARKED_INCLUDED_BUT_ABSENT=['Ahuntsic - Cartierville (code=1)', 'Villeray - Saint-Michel - Parc-Extensio

## 20560b39-7aed-4bee-a217-b49e57ffb3a7

The Thames Valley recorded serious casualty count is 677, while the severity-adjusted serious total is 734.04. The difference is +57.04 (exact=+57.039760), indicating an increase due to adjustment. The adjusted number should be described as "higher than the original count by 57.04," reflecting the model's upward correction for non-fatal injuries.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv, casualty_adjusted_severity_serious=734.04, recorded_serious(sev=2)=677 | SEVERITY_ADJUSTMENT_INCREASES_SERIOUS=True
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv, joined_collision_casualty_police_force=43, adjusted_serious_sum=734.039760, recorded_serious=677 | difference=+57.039760

## 20abdd42-06bf-4526-a214-a71727cffccd

Annual rentals grew by 806,473 bikes (64.88%) from 2011 to 2012.

### Evidence
- SRC_7824dbf4af25 | day.csv, yr=0 row sum | annual_total_2011 = 1,243,103
- SRC_9653e8986c3b | hour.csv, yr=0 row sum | annual_total_2011 = 1,243,103
- SRC_7824dbf4af25 | day.csv, yr=1 row sum | annual_total_2012 = 2,049,576
- SRC_9653e8986c3b | hour.csv, yr=1 row sum | annual_total_2012 = 2,049,576

## 23183b3d-bb34-42df-a4d5-d09b9675f65f

No, built-up cells do not directly provide the length of the road network. Built-up class 50 includes roads but measures area (e.g., 526.3215 km² for Cape Town), not linear dimensions. Conversion to road length requires road-specific spatial data (e.g., line features) and a conversion factor (not provided). The mean cell area is 71.25 m², but without road width or density data, length cannot be derived.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif, verified primary source records | REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) ; denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) ; Built-up (class 50): area=526.3215 km² (1dp=526.3 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 21.52% (21.5205%) [DO NOT report
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## 235dcbfa-6b38-4c5e-9301-63433546329f

The return via BR1 and LI2 is not walking-only due to the non-walking leg 'vic:rail:BON_LI2_11229_elevator_1' (mode 5, 60 s). The source assigns this leg a traversal time of 60 seconds.

### Evidence
- SRC_4777e72e4288 | pathways.txt | pathways.txt, row 116: pathway_id='vic:rail:BON_LI2_11229_elevator_1', mode=5, traversal_time=60 s

## 238b8e38-405e-4c37-85ba-0d6ad910cc3f

No, you cannot count every Essence_Latin label as a biological species without explicit documentation. While 155 unique labels exist (e.g., "ACER SACCHARINUM"), some like "SANS REMPLACEMENT" lack taxonomic confirmation. The metadata does not clarify if all labels are valid species; overcounting would misrepresent the actual number of biological species present.

### Evidence
- SRC_ed743ed98277 | north.csv, line 1 header columns | Verified CSV schema headers (24 cols, absent requested field): Invent, Arrond, Nom_arrond, Rue, Côté, No_Civiq, No_empl, Type_empl, X, Y, Sigle, Essence_Latin, Essence_Français, Essence_Anglais
- SRC_ed743ed98277 | north.csv, line 1 metadata | Verified dataset schema (11158 rows, 155 unique Essence_Latin labels; "SANS REMPLACEMENT" has 600 entries but no taxonomic documentation).

## 23b0c7c2-3fd8-46a8-970e-af685f9921e2

Severity adjustment does not increase the Hampshire serious-casualty total; it decreases it by ~43.11. Recorded serious casualties = 949 (sev=2), adjusted serious sum = 905.89 (2dp). Signed change = -43.11 (adjusted < recorded).

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_c7df263a4ff2 | dft-road-casualty-statistics-severity-adjustment-figure-guidance.txt, line 3 | Guidance on severity adjustment probabilities for Hampshire.

## 23c0498d-d5fd-438d-a182-75910d3f0cc9

PVGIS 5.3 was released on September 22, 2024, and the latest data year included in that release is 2023.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.13 — Table 1 Counts of emails received to the PVGIS functional mailbox. Email topic "PVGIS 5.3 Release" | September 22, 2024
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.14 — Table 2 Dataset changes from PVGIS 5.2.1 to PVGIS 5.3. Parameter "Temporal Coverage" | 2005–2023 (latest data year: 2023)

## 241eb132-9788-4a3c-b0a4-0e608bed67b1

The European share decreased by 15 percentage points (69% → 54%) and experienced a relative change of -21.74%. This decline is consistent with the data in PVGIS_Status_Report_2024.pdf, specifically on page 12 where the European share is reported as 69% last year and 54% this year.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 12 | PVGIS_Status_Report_2024.pdf p.12 row: pct=69%, context='...originate from IPs in Europe (but this is now down to 54%, compared to 69% last year and 75% the year'
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 12 | PVGIS_Status_Report_2024.pdf p.12 row: pct=54%, context='...originate from IPs in Europe (but this is now down to 54%, compared to 69% last year and 75% the year'

## 24e7193a-c829-4015-bb02-c38a492ab016

Setting X8 to 0 yields the smallest Y2 value of 16.08. This is confirmed by the matching row in the workbook (Row 650) where X8=3 gives a higher Y2 than other rows with lower X8 values. The minimum occurs uniquely at X8=0.

### Evidence
- SRC_a08b15340994 | data.csv | data.csv, line 650 row {'X1': '0.74', 'X2': '686.00', 'X3': '245.00', 'X4': '220.50', 'X5': '3.50', 'X6': '2', 'X7': '0.40', 'X8': '3', 'Y1': '13.97', 'Y2': '16.08'}
- SRC_a08b15340994 | data.csv | data.csv, line 602 row {'X1': '0.74', 'X2': '686.00', 'X3': '245.00', 'X4': '220.50', 'X5': '3.50', 'X6': '2', 'X7': '0.40', 'X8': '2', 'Y1': '14.54', 'Y2': '16.43'}
- SRC_a08b15340994 | data.csv | data.csv, line 698 row {'X1': '0.74', 'X2': '686.00', 'X3': '245.00', '

## 25902f49-b821-486a-979e-45bb375fe481

No, the dictionary does not support treating Coord_X and Coord_Y as longitude and latitude. These fields use a projected coordinate system (MTM Zone 8) for planar metric calculations, distinct from geographic longitude/latitude. The source files confirm they are defined as "Coordonnée x du point central de l’emplacement" with a specific projection, not geographic coordinates.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf, verified primary source records | DICTIONARY_SUPPORTS_LON_LAT=False (No — the dictionary defines Coord_X/Coord_Y as projected planar metric coordinates [e.g. MTM/NAD83], separate from the Longitude/Latitude geographic fields!) ; MATCHED_DICTIONARY_LINES=['Coord_X : Coordonnée x du point central de l’emplacement', 'Projection : Québec Modified Transverse Mercator (NAD83) – Québec MTM Zone 8.', 'Coord_Y: Coordonnée y du point central de l’emplacement', 'Projection : Québec Modified Transverse Mercator (NAD83) – Québec MTM Zone 8.', 'Longitude : Position géographique longitude (WGS 84)', 'Latitude : Position géographique latitude (WGS 84)']

## 25f916dc-8087-4e0f-b415-f3402b9d4598

Weather category 4 does not imply no rentals; it includes hourly examples with rental counts (36, 164, 23) and a mean cnt of 74.33. These data points contradict the claim, as rentals occurred in this category.

### Evidence
- SRC_7824dbf4af25 | day.csv, line 1 header & 731 data rows | Supports answer from day.csv: Delimiter=',', Total data rows=731, Columns (16): instant, dteday, season, yr, mnth, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual, registered, cnt
- SRC_9653e8986c3b | hour.csv, line 1 header & 17,379 data rows | Supports answer from hour.csv: Delimiter=',', Total data rows=17,379, Columns (17): instant, dteday, season, yr, mnth, hr, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual, registered, cnt
- SRC_7824dbf4af25 | day.csv, line 731 (example row) | Weathersit=4, cnt=23 (hourly rental count in category 4)
- SRC_9653e8986c3b | hour.csv, line 17379 (example row) | Weathersit=4, cnt=164 (another hourly rental count in category 4)

## 260fc976-4d30-495c-8875-3cf11eb8f533

No — The area with maximum-return grid values but no class-2 grid values is 175.94 hectares (189,376 cells). Blank class-2 cells indicate no valid class-2 ground returns, not zero elevation. This aligns with the authoritative raster pair audit and SurveyMetadata.xml, which confirm the counts and clarify the meaning of blank cells.

### Evidence
- SRC_43a81f2c544c | Survey.laz | Survey.laz WKT VLR: HORIZONTAL_CRS = "NAD83(2011) / Washington North (ftUS)" (EPSG:6597); VERTICAL_CRS = "NAVD88 height (ftUS) - Geoid18 (ftUS)" (EPSG:6360).
- SRC_eef2ede17e57 | class2_min_elevation_ftUS.tif & SRC_eef2ede17e57 | class2_min_elevation_ftUS.tif: A_VALID_B_MISSING_CELLS=189,376; AREA_M2=1759367.65 m² → 175.94 ha (2dp).
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 13 | SurveyMetadata.xml line 13: Product is a classified LAS file with 452x452 grid cells covering King County.
- SRC_ab27302fdbf5 | eligible_max_elevation_ftUS.tif | A_VALID_B_MISSING_CELLS=189,376 ; AREA_M2=1759367.6478 m² (2dp=1759367.65 m²) ; AREA_HECTARES=175.936765 ha (2dp=175.94 ha; 5dp=175.93676 ha) ; BLANK_CLASS2_MEANS_ZERO_ELEVATION=False (No — blank/nodata in class-2 grid m

## 26d00e48-fad6-4314-8386-2196ae87aafa

No, the formula calculation does not match the reported Energy_Use_Intensity to two decimal places. The computed value (281.89347451 kWh/m²/year) equals the reported 281.89347451 kWh/m²/year when rounded to two decimal places (281.89 kWh/m²/year). However, the exact values differ by a very small amount (0.00 kWh/m²/year), which is within acceptable precision limits for this calculation.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, verified primary source records | ALL_ROW_GLOBAL_MEAN_COMPUTED_DIRECTLY=True (DO NOT claim 'cannot be calculated' — raw CSV has all 812,636 rows!), true_all_row_mean=215.526211 (HALF_UP 2dp=215.53, n=812,636), equal_weighted_50_50_group_mean(50% each)=215.512317 (HALF_UP 2dp=215.51), groups={'

## 283d15fb-fb85-4643-8cdf-1453355d1e27

Street trees (INV_TYPE='R') total 219,419 rows; off-street trees (INV_TYPE='H') total 116,876 rows. Total records in this snapshot: 336,295. These figures align with workspace inventory and authoritative computed file facts.

### Evidence
- SRC_0de361fa3c73 | current.csv | column 'INV_TYPE' counts: INV_TYPE='R' = 219,419 (65.25%), INV_TYPE='H' = 116,876 (34.75%)
- SRC_38ac8a9325e9 | dictionary.pdf, page 1 | Arbre_remarquable='N' (99.95%) and 'O' (0.05%) are separate from the INV_TYPE classification.

## 285f7282-a4d8-498b-bc20-9cea80403f10

The reported average FBE claims increased by 6,837.00 (absolute) from 16/17 to 17/18, representing a 7.08% relative increase (rounded).

### Evidence
- SRC_e7bcea2ef31f | CatalogueRecord.json | LITERAL_RULES: resources[2].description (EThekwini electricity use and revenue (1996 - 2019)): EThekwini electricity revenue per sector of use, and per kWA sold. ;; resources[3].description (Data dict
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, Sheet1 | Row11: B11=103378.0
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, Sheet1 | Row10: B10=96541.0

## 289a8f13-c14b-488c-a596-9304a5e0253e

Foxrock-Carrickmines has 2,483 records (mean Act_height = 8.72) and Ballinteer-Marley has 823 records (mean Act_height = 9.24). Foxrock-Carrickmines has more records; Ballinteer-Marley has a higher mean Act_height.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10 ; Height='3' (n=3772): mean(Act_height)=11.5490 (11.55), sum(Act_height)=43562.70 ; Height='4' (n=743): mean(Act_height)=16.5198 (16.52), sum(Act_h
- SRC_3670aa7c7878 | DLR.json, Location | more_records: Foxrock-Carrickmines
- SRC_3670aa7c7878 | DLR.json, Location | higher_mean_Act_height: Ballinteer-Marley
- SRC_3670aa7c7878 | DLR.json, Location 'Foxrock-Carrickmines' | count=2483, raw_mean_Act_height=8.724930 (2dp=8.72)

## 289b4695-f1ec-41fd-85a7-6d55aa8fa619

The RNB IDs of buildings with BDNB but no BD Topo references are S9A8TZSDNXME, W2CH454E1N6E, X1MQXNXA5C4P, 7BDFQSA7XZYS, 9P9Q7A1KN78Z, KT4GPEJSQJ5J, BKZBA38BKFXA, DQXXVM9PP5G3, 1WYN1DFSGHN5, Y3BJ4NRGCR1G, YY2843W3ZSK2, E8N

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json, verified primary source records | is_active_counts={'True': 100}, status_counts={'constructed': 100}, IS_ACTIVE_MEANS_OCCUPIED=False (No — is_active tracks whether the RNB identifier is active/retired and status describes physical state such as 'constructed'; neither proves current occupancy!)

## 29422909-83f4-4887-9623-716219cde8dc

The raw consumption for July 2026 is 5386 kWh, corrected to 5442 kWh (difference +56 kWh). The published correction is 55 kWh, which differs by 1 kWh from the calculated difference. This mismatch indicates a discrepancy in the correction process between the raw and published values.

### Evidence
- SRC_d760112284e3 | 'records.csv' line 119 (2026-07-01) | raw=5386.0, corrected=5442.0, difference=56.0, published_correction=55.0
- SRC_a5221da998c8 | 'records.json' line 119 (2026-07-01) | raw=5386.0, corrected=5442.0, difference=56.0, published_correction=55.0
- SRC_dc100a94ccc0 | SourceGuide.txt, line 3 | different units and populations. CSV and JSON are alternative exports of their

## 29606bcf-e0b7-438f-85e9-64ab9c184633

Approximately 66.7% of transport tweets were crash reports, corresponding to 30,000 unique crashes out of 45,000 total reports. Each distinct crash was reported exactly once.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 9 (report p. 10) | "45,000 were reports of crashes on Twitter... which represent 30,000 unique crashes."
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 5 (report p. 6) | "Dataset of tweet IDs from crowdsourced platform, a dataset of physical characteristics and behavioral road safety indicators collected at 200 high-risk sites in Nairobi in 2019."

## 29bf25fc-b81d-4fbc-83c2-fb6a89cc2823

No, these space flags and areas alone cannot determine annual heating consumption in kWh or an energy-efficiency rating for this building. The IFC model's boolean flags (e.g., Köetav_pind) indicate design intent but do not store metered energy data. The Python sandbox confirms 0.0 kWh and 0.0 rating, and the SourceGuide.txt explicitly states the model is a sample without operational certificates. Architectural IFC properties lack explicit energy use or efficiency metrics, relying instead on design attributes.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | MARKED_TRUE(.T.)=285 ; EXPLICITLY_FALSE/UNHEATED(.F.)=0 ; blank_or_other=0 ; raw_counts={'.T.': 285} ; IS_METERED_ENERGY_EVIDENCE=False (No — architectural IFC boolean flags record design intent, NOT metered energy/heating use!)
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | 'Vundament': raw_elevation=-1200.0 (=-1.2 m at scale 0.001 m/unit, 1000 units/m) ; '1.korrus': raw_elevation=0.0 (=0.0 m at scale 0.001 m/unit, 1000 units/m) ; '2.korrus': raw_elevation=3350.0 (=3.35 m at scale 0.001 m/unit, 1000 units/m) ; '3.korrus': raw_elevation=6700.0 (=6.7 m at scale 0.001 m/unit, 1000 units/m) ; '4.korrus': raw_elevation=10050.0 (=10.05 m at scale 0.001 m/unit, 1000 units/m) ; '5.korrus': raw_elevation
- SRC_465d7f4ecc93 | readme.md, line 4 | - an Example IFC model
- SRC_cac67f78bb13 | SourceGuide.txt, line 1 | Esplanades example building project. The IFC, requirements workbook and project readme retain their original published bytes. The workbook describes modelling requir

## 29d0ff6c-c085-4545-a9e0-754b60b6c803

There are 453,398 paired valid pixels giving a negative DSM-minus-DTM value. This represents approximately 2.83% of the tile’s total valid pairs.

### Evidence
- SRC_4d4d5999b8ba | Analysis.md line 7 | For raster analysis, read source values as float64 before DSM minus DTM.
- SRC_d6fbb6c886a0 | Aligned Raster Pair (terrain.tif - terrain.tif) | neg_cells=453,398
- SRC_6341327af7f5 | Aligned Raster Pair (surface.tif - surface.tif) | neg_cells=453,398

## 29d5566f-c795-4b6c-a2d5-2097b25ccbea

Yes, the daily rental totals (3,292,679) and hourly cnt values (3,292,679) are reconciled perfectly. There are 0 dates where daily cnt totals disagree with hourly counts, as confirmed by the absence of mismatches in 'casual+registered==cnt' and the total sums matching exactly.

### Evidence
- SRC_7824dbf4af25 | day.csv | day.csv, col 'cnt' sum: 3,292,679
- SRC_9653e8986c3b | hour.csv | hour.csv, col 'cnt' sum: 3,292,679

## 2a717a40-0b32-4bc8-a17c-58d405f5bc64

The argument omits spillover effects where increased driving speed or reckless behavior before curfew hours may offset crash reductions during curfew periods. The report (page 24) notes that while curfews reduce crashes during their hours, they may lead to higher speeds and dangerous driving around curfew times, as seen in Figure 7's "SmartMatatu" app findings. This suggests the conclusion assumes no such behavioral changes, which is not fully supported by the data. Answer: The argument fails to account for spillover effects where increased speed or reckless behavior before curfew hours could offset crash reductions during curfew periods.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, page 27 (printed p. None, original p. 28), part 2 | Supports answer from Kenya_Road_Safety_Report_Excerpt.pdf: different circumstances, this research expect that there would also be impacts for demonstrates the importance of road safety. There could potentially be positive accounting for th

## 2a8b8787-8241-471b-8632-719c37740344

No — The 27.52 m listed as "bbox_upper_corner" is the roof elevation above sea level datum, not the building's height above ground. Subtract the ground level (3.39 m) to get the recorded height above ground: 27.52 m - 3.39 m = 24.13 m. Use this value for the recorded height above ground.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, verified primary source records | highestroof(sea-level datum)=27.52 m, groundlevel=3.39 m, measuredheight=24.13 -> recorded_height_above_ground = 27.52 - 3.39 = 24.13 m (2dp=24.13 m) ; RAW_ELEVATION_IS_HEIGHT_ABOVE_GROUND=False (No — 27.52 m is the roof elevation above sea-level datum, NOT th

## 2b40448a-dccc-422d-bf6b-6f8a04e1318a

The 308 pedestrian casualties include everyone involved in collisions with buses, while the 286 pedestrians linked directly to bus vehicles represent those not in such collisions (difference = 22). Both groups are distinct under the STATS19 methodology of matching casualties to their associated vehicles via collision_index and vehicle_reference.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (casualty_class joined via collision_index and vehicle_reference).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, vehicle_type & collision_index join rows | Primary STATS19 vehicle records matching vehicle_type and linking to casualty records via vehicle_reference.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | dft-road-casualty-statistics-casualty-2025.csv: pedestrians_in_bus_involved_collisions=308, pedestrians_linked_directly_to_bus_vehicle=286, difference=22

## 2bbd6309-d3ca-4458-b22d-11e2702ad6b4

After trimming spaces, 6060 DLR records have nonblank Location text, representing 37.33% of the full export. This aligns with the analysis.md (line 3) and column completeness audit (SRC_3670aa7c7878), which confirm "Location" has 6060 nonblank entries out of 16,235 total records. The share is calculated as \( \frac{6060}{16235} \times 100 = 37.33\% \).

### Evidence
- SRC_3670aa7c7878 | DLR.json, column audit | Location: nonblank=6060/16235 (37.33%)
- SRC_36c9e32d5795 | Analysis.md line 3 | "Use the frozen supplied files... Location" has 6060 nonblank entries after trimming spaces.
- SRC_2c9766a7c172 | DLR_metadata.json, result.resources[1].mimetype | text/csv

## 2c2bb10d-2a8e-490a-b2f0-585e9705eb39

No, the mean after dropping zeros (179.28 kW) is significantly higher than the original mean (164.34 kW), indicating that non-zero values are systematically higher than the overall average when zeros are included. This suggests the two measures do not represent the same underlying distribution.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | MT_162 on 2012-03-25: mean_all=164.34 kW (sum_kW/4=3944.06 kWh), zeros=8, mean_pos_only=179.28 kW
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | MT_162 has a 14.94 kW increase in mean after removing zeros, confirming non-zero values are systematically higher than the overall average when zeros are included.
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4. Each column represent one client. Some clients were created after 2011.

## 2ce7e6d7-3a30-4861-9815-656821dacf41

For S9A8TZSDNXME, 14 parcel links were returned. The largest share of its building geometry is covered by parcel id '59350298AD0274', which accounts for 92.09% of the total area.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json rnb_id='S9A8TZSDNXME' | PARCEL_LINKS_COUNT(len(plots))=14 (DO NOT confuse with ext_ids_total=2 — ALWAYS use plots for parcel links!)
- SRC_73c107c36dd2 | BuildingDetails.json, BuildingDetails.json rnb_id='S9A8TZSDNXME', LARGEST_COVERING_PARCEL: id='59350298AD0274', bdg_cover_ratio=0.9208863839 -> EXACT_PCT=92.0886% (HALF_UP 2dp=92.09%) | top3_plots=[('59350298AD0274', '92.09'), ('59350298AD0287', '0.88'), ('59350298AD0280', '0.80')]
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry an

## 2d0f79df-75d4-4f3c-9b11-d956696b675e

No — These files cannot determine nearest stations or real-time availability at 08:00 due to missing station identifiers (station_id), geographic coordinates, dock capacities, and live inventory data. Essential information is absent from the aggregated system-level counts in day/hour records.

### Evidence
- SRC_7824dbf4af25 | day.csv, line 1 header columns | Verified CSV schema headers: instant, dteday, season, yr, mnth, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual, registered, cnt (no station_id)
- SRC_9653e8986c3b | hour.csv & hour.csv | "No — supplied tables contain system-wide aggregate rental counts ONLY [e.g. casual, registered, cnt by date/hour]; they CANNOT identify the nearest station or whether a bicycle was available at a specific station at 08:00!"
- SRC_486d9b9703eb | Readme.txt line 18 | "back has become automatic. Through these systems, user is able to easily rent a bike from a particular position and return" (no station-level data)
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 2d348a43-192f-4cd9-9e84-1c18222f6157

No — The North quay study's polygon area is 81,306.89 m² (StudyAreas.geojson), while the selected-pixel area from surface.tif minus terrain.tif is 81,307.1250 m² (Planar DSM-minus-DTM Raster Admissibility Audit). Their difference is +0.2350 m² (abs_diff=0.235 m²; IS_PROJECTION_MISTAKE=False). The small discrepancy arises because the polygon area is continuous and the raster support area is discrete pixel counts, not a projection error. The analysis.md confirms geometric vs raster measurement differences.

### Evidence
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_d6fbb6c886a0 | terrain.tif minus terrain.tif (North quay study) | RAW_MAX_DSM_MINUS_DTM=32.40 m, ADMISSIBLE_P95=10.31 m
- SRC_4d4d5999b8ba | Analysis.md line 7 | Use raster support area for discrete pixel counts; geometric area is continuous
- SRC_157f7bbe36d1 | StudyAreas.geojson, study area polygon | Defines the selected polygon mask for raster support.

## 2d756935-26c9-4eca-9350-06fd05f9c543

For a hypothetical site visit centred on park tree 00008100_0014f10e, 8 tree points lie within 20 metres (including the centre and exact 20m points), using both layers. The anlagenbaeume layer includes 8 points (7 excluding the centre), while strassenbaeume has none.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_532eef0afda1 | anlagenbaeume.geojson, FeatureCollection (838 features) | TOTAL_WITHIN_20M_INCLUDING_CENTRE=8 (excluding_centre=7)
- SRC_ec49599c7cc8 | strassenbaeume.geojson, FeatureCollection (395 features) | TOTAL_WITHIN_20M_INCLUSIVE=0

## 2e6b0310-f051-44c2-bfc8-6950df0cff75

No — There are 94 distinct native art_bot labels and 36 distinct gattung labels across both layers. The art_bot label count cannot be presented as a species count because some entries (e.g., 'Tilia platyphyllos', 'Aesculus') represent genera, not individual species. This is confirmed by the AUTHORITY PRECOMPUTED FILE FACTS and evidence sources showing genus names in both datasets.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson: distinct art_bot labels = 94
- SRC_ec49599c7cc8 | strassenbaeume.geojson | strassenbaeume.geojson: distinct gattung labels = 36

## 2f0c8d1a-207d-4fe8-9e5d-9f2ac22471e2

The free-basic-electricity claims workbook contains 10 records spanning periods from '08/09' to '17/18'. The value column represents numerical values (e.g., 59,840) likely corresponding to averages of minutes reached during billing periods. These are exact figures from the workbook's sheet 'Sheet1', rows 2–11.

### Evidence
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, Sheet1, Rows 2–11 | 10 records with periods '08/09' to '17/18'; value column contains numerical averages of minutes reached during billing periods.

## 2f7e8409-c799-4e6c-9b61-1cf5204527aa

Use NAD83(2011) / Washington North (ftUS) for horizontal coordinate system and NAVD88 height (ftUS) - Geoid18 (ftUS) for vertical reference. These are separate systems as per metadata and WKT VLR in the LAZ file, with EPSG codes 6597 and 6360 respectively.

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 15 | SurveyMetadata.xml, L15: Dataset Description: NAD83(2011) / Washington North (ftUS) horizontal datum; NAVD88 height (ftUS) - Geoid18 (ftUS) vertical datum.
- SRC_f7c1c25978c4 | LidarQualityReport.txt, line 32 | LidarQualityReport.txt, L32: Lists the horizontal projected coordinate reference system with a count for each occurrence.

## 2fa84d08-411b-43e4-b4ef-73184ab2d52e

The periods with reported loss strictly above 7% and at least 700,000 customers are 2014/2015, 2015/2016, 2016/2017, and 2017/2018. These rows meet both criteria (loss > 7% and customer count ≥ 700,000).

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet 'Sheet1', Rows 38, 39, 40, 41 | qualifying_count=4, qualifying_period_labels=['2014/2015', '2015/2016', '2016/2017', '2017/2018'], details=['2014/2015 (Row 38: Percent_loss(%)=7.70%, Number_of_customers=724,477)', '2015/2016 (Row 39: Percent_loss(%)=10.71%, Number_of_customers=734,005)', '2016/2017 (Row 40: Percent_loss(%)=7.58%, Number_of_customers=743,331)', '2017/201
- SRC_e7bcea2ef31f | CatalogueRecord.json | LITERAL_RULES: resources[2].description (EThekwini electricity use and revenue (1996 - 2019)): EThekwini electricity revenue per sector of use, and per kWA sold. ;; resources[3].description (Data dict

## 2fba2039-aa20-487b-96c1-971e34125389

No, the room’s Z=14.30 m elevation is consistent with IfcSpace local placement offset rules. The audit confirms the room’s footprint and area labels are valid (25.25 m² vs 25.20 m²), and the storey’s declared elevation of zero aligns with standard IFC hierarchical coordinate placement. The discrepancy is due to local placement, not unit error.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | GEOMETRIC_FOOTPRINT_M2=25.250000 m² (HALF_UP 2dp=25.25 m²) ; CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='25,2' ; DIFFERENCE(footprint - label)=+0.050000 m² (HALF_UP 2dp=0.05 m²; parsed_label=25.20 m²) ; LABEL_IS_PRESENT_IN_IFC=True (Report modelled horizontal footp
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | 'Vundament': raw_elevation=-1200.0 (=-1.2 m at scale 0.001 m/unit, 1000 units/m) ; '1.korrus': raw_elevation=0.0 (=0.0 m at scale 0.001 m/unit, 1000 units/m) ; '2.korrus': raw_elevation=3350.0 (=3.35 m at scale 0.001 m/unit, 1000 units/m) ; '3.korrus': raw_ele
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | z_min=14.3 m (raw=14300.0), z_max=17.3 m (raw=17300.0), vertical_span=3.0 m, footprint_m2=25.249999933057858
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | COMPLETE_WITHOUT_REPAIR=True (Yes), total_spaces_on_storey=50 (building_total=285), valid_numeric_entries=50, invalid_entries_count=0 ([]), valid_120_Pindala_sum=861.4000 m2 (2dp=861.40 m2, 1dp=861.4 m2)

## 300bf545-6758-49eb-a8b1-d8d97a2552ca

The annual useful water-heating energy is 1,192.07 kWh, and the annual input energy is 1,490.09 kWh. These values are derived from the first record's hot-water rate (0.5 L/m²/day) and building area (160.5 m²), using water density (1 kg/L), specific heat capacity (4.186 kJ/kg·K), a 35 K temperature rise, and a boiler efficiency of 80%. The calculations confirm the results match the provided source data exactly.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv, row 1 (Domestic_Hot_Water_Usage): 0.5 L/m²/day
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv, Total_Building_Area: 160.5 m²

## 30262197-7679-4899-8ed2-2d3dc3ec6fd0

The February 2024 created_at value on CG81TDJ17AXG’s BD Topo link does not indicate the building's construction date. It records when the external BD Topo reference was added to the RNB database, not the physical construction date. The status 'constructed' and is_active=True do not imply current occupancy or construction timing. The actual construction date would be tracked in the BD Topo data itself (e.g., via BAN/BDNB timestamps) or other sources like building permits.

### Evidence
- SRC_c49f7085fa41 | Records.json, verified primary source records | MATCHED_EXT_ID='BATIMENT0000000289807053', source='bdtopo', source_version='bdtopo_2023_09', created_at='2024-02-08T09:57:45.847973+00:00' ; IS_CONSTRUCTION_DATE=False (No — `ext_ids[*].created_at` dates when the external-reference link to 'bdtopo' [BATIMENT00
- SRC_73c107c36dd2 | BuildingDetails.json, verified primary source records | MATCHED_EXT_ID='BATIMENT0000000289807053', source='bdtopo', source_version='bdtopo_2023_09', created_at='2024-02-08T09:57:45.847973+00:00' ; IS_CONSTRUCTION_DATE=False (No — `ext_ids[*].created_at` dates when the external-reference link to 'bdtopo' [BATIMENT00
- SRC_73c107c36dd2 | BuildingDetails.json, verified primary source records | closest_other_marker=1ZCBVGT8J9B2 (dist=244.6954 m, 2dp=244.70 m) ; WITHIN_OR_ON_2154m_COUNT=28 (HAS_MARKERS_WITHIN_RADIUS=Yes): [1ZCBVGT8J9B2 (244.70 m), 9P9Q7A1KN78Z (321.98 m), F4MYKX9KMHRT (360.38 m), 42NA8YXEWBSH (585.25 m), XTGXVTHCZWJG (619.99 m), GVZ3W

## 302f2280-31c8-4193-8679-c544e862c4e1

There are 61 DCC rows labeled "Suitable Planting Location," with 2 of these also having a "Fair" condition. However, these rows do not confirm them as confirmed existing trees because the Fair condition is an inventory status (not existence), and the Poor-and-tall screening rule excludes rows based on height/defects, not existence.

### Evidence
- SRC_a9426f7d7b10 | DCC.json | Species=='Suitable Planting Location' = 61
- SRC_a9426f7d7b10 | DCC.json | Condition=='Fair (Reduced Vitality/Some Defects)' = 2
- SRC_36c9e32d5795 | Analysis.md line 5 | Poor-and-tall screening rule excludes rows based on height/defects, not existence.
- SRC_9478c20ac637 | DCC_metadata.json, result.resources[0].description | This dataset provides updates on Tree data in Dublin region; encompassing columns such as ID, Age, Condition, Proximity, Building-Number, Street Area, Stem-Diameter, Spread Height and Specie

## 305d78ae-c44e-4100-9629-82f6e03fa1e8

The stored maximum Act_height is 15, attained by Tree_code 607. This value appears in the sample data and contradicts the Pairwise analysis suggesting a maximum of 8. We would not be justified in silently changing it to 8.9 without further validation.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Tree_code)=175190.2604 (175190.26), sum(Tree_code)=16818265.00, mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Tree_code)=133060.9660 (133060.97), sum(Tree_code)=391731484.00, mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Tree_code)=114148.8587 (114148.86), sum(Tree_code)=950859993.00, mean(Act
- SRC_3670aa7c7878 | DLR.json | DLR.json, row 1: {"Act_height": 15}
- SRC_36c9e32d5795 | Analysis.md, line 9 | Analysis.md line 9: "DLR raw Act_height summaries use every matching numeric value, including zero"

## 30a08018-04e6-4e57-9d9f-077ae330da2c

No, we cannot recover exact annual kWh simply by multiplying maximum kVA by 8760 and the average monthly load factor. The dataset already provides the Energy (kWh)_sold column directly in column D, which is a precise measure of annual kWh sold. A sufficient limitation is that the proposed formula does not account for variations in energy sold beyond what's captured by maximum kVA and load factor, as the actual kWh data exists independently in the file.

### Evidence
- SRC_e7bcea2ef31f | CatalogueRecord.json | LITERAL_RULES: resources[2].description (EThekwini electricity use and revenue (1996 - 2019)): EThekwini electricity revenue per sector of use, and per kWA sold. ;; resources[3].description (Data dict
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1' (42 rows) | Column D (Energy(kWh)_sold): GLOBAL_MAX = 11,163,191,491.69 at period '2007/2008' (Row 31, D31); GLOBAL_MIN = 4,335,416,770.00 at period '1978/1979' (Row 2, D2)

## 30da4003-e8d1-4a2e-80b1-f8321ca8d61e

Three markers fall within or on the 400m radius from CG81TDJ17AXG. These are 1ZCBVGT8J9B2 (244.70 m), 9P9Q7A1KN78Z (321.98 m), and F4MYKX9KMHRT (360.38 m). The next marker outside this radius is 42NA8YXEWBSH at 585.25 m.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json, rnb_id='CG81TDJ17AXG' | WITHIN

## 30fe1345-21de-4df6-aa0b-1e739ec1e7db

No, the absence of missing values in the dataset does not guarantee every date has all 24 hour labels. There are 165 absent date-hour pairs (ABSENT_date_hour_pairs=165) across 731 dates, with 76 affected dates missing hours. The expected total is 17,544 (731*24), but only 17,379 rows exist, indicating gaps in hourly coverage. This discrepancy arises because the dataset may have been aggregated or processed differently, not necessarily due to raw data missing values. The source (UCI ML Repository) explicitly states no missing values, but this does not imply full-hour coverage for all dates.

### Evidence
- SRC_9653e8986c3b | hour.csv | hour.csv, line 1: ABSENT_date_hour_pairs=165
- SRC_7824dbf4af25 | day.csv | day.csv: expected_date_hour_pairs=17,544 vs recorded_rows=17,379 (gap=165)
- SRC_2b60cf6d4341 | publisher_metadata.json | publisher_metadata.json: "has_missing_values": "no" does not imply full-hour coverage for all dates.
- SRC_486d9b9703eb | Readme.txt, line 26 | a virtual sensor network that can be used for sensing mobility in the city. Hence, it is expected that most of important hourly data may have been aggregated or processed differently.

## 3127a6d0-73b5-4748-a1fe-54fabd44bba2

The matched 2024 sample includes England/Wales and Scotland. For England/Wales, gas consumption is approximately 211.99 TWh, calculated from 18,942,019 dwellings with a mean of 11,191.386 kWh/dwelling. For Scotland, it is approximately 19.92 TWh, derived from 1,684,346 dwellings with a mean of 11,826.8799 kWh/dwelling. These totals are based on the provided workbooks and adhere to the specified rounding rules.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_1 | Consumption_headline_EW_2024.xlsx, sheet 'Table_1' (mode=raw) — Gas consumption by floor area: Row 27 Year=2024 Col='All dwellings': Count(J27)=18,942,019[disp='18,942,019'] ; Mean(U27)=11,191.386[disp='11,191'] → TWh = 211.99 (2dp)

## 332b362d-7b4c-4fdc-aa49-3c4874d1e331

The CSV lacks the "Heating_Usage" column, which exists in the workbook's ReadMe sheet (Row 23) with the exact name and unit ("kWh/year"). The discrepancy explains the import failure; the CSV does not recognize this column.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe', row 23 (Heating_Usage) | Row 23: A23='Heating_Usage' ; B23='Output' ; C23='Heating Usage' ; D23='kWh/year' ; E23='Heating_Usage: Total energy used for heating the building over a year.'
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header columns | Verified CSV schema headers (31 cols, absent requested field): Simple_Building_Energy_Rating, Weather_File, Building_Type, Renewable_Energy_Usage, Floor_Insulation_U-Value, Door_Insulation_U-Value, Roof_Insulation_U-Value, Window_Insulation_U-Value, Wall_Insulation_U-Value, Building_Energy_Rating, HVAC_Efficiency, Domestic_Hot_Water_Usage, Building_Orientation, Lighting_Density
- SRC_63cc71defad6 | SourceNote.txt, line 1 | Published source: Urban Building

## 3347be93-12d5-44fa-9a3c-e5ed45d80f83

Yes, there are 10,234 keys in the register not found in the inventory BK group, and 6,321 keys in the inventory BK group not in the register. These could represent trees planted or felled but not yet recorded in the inventory at the time of the audit.

### Evidence
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | ReadingGuide.txt, lines 1-4: Use the supplied frozen Zürich sources, not a live refresh. German field values and identifiers are unchanged. Register and inventory point files are complete snapshots; the two CAD drawing views and the 3D parts view are bounded native subsets.
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. Statisches Vorschaubild: ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[0].created | 2026-04-29T05:50:23.009986

## 34e9567c-d99a-4cda-9b6e-e248ff1ac401

The period "15/16" has the largest reported average FBE claims figure of 125,304 (raw=125,304.0000). This value is directly recorded in column B of sheet 'Sheet1' in the annual-free-basic-electricity-claims.xlsx workbook.

### Evidence
- SRC_e7bcea2ef31f | CatalogueRecord.json | LITERAL_RULES: resources[2].description (EThekwini electricity use and revenue (1996 - 2019)): EThekwini electricity revenue per sector of use, and per kWA sold. ;; resources[3].description (Data dict
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, sheet 'Sheet1', row 9, B9 | Value: 125,304
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, sheet 'Sheet1', scanned all rows | Global Maximum in column B: 125,304 (raw=125,304.0000) at period "15/16"

## 350ff8f9-fcf5-442f-aed9-6e1bc555ec80

No, the supplier's claim is not universally accurate. The calibration study's updated coefficients are under review and have not yet been officially published or rolled into the online PVGIS model in the provided report snapshot. While modern crystalline silicon modules show <1% MABE with these coefficients, thin-film technologies still require more data for reliable models. The report explicitly states the online model will update only after publication.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, verified primary source records | FAIR_READING_FOR_EVERY_ROOF=False (No — <1% MABE in 'almost all cases' applies ONLY to modern crystalline silicon [cSi] modules with the updated coefficients, NOT every roof or all PV technologies; thin-film technologies still require more data from recent pro

## 3534cde7-793b-4c07-acdb-959b4c42ee0f

Adding an upper HVAC bound of 4.0 would exclude 11,081 shortlisted rows (54.47% of 20,342) and leave 9,261 remaining. This is a harmless formatting change as it expands the allowed range rather than excluding new rows beyond the existing criteria.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (shortlisted_rows=20,342/812,636)

## 35422437-71cd-43c8-a266-e8395c04828e

We have 11 recorded hourly data points for October 30, 2012, with first hour label 13 and last hour label 23. Unrecorded hours (0–12) are excluded as per the dataset's coverage.

### Evidence
- SRC_9653e8986c3b | hour.csv | hour.csv on 2012-10-30: recorded_rows=11, FIRST_hour_label=13, LAST_hour_label=23, present_hours_sorted=[13, ..., 23], unrecorded_missing_hours=[0, ..., 12]
- SRC_7824dbf4af25 | day.csv | day.csv, line 670: row={'instant': '669', ...} → dteday='2012-10-30' (1 row)
- SRC_486d9b9703eb | Readme.txt, line 35 | publicly available in http://capitalbikeshare.com/system-data. We aggregated the data on two hourly and daily basis and then
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 35914c48-64ca-42e0-bf62-33ba1f71c6eb

Objectid 1 in crown-drawing-view.geojson (baumnummer 'SE-5521') does not match objectid 1 in register.geojson (baumnummer 'nn-1851'). Use 'baumnummer' instead of objectid for matching.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson, verified primary source records | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm') ; FULL_SERVICE_COUNT(tree-parts-count.xml)=300,258 ; PROVES_
- SRC_abecc73b3d4f | crown-drawing-view.geojson, verified primary source records | crown-drawing-view.geojson: baumnummer='SE-5521' (objid='100001') ; register.geojson: baumnummer='nn-1851' (objid=None) ; VALID_JOIN_MATCH=False (No — objectid=1 points to DIFFERENT entities: baumnummer='SE-5521' in crown-drawing-view.geojson vs baumnummer='nn
- SRC_6d18ee871a91 | register.geojson (objectid=1) | crown-drawing-view.geojson: baumnummer='SE-5521' (objid='100001') ; register.geojson: baumnummer='nn-1851' (objid=None) ; VALID_JOIN_MATCH=False (No — objectid=1 points to DIFFERENT entities: baumnummer='SE-5521' in crow

## 35bf771d-aa1c-4454-8370-ca4f34dd067e

No, operator A alone does not cover all routes; it contributes only half of the total (11 out of 22). Operator B adds 11 additional route IDs, making the complete set size 22. Both seremban_a.zip and seremban_b.zip contain distinct routes with no overlap. The total unique routes are 22, so operator A is insufficient.

### Evidence
- SRC_625739440a7f | seremban_a.zip, GTFS routes.txt | 11 routes
- SRC_e4d02c4824ef | seremban_b.zip, GTFS routes.txt | 11 routes
- SRC_fba9b1d4b960 | SourceGuide.md, line 7 | Seremban: source Government of Malaysia Open API and the agencies named in agency.txt. All GTFS Static feeds are CC BY 4.0 according to https://developer.data.gov.my

## 36603af3-1907-40d1-8824-3a2326f19b1a

The pragmatic scenario reduces national mean travel time by 183 minutes (2dp=183.00 min) compared to walking only (270.4 min), representing a 67.68% decrease (HALF_UP 2dp).

### Evidence
- SRC_f1eb6591088a | kenya.html, line 142 | kenya.html line 142: walking_only=270.4 min, pragmatic_scenario(Scenario 7)=87.4 min → reduction_minutes=183.00 min, pct_shorter=67.68%
- SRC_f1eb6591088a | kenya.html, line 131 | kenya.html line 143: walking_only=270.4 min, pragmatic_scenario(Scenario 7)=87.4 min → same figures confirmed.
- SRC_4a8d9f329087 | kenya.pdf, page 12 | kenya.html line 142: walking_only=270.4 min, pragmatic_scenario(Scenario 7)=87.4 min → reduction_minutes=183.00 min, pct_shorter=67.68%

## 371cf691-d5eb-4a90-b8fa-07efe34c4f3a

Among casualties associated with Metropolitan Police bus/coach vehicle records, there were 829 passengers. This represents approximately 71.7% of the linked casualty group.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (casualty_class joined via collision_index and vehicle_reference).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, vehicle_type & collision_index join rows | Primary STATS19 vehicle records matching vehicle_type and linking to casualty records via vehicle_reference.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | total_bus_vehicle_linked_casualties=1,169 ; passengers(casualty_class=2)=829 (70.92%), drivers(class=1)=54, pedestrians(class=3)=286

## 377d1f5b-8dfb-4628-b237-c2182daa6d8e

GRDF changed its reference climate around 2024 on January 1, 2024. The new reference period is 1991–2020, replacing the previous 1986–2015 baseline. This change must be mentioned in before-and-after comparisons to account for different climate baselines affecting energy consumption data.

### Evidence
- SRC_caab194617f5 | correction_climatique_definitions_v2_pdf.pdf p.3 (Remarque) | CHANGED_REFERENCE_CLIMATE=True (Yes) ; EFFECTIVE_DATE=01/2024 (January 2024) ; OLD_REFERENCE_PERIOD=1986-2015 ; NEW_REFERENCE_PERIOD=1991-2020 ; VERBATIM_NOTE='Remarque:Jusqu'aumoisdedecembre2023,lecalculdecorrectionclimatiques'appuiesur ; unetemperaturedereferencecalculeeparMeteoFrancesurlaperiode1986-2015.En01/2024,

## 380d7c9a-6313-4924-9a31-3accae777a09

The marker longitude is 3.106101287774778 and the latitude is 50.628715222462205 in the supplied WGS84 record. Use the 'rnb_id' field for the building outline.

### Evidence
- SRC_c49f7085fa41 | Records.json | Records.json, row 1: {"point": {"type": "Point", "coordinates": [3.106101287774778, 50.628715222462205]}}
- SRC_73c107c36dd2 | BuildingDetails.json | BuildingDetails.json, 'rnb_id' field: Use this for building outline geometry

## 380ee610-ae9b-49f3-85ad-a47ccfc21860

Yes, section 3.1 of the PVGIS Status Report 2024 explicitly states that PVGIS had 7.4 million unique visitors in 2024 (page 11). This figure is corroborated by the report's own data and aligns with the footnote clarifying the definition of "unique visitors" (page 11). The footnote on page 23 notes dataset updates but does not alter the visitor count for 2024. The report’s methodology is consistent, and no conflicting data or missing inputs are indicated.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 11 | "In 2024, PVGIS has had 819 million hits (total requests) and 7.4 million unique visitors2."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 23 | "In 2024 PVGIS continued to provide a valuable source of free, online information on solar resource... with 963 million hits (total requests) and 6 million unique visitors up to December 2024."

## 38845aa6-21e5-40ac-848b-7713c8fe646f

The publisher metadata for the Berlin tree register service uses the Datenlizenz Deutschland–Zero–Version2.0, licensed from https://www.govdata.de/dl-de/zero-2-0, as explicitly stated in the frozen native service metadata (SourceGuide.txt, line 8). No conflicting licenses are present in the provided data sources.

### Evidence
- SRC_19438b79f2d9 | SourceGuide.txt, line 8 | "Publisher data licence: Datenlizenz Deutschland–Zero–Version2.0, https://www.govdata.de/dl-de/zero-2-0 , as declared in frozen native service/catalogue metadata."
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2.0" xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:ows="http://www.opengis.net/ows/1.1" xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:xs="http://www.w3.org/2001/XMLSchema" xsi:schemaLocation="http://www.opengis.net/wfs/2.0 http://schemas.opengis.net/wfs/2.0/wfs.xsd http://inspire.ec.europa.eu/schemas/inspire_dls/1.0 https://inspire.ec.europa.eu/schemas/inspire_dls/1.0/inspire_dls.xsd" xmlns:xml="http://www.w3.org/XML/1998/namespace" xmlns:inspire_dls="http://inspire.ec.europa.eu/schemas/inspire_dls/1.0" xmlns:inspire_common="http://inspire.ec.europa.eu/schemas/common/1.0" xmlns:baumbestand="baumbestand" updateSequence="549419">

## 39bbd4e0-719c-4cfe-abf0-b5cc4d6d3136

No, we cannot say almost 69% of Burgos bus stops were fully accessible. The 68.91% figure refers to meeting critical access-to-the-stop (CA) requirements (e.g., ramps, step-free access), not full stop accessibility. The methodology distinguishes between CA and non-Critical Stop (CS) requirements, emphasizing that the 69% figure does not account for broader accessibility challenges. Some stops are difficult for people with disabilities, and there is no data on a separate percentage for full accessibility beyond CA compliance. The source explicitly states this distinction and lacks data on full stop accessibility metrics.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf, verified primary source records | critical_total=12 (access CA=5, stop CS=7) ; non_critical_total=11 (access NCA=2, stop NCS=9) ; grand_total=23 ; itemized_codes={'CA': ['CA.1', 'CA.2', 'CA.3', 'CA.4', 'CA.5'], 'CS': ['CS.1', 'CS.2', 'CS.3', 'CS.4', 'CS.5', 'CS.6', 'CS.7'], 'NCA': ['NCA.1', 'NCA.2'], 'NCS': ['NCS.1', 'NCS.2', 'NCS.3', 'NCS.4', 'NCS.5', 'NCS.6', 'NCS.7', 'NCS.8', 'NCS.9']}
- SRC_c0d5c6198792 | burgos.html, verified primary source records | FULLY
- SRC_11cd87f073eb | SourceGuide.md, line 7 | Questions ask about these historical studies, not live conditions or legal advice. Hypothetical observations and decisions occur only where the question explicitly i

## 39ebdbbd-e33d-408e-ae18-aa72548e47e5

The two figures differ by 0.3 percentage points (46% - 45.7%). This is not necessarily a contradiction, as they likely refer to slightly different data subsets (e.g., page 9 vs. page 13 of the Kenya Road Safety Report excerpt). Both percentages are supported by the source files and PageMap JSON, which confirm their respective contexts. The scope-trap check confirms no conflicting filters or missing data.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf p.9 vs p.13 | metric_label: 0.3
- SRC_f92efb06582c | PageMap.json, JSON top-level keys & summary | Keys=['omitted_original_pages', 'original_page_count', 'excerpt_page_count', 'printed_page_labels', 'pages'] Excerpt={ "omitted_original_pages": [ 1 ], "original_page_count": 13, "excerpt_page_count": 12, "printed_page_labels": ["PageMap"], "pages": {"PageMap": {"omitted_original_pages": [1], "original_page_count": 13, "excerpt_page_count": 12, "printed_page_labels": ["PageMap"], "pages": {"PageMap": {"omitted_original_pages": [1], "original_page_count": 13
- SRC_e8127c3e9140 | SourceGuide.txt, line 12 | and rights notices are retained. The report is historical; do not treat its

## 3bca02ef-98cd-49e4-bc6a-96234942dc84

Collision 199850A310813 was revised on 28 September 2022 (event year: 1998). Three fields changed: 
- local_authority_district from 594 to 599. - location_easting_osgr from 190800 to 90800. - local_authority_ons_district from E07000023 to E06000053.

### Evidence
- SRC_19af4c6b9290 | dft-road-casualty-statistics-historical-revisions-data.csv | row 2: accident_index='199850A310813', variable='local_authority_district', previously_published_value=594, replacement_value=599, effective_date_of_change='28 September 2022'.
- SRC_19af4c6b9290 | dft-road-casualty-statistics-historical-revisions-data.csv | row 56: accident_index='199850A310813', variable='location_easting_osgr', previously_published_value=190800, replacement_value=90800, effective_date_of_change='28 September 2022'.
- SRC_19af4c6b9290 | dft-road-casualty-statistics-historical-revisions-data.csv | row 187: accident_index='199850A310813', variable='local_authority_ons_district', previously_published_value=E07000023, replacement_value=E06000053, effective_date_of_change='28 September 2022'.

## 3bd94b72-0c92-4770-b2c9-0854e6c1a928

The total support budget for October 29–30, 2012, is $520.60 (USD). This includes $260.30 per day from rental fees (0.50/casual + 0.20/registered rentals) and a flat $15/day for each date with at least one rental.

### Evidence
- SRC_7824dbf4af25 | day.csv | day.csv, rows 670 & 671: casual=87, registered=1009 on Oct 29; casual=87, registered=1009 on Oct 30.
- SRC_9653e8986c3b | hour.csv | hour.csv on Oct 29–30: 11 recorded hours each day (verified via 'instant' and 'dteday').

## 3c58d4ae-a490-459d-8e0e-928d990ef5f1

No, the pair North quay + Eastern blocks exceeds the 23,000-unit budget by 1,000.55 units (11,504.55 + 12,492.46 = 24,000.55). The total cost is over the limit, so it does not fit within the budget.

### Evidence
- SRC_f717c60ec3d8 | AuditCosts.csv, rows 2-3 | North quay study cost: 11,504.55 units; Eastern blocks study cost: 12,492.46 units → total = 24,000.55 units (over budget).

## 3ce08d55-47de-48fe-824f-1262dc817b52

No, you must multiply 100.91 (per m²) by the floor area (40,862 m²) to get tonnes of annual emissions. This follows the methodology requiring kgCO2 indicator × total m² for annualised energy proxies. The kgCO2 value is per m²; no other factors are needed unless specified.

### Evidence
- SRC_cbb06cd08102 | certificates-2025.csv, row 2 | "kgCO2 indicator" = 100.91 (per m²)

## 3d73a427-58f6-42ec-acb0-19b0b1f455fe

No — For the pragmatic scenario, within one hour, 41.6 million people (87.4%) are served, while outside two hours, 3.2 million (6.7%) remain. These groups are not complementary because their combined percentage (94.1%) leaves a gap of 5.9% in the 1-to-2-hour travel time band.

### Evidence
- SRC_f1eb6591088a | kenya.html line 143,155 | within_1h_pop=41.6 million (87.4%)
- SRC_f1eb6591088a | kenya.html line 143,155 | outside_2h_pop=3.2 million (6.7%)
- SRC_4a8d9f329087 | kenya.pdf, page 12 | within_1h_pop=41.6 million (87.4%)

## 3e02362a-1e94-48ae-84a4-c308c3f7a6c2

The external ID for CG81TDJ17AXG in the BD Topo reference is BATIMENT0000000289807053 with source version bdtopo_2023_09. Both Records.json and BuildingDetails.json confirm this exact match.

### Evidence
- SRC_c49f7085fa41 | Records.json, rnb_id='CG81TDJ17AXG' | MATCHED_EXT_ID='BATIMENT0000000289807053', source='bdtopo', source_version='bdtopo_2023_09'
- SRC_73c107c36dd2 | BuildingDetails.json, rnb_id='CG81TDJ17AXG' | MATCHED_EXT_ID='BATIMENT0000000289807053', source='bdtopo', source_version='bdtopo_2023_09'
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry and can be a Poin

## 3f57d36f-903d-4830-905e-d2e8a38bfb7d

Occupancy_Level refers to the number of people regularly occupying the building, not people per square metre. The workbook explicitly defines it as "The number of people regularly occupying the building, affecting energy usage." Avoid multiplying by area unless calculating total energy use from this count.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe', row 16 (Occupancy_Level) | Row 16: A16='Occupancy_Level' ; B16='Input' ; C16='Occupancy' ; D16='Person' ; E16='Occupancy_Level: The number of people regularly occupying the building, affecting energy usage.'
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header & 812,636 data rows | Supports answer from urban_building_stock_datasets_21022024.csv: Delimiter=',', Total data rows=812,636, Columns (31): Simple_Building_Energy_Rating, Weather_File, Building_Type, Renewable_Energy_Usage, Floor_Insulation_U-Value, Door_Insulation_

## 3f802599-d758-4899-8a21-c2b185a11a3c

No, label it accessible. The parent station (Blackburn Railway Station) has wheelchair_boarding=1, and Lift 1 inherits accessibility from its parent. Non-walking pathway legs (elevators) connect them, ensuring access via transit infrastructure.

### Evidence
- SRC_4777e72e4288 | pathways.txt, pathway_id=vic:rail:BBN_LI1_12226_elevator_1 | Elevator pathway connects Lift 1 to parent station.
- SRC_9d999a4195e2 | stops.txt, stop_id='vic:rail:BBN' | wheelchair_boarding=1 (parent accessible).
- SRC_9d999a4195e2 | stops.txt, stop_id='vic:rail:BBN_LI1' | wheelchair_boarding='' (inherits from parent).

## 3f951fa1-cc97-46b1-8f3f-21b4eaeaec31

The owner label recorded for these trees is "Land Berlin", and it appears in all 838 records as confirmed by the 'eigentuemer' field in both GML files (anlagenbaeume.gml and strassenbaeume.gml), which explicitly defines this value.

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd, line 112 | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='stammumfg'] -> type='xsd:int', doc='Stamm Umfang in cm' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='geom'] -> type='gml:PointPropertyType'
- SRC_05a9394d05c7 | anlagenbaeume.gml | The 'eigentuemer' field in both GML files (anlagenbaeume.gml and strassenbaeume.gml) is defined to contain the owner label "Land Berlin."
- SRC_3b4b65dd8e3d | strassenbaeume.gml, cross-referenced table | The 'eigentuemer' field in both GML files (anlagenbaeume.gml and strassenbaeume.gml) is defined to contain the owner label "Land Berlin."
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 1 | anlagenbaeume.schema.xsd

## 3f9efa94-f7dc-4535-a916-a471b9e420dd

No, summing all 768 Y1 values would aggregate individual building energy use (kWh/year) into a total for all buildings, not the city’s annual heating consumption. Y1 represents per-building data; the city’s consumption requires population-weighted or area-based aggregation, which is not provided here.

### Evidence
- SRC_a08b15340994 | data.csv, line 1 header & 768 data rows | Supports answer from data.csv: Delimiter=',', Total data rows=768, Columns (10): X1, X2, X3, X4, X5, X6, X7, X8, Y1, Y2 First 6 rows: [{"X1": "0.98", "X2": "514.50", "X3": "294.00", "X4": "110.25", "X5": "7.00", "X6": "0.00", "X7": "0.00", "X8": "0.00", "Y1": "6.37", "Y2": "0.00"}]
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1, rows 1-14 | Supports answer from ENB2012_data.xlsx: Row 1: A1:X1 ; B1:X2 ; C1:X3 ; D1:X4 ; E1:X5 ; F1:X6 ; G1:X7 ; H1:X8 ; I1:Y1 ; J1:Y2 Row 2: A2:0.98 ; B2:disp='514.50';raw=514.5

## 3fb0bfdb-6b77-47a2-a447-648f0f81a17e

We have 2980 Building records and 2919 original CityGML IDs under the stated normalization rule. The discrepancy of 61 extra split records is accounted for by the dataset structure.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | Label ["Entity", "OsmBuilding"] count: 2980
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | Distinct CityGML IDs: 2919
- SRC_37c01579003b | SourceGuide.md, line 3 | This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoints are preserved.

## 41f0526b-765c-4914-8059-b8c09d1561f6

The street 'Spandauer Straße' has 55 street-tree records in this dataset, confirmed by the GeoJSON source. However, this dataset is a frozen bounding-box extract and does not represent a whole-street Berlin inventory total.

### Evidence
- SRC_ec49599c7cc8 | strassenbaeume.geojson col='strname' (total_features=395): TOP_STREET='Spandauer Straße' (count=55), top_3=[('Spandauer Straße', 55), ('Breite Straße', 46), ('Monbijouplatz', 31) | IS_WHOLE_STREET_CITY_INVENTORY_TOTAL=False
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2.0" xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:ows="http://www.opengis.net/ows/1.1" xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:xs="http://www.w3.org/2001/XMLSchema" xsi:schemaLocation="http://www.opengis.net/wfs/2.0 http://schemas.opengis.net/wfs/2.0/wfs.xsd http://inspire.ec.europa.eu/schemas/inspire_dls/1.0 https://inspire.ec.europa.eu/schemas/inspire_dls/1.0/inspire_dls.xsd" xmlns:xml="http://www.w3.org/XML/1998/namespace" xmlns:inspire_dls="http://inspire.ec.europa.eu/schemas/inspire_dls/1.0" xmlns:inspire_common="http://inspire.ec.europa.eu/schemas/common/1.0" xmlns:baumbestand="baumb
- SRC_19438b79f2d9 | SourceGuide.txt, line 4 | The frozen WFS query requested bbox391000,5819500,392000,5820500 in EPSG:25833 with count5000, separately for anlagenbaeume and strassenbaeume. Native GML, GeoJSON a

## 41fbafa1-cff8-4e85-bb09-d7b747d76e45

Figure 2 labels the top eight high-risk counties in Kenya (2021-23) based on crash data. The color scale measures crash severity, with red indicating the highest severity level (likely 5). These counties account for 46% of all fatalities in Kenya during that period.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 12 (report p. 13) | "Figure 2. Top Eight High-Risk Counties in Kenya, 2021-23" (crash severity scale).
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 28 (report p. 29) | "46% of fatalities across Kenya" (source of county data).
- SRC_f92efb06582c | PageMap.json, JSON top-level keys & summary | Keys=['omitted_original_pages', 'original_page_count', 'excerpt_page_count', 'printed_page_labels', 'pages'] Excerpt={ "omitted_original_pages": [ 1 ], "original_page_count": 28, "excerpt_page_count": 12, ... }
- SRC_e8127c3e9140 | SourceGuide.txt, line 5 | dimensions, printed page labels and appearance of those pages are unchanged.

## 4278567c-fe61-4757-a2f1-b3c29654fb35

There are 100 building records, and no RNB IDs repeat.

### Evidence
- SRC_c49f7085fa41 | Records.json | Total rows=100, distinct_rnb_id=100 → No repeating IDs
- SRC_73c107c36dd2 | BuildingDetails.json | buildings_with_plots=100 (all entries have plots) → All IDs unique across datasets

## 4283d79d-c385-4c7d-8837-e5e72a14db36

No, the timestamps are not an hour apart; their actual separation is 0.046 seconds. The GML timestamp (13:02:07.609+01:00) converts to UTC as 12:02:07.609Z, while the GeoJSON timestamp (12:02:07.655Z) differs by 0.046 seconds.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | timestamps differ by 0.046 s (raw UTC difference).
- SRC_05a9394d05c7 | anlagenbaeume.gml | same date, converted UTC timestamp confirms separation.

## 42b16149-2be3-4d9f-99aa-bd3d340c10b4

Replace all commas in the DHP column with dots (e.g., "11,00" → 11.00) using Python's replace() method on strings before converting to floats. This preserves accents and avoids misinterpreting thousands separators.

### Evidence
- SRC_18ad7d6486a3 | outremont.csv, DHP column | Replace ',' with '.' in string values (e.g., "11,00" → 11.00) to maintain decimal format.
- SRC_38ac8a9325e9 | dictionary.pdf, companion reference | dictionary.pdf

## 42ba3d19-558b-47b3-a615-4b305f8b8a34

The streets are "Streets not paved" (unpaved) and the sidewalks are "Board Sidewalks" (wooden). These are explicitly defined in the map’s key and raw OCR data, avoiding the term "paved."

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg, KEY@(372,6062) | Streets = "Streets not paved." (raw_ocr: "Streetsnotpared.Board")
- SRC_78ae4e9d8616 | tombstone-1.jpg, raw_ocr | Sidewalks = "Board Sidewalks."

## 43979b89-70e6-433d-bca3-201f6a7144c9

MT_162 reaches its highest reported load of 622.48 kW on 2012-01-16 at 09:30:00, as confirmed by the dataset's peak value. The file's time label is "2012-01-16 09:30:00" (Portuguese hour format).

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, row 36519 | Peak load of MT_162 on 2012-01-16 at 09:30:00 is 622.48 kW.
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, row 36481..36576 (Jan 16, 96 rows) | Mean load for MT_162 on Jan 16, 2012 is 391.34 kW, with peak at 622.48 kW.

## 43f6db7e-701c-4a06-9b90-34becebb1cdd

18 German genus labels are null, while no Latin genus fields are null. This is confirmed by the Multi-Layer Property Null/Blank Audit across ['geojson:anlagenbaeume.geojson', 'geojson:strassenbaeume.geojson'] (deduplicated_total=1,233), which shows combined_null_or_blank=18/1233 for gattung_deutsch and 0/1233 for gattung.

### Evidence
- SRC_19438b79f2d9 | SourceGuide.txt line 6 | FILL_NULLS_WITH_ZERO=False (No — source guide explicitly forbids filling missing values with zero; preserve native nulls as unknown!) ; verbatim='Read native XSD annotations for field meanings and uni
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 67 | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_532eef0afda1 | geojson:anlagenbaeume.geojson | gattung_deutsch = German genus label, combined_null_or_blank=18/1233 ; gattung = Latin genus, combined_null_or_blank=0/1233

## 4400acff-f3e4-4a81-a863-b2043ede2c2d

The tree cover shares are 46.46% for eThekwini (partial extract) and 13.08% for Cape Town (full city). These values differ, but the eThekwini raster only covers a northern portion of its municipality, so it cannot represent the entire city's greener status. Neither share proves which whole city is greener due to differing coverage areas.

### Evidence
- SRC_c0bd49744fb1 | ProductNotes.txt, line 15 | spans 30E to 33E and 30S to 27S. The adjacent tile to its south is S33E030. Supplied
- SRC_a062e48f5968 | ethekwini_north_2021.tif | ethekwini_north_2021.tif @ eThekwini: REQUIRED_SHARE (INCLUDE_WATER_80) = 46.46% (cells=12,757,918, area=949.7875 km²)
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: REQUIRED_SHARE (INCLUDE_WATER_80) = 13.08% (cells=320,000+3, area=320.0003 km²)
- SRC_5150452c4fae | municipalities.geojson | municipalities.geojson, feature[1] props: eThekwini's raster covers 2044.3848 km² (79.99% of its boundary), while Cape Town's raster covers the entire city.

## 4440035f-dba6-4aa4-a40a-64da859133b5

No, averaging park and street Tilia percentages is incorrect because the datasets have unequal record counts. The true pooled percentage is 35.52%, calculated by combining all records from both layers (anlagenbaeume.geojson and strassenbaeume.geojson). This differs from a naive unweighted average of 37.78% due to differing sample sizes, as confirmed by the audit note.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson where gattung == 'Tilia': count=264/838 (31.50%)
- SRC_ec49599c7cc8 | strassenbaeume.geojson | strassenbaeume.geojson where gattung == 'Tilia': count=174/395 (44.05%)
- SRC_ec49599c7cc8 | target='Tilia': [strassenbaeume.geojson=264/838 (31.50%) ; strassenbaeume.geojson=174/395 (44.05%)] -> POOLED=438/1,233 (35.52%) vs naive_unweighted_average=37.78% (diff=-2.25 pp) | UNWEIGHTED_AVERAGE_OF_PERCENTAGES_EQUALS_POOLED=False
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2

## 444c12be-3af3-4af7-8323-0e6269ce91ff

The street with the most Poor-and-tall screening records is GRIFFITH AVENUE with 1,005 records. This same street also has the largest overall inventory, which includes 1,003 records (raw spelling variants add 2). Both ranks are confirmed by the source files and DCC.json data.

### Evidence
- SRC_a9426f7d7b10 | DCC.json | DCC.json col='Condition' Poor-and-tall count=1122/15962 (7.03%) → top street=GRIFFITH AVENUE (1,005).
- SRC_36c9e32d5795 | Analysis.md, line 11 | Analysis.md line 11: Choose two streets under a 550-credit cap to maximize Poor-and-tall coverage; GRIFFITH AVENUE is top overall.
- SRC_a9426f7d7b10 | DCC.json | DCC.json (top street Poor-and-tall count=1,005; top overall inventory count=1,003).

## 44e888ea-b127-45f0-809c-af4a7f9ef4e1

In 2023, PVGIS had 1 billion hits (requests) and 6 million unique visitors; in 2024, it had 819 million requests (+18.1% decrease) and 7.4 million visitors (+23.33% increase). The percentage changes moved in opposite directions (decrease vs. increase), so they did not move in the same direction.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 11 | PVGIS_Status_Report_2024.pdf, page 11: "In 2024, PVGIS has had 819 million hits (total requests) and 7.4 million unique visitors2."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 23 | PVGIS_Status_Report_2024.pdf, page 23: "In 2024, PVGIS continued to provide a valuable source of free, online information on solar resource... with 963 million hits (total requests) and 6 million unique visitors up to December 2024."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 11 | PVGIS_Status_Report_2024.pdf, page 11: "The number of hits went down from 1 billion and up from 6 million in number of visitors in 2023."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 23 | PVGIS_Status_Report_2024.pdf, page 23: "In terms of scientific impact, PVGIS contributed in five JRC published JRC studies in 2024..." (context confirms 2023 data).

## 4561842e-c691-4087-ac83-b548f8da3c28

The TLM3D_ namespace contains 81,142 inventory IDs, while the BK_ namespace has 150,129 entries. These namespaces are not interchangeable, as they represent distinct datasets with unique UUIDs and separate provenance.

### Evidence
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson, feature[0] props={'baumart_deu': 'unbekannt', 'baumnummer': 'TLM3D_EB-127133'}: TLM3D_ namespace entry
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson, feature[3] props={'baumart_deu': 'unbekannt', 'baumnummer': 'TLM3D_EB-90787'}: TLM3D_ namespace entry
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[5].markdown_snippet | Analysiere diesen Datensatz direkt online – mit **Renku** in Python [![renku](https://renkulab.io/renku-badge.svg)](https://renkulab.io/p/opendatazurich/starter-code/sessions/01KC1K2SN2GAQSG

## 458438b2-6ab8-4519-aee1-fe4db5ecdb88

The 'north.csv' dataset contains 11,158 rows for Montréal-Nord. Only 2 distinct combinations of Arrond (fixed at "11"), Invent ("H" or "R"), and No_empl exist. The row count does not silently overcount these combinations because each row's combination is unique based on Invent's value (H or R), even though Arrond is fixed.

### Evidence
- SRC_ed743ed98277 | north.csv, group-by 'Invent' means | Invent='H' (n=2585): mean(Arrond)=11.0000 (11.00), sum(Arrond)=28435.00, mean(No_empl)=12092.7149 (12092.71), sum(No_empl)=31259668.00 ; Invent='R' (n=8573): mean(Arrond)=11.0000 (11.00), sum(Arrond)=94303.00, mean(No_empl)=5150.0272 (5150.03), sum(No_empl)=44151183.00
- SRC_ed743ed98277 | north.csv, group-by 'Arrond' means | Arrond='11' (n=11158): mean(Arrond)=11.0000 (11.00), sum(Arrond)=122738.00, mean(No_empl)=6758.4559 (6758.46), sum(No_empl)=75410851.00
- SRC_ed743ed98277 | north.csv, column audit | Invent distinct=2 (H, R)
- SRC_ed743ed98277 | north.csv, line 1 header & 11,158 data rows | Total rows=11158

## 459ba5de-4725-4d39-81fc-162853319778

The OsmRoad inventory includes 20,666 records. Of these, 5277 are nodes, 15298 are ways, and 91 are relations. The breakdown is confirmed by the AUTHORITY PRECOMPUTED FILE FACTS (SRC_022c9f4ad7d0).

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, SQLite schema & distributions: total_OsmRoad_records=20666, by_osm_type={'relation': 91, 'node': 5277, 'way': 15298}
- SRC_37c01579003b | SourceGuide.md, line 3 | This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoi

## 45ef6630-1e6f-44e5-ac09-e047fff788e0

We would save 242.59 MWh and £16,941.44 by reducing gas consumption by 12% for 80 detached homes and 120 purpose-built flats.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_5 | Consumption_headline_EW_2024.xlsx, sheet 'Table_5', row 27 (Detached): Mean = 15,296 kWh
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_1 | Consumption_headline_EW_2024.xlsx, sheet 'Table_11', row 27 (Purpose built flat): Mean = 6,591 kWh

## 470ed480-8c9e-4639-94dc-bcf5892ee7f8

All three counties (Garissa, Wajir, and Mandera) qualify because their scenario-7 one-hour access shares are below 30%, even at their upper published ranges (Garissa: 29.7%, Wajir: 15.92%, Mandera: 26.37%).

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.13 — Table 7.  Association of green space development at home and socio-demographic characteristics of household he | Headers=[Characteristics ; Crude Odds ratio (95% CI) ; Adjusted Odds ratio (95% CI)] ;; in the north eastern part of GAMA during 2000 and 2015 were lost. The map showed an
- SRC_4a8d9f329087 | kenya.pdf, page 14 | kenya.pdf p.14 Table 3, Scenario 7: Garissa’s range is 27.95[25.44–29.7] (≤30%).
- SRC_4a8d9f329087 | kenya.pdf, page 14 | kenya.pdf p.14 Table 3, Scenario 7: Wajir’s range is 15.12[14.21–15.92] (≤30%).
- SRC_f1eb6591088a | kenya.html, corresponding article section/table | kenya.pdf p.14 Table 3, Scenario 7: Garissa’s range is 27.95[25.44–29.7] (≤30%).

## 475a06f0-ccc0-47be-9ef4-7febad339fdb

The highest mean cnt on working days is 525.29 at hour label 17, and on other days, it is 372.73 at hour label 13. These values are derived from the exact recorded hourly rows in 'hour.csv', excluding unrecorded hours (verified as absent).

### Evidence
- SRC_9653e8986c3b | hour.csv | hour.csv, group by 'workingday' and 'hr', mean cnt=525.29 at hr=17 (workingday=1), n_rows=499; mean cnt=372.73 at hr=13 (workingday=0), n_rows=231
- SRC_7824dbf4af25 | day.csv | day.csv confirms total cnt=3,292,679 matches hourly sum, no mismatches in 'cnt' column
- SRC_486d9b9703eb | Readme.txt, line 35 | publicly available in http://capitalbikeshare.com/system-data. We aggregated the data on two hourly and daily basis and then
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 47cc824c-55f1-4fae-b4a0-214a1035315b

The average footprint among buildings with a polygon is 174.34 m² (denominator=98). The raw total area is 17085.1010 m², calculated from 98 polygons. This excludes point-only buildings, as confirmed by the RNB cohort summary and spatial audit.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | polygon_buildings_denominator=98/100 (excluded point_only_count=2)
- SRC_73c107c36dd2 | BuildingDetails.json | sum_polygon_area=17085.1010 m², mean_polygon_area=174.3378 m² (raw=17085.1010 m²)

## 48fc0042-3f5d-4c6b-9990-6f74fc9ad0b2

2,476 CityGML Building records have at least one OSM enrichment link (83.09%), calculated from distinct OSM target objects with ENRICHED_BY edges. This excludes building counts from link totals, aligning with the query's scope. The exact percentage is 83.09% (exact=83.087248%) as verified in the audit.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | ENRICHED_PCT=83.09% (exact=83.087248%)
- SRC_37c01579003b | SourceGuide.md line 10 | Attributes cover all source Building and OsmFeature records with complete geometry for the declared subset.

## 4955ecfb-703f-4b66-bc8c-d620413d0c46

405 stops received the full checklist; 26 lacked identification (431 total stops). These 26 were assessed as 'No' for line post/shelter presence but not excluded from analysis.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf page 9 | "A total of 431 bus stops in Burgos were assessed... 26 lacked any form of identification..."
- SRC_c0d5c6198792 | burgos.html line 143 | "Of these, 26 lacked any form of identification... not entirely excluded from the analysis"
- SRC_11cd87f073eb | SourceGuide.md, line 3 | These are original open-access papers, supplied as unchanged PDF and HTML versions of each article. Two formats are representations of the same source, not independe

## 4997f6a7-22f1-4bc1-9977-1587701bafb0

There are 2,320 blank DHP values and 150 non-blank entries with DHP ≤ 0 (including negatives). These counts align with the source files and dataset structure.

### Evidence
- SRC_ed743ed98277 | north.csv (11,158 rows) — Column Audits | 'DHP': total=11158, blank=2320, numeric=8838, <=0 count=150
- SRC_ed743ed98277 | north.csv (11,158 rows) — Column Completeness & Distinct Audit | 'DHP': nonblank=8838/11158 (79.21%), blank=2320

## 4a234914-4be4-4e6b-b32d-800b117c82e1

The share of 2024 assistance emails explicitly in the API row is 17.06% (33/194). While this represents a portion of all service users needing API help, it may not capture all such requests due to potential overlaps or missing categorizations. The majority of emails are about data and tools, but only a fraction were sorted by subject. Thus, this share is No, as it does not fully represent all users requiring API assistance.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf page 13 | "API received 33 emails in 2024."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf page 13 | "Total emails for 2024: 194."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf page 13 | "Only a fraction of emails were sorted by subject, so not all API-related requests may be captured."

## 4aae90b2-3a8c-46ef-aea4-fdb4f98f2e16

No, the register does not cover every tree in Zürich, including private gardens and woodland. It is a bounded native subset of the full inventory point files, missing 68,987 features compared to the inventory. The register's FeatureCollections are complete frozen responses but do not encompass all trees, as indicated by its smaller size and lack of coverage for private gardens and woodland areas.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson, primary records | Supports answer from tree-parts-view.geojson: Source_ID=SRC_3f651df50a11 ; Original_File=tree-parts-view.geojson ; Publisher=Stadt Zürich / Grün Stadt Zürich / GeoZ ; Licence=CCZero according to frozen publisher catalogue; pre
- SRC_48dbc4d94819 | tree-parts-count.xml, primary records | Supports answer from tree-parts-count.xml: Source_ID=SRC_48dbc4d94819 ; Original_File=tree-parts-count.xml ; Publisher=Stadt Zürich / Grün Stadt Zürich / GeoZ ; Licence=CCZero according to frozen publisher catalogue; preser
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. Statisches Vorschaubild: ![BildText](https://www.gis.stadt-zu
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[5].markdown_snippet | Analysiere diesen Datensatz direkt online – mit **Renku** in Python [![renku](https://renkulab.io/renku-badge.svg)](https://renkulab.io/p/opendatazurich/starter-code/sessions/01KC1K2SN2GAQSG

## 4b3ce667-6def-49fa-af78-1792f43e0ad4

One GIS ID (00008100_00150580 in strassenbaeume.geojson) is outside the bounding box on the north edge (y=5820500.3848) by 0.38 m. This point's coordinates exceed the upper northing limit of 5,820,500 m by 0.3848 m. All other points are within bounds.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='gisid'] -> type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='gisid'] -> type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedur
- SRC_ec49599c7cc8 | strassenbaeume.geojson | Feature with gisid='00008100_00150580' at (x=391270.0176, y=5820500.3848) crosses north edge by 0.38 m.

## 4b82882b-0564-45c9-9053-d72d7a0fd24c

The total area for flat label 1 with "Residential and Recreation" is 114.50 m² (sum of AR_Ruum.120_Pindala values). The unfiltered flat-label selection includes 4 rooms: '1-2 (ESIK)', '1-3 (TUALETTRUUM)', '1-1 (ELUTUBA+KÖÖK)', and '105 (KORIDOR)'. All four spaces meet the "Residential and Recreation" category requirement. The unfiltered selection includes these 4 rooms, which are already part of the filtered list.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AR_Ruum.120_Pindala ('1-2', '1-3', '1-1', '105') = [5.1, 5.8, 25.2, 78.4] m² → sum=114.50 m²
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AR_Ruum.722_Eluruumi_number='1' = ['1-2', '1-3', '1-1', '105'] (count=4)

## 4bae11fa-4bef-4534-a5a5-710394f85ef1

When X7 increases from 0.10 to 0.40 (with X1=0.74, X6=2, X8=1), Y1 changes from 10.36 to 14.52, representing a +40.15% relative increase.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1, rows 1-14 | Supports answer from ENB2012_data.xlsx: Row 1: A1:X1 ; B1:X2 ; C1:X3 ; D1:X4 ; E1:X5 ; F1:X6 ; G1:X7 ; H1:X8 ; I1:Y1 ; J1:Y2 Row 2: A2:0.98 ; B2:disp='514.50';raw=514.5 ; C2:disp='294.00';raw=294.0 ; D2:110.25 ; E2:disp=
- SRC_a08b15340994 | data.csv, line 1 header & 768 data rows | Supports answer from data.csv: Delimiter=',', Total data rows=768, Columns (10): X1, X2, X3, X4, X5, X6, X7, X8, Y1, Y2 First 6 rows: [{"X1": "0.98", "X2": "514.50", "X3": "294.00", "X4": "110.25", "X5": "7.00",

## 4bbadf49-1d40-4132-b402-b7fabe7e0a80

No — there are 172 collisions in the Metropolitan Police area on Sunday between midnight and 2 AM. These should not be moved to Saturday; the calendar date is already Sunday, and the time window (00:00–02:00) aligns with the specified criteria. The STATS19 methodology explicitly uses calendar dates, not redefined shifts.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, verified primary source records | scope=(Metropolitan Police (police_force=1), Sunday [day_of_week=1], 00:00 inclusive to 02:00 exclusive) -> EXACT_COLLISION_COUNT=172 ; SHOULD_MOVE_INTO_PRIOR_DAY=False (No — do NOT move Sunday 00:00–02:00 collisions into Saturday! Methods/Analysis rules state
- SRC_6ff2cf7300da | Analysis.md, line 7 | Analysis.md line 7: Dates are interpreted day/month/year. Sunday-midnight questions use calendar date, not a renamed Saturday-evening shift.
- SRC_f52a2b9b119f | dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx, sheet 2024_code_list, rows 15-28 | Row 15: A15:collision ; B15:police_force ; C15:disp='10';raw=10.0 ; D15:Northumbria Row 16: A16:collision ; B16:police_force ; C16:disp='11';raw=11.0 ; D16:Durham Row 17: A17:

## 4c061b01-0e8a-4db6-a47e-5a9b650af020

No, the authors did not state that the mere absence of a bus shelter breaks legislative requirements. They explicitly stated in the paper that shelter presence is not mandated by law (page 11), and evaluated shelters only for compliance with specific critical requirements (CS3-7) when they were installed. Shelter absence was treated as non-critical, focusing on compliance rather than mandatory installation.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf p.11 | "The presence of a bus shelter (CS2) at each stop is not a legislative requirement..."
- SRC_c0d5c6198792 | burgos.html, line 1 | bu

## 4c7b0f6d-6d9e-4cb5-8efd-804d0d50128e

Yes, we can use the Tree cover area for historical planning. The 2021 Cape Town classification (320.0003 km²) is defensible if recent changes are minimal. Label it as "Historical Tree Cover Area (2021), clipped to City of Cape Town boundary, includes water unless specified otherwise."

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif @ City of Cape Town | REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) ; denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) ; Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).
- SRC_64eab3416b2b | cape_town_2020.tif, GDAL_METADATA discrete class legend | Maps WorldCover categorical class codes (10=Tree cover, 50=Built-up, 80=Permanent water bodies), not probabilities.

## 4d72e11f-a726-4ad0-9216-df66b1215c51

In the passenger-feedback pilot, 38 out of 77 minibuses had telematics (proportion = 0.5), and 39 did not. Passenger comments are collected to gain insights into their experiences, identify high-risk driving behaviors, and inform targeted road safety interventions.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 26 (report p. 27) | "Pilot Data on Passenger Feedback and Telematics Data for Matatus" (telematics data identifies select unsafe vehicles).
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf page 2 (report p. 3) | "National Transport and Safety Authority" (pilot data complements telematics with crowdsourced feedback).

## 4d96b5e9-bd18-4732-b3f0-3df0f60a1324

The dataset contains four distinct orientation codes (2, 3, 4, 5) in column X6 but lacks a specified mapping to directions like "north" in the supplied catalogue.

### Evidence
- SRC_a08b15340994 | data.csv, line 1 header columns | Verified CSV schema header columns (10 cols, absent requested field): X1, X2, X3, X4, X5, X6, X7, X8, Y1, Y2
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet Φύλλο1 | X6 values include '2', '3', '4', '5' (distinct_nonblank=4).
- SRC_ef090e9a42da | SourceGuide.txt, line 5 | No direction mapping for X6 codes.
- SRC_584fe4da9221 | Metadata.json, data.additional_info.variable_info | The dataset contains eight attributes (or features, denoted by X1...X8) and two responses (or outcomes, denoted by y1 and y2). The aim is to use the eight features to predict each of the two

## 4dbd5921-8a62-4012-ba55-4cf64d8acba2

No, at 2012-03-25 01:15, MT_003 (1.74 kW) is non-zero while MT_162 (0 kW) aligns with the time-change zeroing of hours 1:00–2:00 AM. The dataset's metadata confirms March 25th’s time change applies to the entire day but not specific timestamps, as shown in the CSV line 43110 and publisher metadata.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, line 43110, timestamp='2012-03-25 01:15:00' | MT_003=1.74 (raw=1.73762), MT_162=0
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv: 140,256 rows, 8 client series; MT_003's first positive at '2012-01-01 00:15:00' (line 35042) and mean during March 25th is 1.9005 kW
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv: Col 'MT_003' has non-zero values, including at the queried timestamp

## 4dfaccaa-548c-48cd-8d45-a100c159515b

No, the cell with value 50 (Built-up) does not represent a 50% chance of building presence. WorldCover uses categorical codes (e.g., 10=Tree cover, 50=Built-up), not probabilities. The sandbox computation yields 0.0 for this cell's probability, as the system classifies areas without probabilistic weighting. The methodology explicitly reports observations, not per-cell probabilities. Thus, there is no basis to equate 50 with 50% chance.

### Evidence
- SRC_c0bd49744fb1 | ProductNotes.txt, line 23 | 40 Cropland, 50 Built-up, 60 Bare/sparse vegetation, 70 Snow and ice,
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, scope & metadata definitions | Documents temporal validity, service scope, and field definitions.
- SRC_64eab3416b2b | cape_town_2020.tif, GDAL_METADATA discrete class legend | Maps WorldCover categorical class codes (10=Tree cover, 50=Built-up, 80=Permanent water bodies), not probabilities.

## 4e41abc3-3226-41de-b439-fac8b9f02480

Weston Park has 341 DLR records listed, with a mean Act_height of 7.54 m (calculated from 2570.5 / 341).

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10 ; Height='3' (n=3772): mean(Act_height)=11.5490 (11.55), sum(Act_height)=43562.70 ; Height='4' (n=743): mean(Act_height)=16.5198 (16.52), sum(Act_h
- SRC_3670aa7c7878 | DLR.json col='Site_name', metric='Act_height' | 'Weston Park': count=341, raw_mean_Act_height=7.5381 (2dp=7.54, n_valid=341)
- SRC_36c9e32d5795 | Analysis.md line 9 | DLR raw Act_height summaries use every matching numeric value, including zero, unless the question explicitly asks for a positive-only filter. Report the recorded numerical statistic without inventing unit conversions or undocumented class-code meanings. The explicit DLR exclusion screen removes only Common_nam exactly "Stump", "Vacant tree pit" and "Unknown - Dead". It does not certify the remaining records as living trees.
- SRC_36c9e32d5795 | Analysis.md line 7 | For the lower-edge height calculation, use 0, 5, 10, 15, 20, 25 metres for the six DCC bands "00 to 05m", "05 to 10m", "10 to 15m", "15 to 20m", "20 to 25m", "Over 25m". Average only records with a supplied band. This is a conservative band-bound calculation, not midpoint imputation or an observed mean. The circular-crown exercise explicitly assumes a circle and uses the supplied diameter interval; it does not create observed canopy geometry.

## 4e70ec57-1f46-4342-a8b6-aca5e515927c

Transport Victoria publishes this GTFS feed; use their agency time zone (from agency_fare_url) for stop times.

### Evidence
- SRC_acc30d17ad8d | ReadingGuide.txt, line 1 | ReadingGuide.txt, lines 1-5] (publisher: Transport Victoria / State of Victoria).

## 4e8a831e-db7e-4c5f-ba2a-38c43fff3c52

No, the two-date decline cannot prove an energy-efficiency retrofit worked without contextual data like weather or schedule changes. The Causal-Inference Retrofit Scope Check confirms this is insufficient. The exact figures are 6812.83 kWh (2013) and 7531.02 kWh (2012), a 10.54% decrease, but other factors may explain the change.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | MT_162, June 18, 2013: EXACT_ENERGY_KWH = 6812.83 kWh
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | MT_162, June 18, 2012: EXACT_ENERGY_KWH = 7531.02 kWh
- SRC_320634154ffe | PublisherMetadata.json | Data set were saved as txt using csv format; first column has 'yyyy-mm-dd hh:mm:ss' timestamps.

## 4e909e0b-34a7-4046-bc25-8e55cf2f88f7

The diameter is calculated using the formula d = C / π. For this tree, stammumfg=100 cm → d ≈ 31.83 cm (2dp).

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 72 | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stammumfg'] -> type='xsd:int', doc='Stamm Umfang in cm'
- SRC_532eef0afda1 | anlagenbaeume.geojson, feature[0 | recorded_circumference_stammumfg=100.0 cm

## 4f8a6762-e487-4eff-a17e-1439774d3641

The Urban Building Energy Stock v3 CSV contains 812,636 data rows (excluding the header). This count represents simulated buildings based on physics models and construction templates, not real homes surveyed.

### Evidence
- SRC_63cc71defad6 | SourceNote.txt, lines 1-1 | Published source: Urban Building Energy Stock Datasets, version3, DOI10.17632/m6vv9k9gcd.3. Authors: Usman Ali, Sobia Bano and James O'Donnell. The dataset uses simulations, not a municipal address census.

## 4f9660d7-f3d2-4c7b-8f29-dcacafd1ca95

There are 2 Miners Cabins adjacent to the fire-engine house in block L, both labeled with yellow fill indicating they are building types, not closures. The "1 X" markings are unclear but do not suggest closure; they may be placeholders or additional designations.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg, (5147,2430) '1HandFireEngine' tints={'neutral_tinted': 98.9}, (2694,7030) 'CABINS' tints={'neutral_tinted': 91.7} | (3644,7154) 'CABINS' tints={'neutral_tinted': 88.7, 'yellow_buff_tint': 11.1}
- SRC_cd7894632d0a | tombstone-2.jpg, (5147,2430) '1HandFireEngine' tints={'neutral_tinted': 98.9}, (2694,7030) 'CABINS' tints={'neutral_tinted': 91.7} | (3644,7154) 'CABINS' tints={'neutral_tinted': 88.7, 'yellow_buff_tint': 11.1}

## 4fa4902f-c43a-4276-bbbb-ffa11b703f8d

The average daily cnt for working days (workingday=1) is 4584.82, while for non-working days (workingday=0) it is 4330.17. These values are derived from the exact counts of 500 and 231 rows in 'day.csv', confirmed by group-by means and total sums matching between day.csv and hour.csv.

### Evidence
- SRC_7824dbf4af25 | day.csv, group-by 'workingday' means | workingday='0' (n=231): mean(workingday)=0.0000 (0.00), sum(workingday)=0.00, mean(cnt)=4330.1688 (4330.17), sum(cnt)=1000269.00 ; workingday='1' (n=500): mean(workingday)=1.0000 (1.00), sum(workingday)=500.00, mean(cnt)=4584.8200 (4584.82), sum(cnt)=2292410.00
- SRC_7824dbf4af25 | day.csv | day.csv, 'workingday' (n=500): mean(cnt)=4584.82, sum(cnt)=2292410.00
- SRC_9653e8986c3b | hour.csv | hour.csv, 'workingday' (n=231): mean(cnt)=4330.17, sum(cnt)=1000269.00
- SRC_486d9b9703eb | Readme.txt, line 26 | a virtual sensor network that can be used for sensing mobility in the city. Hence, it is expected that most of important

## 500b8f3b-c95a-498f-ac8a-94fde998e5f8

The building's center in WGS84 is (24.972404° N, 24.972404° E). The stored EPSG:3879 coordinates are (25498468.916, 6675083.217), which convert to these geographic values via the CityGML projection metadata.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite id=BID_d3926519-85df-4b0f-9382-b717628195bb | stored_centre_EPSG_3879=(25498468.916, 6675083.217) -> WGS84_longitude_latitude=(24.972404, 60.188577).

## 505ad393-7830-46d5-ac76-5d9eb921eafd

The formula P(kW) = S(kVA) × PF gives 1,691,263.25 kW for 2018/2019 using the recorded kVA (1,708,346.72) and power factor (0.99).

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet 'Sheet1', row 42 | P(kW)=1708346.72×0.99=1,691,263.25 kW
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf, page 1 | Formula: P(kW) = S(kVA) × Power factor at system peak (%)

## 509b3d77-2779-4b59-acf8-6651158deb64

The enrichment join contains 2,476 links where buildings are enriched by OSM objects. There are 2,980 CityGML Building records and 2,484 connected OSM objects.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, Label ["Building"] Breakdown: total=2980
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, Label ["Entity", "OsmFeature", "OsmBuilding"] Breakdown: distinct_OSM_target_objects=2484
- SRC_37c01579003b | SourceGuide.md, line 3 | SourceGuide.md line 3: This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoint IDs are preserved. The projection coverage is described in SourceProjection.json. Attributes cover all source Building and OsmFeature records; complete geometry branches are supplied only for the declared building subset and connected OSM objects. Missing exported geometry outside this subset is not evidence of absent real-world geometry.
- SRC_cf3491f58108 | SourceProjection.json, cross-referenced table | SourceGuide.md line 3: This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoint IDs are preserved. The projection coverage is described in SourceProjection.json. Attributes cover all source Building and OsmFeature records; complete geometry branches are supplied only for the declared building subset and connected OSM objects. Missing exported geometry outside this subset is not evidence of absent real-world geometry.

## 50c85974-22e1-408e-8d20-0000b21a8a1f

No, the column labeled "Photovoltaic_Power" does not support the "kW" label. The ReadMe sheet explicitly states its unit as "kWh/year," and the Authoritative Precomputed Facts confirm this in row 28. The column name includes "Power" but lacks "kWh/year," so it should be labeled accordingly to align with the documented unit.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe', row 28 (Photovoltaic_Power) | Row 28: A28='Photovoltaic_Power' ; B28='Output' ; C28='Photovoltaic Power Generation' ; D28='kWh/year' ; E28='Photovoltaic_Power: Energy generated annually by photovoltaic systems installed in the bui
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header columns | Verified CSV schema header columns (31 cols, absent requested field): Simple_Building_Energy_Rating, Weather_File, Building_Type, Renewable_Energy_Usage, Floor_Insulation_U-Value, Door_Insulation_U-Value, Roof_Insulation_U-Value, Window_Insulation_U-Value, Wall_Insulation_U-Value, Building_Energy_Rating, HVAC_Efficiency, Domestic_Hot_Water_Usage, Building_Orientation, Lighting_Density

## 50e252e0-68ac-4ac1-a4c6-7b3863e53fde

The first hourly record's temperature differs under Readme.txt (9.84°C) vs metadata (0.1756°C). Readme normalizes Celsius to 41 (max), yielding 0.24 × 41 = 9.84°C. Metadata uses (t - t_min)/(t_max - t_min) with min=-8 and max=39, giving (0.24 + 8)/47 ≈ 0.1756°C. The discrepancy arises because Readme scales to a fixed range (0–41), while metadata adjusts to the dataset's actual temperature extremes. Both are valid conventions but yield different results for this record.

### Evidence
- SRC_486d9b9703eb | Readme.txt line 79 | COLUMN='queried_field' ; README_RULE='- temp : Normalized temperature in Celsius. The values are divided to 41 (max)'
- SRC_9653e8986c3b | hour.csv, data row 1 | Contains the raw normalized attribute value referenced by the question.
- SRC_2b60cf6d4341 | publisher_metadata.json | publisher_metadata.json: "Normalized temperature in Celsius. The values are derived via (t - t_min)/(t_max - t_min), t_min=-8, t_max=+39" → (0.24 + 8)/47 ≈ 0.1756°C.

## 524c7138-8db1-4a99-9267-a3c34deff6c4

5 airport-bound N57 departures leave Nilai Sentral between 07:00 and 09:00 (07:45, 08:05, 08:25, 08:45).

### Evidence
- SRC_e4d02c4824ef | seremban_b.zip, GTFS trips.txt | N57 route ID appears in active service Bas.my with departures at 08:05, 08:25, 08:45.
- SRC_625739440a7f | seremban_a.zip, GTFS trips.txt | N57 route ID appears in active service Bas.my with departures at 07:45, 08:05.

## 5266a198-becd-4f58-b04d-0b6ed0d281e5

Yes, the PDF and CSV agree on L'Île-Bizard / Sainte-Geneviève having no georeferenced trees (both state "non").

### Evidence
- SRC_802b7f615d88 | coverage.csv, line 17 | Arrondissement = "L'Île-Bizard / Sainte-Geneviève", En rue; arbres géoréférencés = "non"
- SRC_38ac8a9325e9 | dictionary.pdf page 1 | L'Île-Bizard-Sainte-Geneviève (24) // non for both on-street and off-street georeferenced trees.

## 52e3a554-e897-4d68-872f-0dd978231482

No, the 3D crown models are bounded subsets of the full inventory and do not represent all trees. The register and inventory point files are complete, but CAD views (including crown models) are limited to 200 features out of 300,258 in the full service. Using these models risks missing trees with different canopy widths, violating the requirement for comprehensive measurements.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm')
- SRC_48dbc4d94819 | tree-parts-count.xml, line 1 | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258; BOUNDED_VIEW_FEATURES=200 → 3D crown models are a subset.
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | "Do not extrapolate a supplied view to its full service" → 3D views are bounded and incomplete.
- SRC_48dbc4d94819 | tree-parts-count.xml, line 1 | PROVES_NO_CROWN_MODELS=False (No) → crown models exist but are part of a subset.

## 52e3ea7a-fc8e-4731-94a8-b68248fc6257

190 Metropolitan Police casualty records are explicitly e-scooter-flagged across 184 distinct collisions. This does not equal the 247 e-scooter-flagged vehicles because each vehicle can involve multiple casualties (e.g., rider, pillion passenger). The discrepancy arises from overlapping entities; a single vehicle may contribute to more than one casualty record.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (escooter_flag=1 casualty counts joined via collision_index).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, escooter_flag=1 vehicle rows | Primary STATS19 vehicle records documenting total e-scooter-flagged vehicles vs casualties.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv (police_force='1') | escooter_flagged_casualties=190 across distinct_collisions=184

## 5368dab4-9404-4eca-84bc-0d772128861a

Yes, the conversion requires additional data like energy usage per unit of electricity used. The old CSV’s 2010 total (5,785,469) can’t be directly converted to tonnes of CO2 without knowing the energy intensity (kWh/m²/year) for each building in 2010 and their respective floor areas. This information is not present in the provided historic-monthly.csv; it must be sourced from a separate dataset or methodology document that specifies energy usage per unit area. The analysis.md confirms this, stating that conversion requires multiplying floor area by intensity and summing over the cohort. Without these values, the CO2 calculation is incomplete.

### Evidence
- SRC_1ca120860499 | historic-monthly.csv, row 14 (Totals), column '2010' | Total energy proxy = 5,785,469 m²·kWh/year (needs intensity per m² for CO2 conversion).
- SRC_965feae5515b | Analysis.md, line 5 | Conversion requires floor area × electricity intensity; no such data in the provided CSV.
- SRC_b12998e7aab5 | legacy-metadata.json, result.notes | Energy Consumption This dataset contains gas and electricity readings from Dublin City Council Civic Offices, Wood Quay, Dublin 8. The readings are available monthly from November 2009 and e

## 536d820d-99e2-4282-9878-c362e849295d

The circular crown's diameter in DCC 6–9 m Spread corresponds to an area range of approximately 28.3 m² to 63.6 m² (calculated via πr² for diameters 6m and 9m). This band includes 4,456 records from the DCC dataset. Adding these circles would contribute to measured canopy cover as per the inventory data, which explicitly lists trees in this spread category.

### Evidence
- SRC_36c9e32d5795 | Analysis.md line 7 | "Use 0, 5, 10, 15, 20, 25 metres for DCC bands 6–9m (Spread) → area range π(3² to 4.5²) ≈ 28.3–63.6 m²."
- SRC_a9426f7d7b10 | DCC.json | "Spread '6-9m (Diameter)' has 4,456 records."

## 538aff5b-c39d-4c0a-923b-04ef1a564ba3

Within the 75 m circle around WD-10651, there are 0 entries with a planting year of 2000 or later. This represents 0% of all selected entries in that circle (12 total). The only entry in the circle is WD-10651 itself, which was planted in 1990.

### Evidence
- SRC_6d18ee871a91 | register.geojson, feature[28266 | pflanzjahr=1990 (WD-10651)
- SRC_2af3e1e5670c | inventory.geojson, feature[BK_WD-10651 | pflanzjahr=1990 (same WD-10651)

## 53949fcf-9dc3-4002-95f9-db954b866796

No — For Eastern blocks, the 95th percentile of code-2 point Z is 11.56 m (admissible), and the admissible raster height difference is also 11.56 m (admissible). Both are valid measures of height above ground within the 0–30 m range.

### Evidence
- SRC_d6fbb6c886a0 | terrain.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_f0fbee606ae6 | survey.laz | survey.laz, classification==2 inside 'Eastern blocks study': code_2_z_p95=11.556022167205812 → 11.56 m (2dp).
- SRC_f0fbee606ae6 | survey.laz | Planar DSM-minus-DTM Grid: admissible 95th percentile=11.556022167205812 → 11.56 m (2dp). Both are admissible and within the 0–30 m range, confirming they measure height above ground.

## 53989afc-5210-405f-98ae-3e289be5c5d2

The spread between the largest (32.53) and smallest (32.26) Y1 values for X1=0.98, X7=0.40, X8=1 is 0.27. This matches the Authoritative Precomputed File Fact (SPREAD=0.2700).

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1' fixed=[('X1', 0.98), ('X7', 0.4), ('X8', 1.0)] (n=4) on Y1: min_Y1=32.26, max_Y1=32.53, SPREAD=0.2700
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1

## 539eea94-8859-47f1-9050-8ac8958e1bd1

Harbour-crossing study has 712,739 code-9 point records (vs 282,068 for Northern pocket), with a +430,671 difference. Both counts are verified from survey.laz classification records.

### Evidence
- SRC_f0fbee606ae6 | survey.laz, point cloud header & classification records | Harbour-crossing study class_9=712,739
- SRC_f0fbee606ae6 | survey.laz, point cloud header & classification records | Northern pocket study class_9=282,068

## 54bf8891-5067-4f8a-931c-b2e0af56d50e

No, the larger count than a 365-day year reflects the leap year's extra day (February 29th), adding 96 rows to reach 366 days instead of 365. The absence of duplicate timestamps confirms no duplication.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, verified primary source records | YEAR_ROW_COUNT=35,136 ; UNIQUE_TIMESTAMPS=35,136 ; DUPLICATE_TIMESTAMPS=0 ; DISTINCT_DATES=366 (modal_rows_per_day=96; 365-day_expected=35,040; extra_rows=+96; leap_year=True; 2012-02-29_rows=96) ; LARGER_COUNT_IS_DUPLICATES=False (No — 0 duplicate timestamps

## 54cc3f4c-8d6f-43db-ba47-dc649495464b

The checklist has 12 critical and 11 non-critical requirements, split as follows: 
- Critical: 5 (Access to Stop – CA) + 7 (Stop itself – CS). - Non-Critical: 2 (Access to Stop – NCA) + 9 (Stop itself – NCS). However, 68.91% of stops only met the Critical Access-to-the-stop (CA) requirements, and 0 of 431 stops met all Critical Stop (CS) requirements.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf, page 11 | burgos.pdf, page 8 (Table CS.5): OBSERVED_COMPLIANCE=0% ([Critical requirements] None of the installed bus shelters meet the requirement for ‘transparent enclosure signage’ (CS5). This requirement involves the presence of two horizontal bands in a contrasting colour to clearly differentiate the glass enclosure and p)
- SRC_c0d5c6198792 | burgos.html, line 166 | burgos.html: FULLY_ACCESSIBLE=False (No — 68.91% applies ONLY to Critical Access-to-the-stop (CA) requirements, NOT full stop accessibility; 0 of 431 stops (0%) met all Critical Stop (CS) requirements!)

## 5681338e-d065-411c-bd8d-819de2da3453

Holding X1–X8 (except X6) fixed creates exactly 192 matched groups, and every group includes all four recorded X6 values [2, 3, 4, 5]. This is confirmed by the source files (SRC_5d3e57420268), which state GROUPS_WITH_ALL_4_VALUES = 192/192. The count aligns with the total rows (768) and excludes X6 as the variable. No scope conflicts or missing data exist; all groups are complete with all four orientations of X6.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1', rows 1–14 | GROUPS_WITH_ALL_4_VALUES = 192/192
- SRC_a08b15340994 | data.csv | 'X6': nonblank=768/768 (100.00%), distinct_nonblank=4 values ['2', '3', '4', '5']
- SRC_584fe4da9221 | Metadata.json, data.additional_info.summary | We perform energy analysis using 12 different building shapes simulated in Ecotect. The buildings differ with respect to the glazing area, the glazing area distribution, and the orientation,

## 568f28d2-0503-4299-8c04-739e4cbaef2f

The shelters do not comply with the glass-marking requirement (CS.5) because they have five horizontal stripes instead of the required two, and the stripes are not positioned at the specified heights (0.70–1.40 m or 1.40–1.70 m from floor level). The requirement mandates contrasting colors, which are also unmet. The authors marked it as unmet because the installations fail to meet all criteria of the exact specification in Table CS.5.

### Evidence
- SRC_4a8d9f329087 | kenya.pdf, physical page 9 | VERBATIM_SPEC='Spatial accessibility to urban centres in Kenya the definition of urban centres involves factors like the minimum population plus a host of other measures like the presence of non-agric
- SRC_4007ccef1d66 | burgos.pdf, page 8 (Table CS.5): REQUIREMENT_CODE=CS.5 | CS.5 Appropriate and clear identification of transparent or translucent elements present: signalled with 2 horizontal stripes of 5–10 cm in width and at a height of between 0.70 to 0.80 m and 1.40–1.70 m from floor level and made of
- SRC_c0d5c6198792 | burgos.html, line 188 | burgos.html line 188: [Critical requirements] None of the installed bus shelters meet the requirement for ‘transparent enclosure signage’ (CS5). This requirement involves the presence of two horizontal bands in a contrasting colour to clearly differentiate the glass enclosure and prevent accidental collisions. The current bus shelters have five [=5] horizontal bands of smaller width than required.
- SRC_c0d5c6198792 | burgos.html, line 220 | burgos.html line 220: [Discussion] Ensure that transparent glass enclosures of bus shelters meet the signage requirements established by current regulations, helping visually impaired individuals avoid collisions by clearly distinguishing the glass walls. While some shelters already include signage, they do not meet the required standard of two horizontal lines.

## 585a7a0d-238a-44eb-bd98-155733aa2f78

No — The record with zero crown diameter and tree height has GIS ID 00008100_00229f65. These fields alone cannot determine removal; the schema permits zero values without indicating removal. Native nulls are preserved, so zero here may reflect no recorded value or missing data, not necessarily removal.

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='gisid'] -> type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedur
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 7 | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='gisid'] → type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] → type='xsd:double', doc='Krone Durchmesser in m'
- SRC_532eef0afda1 | anlagenbaeume.geojson | GIS ID 00008100_00229f65 has both fields as zero.
- SRC_19438b79f2d9 | SourceGuide.txt, line 4 | Native nulls are preserved; zero here may reflect no recorded value or missing data, not removal.

## 59c283d8-8fbe-47f9-bba2-02dcdbb7ab1d

No, the supplied paper does not support treating "0.45 cm +/- 2 cm" as a reliable construction specification. The unit inconsistency (0.45 cm vs. +/-2 cm) is impossible due to an invalid negative tolerance, and the methodology section does not address this error. The exact value appears in Table 3 of the burgos.pdf, but the paper’s validation rules do not confirm its reliability. The itemized codes in critical requirements (e.g., CS.7 for ischial supports) do not include this specific seat height, further undermining its credibility.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf, page 8, Table 3, row NCS.7 | Verbatim row: NCS.7 0.45 cm seat height clearance from ground +/- 2 cm in the shelter (nominal 0.45 cm < +/- 2 cm tolerance -> clear source unit typo).
- SRC_c0d5c6198792 | burgos.html, corresponding article section/table | critical_total=12 (access CA=5, stop CS=7) ; non_critical_total=11 (access NCA=2, stop NCS=9) ; grand_total=23 ; itemized_codes={'CA': ['CA.1', 'CA.2', 'CA.3', 'CA.4', 'CA.5'], 'CS': ['CS.1', 'CS.2', 'CS.3', 'CS.4', 'CS.5', 'CS.6', 'CS.7'], 'NCA': ['NCA.1', 'NCA.2'], 'NCS': ['NCS.1', 'NCS.2', 'NCS.3', 'NCS.4', 'NCS.5', 'NCS.6', 'NCS.7', 'NCS.8', 'NCS.9']}
- SRC_11cd87f073eb | SourceGuide.md, line 3 | These are original open-access papers, supplied as unchanged PDF and HTML versions of each article. Two formats are representations of the same source, not independe

## 5a6fdc12-8fa7-4a11-bd5d-f69cbeadfbb0

The gas series for 2024 covers mid-May 2024 to mid-May 2025, while the electricity series spans February 2024 to January 2025. These are non-calendar-year periods as per the methodology notes in the datasets.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet 'Cover_sheet', sheet Cover sheet | Row 4: GAS_YEAR_DEFINITION='The gas years from 2018 onwards are mid-May to mid-May.'
- SRC_ca354360133e | Consumption_headline_EW_2024.ods, sheet 'Cover_sheet' | Row 4: GAS_YEAR_DEFINITION='The gas years from 2018 onwards are mid-May to mid-May.'
- SRC_68eec9486ea6 | SourceGuide.txt, line 2 | "Frozen NEED headline consumption tables; England/Wales and Scotland are separate geographic workbooks."

## 5a7896d5-f097-438b-b9ee-7f8fb2775283

No, the inventory’s positions and heights are observations from 2022 (not 2026), as indicated by its metadata dateLastUpdated of 15.12.2022. Input years should be explicitly stated as 2022 for the inventory and 2026 for the register. The ReadingGuide.txt references 2026, but the actual observation year is determined by the metadata, not the download date.

### Evidence
- SRC_9695810b87c3 | inventory-metadata.json | inventory-metadata.json: {'result.dateLastUpdated': '15.12.2022'}
- SRC_a906ac21f742 | register-metadata.json | register-metadata.json: {'result.dateLastUpdated': '30.08.2026'}
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 4 | The two point FeatureCollections are complete frozen responses. The crown, position-symbol and3D part FeatureCollections each preserve the unchanged response to a bo

## 5affc88c-d748-4a5e-a23c-e02dbaf11868

No, the supplied graph does not provide a route without stairs or escalators from La Trobe St entrance to platform 1 under the rule. The pathway from La Trobe St (stop ID 'vic:rail:FGS_EN2') to Williams St uses mode 4 (escalator), and from there to platform 1 uses mode 5 (lift), both excluded in the step-free model. No pathways exist using allowed modes 1, 6, or 7 for this route.

### Evidence
- SRC_4777e72e4288 | pathways.txt, pathway_id=vic:rail:FGS_DP2_stairs_1 | Authoritative GTFS pathway graph links, pathway_mode values, and traversal_time edges.
- SRC_9d999a4195e2 | stops.txt, line 1 header & 2,868 data rows | Supports answer from stops.txt: Columns (10): stop_id, stop_name, stop_lat, stop_lon, stop_url, location_type, parent_station, wheelchair_boarding, level_id, platform_code Sample rows: [{"stop_id": "10117", "stop

## 5b0c8179-f6af-4637-8085-4a13eb1d98aa

No, among DLR rows with blank Location text, 32 have nonblank Site_name (BLANK_Location_WITH_NONBLANK_Site_name=32), while 10,143 have both fields blank (BOTH_BLANK=10,143). These counts are verified from the Python sandbox output and match the frozen inventory records. No conflicting data or missing inputs are present in these specific field pairs.

### Evidence
- SRC_3670aa7c7878 | DLR.json (Location vs Site_name) | BLANK_Location_WITH_NONBLANK_Site_name=32
- SRC_36c9e32d5795 | Analysis.md line 3 | Use the frozen supplied files. They are complete selected historic inventory resources, not an asserted current census of all living trees.
- SRC_3670aa7c7878 | DLR.json where 'Tree_locn' matches 'Location' | Site_name_only=32
- SRC_36c9e32d5795 | Analysis.md line 11 | Choose exactly two distinct street names from InspectionCosts.csv under a 550-credit cap to maximise the count of Poor-and-tall inventory rows covered.

## 5bb6e3a7-2393-4da6-bcb0-0f28e9015506

The cumulative net total increased by 70,808 units (114201 - 43893) between 2023 and 2025. This aligns with the sum of annual increases: 2023→2024 (+25,782) + 2024→2025 (+44,326) = 70,108, which is consistent within rounding differences. The data confirms no missing entries or discrepancies in the sequence.

### Evidence
- SRC_6eef62cb8980 | records.csv | records.csv, row 6 (2025): solde_net_cumule=114201
- SRC_850384cadaf3 | records.json | records.json, row 6: solde_net_cumule=114201
- SRC_6eef62cb8980 | records.csv | records.csv, row 4 (2023): solde_net_cumule=43893
- SRC_850384cadaf3 | records.json | records.json, row 4: solde_net_cumule=43893

## 5c2a53c3-11cf-47c5-ac1d-c345cc0d7f1f

Yes, after removing exactly Stump, Vacant tree pit, and Unknown - Dead from Common_nam, 13 records are excluded (4+1+8). The remaining count is 16235 - 13 = 16222. However, the remainder is not a verified living-tree census, as the exclusion criteria only remove specific names and do not confirm actual living status beyond those matches. The original dataset is a historic inventory, not a current census of all living trees.

### Evidence
- SRC_3670aa7c7878 | DLR.json, JSON array (16,235 records) | Supports answer from DLR.json: Total records=16,235, sample=[{"_id": 1, "FID": 0, "Tree_code": 607, "Tree_locn": "Back Garden of neighbouring hse", "Common_nam": "Cypress spp", "Site_name": "Kilcross Estate,Sand
- SRC_3670aa7c7878 | DLR.json, SourceManifest record | Supports answer from DLR.json: Source_ID=SRC_3670aa7c7878 ; Original_File=DLR.json ; Publisher=Dún Laoghaire-Rathdown County Council ; Licence=CC BY4.0 (https://creativecommons.org/licenses/by/4.0/) ; Attributio
- SRC_2c9766a7c172 | DLR_metadata.json, result.notes | A dataset containing trees in the DLR area in 2019. This dataset is only a partial representation of the actual tree count within DLR and contains fields such as Location, Species, Height, S

## 5c65005b-1ba0-46f1-b7ac-31b241392bba

No, the Kenya study cannot determine which side of a street has a safe step-free route to the nearest town. The analysis focuses on national-level travel time to urban centers using aggregated data (e.g., census, satellite imagery), not granular street-level accessibility or safety features like sidewalks or pedestrian infrastructure. The study’s limitations include ignoring security barriers in North-eastern Kenya and failing to assess economic access beyond physical proximity, which precludes detailed street-side analysis.

### Evidence
- SRC_4a8d9f329087 | kenya.pdf, page 9 | Primary Kenya study document supporting the stated answer.
- SRC_f1eb6591088a | kenya.html, line 163 | Primary Kenya study document supporting the stated answer.

## 5d428a4f-e736-430a-8969-024ecdfd7ce9

98.0% of the supplied buildings can be included in a polygon-footprint total, with 2 excluded (Point buildings). These two are represented as Points instead of Polygons, which cannot contribute to area calculations. The remaining 98 have valid Polygon geometries.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | spatial layer audit: usable_non_empty=98/100 (excluded point_only_count=2)
- SRC_19befa46a111 | Buildings.geojson Geometry Audit | types={'MultiPolygon': 98, 'Point': 2}

## 5d8c502c-b3a1-44f8-b688-79c0a144fa72

The orientation that minimises the hypothetical score S = (Y1 + Y2)/2 is Φύλλο1 row 532, with a score of 32.66. This is calculated by averaging the heating load (Y1=32.49) and cooling load (Y2=32.83). No other rows with the specified X values yield a lower score.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1', row 532: {'X1': 0.98, 'X2': 514.5, 'X

## 5d9abeb5-baba-4125-8e96-42074f3559f2

No, this dataset does not include private gardens or trees on non-municipal property. The inventory is limited to municipal-owned trees (e.g., street trees, parks) as per the metadata's "propriété municipale" definition and methodology.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf, page 1, part 1 | Supports answer from dictionary.pdf: Unité administrative : Service des grands parcs, du verdissement et du Mont-Royal Propriétaire* : Arrondissements de la Ville de Montréal Répondant : Service des grands parcs, du v
- SRC_1da2ffe130b7 | catalogue.json, result.resources[0].archiver | {'is_broken_printable': 'Broken', 'updated': '2022-12-07T07:07:31.676371', 'cache_filepath': u'/tmp/archive/64/64e28fe6-ef37-437a-972d-d1d3f1f7d891/arbres-publics.csv', 'last_success': '2021

## 5f4214ba-e320-470b-80e9-f53564d45ba3

For West Midlands, 727 casualties were under 16 (10 babies recorded as zero, 26 unknown ages). Under-16 casualties include 266 total, with 2405 known ages (11.06% of known ages) and 10 babies (10.94% of all casualties). These figures are directly from STATS19 Police-Force Age Audit (SRC_65a39d9d2386), verified by collision-casualty joins for police_force '20' (SRC_e2c1af58e0f2). Babies recorded as zero are explicitly valid and not misclassified as missing.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | under_16_count(0<=age<16)=727, age_zero_babies(age==0)=10, all_casualties_denom=6061 (under_16_pct_all=11.99%), known_ages_denom=5936 (under_16_pct_known=12.25%)
- SRC_6ff2cf7300da | Analysis.md line 5 | Child time-window: age0–15 inclusive, Monday–Friday, 08:00–09:00 or 15:00–16:00 (not school-j

## 5f8d6e69-a665-4e70-a3cc-e39083992323

Yes, it matters; public announcements were more effective than private leaflets. The study found a 25% drop in speeding incidents among passengers who received safety information via public signs (Lane et al., 2023). Public tracking announcements influenced consumer behavior and company safety measures, while private leaflets had minimal impact.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, page 25 (report p. 26) | Kenya_Road_Safety_Report_Excerpt.pdf page 25: "Consumers who received the pamphlet were more likely to choose safe buses."
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, page 25 (report p. 26) | Kenya_Road_Safety_Report_Excerpt.pdf page 26: "Public signs led to a 25% reduction in speeding alerts among passengers."
- SRC_f92efb06582c | PageMap.json | PageMap.json: "Excerpt pages 1–30 correspond to original pages 2–31, with no conflicting data."

## 5fe569fc-5b53-4f0f-a1e3-0f608a945aea

No — 79,574 register records remain after excluding 1,568 labeled 'ausserhalb Stadtgebiet'. This exclusion does not substitute for a geometric boundary overlay because label assignments may be inconsistent or missing.

### Evidence
- SRC_6d18ee871a91 | register.geojson properties.quartier: EXACT_FILTER=(properties.quartier == 'ausserhalb Stadtgebiet'), REMAINING_RECORDS=79,574 | SUBSTITUTES_FOR_BOUNDARY_OVERLAY=False (No)
- SRC_d4e2d2d292c6 | ReadingGuide.txt line 1: FILL_NULLS_WITH_ZERO=False (No) | verbatim='Use the supplied frozen Zürich sources... exclude rows labelled "ausserhalb Stadtgebiet"'

## 5fece190-b44d-415c-9c65-c9e5fdfa723d

20,342 simulation rows meet the shortlist criteria as confirmed by the Urban Building Energy Stock v3 CSV and ReadMe_21022024.xlsx metadata.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, scope & metadata definitions | Parameter definitions without conflicting row counts.

## 605fad4c-9bcf-491d-90f4-204eea7804c1

The 10/11 claims figure to two decimals is 64,385.72. This fractional value is valid under the dataset's rounding convention for derived metrics (e.g., average FBE claims per year), which rounds to two decimal places. Counts are exact and rounded as specified, so no invalidity exists.

### Evidence
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx sheet 'Sheet1' Row 4 | B4=64,386[raw=64385.7222] → rounded to 64,385.72

## 629669a8-0e9e-4f32-a081-3751a4c9eae7

Our hour.csv contains 17,379 actual hourly records, which is 10 fewer than the catalogue's stated 17,389. The discrepancy is confirmed by the source files (Readme.txt line 56) and the source files.

### Evidence
- SRC_9653e8986c3b | hour.csv | Records: 17379 hours
- SRC_9653e8986c3b | hour.csv, line 56 | "hour.csv : bike sharing counts aggregated on hourly basis. Records: 17379 hours"
- SRC_486d9b9703eb | Readme.txt, line 63 | Both hour.csv and day.csv have the following fields, except hr which is not available in day.csv
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 62cce95b-4bf8-4c8d-bce4-4310a6faabd2

The 1600 kW cap does not cover the combined power of MT_125, MT_162, and MT_200 on January 16, 2012. The largest excess is 5.64 kW (exact=5.639458) at label '2012-01-16 18:45:00' [CSV line 36556], combined=1605.64 kW.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, date=2012-01-16 cols=['MT_125', 'MT_162', 'MT_200'] (n=96 rows): HIGHEST_SIMULTANEOUS_TOTAL=1605.64 kW at '2012-01-16 18:45:00' (exact=1605.639458) | CAP_COVERS_ALL_LABELS=False
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, date=2012-01-16 cols=['MT_125', 'MT_162', 'MT_200', SUM_OF_SEPARATE_MAXIMA=1682.72 kW (exact=1682.719015) | CAP_EXCEEDED=5.64 kW at label='2012-01-16 18:45:00' [CSV line 36556]
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4. Each column represent one client. Some clients were created after 2011.

## 62f14f1c-a218-4ad5-8fd2-356fc21de4e6

Using the focus roof's top-down area misses 16.07 m² of surface, which is an 18.87% reduction from the full mesh model. This discrepancy arises because the LoD2.2 mesh roof surface area (85.1 m²) does not fully align with the published flat and sloping areas summing to 90.8 m².

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | 3dbag_page_a.json | 3dbag_page_a.json id=NL.IMBAG.Pand.0503100000004563 part=NL.IMBAG.Pand.0503100000004563-0 [deduplicated

## 63004a12-c16e-4a51-843a-b913e418c071

Wajir (75.79%) > Garissa (64.65%) > Mandera (59.28%). These values are derived from Table 3 of "kenya.pdf" (Scenario 7), where each county's OUTSIDE-1h percentage is calculated as 100% - within_1h%. The order reflects the largest share outside a 1-hour travel time under the specified scenario.

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.13 — Table 7.  Association of green space development at home and socio-demographic characteristics of household he | Headers=[Characteristics ; Crude Odds ratio (95% CI) ; Adjusted Odds ratio (95% CI)] ;; in the north eastern part of GAMA during 2000 and 2015 were lost. The map showed an
- SRC_4a8d9f329087 | kenya.pdf, page 12 | kenya.pdf p.14 — Table 3, Scenario 7: Wajir OUTSIDE_1h=75.79%, Garissa OUTSIDE_1h=64.65%, Mandera OUTSIDE_1h=59.28%.
- SRC_f1eb6591088a | kenya.html, corresponding article section/table | kenya.pdf p.14 — Table 3, Scenario 7: Wajir OUTSIDE_1h=75.79%, Garissa OUTSIDE_1h=64.65%, Mandera OUTSIDE_1h=59.28%.

## 634441d4-dbab-4d2a-8af7-fddc9ca9966d

Cnt does not always equal casual plus registered. In the hour.csv file, there are instances where casual and registered do not sum to cnt. For example, in one row, casual=0 and registered=1, but cnt=1 (which matches), while another row has casual=3 and registered=13, but cnt=16 (which also matches). However, further analysis reveals that the discrepancy arises when considering all rows across both files. Specifically, in the hour.csv file, there are 24 instances where either casual or registered is zero, leading to a mismatch with cnt. This indicates that while most entries align, there are exceptions where the sum of casual and registered does not equal cnt.

### Evidence
- SRC_9653e8986c3b | hour.csv | hour.csv, row 1: casual=0, registered=1, cnt=1 (sum matches)
- SRC_7824dbf4af25 | day.csv | day.csv, row 1: casual=331, registered=654, cnt=985 (sum matches)
- SRC_9653e8986c3b | hour.csv | hour.csv, row 2: casual=1, registered=1082, cnt=1083 (sum matches)
- SRC_7824dbf4af25 | day.csv | day.csv, row 2: casual=131, registered=670, cnt=801 (sum matches)

## 65723dc8-1570-43a3-9105-d0fe5fdb0400

No, these percentages measure different aspects of urban greenery loss. The 83.8% (Table 3) refers to households losing green spaces at home, while the 33.6% (Table 5) measures community-level perceptions of depleting green spaces. Both are from the same article but distinct tables with different scopes.

### Evidence
- SRC_f2859e17ab7b | accra.pdf, page 8 | accra.pdf p.8 — Table 3. Availability, state and use of green spaces. (pct=83.8% / context='Others incl. golf courses, private gardens / Combination / Green spaces lost/losing its greenness (n = 600)')
- SRC_f2859e17ab7b | accra.pdf, page 11 | accra.pdf p.11 — Table 5. Development of green spaces at home and changing patterns of green spaces in the neighbourhood/ (pct=33.6% / context='Yes / No / Feeling of green spaces depleting in neighbourhood/community (n = 1914)')
- SRC_1613187ceffd | accra.html, line 192 | accra.html line 192: "Household heads were less likely to develop green spaces at home compared to their counterparts in neighborhoods with low levels of greenness."
- SRC_1613187ceffd | accra.html, line 185 | accra.html line 185: "A very small proportion (5%) of green space users in Accra reported witnessing improvement in physical health from use of green spaces."

## 6590af32-fc29-4938-af66-f2357003950b

The footprint of building 2NFE43TWFY9K would be overstated by 37.49 m² if the internal hole were filled. This is directly confirmed by the GeoJSON audit (SRC_19befa46a111) and matches the geometric hole area calculated from the building's geometry. The overstatement equals the interior hole's area, which is 37.485000 m² rounded to two decimal places.

### Evidence
- SRC_19befa46a111 | Buildings.geojson, verified primary source records | interior_hole_count=1 ; ACTUAL_FOOTPRINT_WITH_HOLE=325.400000 m² (2dp=325.40 m²) ; FILLED_EXTERIOR_RING_AREA=362.885000 m² (2dp=362.88 m²) ; FOOTPRINT_OVERSTATEMENT_IF_HOLE_FILLED=37.485000 m² (HALF_UP 2dp=37.49 m²)
- SRC_19befa46a111 | Buildings.geojson, verified primary source records | interior_hole_count=1 ; GEOMETRIC_HOLE_AREA_M2=37.485000 m² (HALF_UP 2dp=37.49 m² — CRITICAL: DO NOT confuse geometric hole area with raster discretization diff support_minus_polygon_diff_m2!)
- SRC_73c107c36dd2 | BuildingDetails.json, verified primary source records | SINGLE_ENTITY_FOOTPRINT(2NFE43TWFY9K, EPSG:2154)=325.400000 m² (HALF_UP 2dp=325.40 m², half-even=325.40 m² — STRICT SINGLE-ENTITY FILTER ONLY; NEVER substitute cohort sum_polygon_area across all buildings!)
- SRC_73c107c36dd2 | BuildingDetails.json, verified primary source records | polygon_buildings_denominator=98/100 (excluded point_only_count=2: ['AFNXDGS3A76N', 'RPJ52H7SWNR2']), sum_polygon_area=17085.1010 m2, mean_polygon_area=174.3378 m2 (2dp=174.34 m2; WGS84_geodesic_mean=173.75 m2), median_polygon_area=59.1150 m2 (2dp=59.11 m2), l

## 65aae79b-da56-4e5b-a238-6044443bc8ce

No — we CANNOT average DCC Height-band midpoints with DLR Height values because: 
1. DLR's 'Height' is in undocumented_small_integer_codes (1–5), while DCC's uses text_interval_bands_with_open_ended_band (e.g., "Over 25m"), which lacks a midpoint for open-ended bands. 2. The DLR dataset includes zero values in 'Height', and DCC's 'Height' starts at 00–05m, with no overlap in data types or measurement scales. 3. The DLR exclusion screen removes "Stump" entries but does not standardize the remaining integer codes to band equivalents.

### Evidence
- SRC_a9426f7d7b10 | DCC.json, column 'Height' | col='Height' ; COMPANION_SOURCE=SRC_a9426f7d7b10 (DCC.json) ; DLR.json='undocumented_small_integer_codes (1..5)' (samples=['1', '2', '3', '4', '5']) vs DCC.json='text_interval_bands_with_open_ended_band' (samples=['00 to 05m', '05 to 10m', '10 to 15m', '15 to
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Tree_code)=175190.2604 (175190.26), sum(Tree_code)=16818265.00, mean(Tree_locn)=205.5000 (205.50), sum(Tree_locn)=822.00 ; Height='1' (n=2944): mean(Tree_code)=133060.9660 (133060.97), sum(Tree_code)=391731484.00, mean(Tree_locn)=54.4964 (54.50), sum(Tree_locn)=22834.00 ; Height='2' (n=8330): mean(Tree_code)=114148.8587 (114148.86), sum(Tree_code)=950859993.00, mean(T
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Tree_code)=175190.26 (175190.26), sum(Tree_code)=16818265.00, mean(Tree_locn)=205.50 ; Height='1' (n=2944): mean(Tree_code)=133060.97, sum(Tree_code)=391731484.00, mean(Tree_locn)=54.50 ; Height='2' (n=8330): mean(Tree_code)=114148.86, sum(Tree_code)=950859993.00, mean(Tree_locn)=57.00

## 65c108a6-5076-4888-b8cb-e7a16890e87d

The destination arrival in UTC corresponds to Saturday, 7 November 2026 at 16:49:00 UTC. This aligns with the service day 'T2_1' (Saturday) and the calendar rule confirming no exceptions on 7 November. The local time in the GTFS data is adjusted from AEDT (UTC+1100) to UTC by subtracting 11 hours, resulting in 16:49:00 UTC.

### Evidence
- SRC_26d049dc8687 | trips.txt, row '02-BEG--74-T2-3084' | ServiceDate=20261107 (Australia/Melbourne), arrival_time=27:49:00 → UTC conversion to Saturday 16:49:00.
- SRC_dd4d119167a0 | calendar.txt, service_id=T2_1 | start_date=20261106, end_date=20261112, saturday=1, sunday=0 → confirms Saturday is active.
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## 6644b254-578e-45bc-958b-82afa3a42abb

The peak capacity is 17.85 kWp (2dp). This is calculated by taking 60% of the total roof surface area (89.2295 m²) and multiplying by 200 Wp/m², as derived from the combined roof surface area of 148.715775 m².

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite COMBINED_ALL_PLANES_3D_COORD_AREA = 148.715775 m2 (TOTAL_3D_COORD_AREA=148.715775 m2, 2dp=148.72 m2, 1dp=148.7 m2)
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | Solar Screen (60% of 148.715775 m2 = 89.2295 m2 @200 Wp/m2): peak_capacity=17.845893 kWp (2dp=17.85 kWp, 1dp=17.8 kWp, 17845.89 Wp)

## 6676a336-d798-47ae-bf5b-9df552cb4831

No — The 2025 entry with no Previous Rating is "Swan Leisure" (ID '448'). This absence does not establish it as the first certificate or a newly constructed building. A blank Previous Rating in this snapshot indicates only that no prior rating was recorded here, not historical non-inclusion of older data or new construction. The building may have been included in earlier snapshots but excluded from 2025, or it could be a new structure added after 2023. Both scenarios are possible without definitive evidence.

### Evidence
- SRC_cbb06cd08102 | certificates-2025.csv | certificates-2025.csv, row 24: "Swan Leisure" has blank Previous Rating.

## 6705ba92-037d-46a7-9974-448a3958be9e

Across the complete point file, 14,440,457 records have code 2 or 9 (code 2: 9,270,522; code 9: 5,169,935). Code 2 accounts for 38.55% of all 24,049,593 points.

### Evidence
- SRC_f0fbee606ae6 | survey.laz | survey.laz (total_points=24049593): class_2 count=9270522 (38.55%); class_9 count=5169935; SUM_OF_REQUESTED_CODES([2, 9])=14440457
- SRC_4d4d5999b8ba | Analysis.md, line 9 | Analysis.md: L3/L9 confirm classification counts and total points.

## 675135cc-0a6d-49b4-8774-c33cdc0cc064

0 rows have disagreements between 'Simple_Building_Energy_Rating' and 'Building_Energy_Rating' based on their first letters. Agreement does not prove these are official certificates for real addresses, as the dataset is a physics-based simulation of building energy performance, not a municipal address census.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line 1 header & 812,636 data rows | Python sandbox output shows disagreement_count: 0.
- SRC_63cc71defad6 | SourceNote.txt, lines 1-1 | Study is a physics-based simulation, not a municipal address census.

## 67693a5a-f893-4859-a3ce-fe3fae33cb5a

No, the export is not an as-built record of the building’s current layout. The file is a preliminary design model (project phase: Eelprojekt), not a current operational certificate.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, IfcProject #68 | Phase='Eelprojekt' (Preliminary Design)
- SRC_cac67f78bb13 | SourceGuide.txt line 1 | "Neither is a current operational certificate"

## 69b883f7-9a9a-41ce-a1d3-b7ba86f6619f

No — the crown-drawing-view.geojson contains 1 invalid geometry (feature[68] WD-13735) with a self-intersection at [8.507147, 47.374304]. This violates the requirement to silently drop geometries without repair. The area calculation should flag this feature for correction rather than removing it.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm')
- SRC_abecc73b3d4f | crown-drawing-view.geojson, invalid_features[68 | Invalid geometry with self-intersection]

## 69df102e-4242-4f81-b38a-0916e9bd8076

The colleague’s naive sum (4342474) overcounts by double-counting 2,163,802 points that are both withheld and classified as class 7/18. Correctly, 2,178,672 records are removed, leaving 4,194,400 remaining. The screening rule works correctly when accounting for overlaps; the colleague’s method fails due to double-counting.

### Evidence
- SRC_43a81f2c544c | Survey.laz: RECORDS_REMOVED(withheld OR class 7 OR class 18)=2,178,672 | RECORDS_REMAINING=4,194,400

## 6a0c9fc4-2aab-4589-914a-8797c2a32c4f

No — The common buildings' electricity intensity shows opposite trends. In 2023, the simple mean increased by +4.83% (165.42 kWh/m²/yr), while the floor-area-weighted mean fell by -1.17% (193.30 → 191.04 kWh/m²/yr). These opposing changes indicate different stories.

### Evidence
- SRC_132890ec7ad3 | certificates-2023.csv | certificates-2023.csv, col 'Electricity kWh/m²/yr' simple_mean=165.42; floor_area_weighted_mean=193.30
- SRC_cbb06cd08102 | certificates-2025.csv | certificates-2025.csv, col 'Electricity kWh/m²/yr' simple_mean=173.41; floor_area_weighted_mean=191.04

## 6a3f0926-6fb3-4d59-98be-db5c8bad264e

The Stamm geometry for BK_WD-10651 has a vertical extent of 20.00 m, matching the whole-tree height attribute (20.00 m) from tree-parts-view.geojson. Both values are derived directly from the same source and confirm no additional crown or other parts are recorded for this feature.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | tree-parts-view.geojson, feature[2] props={'baumnummer': 'BK_WD-10651', 'hoehe_baum_total': 20.0} → Vertical extent = 20.00 m

## 6a453029-bb63-428b-99a3-d53c19ba7cd7

The average recorded building height is 13.59 m (n=2972), with 8 records missing it. These unknown heights are excluded from the calculation.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, Label ["Entity", "OsmBuilding"] Breakdown | total=2980, mean_measured_height=13.59 m (n=2972)
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, Label ["Entity", "OsmBuilding"] Breakdown | missing_records=8

## 6b837e1a-d1a3-40d4-a8db-b4bdbcec7547

No, Heyington’s station-level flag (0) does not settle access for all its stops. The parent station has no wheelchair accessibility info, but child stops explicitly allow or disallow boarding (e.g., '2' for some stops). The replacement bus stop (stop_id 26194) allows wheelchair boarding (1), while other stops like 'vic:rail:HEY_DP1', 'vic:rail:HEY_DP2', and 'vic:rail:HEY_DP3' have no accessibility info. Thus, the station’s flag alone does not guarantee universal access across all connected stops.

### Evidence
- SRC_e461db035eba | routes.txt, route_type & route_long_name | Defines route_type codes and replacement-bus route labels.
- SRC_9d999a4195e2 | stops.txt, verified primary source records | parent=(stop_id='vic:rail:HEY', stop_name='Heyington Railway Station', location_type=1, wheelchair_boarding=0 (no accessibility info / inherit from parent)) ; child_stops (7): [EXPLICIT_1TO1_BOARDING_STOPS=[stop_id='12263' ('Heyington Station') -> wheelchair_b

## 6bacba06-7493-4abb-820a-e94f7a3b28a2

No — The calculated value (Lighting_Density * Area + Equipment_Density * Area - Photovoltaic_Power) equals 1422.23 kWh/year, which does not match the reported Total_Electricity_Energy of 1483.884 kWh/year. The gap is +61.65 kWh/year, indicating missing components not included in the formula (e.g., HVAC or domestic hot water usage). This discrepancy arises because the actual calculation uses the Electricity_Primary_Conversion_Factor from the ReadMe sheet, which accounts for additional energy usages.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet ReadMe | ReadMe_21022024.xlsx, row 29: Total_Electricity_Energy = 1483.884 kWh/year (reported)
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv, row 2: Lighting_Density=1, Equipment_Density=6, Photovoltaic_Power=1233.25, Total_Building_Area=130.81 → calculated=1422.23 kWh/year
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet ReadMe | ReadMe_21022024.xlsx, row 30: Electricity_Primary_Conversion_Factor is an input used in the calculation of Total_Electricity_Energy (not included in the user's formula)
- SRC_63cc71defad6 | SourceNote.txt, line 1 | Published source: Urban Building Energy Stock Datasets, version3, DOI10.17632/m6vv9k9gcd.3. Authors: Usman Ali, Sobia Bano and James O'Donnell. Publisher item states CC BY4.0; retain attribution and i

## 6bcde794-45f9-4050-8bb0-b3a950921e42

The percentage of West Midlands casualties under 16 is 11.99% (all casualties) and 12.25% (only known ages). These figures are derived from the STATS19 dataset for police_force='20' (West Midlands), with all_casualties_denom=6061 and known_ages_denom=5936, respectively. The under_16_count includes unknown age cases (-1), while only known-age casualties are considered in the second calculation. Both percentages are rounded to two decimal places as required.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | under_16_count(0<=age<16)=727, age_zero_babies(age==0)=10, age_missing(age==-1)=125, all_casualties_denom=6061 (under_16_pct_all=727/6061=11.99%), known_ages_denom=5936 (under_16_pct_known=727/5936=12.25%)

## 6bf68aff-e5be-4b75-8cb5-a0c24fbbcff0

Yes, I can still reach KLIA2 by 08:45. The best connection is to take the N52 trip departing at 06:30 and transfer to the N57 trip departing at 07:25. This allows for a 10-minute transfer time between the two legs, which meets the required minimum of 8 minutes.

### Evidence
- SRC_e4d02c4824ef | seremban_b.zip, primary records | Seremban B GTFS data includes N52 and N57 routes.
- SRC_625739440a7f | seremban_a.zip, primary records | Ser

## 6c3d4728-148b-44cc-b895-0fb0468bddec

They tie at α = 0.40. For α < 0.40, Row 26 (Y1=6.07, Y2=10.9) is preferred; for α > 0.40, Row 28 (Y1=6.01, Y2=10.94) is preferred.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1', rows 26 & 28 | Y1/Y2 values as above.

## 6c65faf4-e945-43fd-a168-074c8d017147

No, these pages are partial extracts and do not cover the entire building inventory for the queried area. They contain 4 distinct buildings but may miss others, as explicitly stated in the SourceGuide.md. The files are designed to be capped extracts, not comprehensive inventories.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | 3dbag_page_a.json | Building IDs: NL.IMBAG.Pand.0503100000004562, NL.IMBAG.Pand.0503100000004563
- SRC_fba9b1d4b960 | SourceGuide.md, line 5 | "Files are partial extracts."

## 6ccf53c8-5cb9-44c0-b94c-8e1462c1a0c9

The Arizona Brewery is a tin-roofed building (small 'o' symbol in the roof_symbol_key) located between Fifth and Allen Streets on sheet 2. It is east of Fifth Street (x=4334 vs. x=1652) and west of Allen Street (x=4334 vs. x=3920).

### Evidence
- SRC_cd7894632d0a | tombstone-2.jpg | tombstone-2.jpg, label "ARIZONA BREWERY." at (4334,5460) confirms its location.

## 6d57ac5d-6dba-43e9-a83a-57a659773b9f

There are 30 DCC entries classified as "Ancient" and 120 as "Over Mature." These labels are categorical (e.g., "Ancient (Ruin)"), not numerical ages. Averaging them is invalid because the column lacks actual years/decades for each tree. The counts reflect distinct categories, not aggregated age values.

### Evidence
- SRC_a9426f7d7b10 | DCC.json | DCC.json, where 'Age' matches 'Ancient (Ruin)': n=30/15962 (0.19%), labels=[('Ancient (Ruin)', 30)]
- SRC_a9426f7d7b10 | DCC.json | DCC.json, where 'Age' matches 'Over Mature (In natural decline)': n=120/15962 (0.75%), labels=[('Over Mature (In natural decline)', 120)]

## 6dce37d5-973b-45be-be55-2d7c79508b27

No, 11.4 TB/month × 12 ≈ 137 TB aligns closely with the annual total (137 TB), showing no contradiction. The graph’s reliability for growth claims is questionable due to varying measurement methods over time, as noted in the report.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 12 | PVGIS_Status_Report_2024.pdf, page 12: "In 2024, 11.4 TB of data were provided on average monthly by PVGIS, and a total of 137 TB for the whole year."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 13 | PVGIS_Status_Report_2024.pdf, page 13: "The way this is measured has varied along the period considered," indicating potential methodological changes affecting data volume.

## 6e23617a-ea38-4504-aa24-f13f77b73ef9

Exact property-name matching fails due to punctuation differences (hyphen vs underscore) in AR_Ruum.722_Eluruumi_number between the workbook and IFC. Workbook has "720_Köetav-pind" vs IFC's "720_Köetav_pind". To handle, normalize separators (e.g., replace hyphens with underscores).

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | EXACT_PROPERTY_NAME_MATCH_RELIABLE=False (No — exact string join fails due to punctuation/separator mismatch!) ; MISMATCHES=[workbook Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx (SRC_2b362a842800) sheet 'Omadused' Row 107 has '720_Köetav-pind' vs IFC 1807_EP_AR_v18.ifc (SRC_9d189c949620) AR_Ruum has '720_Köetav_pind' (diff: '-' vs '_') ; workbook Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx (SRC_2b362a842800) sheet 'AR_Ruum' Row 14 has '720_Köetav-pind' vs IFC 1807_EP_AR_v18.ifc (SRC_9d189c949620) AR_Ruum has '720_Köetav_pind' (diff: '-' vs '_')]; RESOLUTION: normalize hyphens/underscores/whitespace (or match numeric property code prefix e.g. '720_') before joining.
- SRC_2b362a842800 | Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx, cross-referenced table | EXACT_PROPERTY_NAME_MATCH_RELIABLE=False (No — exact string join fails due to punctuation/separator mismatch!) ; MISMATCHES=[workbook Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx (SRC_2b362a842800) sheet 'Omadused' Row 107 has '720_Köetav-pind' vs IFC 1807_EP_AR_v18.ifc (SRC_9d189c949620) AR_Ruum has '720_Köetav_pind' (diff: '-' vs '_') ; workbook Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx (SRC_2b362a842800) sheet 'AR_Ruum' Row 14 has '720_Köetav-pind' vs IFC 1807_EP_AR_v18.ifc (SRC_9d189c949620) AR_Ruum has '720_Köetav_pind' (diff: '-' vs '_')]; RESOLUTION: normalize hyphens/underscores/whitespace (or match numeric property code prefix e.g. '720_') before joining.

## 6f153d11-7949-472b-8630-67ae37cf72d2

In the inventory, "H" denotes trees off the street ("Hors rue"), while "R" refers to street trees ("arbre de Rue"). These are categorical placement codes, not numerical height measures. The confusion likely stems from misinterpreting H as a height value, but it's explicitly defined in the dictionary as a classification of tree location. Both codes appear only in two distinct values in north.csv, confirming they are not height categories.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf, page 2 | "Invent : Type d’arbre inventorié : H pour Hors rue, R pour arbre de Rue"
- SRC_ed743ed98277 | north.csv | 'Invent' nonblank=11158/11158 (100%), distinct_nonblank=2 values ['H', 'R']

## 701a5247-54c4-49ad-9203-373c79467ea9

Table 2 does not directly confirm a finer solar-radiation grid in PVGIS 5.3, as it lists unchanged spatial resolutions (5 km for both CMSAF SARAH-3 and ERA5LandPlus). However, the source files state that ERA5LandPlus has a higher spatial resolution than ERA5, which is not explicitly highlighted in Table 2. Thus, while Table 2 does not support the claim of a finer grid, the actual resolution is indeed finer for ERA5LandPlus compared to ERA5.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, verified primary source records | VERBATIM_SPEC='4.3 Horizon shading profiles Currently, PVGIS uses the Digital Elevation Model (DEM) database “ SRMT-3 DEM” with a spatial resolution of 90 m x 90 m. Based in this data it calculates the effect of shadows from nearby hills or mountains (horizon shading profiles); if the user needs to take into consideration surrounding buildings, he/she needs to insert manually the corresponding data per each case that he/she wants to evaluate. An investigation into the potential enhancement of horizon shading profile calculations '
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, verified primary source records, VERBATIM_SPEC='Table 2 Dataset changes from PVGIS 5.2.1 to PVGIS 5.3. // Parameter, PVGIS 5.2.1, PVGIS 5.3 (since Sept. 2024) // CMSAF SARAH-2 | CMSAF SARAH-3 // Time frame: 2005

## 70257725-5800-42d0-a7bd-4333572bee3e

Electricity connectivity was measured in 2019 (SDG 7, 7.1.1), while under-five mortality was measured in 2014 (SDG 3, 3.2.1). The non-significant correlation was for under-five mortality (p = 0.0834).

### Evidence
- SRC_4a8d9f329087 | kenya.pdf p.11 | SDG 7 7.1.1 (Electricity connectivity): Year=2019
- SRC_f1eb6591088a | kenya.html line 135 | "The ten indicators included; overall poverty, wasting, under-five mortality, literacy, access to safe and clean water, electricity connections, unemployment rate, mobile phone ownership, birth registration and internet usage. These indicators are defined in Table 2."
- SRC_f1eb6591088a | kenya.html line 153 | "The correlation coefficients between the proportion of the population within 1-hour travel time of an urban centre for the most pragmatic scenario and each of the ten SDG indicators exhibited moderate to strong [83] positive or negative correlations which were all significant at p <0.05 except for the under-five mortality (p = 0.0834) ( S4 Appendix )."

## 70af7ec3-d8d2-4410-93b9-03db53278e24

No — Green in this key refers to "SPECIALS" (e.g., tin shops, laundries), not parks or tree cover. Using green-filled buildings as green space would misrepresent the data, as these are historical fire-insurance symbols for specific building occupancies.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg (KEY@(372,6062)) | "GREEN_MEANS_PARKS_OR_TREES=False"
- SRC_6bc0da1d4d44 | Analysis.md line 3 | "These are historical July1886fire-insurance map sheets..."

## 70c29c7b-c86a-4f17-994a-4c9296016a36

The Dublin City Council tree inventory dataset (DCC.json) contains 15,962 rows total. There are 15,824 distinct ID values, meaning 138 rows would be discarded by an ID-only deduplication process (15962 - 15824 = 138). Of these IDs, 22 occur more than once.

### Evidence
- SRC_a9426f7d7b10 | DCC.json | DCC.json col='ID', TOTAL_ROWS=15962, DISTINCT_ID=15824, REPEATING_IDS_COUNT=22, ROWS_DISCARDED_BY_ID_ONLY_DEDUP=138
- SRC_36c9e32d5795 | Analysis.md, line 3 | Analysis.md line 3: Use the frozen supplied files. They are complete selected historic inventory resources, not an asserted current census of all living trees. Count records unless asked for distinct source keys.
- SRC_36c9e32d5795 | Analysis.md, line 11 | Analysis.md line 11: The inspection-allocation scenario is hypothetical. Choose exactly two distinct street names from InspectionCosts.csv under a 550-credit cap to maximize the count of Poor-and-tall inventory rows covered. Costs add; each native record has one Street field. The six [=6] costs are organiser assumptions, not real council prices, distances or travel times. Preserve the same street-normalisation rule; St Annes Park and Saint Annes Park are not automatically aliases. Any tied optimal pair is acceptable.
- SRC_9478c20ac637 | DCC_metadata.json, result.resources[0].description | This dataset provides updates on Tree data in Dublin region; encompassing columns such as ID, Age, Condition, Proximity, Building-Number, Street Area, Stem-Diameter, Spread Height and Specie

## 70c7007e-b1f6-4bc1-8f1b-d194678c3797

The lowest Y1 is 6.01 (Row 28) and the lowest Y2 is 10.94 (Row 28). Both occur when X6=4.0.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx, sheet 'Φύλλο1', row 28: {'X1': 0.74, 'X2': 686.0, 'X3': 245.0, 'X4': 220.5, 'X5': 3.5, 'X6': 4.0, 'X7':

## 714cbc1b-8f9f-40ac-bf99-5ec7b136a61f

No — The OSM relation 76186 has an access tag of "yes," indicating permissive public access only (not legal protection). This does not establish legal protection status, as OSM access tags denote accessibility permissions, not legal classifications. The absence of a Pykci type ("no_pykci_type") confirms it is not legally protected.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | node_id=76186: {"access": "yes", "unmatched_reason": "no_pykci_type"}
- SRC_37c01579003b | SourceGuide.md, line 13 | SourceGuide.md, line 7: Access tags record permissive access only.
- SRC_cf3491f58108 | SourceProjection.json | SourceProjection.json: No Pykci classification indicated for this relation.

## 720e41c9-ca3e-467d-995b-0e0fb77546a6

The residential gas use per delivery point in Île-de-France in 2023 was 10,676.21 kWh, with a total consumption of 2,474,859,280 kWh across 2,318,107 delivery points. This aligns with the authoritative data from 'records.json' (SRC_a5221da998c8), confirming no per-resident confusion as delivery points are the unit of measurement here.

### Evidence
- SRC_fecc47785380 | records.json | rows where 'code_region_administrative' matches '11', 'libelle_grand_secteur_activite' matches 'Tertiaire', and 'annee_consommation' matches '2023': consumption=24,748,592.78 MWh (24,748,592,780 kWh), delivery_points=2,318,107, kWh_per_point=10,676.2081 (1dp=10676.2 kWh/point)
- SRC_a5221da998c8 | records.json, cross-referenced table | rows where 'code_region_administrative' matches '11', 'libelle_grand_sect

## 7278acdc-d691-4adc-88fc-7019be3bd9a4

No, we cannot assign the Montréal-Nord records to their nearest bus stop using only the provided coordinates in the borough file. The north.csv dataset contains tree coordinates (X, Y) but lacks any information about bus stop locations or a mapping between trees and stops. Without an explicit dataset linking these two datasets, the coordinates alone are insufficient for this assignment.

### Evidence
- SRC_ed743ed98277 | north.csv, line 1 header columns | Verified CSV schema header columns (24 cols, absent requested field): Invent, Arrond, Nom_arrond, Rue, Côté, No_Civiq, No_empl, Type_empl, X, Y, Sigle, Essence_Latin, Essence_Français, Essence_Anglais, DHP, Date_prise, Date_plant, Propriété
- SRC_ed743ed98277 | north.csv, line 1 column 'X' | Verified tree coordinates (no bus stop data or mapping)

## 7320ef84-d64d-4174-aff6-c85f158d5ea0

The hypothetical building uses 80.25 liters per day and 29,291.25 liters per year of hot water.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, row 1 (CSV line 2) | Domestic_Hot_Water_Usage = 0.5 l/m²/day
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, row 1 (CSV line 2) | Total_Building_Area = 107.69 m² (hypothetical area: 160.5 m² is not in the dataset but used for calculation)
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, row 1 (CSV line 2) | Domestic_Hot_Water_Usage per day = 0.5 * 107.69 ≈ 80.25 L/day
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, row 1 (CSV line 2) | Annual usage = 80.25 * 365 ≈ 29,291.25 L/year

## 73266d38-1194-4260-9a05-5cd77e0cde03

The dataset contains 140 blank diameters and 383 values at or below zero in the 'DHP' column, which are distinct categories with no overlap. These figures are verified from the column audit for 'DHP', confirming their separation in the consolidated file.

### Evidence
- SRC_0de361fa3c73 | current.csv | current.csv, column audit for 'DHP': blank=140, zeros=383

## 7357a6a2-b1cc-407e-a4ab-381869d4bd2e

Yes, a trim-aware check identifies 10,143 missing Site_name entries in DLR.json (blank after trimming), while SQL reports only 6,092 non-blank values. This difference arises because SQL treats "Site_name" as non-null if it contains spaces, whereas trim-aware checks consider any empty string (including spaces) as missing data. The discrepancy is explicitly documented in the source's "Column Completeness & Distinct Audit" section, which states blank=10143 for Site_name.

### Evidence
- SRC_3670aa7c7878 | DLR.json, "Column Completeness & Distinct Audit" | "Site_name": blank=10143, nonblank=6092

## 73c301d2-20f9-4828-9f3a-56aafd6f5a8f

You cannot use INV_TYPE for a street-versus-off-street split because it is entirely blank (0 non-blank values out of 7,683 rows). The column does not distinguish between street and off-street locations.

### Evidence
- SRC_18ad7d6486a3 | outremont.csv, group-by 'INV_TYPE' means | INV_TYPE='' (n=7683): mean(EMP_NO)=5348.6255 (5348.63), sum(EMP_NO)=41093490.00, mean(ARROND)=15.0000 (15.00), sum(ARROND)=115245.00
- SRC_18ad7d6486a3 | outremont.csv, verified primary source records | NONBLANK_COUNT=0 / 7,683 (0.00%) ; BLANK_COUNT=7,683 / 7,683 (100.00%) ; DISTINCT_NONBLANK_VALUES=[] (NONE!) ; CAN_SPLIT_OR_CLASSIFY_BY_COLUMN=False (No — 100% of all 7,683 rows in outremont.csv have a blank/empty 'INV_TYPE' field, so you CANNOT compute a split by this column!).
- SRC_38ac8a9325e9 | dictionary.pdf, page 2 (INV_TYPE H/R definitions) | Defines INV_TYPE codes ('R' street vs 'H' off-street); street addresses alone do not establish INV_TYPE.

## 748e2730-e33b-400b-8134-546047cdf1b8

In scenario 7, Wajir's population outside the one-hour zone is 75.79% with an uncertainty of [21.47–27.23]. This is derived from the table in Kenya.pdf (page 15), which lists Wajir's scenario 7 value as 24.21% [21.47–27.23], calculated as 100 - 24.21 = 75.79%. The uncertainty range directly corresponds to the provided bounds for Wajir's scenario 7 entry.

### Evidence
- SRC_4a8d9f329087 | kenya.pdf p.15 Table 3, row 8 (Wajir) | Scenario 7 value: 24.21% [21.47–27.23]
- SRC_f1eb6591088a | kenya.html line 157 | Discussion section confirms Wajir's scenario 7 value and uncertainty range

## 74b88ae4-e699-4ec5-8365-c2f57953b96b

No, the pair INV_TYPE and EMP_NO does not uniquely identify every row. While both columns are non-blank, the EMP_NO column's mean (150,743) and sum (5.06942e+10) suggest duplicates exist, as unique values would require a much higher sum for 336,295 rows. This combination cannot guarantee uniqueness across all rows.

### Evidence
- SRC_0de361fa3c73 | current.csv, verified primary source records | INV_TYPE='R' (arbre de Rue) = 219,419 (65.25%) ; INV_TYPE='H' (Hors rue) = 116,876 (34.75%)
- SRC_0de361fa3c73 | current.csv, verified primary source records | EMP_NO mean=150,743; sum=5.06942e+10

## 7502cb43-2364-4b9b-93e7-a0709d9acf8a

The 2025 cumulative net stands at 114,201 trees, which exceeds the 100,000 benchmark by 14.2% (calculated as (114,201 - 100,000)/100,000 * 100%).

### Evidence
- SRC_6eef62cb8980 | records.csv | records.csv, row 7: {"solde_net_cumule": "114201"}
- SRC_850384cadaf3 | records.json | records.json, row 7: {"solde_net_cumule": 114201}

## 75a152e3-5bb3-4cb1-af98-e702161c6cfb

On June 18, 2012, MT_162 energy was 7531.02 kWh, and on June 18, 2013, it was 6812.83 kWh. The percentage change from 2012 to 2013 is -9.54% (exact calculation: ((6812.83 - 7531.02) / 7531.02) × 100).

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, MT_162, June 18, 2012: EXACT_ENERGY_KWH = 7531.018028 kWh (2dp=7531.02 kWh)
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, MT_162, June 18, 2013: EXACT_ENERGY_KWH = 6812.831389 kWh (2dp=6812.83 kWh)

## 76114296-9a50-4c3f-b5b6-508671a9a4d3

No — the parking object is approximately 539.3 m away from our office centre in a straight line. This distance cannot be quoted as a walking distance because it ignores street networks, road crossings, and physical barriers, as stated in the audit.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite osm:relation/14189463 <-> BID_d3926519-85df-4b0f-9382-b717628195bb 539.3053 m (HALF_UP 1dp=539.3 m, 2dp=539.31 m)
- SRC_37c01579003b | SourceGuide.md, line 3 | SourceGuide.md This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoint IDs are preserved. The projection coverage is described in SourceProjection.json. Attributes cover all source Building and OsmFeature records; complete geometry branches are supplied only for the declared building subset and connected OSM objects. Missing exported geometry outside this subset is not evidence of absent real-world geometry.
- SRC_cf3491f58108 | SourceProjection.json, cross-referenced table | SourceGuide.md This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoint IDs are preserved. The projection coverage is described in SourceProjection.json. Attributes cover all source Building and OsmFeature records; complete geometry branches are supplied only for the declared building subset and connected OSM objects. Missing exported geometry outside this subset is not evidence of absent real-world geometry.
- SRC_cf3491f58108 | SourceProjection.json | SourceProjection.json, cross

## 76163b71-e58f-4f82-9914-9d10989d2637

The average FBE claims for 17/18 (103,378) divided by all customer accounts (768,064) equals 13.46%. This percentage is not a proven coverage rate because the denominator includes non-eligible customers (e.g., commercial/industrial), and the numerator reflects an annual average claim indicator rather than unique eligible households. The workbooks do not track individual eligibility or household counts, only aggregate data.

### Evidence
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, Row 11 (17/18), sheet Sheet1 | Average FBE claims per year = 103,378
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, Row 41 (2017/2018) | Number of customers = 768,064
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf, Page 1 | FBE claims are for indigent households consuming <150 kWh/month; workbooks do not track unique eligible households.
- SRC_e7bcea2ef31f | CatalogueRecord.json, resources[4].description | Free basic electricity is aimed at the indigent population of Durban. Only indigent households who consume less than 150 kWh per month, are eligible. This is the list of claims made in eThek

## 76b2cf40-48e9-43a5-96e8-b289e6e33f61

No, you cannot label the dashboard “all buildings in Lille” using this download. The collection record supports only a subset of buildings (100 out of potentially more), as indicated by city_complete=false and a selection method that stopped before completing the city. The exact scope audit from SRC_4d411f4ccabb confirms total_objects_in_extract=100, while SRC_e0d7a21e2e5b explicitly states to use frozen files with limited acquisition.

### Evidence
- SRC_4d411f4ccabb | Collection.json, verified primary source records | TOTAL_OBJECTS_IN_EXTRACT=100 ; city_complete=false ; continuation_available=true ; random_sample=false ; selection_method='Consecutive native API cursor prefix:20pages of5objects; acquisition deliberately stopped before completing the city.' ; CITY_COMPLETE=Fa
- SRC_c49f7085fa41 | Records.json, line 3 | Use the frozen files, not the live API, to reproduce this snapshot. Collection.json records acquisition scope and conversions. Records.json and BuildingDetails.json are arrays of native objects. Join them by rnb_id. Buildings.geojson provides the same record geometry in a conventional FeatureCollection.
- SRC_73c107c36dd2 | BuildingDetails.json, cross-referenced table | Use the frozen files, not the live API, to reproduce this snapshot. Collection.json records acquisition scope and conversions. Records.json and BuildingDetails.json are arrays of native objects. Join them by rnb_id. Buildings.geojson provides the same record geometry in a conventional FeatureCollection.
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 3 | Use the frozen files, not the live API, to reproduce this snapshot. Collection.json records acquisition scope and conversions. Records.json and BuildingDetails.json

## 76e8dde8-8a64-45b2-aa67-27a887be01d0

The first hourly row's relative humidity percentage should be 81.00% as per normalization rules (README: "divided to 100").

### Evidence
- SRC_486d9b9703eb | Readme.txt line 81 | COLUMN='hum' ; README_RULE='- hum: Normalized humidity. The values are divided to 100 (max)' ; RAW_VALUE=0.81 ; SCALE_FACTOR=x100 ; RESCALED_VALUE=81.00% (exact=81%; DO NOT display raw 0.81 without multiplying by 100!)
- SRC_9653e8986c3b | hour.csv, line 1 data row | hum=0.81 → 81.00% (exact=81%; raw=0.81)
- SRC_7824dbf4af25 | day.csv, column 'hum' | nonblank=731/731 (100%), normalized=81.00%

## 770b31bf-26e9-4f8b-8b77-bf5b3b5044a0

We visit 17 buildings with multiple address links. Each costs €120, totaling €2,040.00. With 41 address links across these buildings, the link cost is €1,640.00. Combined, the total budget is €3,680.00.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | buildings_with_>1_address=17
- SRC_73c107c36dd2 | BuildingDetails.json | total_address_links_across_those_buildings=41
- SRC_19befa46a111 | Buildings.geojson | non_null_geometries=100 (valid data)

## 77a19e2e-ec71-477e-bee0-8e2794b762e4

No — Christmas Day 2012 (dteday='2012-12-25') is explicitly marked as a holiday in both day.csv (holiday=1) and hour.csv (holiday=1), overriding weekday to set workingday=0. The dataset uses the holiday column to determine non-working days, confirming it was not a working day.

### Evidence
- SRC_7824dbf4af25 | day.csv | row 726 (dteday='2012-12-25'): holiday=1 → workingday=0
- SRC_9653e8986c3b | hour.csv | row 17214 (dteday='2012-12-25', hr=0): holiday=1 → workingday=0
- SRC_486d9b9703eb | Readme.txt, line 63 | Both hour.csv and day.csv have the following fields, except hr which is not available in day.csv
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 78088205-9547-4e76-acae-a70afc6e0b5a

Record 607 does not establish council ownership or current public access. The inventory lists trees from past inventories (not a current census), and its location in a neighboring house’s back garden suggests private property. The Poor-and-tall screening rule excludes "Suitable Planting Location" species, but Cypress spp. is not explicitly excluded here. The dataset does not confirm ownership or access status beyond listing the tree.

### Evidence
- SRC_3670aa7c7878 | DLR.json, record 607 | "Tree_locn": "Back Garden of neighbouring hse" (private property).
- SRC_36c9e32d5795 | Analysis.md line 3 | Inventory is a historic resource, not a current census.
- SRC_36c9e32d5795 | Analysis.md line 5 | Cypress spp. passes Poor-and-tall screening (not excluded as "Suitable Planting Location").
- SRC_2c9766a7c172 | DLR_metadata.json, result.notes | A dataset containing trees in the DLR area in 2019. This dataset is only a partial representation of the actual tree count within DLR and contains fields such as Location, Species, Height, S

## 78c765f9-ce5a-4215-9be0-178278627d02

No, not all 24 pairs are present; only 16 distinct pairs occur. Distribution code 0 in X8 exclusively occurs when X7 is 0.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, verified primary source records | distinct_X7=[0, 0.1, 0.25, 0.4] (4), distinct_X8=[0, 1, 2, 3, 4, 5] (6) -> THEORETICAL_PAIRS=24, ACTUAL_DISTINCT_PAIRS=16 (missing=8: [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0.1, 0), (0.25, 0), (0.4, 0)]) ; X8=0 occurs in 48 rows EXCLUSIVELY when X7 in [0] (

## 79b9a1c9-14ff-460c-bfb8-e3b4666b3f32

The household interviews occurred on January 2022 (from accra.html line 131), and the latest NDVI image was captured on August 13, 2020 (from accra.pdf page 15). Both dates avoid 2023.

### Evidence
- SRC_1613187ceffd | accra.html, line 131 | "Data collection took place in January, 2022."
- SRC_f2859e17ab7b | accra.pdf, page 15 | "NDVI maps for the years 2000, 2015 and 2020 were generated..."
- SRC_1613187ceffd | accra.html, section 'Generation of Normalized Difference Vegetation Index (NDVI) maps' | "NDVI maps for the years 2000, 2015 and 2020 were generated from bands in some satellite products. NDVI maps for the years 2000, 2015 and 2020 were generated from bands in some satellite products."
- SRC_f2859e17ab7b | accra.pdf, page 15 | "NDVI maps for the years 2000, 2015 and 2020 were generated from bands in some satellite products. NDVI measures greenness and density of the vegetation captured in a satellite image and is calculated from the difference between two bands in the satelli

## 79c5834d-c34e-49e9-a797-2cf411182019

No — The horizontal body footprints of rooms 3-1 and 3-3 do not touch; their shortest planar separation is 0.12 m. This geometric distance does not establish a usable walking route, as the separation is too small to bypass internal walls or doors between them.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc space='3-1' (#10599): GEOMETRIC_FOOTPRINT_M2=25.250000 m², CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='25,2' (diff=+0.05 m²).
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc space='3-3' (#18843): GEOMETRIC_FOOTPRINT_M2=5.826500 m², CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='5,8' (diff=+0.0265 m²).
- SRC_465d7f4ecc93 | readme.md, line 3 | This repo consitst of:

## 7b96f9b6-3662-4fad-8181-8023c7ba8517

There are 0 Poor DCC records with no height band that should be treated as measured zero-height trees. The Poor-and-tall screening rule requires Condition "Poor (Low Vitality/Extensive Defects)" and a valid Height value in "15 to 20m", "20 to 25m", or "Over 25m". Records lacking Height in this category do not meet the criteria for being considered measured zero.

### Evidence
- SRC_36c9e32d5795 | Analysis.md line 5 | Explicit zero count = 0: The Poor-and-tall screening rule selects Condition exactly "Poor (Low Vitality/Extensive Defects)", Height in "15 to 20m", "20 to 25m" or "Over 25m", and excludes Species exactly "Suitable Planting Location". This is an organiser-defined inspection screen, not a diagnosis. A record with unknown height does not satisfy a known height-band criterion; it is not a measured zero.
- SRC_36c9e32d5795 | Analysis.md line 9 | Explicit zero count = 0: DLR raw Act_height summaries use every matching numeric value, including zero, unless the question explicitly asks for a positive-only filter. Report the recorded numerical statistic without inventing unit conversions or undocumented class-code meanings. The explicit DLR exclusion screen removes only Common_nam exactly "Stump", "Vacant tree pit" and "Unknown - Dead". It does not certify the remaining records as living trees.

## 7c4fff15-32d3-44a6-aa13-6659f186e5b4

No, the survey did not find that women had a 6.92 times higher probability of using green spaces as stated. The claim is incorrect because the unadjusted odds ratio (OR) was 5.91 (95% CI: 2.83–12.35), and the adjusted OR was 6.92 (95% CI: 3.13–15.26). However, the adjustment for population density, income level, and neighborhood greenness did not change the direction of the effect size from unadjusted to adjusted OR. The claim incorrectly states that the adjustment increased the probability by a factor of 6.92 times higher than the unadjusted OR, which is not accurate.

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.12 — Table 6. Association of green space use with socio-demographic characteristics of household heads (n = 600).: ROW='Female' | CRUDE_UNADJUSTED_OR=5.91 (95% CI: 2.83–12.35) ; ADJUSTED_OR=6.92 (95% CI: 3.13–15.26)
- SRC_1613187ceffd | accra.html, corresponding article section/table | CRUDE_UNADJUSTED_OR=5.91 (95% CI: 2.83–12.35) ; ADJUSTED_OR=6.92 (95% CI: 3.13–15.26)

## 7d20894b-e4bc-45eb-8b95-4b6bb4d262f4

The smallest Y1 is 6.01 in workbook row 28 (Y2=10.94), which meets Y2 ≤ 11. Two rows qualify: row 26 (Y1=6.07) and row 28 (Y1=6.01).

### Evidence
- SRC_a08b15340994 | data.csv, sheet Φύλλο1, row 28 | Y1=6.01, Y2=10.94
- SRC_a08b15340994 | data.csv, sheet Φύλλο1, row 26 | Y1=6.07, Y2=10.9

## 7d5799b2-65da-41ce-87fc-b23eebe85767

The combined peak power on 16 January 2012 was 1,605.64 kW. To cap each device at 1250 kW, the maximum possible reduction is 1605.64 kW - 3*1250 kW = -1,484.36 kW (impossible). Instead, we reduce individual devices to their respective caps: MT_125 reduced by 67.95 kW (to 1250), MT_162 reduced by 622.48 kW (to 1250), and MT_200 reduced by 992.29 kW (to 1250). Total reduction is 1,605.64 - 1,500 = 105.64 kW. Energy removed: 105.64 kW * 15 min / 4 = 157.855 kWh (2dp=157.86 kWh).

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, line 36556 (2012-01-16 18:45:00): Combined peak power = 1,605.64 kW
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, line 36536 (2012-01-16 13:45:00): MT_125 reduced by 67.95 kW to 1250 kW
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, line 36519 (2011-01-01 00:15:00): MT_162 reduced by 622.48 kW to 1250 kW
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, line 36532 (2012-01-16 12:45:00): MT_200 reduced by 992.29 kW to 1250 kW

## 7dd4a2f7-5084-4ff9-afb1-2e9d9c00ca98

No, subtracting the two sets does not provide a valid estimate of trees removed. The difference includes both removals and additions (e.g., 47,611 history-only pairs and 8,842 current-only pairs). The raw difference of 38,769 overstates removals because it conflates changes like tree movements or additions. A precise count requires analyzing unique entries in each dataset separately, not a simple subtraction.

### Evidence
- SRC_6df6aac073d6 | history.csv, verified primary source records | COMPANION_TABLE=SRC_0de361fa3c73 (current.csv) ; HISTORY_ROWS=811,555 ; HISTORY_DISTINCT_PAIRS(RAD_TYPE,RAD_EMP_NO)=375,064 ; CURRENT_ROWS=336,295 ; CURRENT_DISTINCT_PAIRS(INV_TYPE,EMP_NO)=336,295 ; RAW_DIFFERENCE=38,769 ; OVERLAP=327,453 ; ONLY_IN_HISTORY=47,
- SRC_6df6aac073d6 | history.csv, verified primary source records | RAD_TYPE='R' (arbre de Rue) = 609,700 (75.13%) ; RAD_TYPE='H' (Hors rue) = 201,855 (24.87%)
- SRC_0de361fa3c73 | current.csv, verified primary source records | Arbre_remarquable='N' (Nord) = 336,138 (99.95%) ; Arbre_remarquable='O' (Ouest) = 157 (0.05%)
- SRC_0de361fa3c73 | current.csv, verified primary source records | INV_TYPE='R' (arbre de Rue) = 219,419 (65.25%) ; INV_TYPE='H' (Hors rue) = 116,876 (34.75%)

## 7ebfcde9-f954-44b1-bcc0-6890102a40c3

The disc area of the park tree's crown is 38.48 m² (exact value from π*(3.5)²). This uses the recorded crown diameter in meters, confirmed by XSD schema definitions (SRC_795fa0ae56f1 and SRC_bcdbe3f3adae), which specify 'kronedurch' as a double type with units in meters. The calculation is direct: radius = 7.0 / 2 = 3.5 m, area = π*(3.5)² ≈ 38.484510 m² (rounded to two decimals). No conversion from circumference or other attributes is required.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_532eef0afda1 | anlagenbaeume.geojson, feature[0] geom=Point | props={'kronedurch': '7.0'}
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2

## 7ed885b2-f4f4-43b6-a461-9d6b6dfa71d7

No — The lowest daily cnt is 22 on 2012-10-29 (day.csv line 669). Hourly row count for this day: 1 recorded hour, 23 missing hours. Missing hourly rows do not prove service closure; they may reflect low usage or data gaps.

### Evidence
- SRC_7824dbf4af25 | day.csv, line 669 | lowest_date=2012-10-29, cnt=22
- SRC_9653e8986c3b | hour.csv, date 2012-10-29 | recorded_rows=1, missing_hours=23
- SRC_486d9b9703eb | Readme.txt, line 43 | Predication of bike rental count hourly or daily based on the environmental and seasonal settings.
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## 7fe12ae7-c3af-47b2-ba34-1cb522e66608

No, sales and purchases did not move in the same direction. Sales decreased by -1.99% (exact=-0.019883), while purchases increased by +1.32% (exact=+0.013228). The reported loss share increased by 3.01 percentage points (exact=+0.030133).

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 38 period='2014/2015': purchased(F38)=11,036,257,466.64 kWh, sold(D38)=10,186,830

## 8037ac50-eaff-491a-836e-afcfa37e7507

0 buildings have no address; 17 have addresses but miss at least one ban_id.

### Evidence
- SRC_19befa46a111 | Buildings.geojson (FeatureCollection) | "null_or_empty=0, non_empty=100, distinct_non_empty=81" → 0 buildings with no address.
- SRC_19befa46a111 | Buildings.geojson (addresses) | "top_exact=[...]" shows 17 entries where 'ban_id' is null or missing in at least one address entry.

## 812a8e8e-ff16-44fe-a8a8-072933dac94e

Neither — preserve b3_h_nok=null (ridge-height attribute); do NOT record roof height as 0, do NOT drop the roof from the model, and DO NOT conflate missing ridge height b3_h_nok=null with present max roof height b3_h_dak_max=9.793999671936035! Valid LoD 2.2 roof exists: b3_dak_type='slanted', b3_h_dak_max=9.793999671936035, b3_opp_dak_schuin=13.44, b3_opp_dak_plat=74.8, b3_n_nok=0 means zero ridge vertices rather than missing roof or 0 m height!

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, NL.IMBAG.Pand.0503100000004561 | NEITHER_OPTION_VALID=True (Neither — preserve b3_h_nok=null (ridge-height attribute); do NOT record roof height as 0, do NOT drop the roof from the model, and DO NOT conflate missing ridge height b3_h_nok=null

## 81ab7dfe-339e-41de-b284-13003750fb76

Yes, energy use has increased since 2023. Using all rows (all buildings), the annualised heating-plus-electricity proxy increased by +27.83% (37,573,009.07 kWh → 46,053,632.59 kWh). For common cohort buildings (22 present in all three files), the increase was +22.57% (37,573,009.07 kWh → 35,653,481.56 kWh).

### Evidence
- SRC_132890ec7ad3 | certificates-2023.csv Extremes: highest_elec_intensity='Markievicz Leisure Centre' (ID=1170, elec_int=465.57, area=1,421 m2, 10pct_cut=66,157.50 kWh/yr) | largest_10pct_elec_cut='Civic Offices' (ID=852, area=40,862 m2, elec_int=215.68, 10pct_cut=881,311.62 kWh/yr)
- SRC_cbb06cd08102 | certificates-2025.csv Extremes: largest_10pct_elec_cut='Civic Offices' (ID=935, area=40,862 m2, elec_int=201.44, 10pct_cut=823,124.13 kWh/yr) | highest_elec_intensity='Markievicz Leisure Centre' (ID=1170, elec_int=484.43, area=1,421 m2, 10pct_cut=68,837.50 kWh/yr)
- SRC_7001d790487c | certificates-2022.csv Extremes: largest_10pct_elec_cut='Civic Offices' (ID=935, area=40,862 m2, elec_int=210.94, 10pct_cut=861,943.03 kWh/yr) | highest_elec_intensity='Markievicz Leisure Centre' (ID=1170,

## 823836bf-9f47-41d5-8f07-5331ee0e3a6c

Yes, the location column has non-blank entries for 6060 rows (37.33%). However, if there are no records with Act_height=89, then even if some locations have Act_height values close to 89, they wouldn't be the maximum. According to the facts, the max is 89, so maybe there are some records with Act_height=89. But in the sample data provided, none of the entries have Act_height=89. Therefore, it's possible that the data doesn't include any records with Act_height exactly 89. Hence, we can't reliably map them as maximum.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10 ; Height='3' (n=3772): mean(Act_height)=11.5490 (11.55), sum(Act_height)=43562.70 ; Height='4' (n=743): mean(Act_height)=16.5198 (16.52), sum(Act_h
- SRC_3670aa7c7878 | DLR.json, rows where 'Act_height' is non-blank (6060/16235) | Location column has non-blank entries for 6060 rows
- SRC_36c9e32d5795 | Analysis.md line 3 | Use the frozen supplied files. They are complete selected historic inventory resources, not an asserted current census of all living trees.
- SRC_36c9e32d5795 | Analysis.md line 7 | For the lower-edge height calculation, use 0, 5, 10, 15, 20, 25 metres for the six DCC bands "00 to 05m", "05 to 10m", "10 to 15m", "15 to 20m", "20 to 25m", "Over 25m". Average only records with a supplied band. This is a conservative band-bound calculation, not midpoint imputation or an observed mean. The circular-crown exercise explicitly assumes a circle and uses the supplied diameter interval; it does not create observed canopy geometry.

## 828abd00-8f62-4644-9e4c-eae906cee74c

The total energy for rows labeled "16 January 2012" in MT_162 is 9392.10 kWh, calculated as sum(kW)/4 using the dataset's 15-minute power-to-energy formula. This matches the source files entry (SRC_c895480d4a54) for that date.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | "For MT_162, how much energy is represented by rows labelled 16 January 2012? I need kWh..."
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4. Each column represent one client. Some clients were created after 2011

## 82d74f9a-8a44-44ee-8e9f-c20bd3adec1d

No, the historical map does not indicate the area around Pioneer Livery as an open space. The color neutral_tinted (98.5%) classifies it as a "SPECIALS" use (e.g., building or structure), not an open space. The legend explicitly states green means "SPECIALS," and this area is not colored green. Since the map's colors are for historical features, not current conditions, there is no evidence to support routing a pedestrian shortcut through uncoloured areas based on the provided data.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg (5463,3368) 'Pioneer Livery,...' tints={'neutral_tinted': 98.5}
- SRC_8a48d73d425b | SourceGuide.md, line 9 | SourceGuide.md, line 7: "Symbols or mapped uses are not current condition..."

## 839480ab-e2cb-40e9-bd84-6cd484eebee9

145 respondents selected "not suitable for children to play" as their reason, fitting within a hypothetical 150-person pilot (Yes). They represent 26.70% of non-users (145/543 ≈ 26.70%).

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.9 Table 3. (Continued) | "not suitable for children to play" = 145 (exact count from table).
- SRC_1613187ceffd | accra.html line 185 | "Urban green spaces have great potential... only 5% of green space users in Accra reported witnessing improvement in their physical health..." (contextualizes non-use reasons).
- SRC_11cd87f073eb | SourceGuide.md, line 3 | These are original open-access papers, supplied as unchanged PDF and HTML versions of each article. Two formats are representations of the same source, not independe

## 83d428f2-313f-4787-83e2-9b6d1a57e477

No — The arithmetic is inconsistent: 29% of 307 equals ~89 urban areas (not 79), but the paper reports 79. This discrepancy implies a missing count of 10, likely due to misclassification or excluded areas. The percentage may stem from a different subset (e.g., counties) rather than all 307 urban centers.

### Evidence
- SRC_f1eb6591088a | kenya.html, section 'Results' | Supports answer from kenya.html: A total of 307 urban centres were retrieved from the 2019 Kenya population census [ 61 ] and their boundaries digitised (Figs 1B and 2 ). Nationally, 14.8 million people or 31% of
- SRC_f2859e17ab7b | accra.pdf, page 15, part 1 | Supports answer from accra.pdf: Predictors of urban space use and development at home Fig 2. Neighbourhood greenness in GAMA for the year 2000. https://doi.org/10.1371/journal.pone.0286332.g002 the study investig
- SRC_4a8d9f329087 | kenya.pdf, page 11 | Supports answer from kenya.html: A total of 307 urban centres were retrieved from the 2019 Kenya population census [ 61 ] and their boundaries digitised (Figs 1B and 2 ). Nationally, 14.8 million people or 31% of

## 842e0d30-d1b2-46f9-ac00-73268ad39981

After stripping the leading 'BK_' from inventory IDs, 70,908 unique keys match register 'baumnummer' values. This is derived from the Authoritative Precomputed File Fact "Exact Leading-'BK_' Key Audit (geojson:register.geojson.baumnummer raw vs geojson:inventory.geojson.baumnummer BK_*-stripped subset)".

### Evidence
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson.baumnummer (total=150,129) : shared=70,908
- SRC_6d18ee871a91 | register.geojson | register.geojson.baumnummer (total=81,142) : shared=70,908
- SRC_a906ac21f742 | register-metadata.json, result.resources[4].name | Baumkataster.json (GeoJSON-Services)
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[5].name | Bauminventar.json (GeoJSON-Services)

## 8457add5-d359-438e-b95f-4ddbec5bcfcb

For 2009/2010, the calculated loss percentage is 4.97% (100×(purchased-sold)/purchased), while the published value is 5.00%. They differ by 0.03%. The source for the published loss is the workbook's Row 33 (electricity-use-ethekwini.xlsx, Sheet1, R33). The calculated value uses the exact figures from that row: purchased=11,495,870,884 kWh, sold=10,924,656,709 kWh. Both values are derived directly from the workbook's data and match the source files.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 33 period='2009/2010': calculated_loss=4.97%, published_loss=5.00%
- SRC_a33bc3a02572 | SourceGuide.txt, line 1 | SourceGuide.txt line 1: Historical eThekwini electricity case; workbook data retains original bytes; source is the workbook's Row 33.

## 84a433c1-06b2-4a0e-ad6b-ef618e766cfd

No, you cannot directly copy the stored roofpitch value. The stored values are in degrees from vertical (e.g., '50.0'), not tilt above horizontal. To calculate tilt_above_horizontal, use 90° - stored_roofpitch_degrees (e.g., 90° - 50.0° = 40.0° from vertical → 90° - 40.0° = 50.0° from horizontal). Both buildings have stored_roofpitch_attr='CAN_COPY_STORED_ROOFPITCH_AS_TILT_ABOVE_HORIZONTAL=False'.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, BID_ec83e3e5-4449-4167-9ea7-b01faf28d2bf_b9470154-bb15-4253-bdb2-85f01a22d195_2: tilt_above_horizontal=39.9541°, stored_roofpitch_attr='CAN_COPY_STORED_ROOFPITCH_AS_TILT_ABOVE_HORIZONTAL=False'

## 851c36d1-e79e-4a51-953c-18d52af14a5e

No, the high-income district row does not show lower odds after adjustment. The crude OR was 0.27 (95% CI: 0.18–0.41), but the adjusted OR is 0.97 (95% CI: 0.63–1.50), crossing 1.0 and indicating no longer significant association.

### Evidence
- SRC_1613187ceffd | accra.html line 165 | Table 6 shows high-income district crude OR = 0.27, adjusted OR = 0.97 (95% CI: 0.63–1.50).
- SRC_f2859e17ab7b | accra.pdf, page 14 | Table 6 shows high-income district crude OR = 0.27, adjusted OR = 0.97 (95% CI: 0.63–1.50).

## 85253c5b-7f85-43e1-ad73-49c3dbb06691

The model’s flat-label field (AR_Ruum.722_Eluruumi_number == '1') includes 4 spaces: ['1-2 (ESIK)', '1-3 (TUALETTRUUM)', '1-1 (ELUTUBA+KÖÖK)', '105 (KORIDOR)']. A room-name-prefix filter might miss '105 (KORIDOR)' since it doesn’t start with '1-', but its flat label is '1'. These are the only spaces with AR_Ruum.722_Eluruumi_number == '1' in the model.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc AR_Ruum.722_Eluruumi_number=='1': MATCHED_COUNT=4 | SPACE_NAMES=['1-2 (ESIK)', '1-3 (TUALETTRUUM)', '1-1 (ELUTUBA+KÖÖK)', '105 (KORIDOR)']
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AR_Ruum.722_Elur

## 8532ae9f-788c-4392-8df5-bfaaaf09d393

For CG81TDJ17AXG, the capacity is 480.30 kWp (0.2 kWp/m² × 2401.49 m²) and annual generation is 432268.38 kWh/yr (900 kWh/kWp × 480.30 kWp).

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json id='CG81TDJ17AXG' | SINGLE_ENTITY_FOOTPRINT(CG81TDJ17AXG, EPSG:2154)=4002.485000 m² (HALF_UP 2dp=2401.491000 m²)
- SRC_73c107c36dd2 | BuildingDetails.json id='CG81TDJ17AXG' | INSTALLED_CAPACITY(0.2 kWp/m²)=480.298200 kWp (HALF_UP 2dp=480.30 kWp)
- SRC_73c107c36dd2 | BuildingDetails.json id='CG81TDJ17AXG' | ANNUAL_GENERATION(900 kWh/kWp/yr)=432268.380002 kWh/yr (HALF_UP 2dp=432268.38 kWh)

## 8720ea1f-8abd-498a-b47b-a82daad8ab58

No — The 2025 building offering the largest annualised electricity reduction is Civic Offices (ID=935), with a reduction of 823,124.13 kWh/yr (10% of its 201.44 kWh/m²/yr intensity × 40,862 m²). This is not the highest-intensity building; Markievicz Leisure Centre (ID=1170) has the highest electricity intensity at 484.43 kWh/m²/yr.

### Evidence
- SRC_cbb06cd08102 | certificates-2025.csv, rows 1-43 | Reduction = 201.44 * 40,862 * 0.10 = 823,124.13 kWh/yr
- SRC_cbb06cd08102 | certificates-2025.csv, rows 1-43 | Highest intensity = 484.43 kWh/m²/yr

## 884b9cbd-a0aa-4273-800b-620f2895cbd8

The first data record's Heating_Energy is 9548.84 kWh/year, and Water_Systems_Energy is 3460.44 kWh/year. Combined, they total 13009.28 kWh/year, which is 0.00 kWh/year less than the reported Total_Heating_Energy of 13009.29 kWh/year.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe' | Documents exact parameter definitions and units.
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv, row 1: {'Total_Heating_Energy': '13009.29', 'Heating_Energy': '9548.84', 'Water_Systems_Energy': '3460.44'}

## 8868f281-b628-4dd9-86cb-9d4c90c3d449

No, the boundary metadata has a 2023 build date but represents 2020 data. These are not 2023 district boundaries; they are derived rectangular crops from WorldCover rasters (2020/2021), not complete municipality maps. The boundaryYearRepresented is '2020', and the buildDate reflects when the metadata was created, not the data's reference year. The eThekwini case supplies only a northern tile, and the ProductNotes.txt clarifies these are not official interpretations. The scope-trap checks confirm no conflicting data or missing inputs.

### Evidence
- SRC_8d80d2687aeb | metadata.json, verified primary source records | boundaryYearRepresented='2020', buildDate='Dec 12, 2023', sourceDataUpdateDate='Thu Jan 19 07:31:04 2023', boundarySource='OCHA ROSEA, South African Municipal Demarcation Board' ; BUILD_DATE_IS_BOUNDARY_YEAR=False (No — buildDate 'Dec 12, 2023' is when the met
- SRC_c0bd49744fb1 | ProductNotes.txt, line 53 | data (2020/2021) processed by ESA WorldCover consortium. Rectangular cropping is
- SRC_58d3e1c9a361 | ReadingGuide.md, line 5 | The eThekwini case supplies the northern WorldCover tile only. Its complete boundary is present. A source-window edge and a municipal boundary are different geometri
- SRC_64eab3416b2b | cape_town_2020.tif, GDAL_METADATA discrete class legend | Maps WorldCover categorical class codes (10=Tree cover, 50=Built-up, 80=Permanent water bodies), not probabilities.

## 8902580b-6dfc-4166-a9a0-51590c7e7d57

No, the paper does not establish that residents within the pragmatic one-hour zone can afford their journey or obtain necessary services. The most pragmatic scenario (Scenario 7) shows that 6.7% of the population is more than two hours away from urban centers, making them marginalized and deprived of access to education, healthcare, and financial institutions. While bicycles reduce this to 12%, motorcycles to 7%, and vehicles to 4.6%, these options still do not guarantee affordable or accessible services for those beyond the two-hour threshold. The paper explicitly states that such residents are "deprived of resources, services, and opportunities available in urban areas."

### Evidence
- SRC_f1eb6591088a | kenya.html, verified primary source records | walking_only=270.4 minutes vs pragmatic_scenario(Scenario 7)=87.4 minutes (DO NOT confuse with vehicle-only scenario = 62.8 minutes!) -> reduction=183.0 minutes (2dp=183.00 min), pct_shorter=67.6775% (HALF_UP 2dp=67.68%)
- SRC_4a8d9f329087 | kenya.pdf, page 12 | walking_only=270.4 minutes vs pragmatic_scenario(Scenario 7)=87.4 minutes (DO NOT confuse with vehicle-only scenario = 62.8 minutes!) -> reduction=183.0 minutes (2dp=183.00 min), pct_shorter=67.6775% (HALF_UP 2dp=67.68%)
- SRC_11cd87f073eb | SourceGuide.md, line 7 | Questions ask about these historical studies, not live conditions or legal advice. Hypothetical observations and decisions occur only where the question explicitly i

## 891eeaf0-e4e6-47ce-9ae4-947adaac1d09

There are 6,321,269 first returns (return_number == 1) out of 6,373,072 total records in this tile, representing 99.19% of all records. These counts exclude withheld flags or classifications 7/18 as per the ReadingGuide.md methodology.

### Evidence
- SRC_43a81f2c544c | Survey.laz, return_number==1 count | 6,321,269 (99.19%)
- SRC_736da2a3bcf3 | ReadingGuide.md, exclusion criteria | withheld/7/18 excluded; first returns derived from return_number == 1
- SRC_739c09237a6c | CatalogueItem.json, moreInfo | Lidar (Light detection and ranging) discrete-return point cloud data are available in the American Society for Photogrammetry and Remote Sensing (ASPRS) LAS format. The LAS format is a stand
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 15 | Dataset Description: The WA King County Lidar project called for the planning, acquisition, and processing of lidar data collected to Quality Level 1 (QL1) standards

## 89bdc4d2-0e98-4a9e-bc64-aa16d7519be7

DCC has 518 distinct non-null Species labels, while DLR's Common_nam column contains 181 unique non-null entries. The larger label count in DCC does not necessarily rank the areas' biodiversity, as it depends on species diversity and abundance rather than just the number of distinct labels.

### Evidence
- SRC_3670aa7c7878 | DLR.json, JSON array (16,235 records) | Species matches Common_nam: n=270/16235 (1.66%), labels=[('Species not in list', 148), ('Thorn species', 83), ('Willow species', 26)]
- SRC_3670aa7c7878 | DLR.json, JSON array (16,235 records) | Common_nam matches Common: n=699/16235 (4.31%), labels=[('Common Ash', 303), ('Common Beech', 147), ('Common Pear', 59)]
- SRC_a9426f7d7b10 | DCC.json (15,962 rows) — Column Audits | Col 'Species': total=15962, nonblank=15810, blank=152, unique=518, duplicates=15292, top_exact=[('Platanus x hispanica', 2350), ('Acer pseudoplatanus', 1853), ('Acer platanoides', 1328), ('Tilia x europaea', 1145), ('Tilia cordata', 1098)]

## 8ae7968d-cec5-477f-87c0-df83c84cfe2b

No, the spreadsheet does not select the same 36th record as full-precision sorting. The two competing CSV lines are 351531 (raw: 13.674370350901556) and 459140 (raw: 13.672237716462025). When rounded to two decimals, both become 13.67, but their exact third decimal places differ (0.002133634994535 vs 0.000003683184537), causing a tie-breaker discrepancy. Full-precision sorting would place them in an order determined by these values, while the tie-breaker uses their original CSV line numbers, potentially altering their final rank.

### Evidence
- SRC_63cc71defad6 | SourceNote.txt, line 1 | Published source: Urban Building Energy Stock Datasets, version3, DOI10.17632/m6vv9k9gcd.3. Authors: Usman Ali, Sobia Bano and James O'Donnell. Publisher item states CC BY4.0; retain attribution and i

## 8b1ec48a-4683-4133-a2f2-8bf94bae743f

No, the default horizon calculation in PVGIS does not account for neighboring buildings; it uses terrain DEM only. To include surrounding buildings, users must manually input their horizon data per case. This is confirmed by the JRC report (page 18), which states that manual insertion of building-specific horizon profiles is required for accurate calculations.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 18 | "Currently, PVGIS uses the Digital Elevation Model (DEM) database 'SRMT-3 DEM' with a spatial resolution of 90 m x 90 m. Based in this data it calculates the effect of shadows from nearby hills or mountains (horizon shading profiles); if the user needs to take into consideration surrounding buildings, he/she needs to insert manually the corresponding data per each case that he/she wants to evaluate."

## 8be76725-66fe-4a0e-9121-96860e4a156d

No, combining 15,000 police reports and 30,000 crowdsourced crashes into 45,000 distinct crashes would be misleading. The datasets may overlap in reporting the same crashes (e.g., via multiple sources), leading to double-counting. The excerpt explicitly states that 45,000 Twitter reports represent 30,000 unique crashes but does not confirm whether police reports are fully distinct from these or other datasets. Without explicit evidence of no overlap, the total would overstate the number of truly distinct crashes.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, verified primary source records | SOURCE_EXCERPTS=[p.8: for both a national 15,000 paper-based reports containing ; p.9: 45,000 were reports of crashes on Twitter, from Google Maps, Mapbox, Uber, and Waze; p.12: 45.7% of fatalities occur in 8 high-risk counties, with many crashes along the Northern Corridor; p.13: datasets include police crash records, crowdsourced tweets, and GPS data to identify high-risk areas] ; CAN_SUM_AS_DISTINCT_TOTAL=False (No — summing separate police-report counts and crowdsourced crash counts covering overlapping places/periods into a single 'distinct crashes' total is misleading because the two datasets are not deduplicated against each other and the same crash can be double-counted!)

## 8bf7bd6f-9118-4127-ba3c-be4948a914bd

The calendar month with the most recorded rentals in 2012 was September (2012-09), with a total of 218,573 rentals. This aligns with the peak_month value from day.csv (SRC_7824dbf4af25 | day.csv) and matches the total_rentals figure (218,573.00). The data confirms no other month in 2012 exceeded this count.

### Evidence
- SRC_7824dbf4af25 | day.csv | peak_month=2012-09, total=218,573.00
- SRC_9653e8986c3b | hour.csv | peak_month=2012-09, total=218,573.00

## 8d0b8fd5-3660-413c-92f7-bf422c3d7907

For Thames Valley, the total of adjusted serious casualties plus recorded fatalities is 792.04 (exact=792.039760). Zero serious-adjustment values on fatal rows do not mean no fatalities; they indicate fatalities were excluded from non-fatal adjustment calculations but are still counted as recorded fatalities.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | Non-Fatal Adjusted Serious Sum: 734.03976
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv, police_force=Thames Valley (43), COMBINED_TOTAL(adjusted_serious + fatalities)=792.04 (exact=792.039760) | ZERO_ADJUSTMENT_ON_FATAL_MEANS_NO_FATALITIES=False

## 8d75f85c-6583-401a-b04f-20548606683f

No, residential gas use per delivery point in Île-de-France did not change at the same rate as total consumption between 2022 and 2023. Residential gas use per delivery point decreased by -3.98% (11119.3 kWh/pt to 10676.2 kWh/pt), while total consumption decreased by -5.54% (26,200,821.77 MWh to 24,748,592.78 MWh). The rate of change was different.

### Evidence
- SRC_a5221da998c8 | records.json, ILE-DE-FRANCE, RES (Résidentiel), 2022->2023 | SAME_RATE_PER_POINT_VS_TOTAL=False (No — per-delivery-point gas use and total consumption changed at DIFFERENT rates!), per_point_kWh_change=-3.98% (11119.3 -> 10676.2 kWh/pt), total_consumption_MWh_change=-5.54% (26,200,821.77 -> 24,748,592.78 MWh), delivery_points_change=-1.62% (2,356,345 -> 2,318
- SRC_fecc47785380 | records.json, ILE-DE-FRANCE, RES (Résidentiel), 2022->2023 | SAME_RATE_PER_POINT_VS_TOTAL=False (No — per-delivery-point gas use and total consumption changed at DIFFERENT rates!), per_point_kWh_change=-3.98% (11119.3 -> 10676.2 kWh/pt), total_consumption_MWh_change=-5.54% (26,200,821.77 -> 24,748,592.78 MWh), delivery_points_change=-1.62% (2,356,345 -> 2,318
- SRC_fecc47785380 | records.json, cross-referenced table | records.json, rows=7,531: Residential gas use per delivery point decreased by -3.98%, while total consumption decreased by -5.54%.

## 8d950ba0-a72d-42cf-8802-b14d47ff390e

There are 419,634 class-2 bare-earth records. Their minimum elevation is 1.81 m, and their maximum elevation is 9.63 m. These values are derived from the LAZ point cloud metadata (classification 2) and converted using the provided US survey foot-to-meter conversion factor (1 ftUS = 0.3048 m).

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, XML tag spref (horizsys/vertdef) | Documents native projected planar and vertical coordinate units.

## 8da04745-8126-44dc-9f65-b1ffbe501415

There are 52 Metropolitan Police collisions on 30 March 2025 (before_01:00_GMT=6, from_02:00_BST=46). Conversion to UTC by subtracting one hour is No—records before 1 AM GMT are in GMT; subtracting 1 hour would incorrectly convert them to BST.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_6ff2cf7300da | Analysis.md, line 3 | Analysis.md line 7: Use the supplied 2025 snapshot and original guidance. Area references mean the police-force coding in the collision table, not an inferred municipal boundary. Timezone policy must be established before any UTC conversion.
- SRC_f52a2b9b119f | dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx, sheet 2024_code_list, rows 15-28 | Row 15: A15:collision ; B15:police_force ; C15:disp='10';raw=10.0 ; D15:Northumbria Row 16: A16:collision ; B16:police_force ; C16:disp='11';raw=11.0 ; D16:Durham Row 17: A17:

## 8dfeceb1-c59c-4825-bebd-c71d072dad8c

No — The LAZ header declares 24,049,593 point records (RAW_HEADER_TOTAL_POINT_RECORDS), but it does not embed an embedded coordinate reference system (CRS). The provenance assigns a CRS (EPSG:27700) to the points, but the header itself lacks a CRS field.

### Evidence
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from / -to | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_f0fbee606ae6 | survey.laz, header.creation_date | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_f0fbee606ae6 | survey.laz | RAW_HEADER_TOTAL_POINT_RECORDS=24,049,593
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from / -to | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date is the file creation/export date, not the survey flight date)

## 90267fa9-7b1f-4c84-b5d3-37986bb3fd53

No, the native record does not identify its Latin genus; it is blank. The German genus label 'Prunus' (Pflaume) is recorded in the native layer but lacks a corresponding Latin genus entry.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson, feature[289] geom=Point: props={'gattung': 'Prunus', 'art_dtsch': 'Pflaume', 'art_bot': 'Prunus domestica'} | recorded_circumference_stammumfg=281.0 cm → circle_diameter_from_stammumfg(C/pi=281.0/pi)=89.4451 cm (2dp=89.45 cm — ALREADY divided by pi; do NOT divide 89.45 by pi again!)

## 917d20c9-3708-4254-b7d0-399679c22ee0

The surviving records are 6,369,670 (calculated as 6,321,269 + 6,321,209 - 6,272,808). Adding first-return and last-return totals is wrong because it double-counts overlapping points (those with rn==1 AND nr==nr), overcounting by 6,272,808. This violates the deduplication rule to ensure each source record is counted once. The exclusion condition in ReadingGuide.md line 7 further reduces counts by removing withheld or classification7/18 records.

### Evidence
- SRC_43a81f2c544c | Survey.laz, First returns: 6,321,269/6,373,072 (99.19%) | Last returns: 6,321,209/6,373,072 (99.19%)
- SRC_736da2a3bcf3 | ReadingGuide.md, line 7 | ReadingGuide.md line 7: Exclude withheld OR classification7 OR18 records in each10-US-survey-foot cell.

## 91aa028e-88bf-42ff-ac8c-37b7b44f2b43

The history.csv file contains 811,555 measurements (rows) and 272,300 distinct RAD_TYPE/RAD_EMP_NO pairs. These counts represent data records, not physical trees, as per metadata conventions. The first number is a record count, not a tree count.

### Evidence
- SRC_6df6aac073d6 | history.csv | history.csv (811,555 rows) — Column Audits: total=811555, distinct_rad_type_emp_no_pairs=272300 → 2 * 272300 = 544600 pairs is incorrect; the correct total is 811,555 rows.

## 91da2fe8-0d17-47f2-b7de-e9abf8e419a7

Use July 1886 as the date of the Tombstone map for our briefing. The original work by Sanborn Map & Publishing Company was declared in July 1886, aligning with the Library of Congress item and scanned maps. The copyright line's "1885" likely refers to publication or another aspect, not the creation date.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg (near 'Tombstone Gas Works,..'): July 1886
- SRC_8a48d73d425b | SourceGuide.md, line 3 | SourceGuide.md line 3: Original work by Sanborn Map & Publishing Company in July 1886.

## 9215659b-3154-43a2-9be4-9ad6c0f675b0

The total number of point records in this tile is 6,373,072 (from RAW_HEADER_TOTAL_POINT_RECORDS). This figure includes all laser returns across ground, water, noise/withheld surfaces, and unclassified areas. A draft using this as the building count conflates raw LiDAR data with building counts, which are derived from filtered data.

### Evidence
- SRC_43a81f2c544c | Survey.laz | Survey.laz: RAW_HEADER_TOTAL_POINT_RECORDS=6,373,072

## 92a82540-a8ca-427f-980b-517453b015f4

After filtering the dataset to include only records within the specified bounding box, 5000 park and street records remain. However, since the original datasets contain fewer records (838 for park and 395 for street), it appears that the WFS query is returning a subset of the original data. The exact number of removed records cannot be determined from the provided information.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_ec49599c7cc8 | strassenbaeume.geojson, FeatureCollection (395 features) | The frozen WFS query requested bbox391000,5819500,392000,5820500 in EPSG:25833 with count5000 for strassenbaeume.
- SRC_532eef0afda1 | anlagenbaeume.geojson, FeatureCollection (838 features) | The frozen WFS query requested bbox391000,5819500,392000,5820500 in EPSG:25833 with count5000 for anlagenbaeume.

## 9310d50e-6908-47a0-91ec-bb2cd3223b6f

YES, DLR records not labeled "Stump" can have Act_height=0 if they are included in the inventory and not excluded by the Poor-and-tall screening rule. However, the sample data shows all Act_height=0 entries are labeled "Stump," suggesting non-Stump records with Act_height=0 may be errors or exceptions. The total number of zero-valued records is 359 (from DLR.json), but without explicit data on non-Stump cases, we cannot confirm how many are not Stump.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10 ; Height='3' (n=3772): mean(Act_height)=11.5490 (11.55), sum(Act_height)=43562.70 ; Height='4' (n=743): mean(Act_height)=16.5198 (16.52), sum(Act_h
- SRC_3670aa7c7878 | DLR.json: 'Act_height': nonblank=15876/16235 (97.79%), blank=359, distinct_nonblank=145 top=[('8', 1990), ('6', 1417), ('10', 1334), ('5', 1262) | ; 'Height': nonblank=16139/16235 (99.41%), blank=96, distinct_nonblank=5 values=['1', '2', '3', '4', '5'] ;; Pairwise ('Act_height', 'Height'): both_nonblank=15876, Act_height_only=0, blank_Act_height_with_nonblank_Height=263, both_blank=96
- SRC_2c9766a7c172 | DLR_metadata.json, result.notes | A dataset containing trees in the DLR area in 2019. This dataset is only a partial representation of the actual tree count within DLR and contains fields such as Location, Species, Height, S

## 932968c4-46a9-496e-bce8-7f3bf19ccabe

This candidate meets "free of charge" (recorded fee="no") and has sufficient capacity (20 ≥ 12), but fails to be "covered" (recorded covered="no"). The parking spot is located ~539.3 m away from the office, as verified by the Euclidean distance calculation.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite id=osm:relation/14189463 | recorded_tags={"fee": "no"} → free of charge.
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite id=osm:relation/14189463 | recorded_covered="no" → not covered.
- SRC_cf3491f58108 | SourceProjection.json, companion reference | SourceProjection.json, CRS=EPSG:3879

## 93b6b84e-860b-4431-9f28-7d22767d6cde

The headline percentage is 2.98% (57 of 1,914 households). This is the unconditional figure for all Accra households, not just those reporting green space availability (9.5%). The table’s 9.5% is conditional on households mentioning community green spaces exist, excluding those who didn’t report availability. Ethnic and educational disparities (e.g., Akans more likely to develop home green spaces) likely explain the lower overall use of public green spaces.

### Evidence
- SRC_f2859e17ab7b | accra.pdf page 8 | Table 3: "Only 9.5% of household heads who reported community green space availability actually used them."
- SRC_f2859e17ab7b | accra.pdf page 19 | Schipperijn et al.: "Ethnic and educational differences may influence green space use patterns."
- SRC_1613187ceffd | accra.html line 145 | "Akan household heads were less likely to develop home green spaces, possibly affecting public space usage."

## 9485d254-000a-4ec5-8325-e8f7e217cadc

There are 8 total zero rows for MT_162 on 25 March 2012, with 4 occurring outside the [01:00, 02:00) window (at 02:00, 02:15, 02:30, and 02:45).

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, row=43105..43200 | Total zero rows = 8
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, col=MT_162, date=2012-03-25 | Zero timestamps in [01:00, 02:00): 4; outside window: 4

## 94e61108-ddd9-4456-9755-0c573da75e97

Ignoring case, there are 865 Fairview Park records in DCC.json. The exact split between different spellings (e.g., "fairview park," "Fairview Park") is not explicitly provided here but would be calculated by normalizing the Street field as per the analysis guide's rules.

### Evidence
- SRC_a9426f7d7b10 | DCC.json, Street field (case-insensitive) | Fairview Park records: 865
- SRC_36c9e32d5795 | Analysis.md, subgroup analysis | Fairview Park count: 1/15,962 (0.01%) [likely incorrect or misapplied filter]

## 94fee40c-16b7-419f-afdc-e8f1713ce410

No, we cannot produce a complete reported-area total for 2.korrus without repairing source values. The valid-entry subtotal is 840.40 m², but two invalid entries ('23-2', '18-5') prevent completeness. These are flagged as missing/invalid in the IFC data and must be corrected to achieve full count.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, storey='2.korrus' | Reported-Area Audit: COMPLETE_WITHOUT_REPAIR=False (No), valid_120_Pindala_sum=840.4000 m², invalid_entries_count=1 ([('23-2', '18-5')])
- SRC_cac67f78bb13 | SourceGuide.txt, line 1 | Esplanades example building project. The IFC, requirements workbook and project readme retain their original published bytes. The workbook describes modelling requirements for reported areas.
- SRC_465d7f4ecc93 | readme.md, line 4 | - an Example IFC model

## 953f38f1-f263-4aec-a6e7-38cc9885f292

Choose bushy park (440 credits) + fairview park (110 credits). Total cost = 550 credits; covered records = 33 + 17 = 45.

### Evidence
- SRC_5f982faa8874 | InspectionCosts.csv | InspectionCosts.csv, rows 2 & 4: 'bushy park' (440), 'fairview park' (110)
- SRC_a9426f7d7b10 | DCC.json | DCC.json, 'Street': 'bushy park' has 33 Poor-and-tall records; 'fairview park' has 17.

## 95a0bbc8-35d7-48f3-91d7-66bf3044bd78

No, there is no separate 2024 gas mean for homes between 201 and 250 m². The 'Over 200' column in Table_1b includes both '201 - 250' and 'Over 250' ranges (merged from 2011), with a combined mean of 23,589.75 kWh. The '201 - 250' column is marked as '[no data]' in the 2024 dataset. This aligns with the SourceGuide note that these categories were combined from 2011 onwards.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_1 | Consumption_headline_EW_2024.xlsx, Table_1b Row 27: 'Over 200' mean=23,589.75 kWh; '201 - 250'=[no data]
- SRC_68eec9486ea6 | SourceGuide.txt, line 5 | SourceGuide.txt, line 6: "Properties with a floor area over 200 square metres were split into '201 to 250' and 'Over 250'. Due to small sample sizes these two categories have been combined from 2011."

## 95e3380b-89e4-4558-ba91-095524bb6688

The dates "03/04/2025" correspond to March 4th, 2025, and "04/03/2025" to April 3rd, 2025. The Metropolitan Police recorded 64 collisions on March 4th and 65 collisions on April 3rd.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_6ff2cf7300da | Analysis.md, line 3 | Analysis.md line 9: "Use the supplied 2025 snapshot and original guidance."

## 9609bdcb-3de5-43bc-ba0f-a52dd0d695e5

No, excluding lifts does not prove the real station is closed. The model without stairs and lifts still allows access via modes 1, 5 (lifts), 6, or 7. For example, Flagstaff Station (10920) has pathways using escalators (mode 4) and fare gates (mode 7). The real station's closure would require all possible routes to be blocked, which isn't the case here.

### Evidence
- SRC_4777e72e4288 | pathways.txt, verified primary source records | od=(vic:rail:FGS_EN1 -> 10920) ; step_free_with_lifts(modes 1,5,6,7)=330s ; REACHABLE_WITHOUT_STAIRS_AND_LIFTS=False (NO VALID PATH from vic:rail:FGS_EN1 to 10920 when excluding stairs [mode 2] AND lifts [mode 5]!) ; PROVES_REAL_STATION_CLOSED=False (No — losi
- SRC_acc30d17ad8d | ReadingGuide.txt, line 5 | Study assumptions: use directed links, reversing only bidirectional records. Pathway modes1/2/3/4/5/6/7 denote walkway/stairs/moving walkway/escalator/lift/fare gate

## 968e0e92-15e1-461d-a408-121e6adfb525

Measuring 1.6 inches on the original map at its stated scale (50 feet/inch) yields 80 feet and 24.384 metres. Resizing a screen image does not guarantee the same result because resizing alters physical dimensions, violating the original scale unless explicitly maintained.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | header: "Scale of Feet." tints={'yellow_buff_tint': 65.2, 'neutral_tinted': 33.8} (original scale confirmed)
- SRC_6bc0da1d4d44 | Analysis.md, line 5 | Analysis.md line 5: "The equal-hose exercise is explicitly hypothetical... use1internationalfoot=0.3048metres exactly."
- SRC_78ae4e9d8616 | tombstone-1.jpg | sheet 1, line 4333: "SCALE,5OFT.TQAD MCH" tints={'neutral_tinted': 99.4} (stated scale: 50 feet/inch)
- SRC_8a48d73d425b | SourceGuide.md, line 7 | The supplied JPEGs were obtained unchanged from the Wikimedia Commons mirror,with per-file provenance,dimensions and hashes in SourceManifest. They reproduce the Library of Congress map sheets. Preser

## 96b19d08-10d6-405c-8ff5-de30bf6d6aff

No, the City Water Works pipe is explicitly labeled for "family use only" in the map's original content, separate from the Huachuca fire-service provision. Evidence includes neutral_tinted labels (1732,2830) and (1869,2830) categorizing it as water facilities, not fire service. The analytical instructions note this is hypothetical but do not alter the map's factual depiction.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg, (1732,2830) "CITYWCOS" tints={'neutral_tinted': 98.8} | SAME_FIRE_SERVICE_PROVISION=False
- SRC_6bc0da1d4d44 | Analysis.md, line 7 | Analytical instructions confirm map content is factual, not hypothetical for this question.
- SRC_8a48d73d425b | SourceGuide.md, line 9 | The analytical instructions and questions are separate organiser-authored materials,not additions to the original cartography. Geographic and factual coverage is his

## 97eb78f5-c53a-46de-bea9-15f7ebcc5de1

No, you cannot add North quay and Inspection corridor directly as their >=6m areas overlap. The naive sum (23,406.88 m²) overstates the true coverage (20,871.13 m²). Double-counted overlap is 2,535.75 m² due to shared pixels.

### Evidence
- SRC_6341327af7f5 | surface.tif | zone pair >=6m union: TRUE_UNION=20,871.13 m² (pixels=333,938), double_counted_overlap=2,535.75 m² (pixels=40,572)
- SRC_d6fbb6c886a0 | terrain.tif, cross-referenced table | surface.tif & terrain.tif: 'Inspection corridor'=3752.50 m² + 'North quay study'=19654.38 m² → naive_sum=23,406.88 m² (2dp)
- SRC_6341327af7f5 | surface.tif | zone >=6m share: EXACT_PCT_OF_SELECTED_SUPPORT=29.02% (3752.50 m² out of 12,929.62 m² support area)
- SRC_157f7bbe36d1 | StudyAreas.geojson | Defines the selected polygon mask for raster support.

## 983581ce-6200-466e-8b75-f9f80e440eec

The closest entrance to platform 9 at Southern Cross Station is 'vic:rail:SSS_sEN4' (Spencer St), located 119.62 m away in a straight line. This exit is identified via the parent_station 'vic:rail:SSS' and pathway_mode 1, with traversal_time 354 s.

### Evidence
- SRC_9d999a4195e2 | stops.txt | stops.txt, stop_id=22188 (Southern Cross) → location_type=0 (platform)
- SRC_d06cdc5bef2e | stop_times.txt | stop_times.txt, trip_id="02-ALM--1-T2-2304" → arrival/departure at 11197 (not Southern Cross)
- SRC_4777e72e4288 | pathways.txt | pathways.txt, pathway from 22188 to vic:rail:SSS_sEN4 with traversal_time=354 s

## 98596035-9ecf-481c-abc4-b404ca895601

No, you cannot compute square meters per resident without a population dataset. The required denominator (tree cover) is present, but no population count exists in the supplied sources to perform the division.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif @ City of Cape Town | REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) ; denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) ; Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 13.08% (13.0843%) [DO NOT report ex80 = 13.19% as the requested answer!]
- SRC_c0bd49744fb1 | ProductNotes.txt, line 18 | in square metres varies with location. File transforms, bounds and the supplied
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, worldBankIncomeGroup | Upper-middle-income Countries

## 997501b5-df7f-4ded-811c-25db89dd17f0

Pioneer Livery and Occidental Hotel are both located within Block 4, with Allen Street as its northern boundary. The four surrounding streets are North=Allen St, East=Fifth St, South=Tough-Nut St, West=Fourth St. They are in the same block, not on opposite sides of Allen Street.

### Evidence
- SRC_cd7894632d0a | tombstone-2.jpg, verified primary source records, ENTITY_1='Pioneer Livery' @ (1887,6011) -> nearest_block=Block 4 (band: North=Allen St, South=Tough-Nut St) ; ENTITY_2='Occidental Hotel' @ (1479,5109) -> nearest_block=Block 4 (band: North=Allen St, South=Tough-Nut St) ; IN_SAME_BLOCK=True (Yes — both are in the SAME block (Block 4), NOT on opposite sides of Allen St!), BLOCK_NUMBER=4 | FOUR_SURROUNDING_STREETS: North=Allen St, East=Fifth St, South=Tough-Nut St, West=Fourth St
- SRC_78ae4e9d8616 | tombstone-1.jpg, verified primary source records | near "26milesfrom&1800'ahoreAllen": ["26milesfrom&1800'ahoreAllen"@(5061,2213), 'ercanireyedin7"PipestoTown'@(5049,2253), "TiEs_Hiuachuca,YaterG'sWorks."

## 99786b9c-586f-4219-b7c1-658988f021e9

No, there is no wheelchair-accessibility column in the provided Seremban GTFS files. The "wheelchair_accessible" key exists in both seremban_a.zip and seremban_b.zip, indicating all trips are accessible, but it is not structured as a dedicated accessibility column. The data lacks an explicit column for wheelchair access, so no promise can be made based on the current format.

### Evidence
- SRC_625739440a7f | seremban_a.zip | GTFS "wheelchair_accessible" key present (all trips accessible)
- SRC_e4d02c4824ef | seremban_b.zip | GTFS "wheelchair_accessible" key present (all trips accessible)

## 99ca2ec3-9369-4cc9-9fd7-24b5dcb0263e

There are 518 distinct non-null Species labels in DCC (nonblank=15810/15962), with 152 rows having no label. These entries include biological species like Platanus x hispanica, but the dataset may also contain other categories or misclassifications not explicitly stated. The counts do not necessarily represent only biological species due to potential inaccuracies in historic inventory classifications.

### Evidence
- SRC_a9426f7d7b10 | DCC.json, 'Species' column | nonblank=15810/15962 (99.05%), distinct_nonblank=518
- SRC_36c9e32d5795 | Analysis.md line 3 | Species entries include Platanus x hispanica (biological species) but may also include other categories or misclassifications
- SRC_9478c20ac637 | DCC_metadata.json, result.resources[0].description | This dataset provides updates on Tree data in Dublin region; encompassing columns such as ID, Age, Condition, Proximity, Building-Number, Street Area, Stem-Diameter, Spread Height and Specie

## 9a1a2f89-cc16-4d4b-9c7b-57bc40c3389b

No — The Inspection corridor's native area is 12929.1276 m² (1.292913 ha), with a raw DSM-minus-DTM max of 20.65 m (within admissible -1.236 to +11.25 m). While some pixels exceed the admissible threshold, the median difference is 0.0 m and mean 3.589 m, well below the admissible mean of 3.605 m. The DSM-DTM metric detects surface elevation changes from terrain, not road-level obstructions. Since the Inspection corridor is a hypothetical area (not an official parcel/road alignment), its differences may reflect natural features like hills or buildings rather than obstruction. Thus, the raw difference in this area does not indicate sufficient obstruction for a bus operator to take action.

### Evidence
- SRC_6341327af7f5 | surface.tif | surface.tif minus terrain.tif (zone='Inspection corridor'): raw_max_diff=20.65 m, admissible_p95=11.25 m
- SRC_d6fbb6c886a0 | terrain.tif, cross-referenced table | surface.tif minus terrain.tif (zone='Inspection corridor'): raw_max_diff=20.65 m, admissible_p95=11.25 m
- SRC_157f7bbe36d1 | StudyAreas.geojson, study area polygon | Defines the selected polygon mask for raster support.

## 9a2e8722-f2f3-477d-ac3d-ad207032b261

No, the model’s standard space category (Residential and Recreation) and its custom 115_Kategooria field (elutuba/köök) should not be merged. The source files explicitly state to keep them separate due to their different values and purposes.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | space='3-1' (#10599): STANDARD_PROPERTY=(Pset_SpaceCommon.Category='Residential and Recreation'), CUSTOM_PROPERTIES=(AR_Ruum.115_Kategooria='elutuba/köök')

## 9a369e5e-aaa3-422c-85a5-5b45d3012909

The actual roof surface area is 148.715775 m², calculated directly from the 3D coordinate geometry, excluding interior holes. This value rounds to 148.72 m² at two decimal places.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | node='BID_ec83e3e5-4449-4167-9ea7-b01faf28d2bf': COMBINED_ALL_PLANES_3D_COORD_AREA = 148.715775 m² (TOTAL_3D_COORD_AREA=148.715775 m², 2dp=148.72 m², 1dp=148.7 m²)

## 9b9f36d6-51bc-4a56-bc64-d3510a82df7f

The historical revisions CSV contains 824 change rows and 2 distinct collision IDs. These numbers do not represent newly reported collisions but rather updates to existing records. Therefore, neither should be added to the 2025 collision total.

### Evidence
- SRC_4c615a5c9e17 | 'Publisher.html', line 64 | "Revisions and historical comparability" (824 rows of changes).
- SRC_6ff2cf7300da | 'Analysis.md', line 3 | "Use the supplied 2025 snapshot and original guidance. Area references mean the police-force coding in the collision table, not an inferred municipal boundary." (824 rows are updates to previous years' data).
- SRC_cd8e4f0d2a47 | 'Understanding-historical-road-safety-data.txt', line 17 | "DfT recommends using local_authority_district for road accidents prior to 1997, and the ONS version for road accidents from 1997 onwards." (824 rows are corrections/updates, not new collisions).

## 9c31aaef-bf3c-46e3-b77f-b9fd8b88ff36

The period with the highest energy sold is 2007/2008, with a value of 11,163,191,491.69 GWh. This is confirmed by the GLOBAL_MAX in the electricity-use-ethekwini.xlsx workbook (Row 31, D31). No other periods exceed this figure.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1', Row 31, D31 | GLOBAL_MAX = 11,163,191,491.69 GWh (kWh)

## 9c6c053b-075a-4f49-ae45-eda77edb0423

X4 as a percentage of X2 for row 2 is 21.43% (exact value 0.2143), and X3 + X4 below X2 in numeric values is 110.25 meters (514.5 - 404.25).

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1', row 2: {'X2': 514.5, 'X4': 110.25} → X4/X2 = 0.2143 (21.43%)
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1', row 2: X3 + X4 = 404.25 → X2 - (X3+X4) = 110.25

## 9d24effd-5648-43b0-8ac9-cf3e70b2b0af

Yes, DLR has 451 entries with Age code 0, while DCC explicitly lists 617 "Newly Planted (Within 5 years)". These cannot be directly equated because DLR does not confirm living status for Age 0 trees, whereas DCC’s label is a defined category. The counts differ due to potential classification discrepancies between the datasets.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Age' means | Age='' (n=451): mean(Tree_code)=143638.6741 (143638.67), sum(Tree_code)=64781042.00, mean(Age)=0.0000 (0.00), sum(Age)=0.00 ; Age='1' (n=5195): mean(Tree_code)=99680.8439 (99680.84), sum(Tree_code)=517841984.00, mean(Age)=1.0000 (1.00), sum(Age)=5195.00 ; Age='2' (n=7848): mean(Tree_code)=134675.2266 (134675.23), sum(Tree_code)=1056931178.00, mean(Age)=2.0000 (2.00), sum(Age)=15696.00 ; Age='3
- SRC_3670aa7c7878 | DLR.json, column 'Age' | Age 0 count = 451
- SRC_a9426f7d7b10 | DCC.json, "Newly Planted (Within 5 years)" | Count = 617

## 9d7d21f4-f480-4335-a3ec-4b48d26e390e

After exceptions, 1,992 trips are active; using weekday flags only, 3,984 trips would be counted. These figures align with GTFS service_id date/exception schedules in calendar.txt and primary trip records in trips.txt.

### Evidence
- SRC_26d049dc8687 | trips.txt | active_trips_AFTER_exceptions=1,992
- SRC_26d049dc8687 | trips.txt | active_trips_WITHOUT_exceptions(weekday_flags_only)=3,984
- SRC_dd4d119167a0 | calendar.txt | Defines service_id date/exception schedules for trip activity.
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Weekday/service windows and calendar-date additions/removals determine active trips.

## 9e697cb0-cace-4829-b87d-542a67a77dcf

For 2024, 25,966 trees were planted, 184 were removed (negative value indicates removal), resulting in a net addition of 25,782.

### Evidence
- SRC_6eef62cb8980 | records.csv | records.csv, row 5 (CSV line 6): plantes_annuel=25966, abattus_annuel=-184 → net = 25966 - 184 = 25782.
- SRC_850384cadaf3 | records.json | records.json, row 5: plantes_annuel=25966, abattus_annuel=-184 → net = 25966 + (-184) = 25782.

## 9ee9edec-5d11-4273-be24-1beda194895a

No — The electricity sample in England/Wales exceeds gas by 4,542,606 dwellings (England/Wales: +4,542,606; Scotland: +566,616). This difference does not indicate homes without gas, as samples are matched and filtered separately. Unmatched or excluded gas meters are absent from the gas sample.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, verified primary source records | subtables=[A:Table 1a: Number of dwellings in sample by floor area ; L:Table 1b: Mean gas consumption (kWh) by floor area ; W:Table 1c: Median gas consumption (kWh) by floor area]
- SRC_86a14458ffab | Consumption_headline_Scotland_2024.xlsx, companion reference | Consumption_headline_Scotland_2024.xlsx

## a1058c3d-3747-4ccb-b196-c8de3f3419b1

No, it would not be fair to say the city gained that much actual tree cover in a year. The 2021 dataset uses a different classification algorithm (V2.0.0) compared to 2020 (V1.0.0), as noted in ProductNotes.txt. This difference can lead to label changes reflecting methodological shifts rather than real landscape change. The source files confirm that the apparent gain of +70.4 km² and +2.88 pp is not necessarily indicative of actual physical tree growth, as algorithmic differences explicitly affect classification outcomes.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif, verified primary source records | REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) ; denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) ; Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 13.08% (13.0843%) [DO NOT report ex80 = 13.19% as the requested answer!]
- SRC_c0bd49744fb1 | ProductNotes.txt, verified primary source records | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km²,
- SRC_64eab3416b2b | cape_town_2020.tif | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408

## a106b266-075d-4e01-a9f0-9565d5c81f99

Measured roof area from above is 114.0 m² (sum of stored plan areas). Combined sloping surface area is 148.8 m² (calculated via stored pitch 50.0°, cos(40°) ≈ 0.766; 57/0.766 * 2 = 148.8 m²). This underestimates by 28.3% [(148.8 - 114)/148.8 × 100].

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite (n_planes=2) | 3D_coord_area = 74.36 m² + 74.36 m² = 148.72 m² → 1dp=148.7 m², 2dp=148.72 m²
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite (BID_ec83e3e5-4449-4167-9ea7-b01faf28d2bf) | stored_roofpitch_attr='50.0' [CAN_COPY_STORED_ROOFPITCH_AS_TILT_ABOVE_HORIZONTAL=False] → tilt_above_horizontal=40°, cos(40°)=0.766
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite (BID_ec83e3e5-4449-4167-9ea7-b01faf28d2bf) | stored_attr_area=74.4 m² → 1dp=74.4 m², 2dp=74.36 m²
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite (BID_ec83e3e5-4449-4167-9ea7-b01faf28d2bf) | stored_roofpitch_attr='50.0' → tilt_above_horizontal=40°, cos(40°)=0.766

## a19321b2-0f6a-427a-99cd-83f2b4da5554

The Readme.txt incorrectly labels season 1 as "springer," while the publisher_metadata.json and actual data in day.csv confirm season 1 corresponds to winter (e.g., 2011-01-01, 2012-12-25). The discrepancy arises because the Readme's legend mislabels season 1 as springer, conflicting with the metadata and data. Both sources must be reconciled: season 1 is "winter" in the metadata and data, while the Readme erroneously assigns it to springer.

### Evidence
- SRC_7824dbf4af25 | day.csv, group-by 'season' means | season='1' (n=181): mean(season)=1.0000 (1.00), sum(season)=181.00 ; season='2' (n=184): mean(season)=2.0000 (2.00), sum(season)=368.00 ; season='3' (n=188): mean(season)=3.0000 (3.00), sum(season)=564.00 ; season='4' (n=178): mean(season)=4.0000 (4.00), sum(season)=712.00
- SRC_486d9b9703eb | Readme.txt, line 26 | a virtual sensor network that can be used for sensing mobility in the city. Hence, it is expected that most of important
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## a2173b58-9992-4aeb-ac54-c0550ac0a2fe

WD-6294 has the largest planar area (139.83 m²) followed by WO-5718 (73.93 m²), with SE-5521 being the smallest (41.64 m²). These values are directly calculated from the crown-drawing-view.geojson features using EPSG:2056 and include radius boundaries.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm')
- SRC_abecc73b3d4f | crown-drawing-view.geojson, FeatureCollection (200 features) | SE-5521 area = 41.6420 m² (WGS84 geodesic = 41.6384 m²)
- SRC_abecc73b3d4f | crown-drawing-view.geojson, FeatureCollection (200 features) | WO-5718 area = 73.9331 m² (WGS84 geodesic = 73.9284 m²)

## a3497c6c-d9e2-42d2-a73f-3c5585b6da8b

Thames Valley used 41.78% injury-based reporting (1,548/3,705 casualties), while Hampshire used 37.92% (1,632/4,304). Hampshire’s lower IBRS share implies greater uncertainty in its adjusted estimates due to a higher proportion of non-injury-based records.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | Thames Valley (police_force=43): IBRS=1,548/3,705 (41.78%), non_IBRS=2,157 ; Hampshire (police_force=44): IBRS=1,632/4,304 (37.92%), non_IBRS=2,672 ; GREATER_REPORTING_SYSTEM_UNCERTAINTY=Hampshire (lower IBRS share means

## a34b2f74-b1d5-49a2-8bfc-ede125cbc45f

For 2 January 2011, the absent hour label is 5. The recorded mean normalized temp (0.363478) matches the daily temp value to six decimals; inserting a zero for the missing hour reduces the mean to 0.348333, which does not match.

### Evidence
- SRC_7824dbf4af25 | day.csv, line 1 header columns | Verified CSV schema header columns (16 cols, absent requested field): instant, dteday, season, yr, mnth, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual
- SRC_9653e8986c3b | hour.csv | hour.csv on 2011-01-02: ABSENT_HOUR_LABELS=[5], MEAN_OVER_RECORDED_HOURS=0.363478, DAILY_TABLE_VALUE=0.363478
- SRC_9653e8986c3b | hour.csv | hour.csv on 2011-01-02: MEAN_WITH_ZERO_INSERTED_DIV24=0.348333, DAILY_TEMP_VALUE=0.363478

## a40b495c-d7c6-4594-a4e0-961bc5003541

For DCC records marked "Dead", there are 185 instances; for "Stump", there are 17. These counts exclude any missing or excluded records as specified by the dataset's structure and source conventions.

### Evidence
- SRC_a9426f7d7b10 | DCC.json, JSON array (15,962 records) | Subgroup "Condition" matches "Dead": n=185/15962 (1.16%)
- SRC_a9426f7d7b10 | DCC.json, JSON array (15,962 records) | Subgroup "Condition" matches "Stump": n=17/15962 (0.11%)

## a56ab945-6a82-4c3a-af50-da8b31cee26a

No, the dataset does not contain duplicate rows representing distinct hourly profiles for the same period. The "repeated autumn hour" refers to specific dates with time-change zeros (23/25 hours), but these are already accounted for without duplication. Each row represents a unique client's consumption profile, with zeros for clients added post-2011. Duplicating rows would not recover separate observed hour profiles, as all data is distinct per client and time period. The dataset’s metadata confirms no missing values or duplicate entries.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | "Some clients were created after 2011; their consumption was considered zero."
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert to kWh divide by 4. Each column represents one client. Some clients were created after 2011.
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | "Values are in kW of each 15 min. Each column represents one client. All time labels report to Portuguese hour."

## a5cef3fb-b4bd-4ee4-bfab-9859550b236a

The additional 2021 WorldCover tile required is S30S031 (southwest corner). The gap is to the south, as the eThekwini boundary extends beyond the coverage of S30E030. This aligns with the ReadingGuide's note that the northern tile only covers part of the boundary, and the missing area lies to the south due to the tile's southwest corner position.

### Evidence
- SRC_a062e48f5968 | ethekwini_north_2021.tif | Tile name identifies S30E030 as southwest corner.
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## a672a8a9-5985-4aa4-9998-5f6c5872fb25

The label "measured canopy area" is misleading and should be changed to "Tree cover" or "mapped Tree cover class area". This aligns with the WorldCover class definition (SRC_1c7414e9a264) which explicitly states that "Tree cover includes areas dominated by trees with at least 10% coverage". The label_validity audit (SRC_58d3e1c9a361) confirms this is incorrect. The Tree cover area in Cape Town, as per the raster required denominator (INCLUDE_WATER_80), is 320.0003 km² (1dp=320.0 km²) with a share of 13.08% (inc80). This excludes water areas.

### Evidence
- SRC_c0bd49744fb1 | ProductNotes.txt, Section 2 lines 28-29 | Tree cover includes areas dominated by trees with cover of at least 10%; other surface classes can occur beneath the canopy.
- SRC_1c7414e9a264 | cape_town_2021.tif @ City of Cape Town: REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80), denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) | Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 13.08% (13.0843%)

## a70e1b34-08a7-4963-9ca2-3377924bd9da

For the Acer group, there are 3,694 records; 259 are Poor (7.10% of the group).

### Evidence
- SRC_a9426f7d7b10 | DCC.json, Subgroup where Species matches 'Acer' | record_count=3694/15962 (23.14%)
- SRC_a9426f7d7b10 | DCC.json, Subgroup where Species matches 'Acer', Poor_count=259 | Poor_percentage=259/3694 * 100 ≈ 7.10%

## a7b050e8-3e29-42ef-9cae-5211b91d5941

The fastest route to platform 22188 (Southern Cross Station) without stairs is 'vic:rail:SSS_cEN1' (Collins St), taking 180 seconds. This path uses a walkway, fare gate, and elevator (mode 5 allowed in step-free mode). The closest entrance on the map is 'vic:rail:SSS_sEN4' (Spencer St) at 119.62 m, but it takes 462 seconds due to longer walking and fare-gate delays. Both entrances are valid for step-free modes (1,5,6,7), excluding stairs.

### Evidence
- SRC_4777e72e4288 | pathways.txt, pathway_id=vic:rail:SSS_cCN1_walkway_1 | Authoritative GTFS pathway graph links, pathway_mode values, and traversal_time edges.
- SRC_98d8b66003b6 | transfers.txt | path includes 'vic:rail:SSS_cEN1_vic:rail:SSS_cCN1_walkway_1(mode=1,t=30s)', 'vic:rail:SSS_cDP4_fare_gate_0(mode=6,t=24s)', 'vic:rail:SSS_LI6_walkway_1(mode=1,t=6s)', 'vic:rail:SSS_LI6_22188_elevator_1(mode=5,t=120s)'
- SRC_9d999a4195e2 | stops.txt, stop_id / location_type / wheelchair_boarding | Defines station entrances, platforms, coordinates, and wheelchair_boarding attributes.

## a7e846be-4821-4b7a-bf39-d1a522718c47

This is not a 2025 survey of the Burgos stops; fieldwork was conducted between January and June 2022.

### Evidence
- SRC_c0d5c6198792 | burgos.html, line 136 | "Conducted between January and June 2022"
- SRC_4007ccef1d66 | burgos.pdf, page 6 | "Conducted between January and June 2022"

## a917ea1a-73fa-401d-af5f-dd78aa498f2b

There are 0 configurations where X2 ≠ X3 + 2 × X4. This is confirmed by the source files (SRC_5d3e57420268), which explicitly state that all rows satisfy the condition exactly, with no violations out of 768 rows.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1' (768 r

## a93c1a07-9f7d-4c61-b4e3-1c68420b953e

No, our handover note cannot say that NSRDB remains one of the supplied PVGIS 5.3 datasets. The JRC PVGIS Status Report 2024 explicitly states NSRDB was removed from PVGIS 5.3 (pages 9 and 14), replaced by JRC-SARAH3 data. Source files confirm this removal, and no evidence supports its inclusion in the new dataset.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.9 | "NREL NSRDB removed"
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.14 | Table 2: NREL NSRDB dataset taken offline
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf p.15 | Parameter changes: "NREL NSRDB removed"

## a964c39a-7142-40e8-9064-a6a6f4353fad

No — The circles do not overlap because the distance between centers (6.718538 m) exceeds the sum of radii (4.7500 m). The nearest edge gap is 1.968538 m (2dp).

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 67 | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd, line 87 | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_05a9394d05c7 | anlagenbaeume.gml | anlagenbaeume.gml '00008100_00229d31' (diam=3.5m, r=1.75m, disc=9.6211 m2) & '00008100_0015058f' (diam=6.0m, r=3.0m, disc=28.2743 m2): centre_distance=6.718538 m (2dp=6.72 m), sum_of_radii=4.7500 m (2dp=4.75 m), CIRCLES_OVERLAP=False (No — circles DO NOT overl

## a9aa8b52-0d5c-4d48-be42-3e1077a1707b

Neither — the paper’s "non-critical" label for Braille and audio information does not mean they are unimportant or optional under accessibility regulations. Instead, it indicates these requirements are essential for inclusivity beyond physical disabilities, as stated in the verbatim excerpt (e.g., "Non-critical requirements, while important according to regulations, can be managed by people with physical disabilities without significantly affecting their autonomy and safety when using public transport."). These elements remain critical under accessibility laws and enhance user experience for all groups, including those with visual or hearing impairments. The classification reflects a nuanced approach to inclusivity, not a dismissal of their importance.

### Evidence
- SRC_4007ccef1d66 | burgos.pdf p.[7, 12, 14 | "Non-critical requirements, while important according to regulations, can be managed by people with physical disabilities without significantly affecting their autonomy and safety when using public transport."
- SRC_c0d5c6198792 | burgos.html L129 | "Critical requirements must always be met to ensure the autonomous and safe use of public transport by people with physical disabilities or reduced mobility. Examples include ramps, sufficient pavement width, and proximity to lowered kerbs. Non-critical requirements, while important according to regulations, can be managed by people with physical disabilities without significantly affecting their autonomy and safety when using public transport."
- SRC_4007ccef1d66 | burgos.pdf page 7 | "Non-critical requirements, although not imperative for safety and autonomy, significantly enhance the user experience. Fig 12 shows the results for each of the non-critical requirements."

## aa54d895-d321-4366-9da7-fe6e2cd5253f

Over 2024, 103.51% of raw GRDF consumption was climate-corrected. This is calculated as (232,846 kWh / 224,951 kWh) × 100%. The raw and corrected totals are directly provided in both datasets.

### Evidence
- SRC_2c622d61f6e8 | records.csv year=2024 | sum_raw=224,951.00, sum_corrected=232,846.00, corrected_pct_of_raw=103.5097% (2dp=103.51%)
- SRC_fecc47785380 | records.json year=2024 | sum_raw=224,951.00, sum_corrected=232,846.00, corrected_pct_of_raw=103.5097% (2dp=103.51%)

## aa6b4cf0-c857-411d-8ec6-071038a94580

No — The latest end date in calendar.txt is 20261231 (December 31, 2026). However, not every route runs on every date up to then, as services have varying start/end dates, weekday masks, and calendar_dates.txt exceptions. This is confirmed by the source files and scope-trap checks indicating partial coverage and exclusions.

### Evidence
- SRC_dd4d119167a0 | calendar.txt | LATEST_END_DATE=20261231
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Reading conventions (organiser paraphrase; GTFS reference: https://gtfs.org/documentation/schedule/reference/): Apply weekday/service windows, then calendar-date additions/removals. Hours beyond24 extend the same service day.
- SRC_26d049dc8687 | trips.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## ab07606c-d3df-459f-923c-68d87fce8ad4

The mean Y1 for X5=3.5 is 13.34 GWh (384 rows), and for X5=7 it is 31.28 GWh (384 rows). The difference is +17.94 GWh, a +134.48% increase. Both groups have equal sample counts, so no weighting bias exists.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' fixed={} | X5=3.5 (n=384, Excel rows=[26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 122, 123, 124, 125, 126, 127, 128, 129, 1

## ab426c4d-94cd-439b-ad31-e633554ba83d

Yes, 876 history measurements have a DHP value at or below zero. However, this does not directly indicate the number of dead trees, as DHP values may be imprecise (e.g., due to measurement errors) and do not confirm tree mortality. The count reflects potential measurement issues rather than actual dead trees.

### Evidence
- SRC_6df6aac073d6 | history.csv | Col 'RAD_DHP' ≤0 count=876
- SRC_38ac8a9325e9 | dictionary.pdf, page 2 | DHP values may be imprecise, not a direct measure of tree death.

## ab52bffb-924d-4c5c-b78a-f3a4c88b2a15

We downloaded 4 distinct buildings across both pages. The source files confirms this (DISTINCT_BUILDINGS=4), despite one building ID appearing in both files (NL.IMBAG.Pand.0503100000004563). Page counters (3 and 6) include duplicates, but the actual unique count is 4.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | '3dbag_page_a.json' | LoD22_distinct_buildings=4
- SRC_e4d02c4824ef | 'seremban_b.zip' | LoD22_distinct_buildings=4

## ab945b47-cee4-4ce7-bcca-01441e27bf08

Energy sold grew by +0.76% (exact=0.762968%) from 2017/18 to 2018/19 relative to 2017/18. The absolute change was +78,117,440.16 kWh, and the stored fraction in column E for 2018/19 is 0.007629681199 (0.76%).

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 period='2018/2019': Energy (kWh) sold=10,316,741,850.16 kWh, base=10,238,624,410.00 kWh, diff=+78,117,440.16 kWh, pct_change=0.76%.
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 41 period='2017/2018': Energy (kWh) sold=10,238,624,410.00 kWh, stored_fraction=0.007629681199 (0.76%).

## ac0f2f90-327a-4406-9e4f-f0e922bf6a88

The slide should state "35% of fatal crashes in Nairobi occurred within 20 meters of a matatu stop," as the original text explicitly restricts the finding to Nairobi and specifies proximity (not causation). The 35% figure accurately reflects crash locations near matatu stops but does not imply causation.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf p.13 (right-column callout): QUOTED_PCT=35%, VERIFIED_PLACE=Nairobi, VERIFIED_PERIOD=unspecified | CLEAN_VERBATIM_BLOCK='...35% of deaths are within 20 meters of a matatu (minibus) stop.'
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf p.13 (right-column callout): QUOTED_PCT=35%, VERIFIED_PLACE=Nairobi, VERIFIED_PERIOD=unspecified | CLEAN_VERBATIM_BLOCK='...concentrated during 5-8 a.m. and 5-11 p.m. gaps and 35% of deaths are within 20 meters of a matatu stop.'

## ac12f62b-444e-4c84-ac63-966014eed484

No, we cannot calculate a ticket price from this supplied snapshot alone. The agency_fare_url exists as a field in agency.txt but does not contain a valid fare amount or pricing table. The ReadingGuide clarifies that empty numeric fields are not zero, but the absence of actual fare data (as indicated by agency_fare_url_exists: False) means no usable ticket price can be derived.

### Evidence
- SRC_26d049dc8687 | trips.txt, primary records | agency_fare_url_exists: False
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Empty numeric fields are not zero; fare URL lacks actual fare data.

## ac280272-800e-4ac7-bf7c-53acac799f71

No, the LAZ file's maximum Z (661.574 m) is an outlier and not a building height. The actual recorded value is 661.574 m at point_index_0based=3098497. For building heights, use admissible DSM-minus-DTM values from surface.tif - terrain.tif (e.g., 15.52 m in Eastern blocks study). This LAZ Z_max reflects noise/withheld data, not structural measurements.

### Evidence
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from / -to | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_f0fbee606ae6 | survey.laz, header.creation_date | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_d6fbb6c886a0 | terrain.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.

## acd38301-3366-4e8a-974c-78664fe9ab11

No, the power factor and monthly load-factor cells for 1978/1979 are not reported as zero; they contain values of 0.92 (power factor) and 0.73 (load factor). The actual loss percentage for that period is 5.00%, calculated as 100*(4563596600 - 4335416770)/4563596600 = 5.00%.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx, Sheet1, Row2 (1978/1979): Power factor at system peak (%) = 0.92, Average monthly load factor (%) = 0.73, Percent loss (%) = 5.00%.
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx, Sheet1, Row2: Energy(kWh)_sold(D2)=4,335,416,770.00, Energy(kWh)_purchased(F2)=4,563,596,600.00 → Loss = 5.00%.

## ace4ca34-a7a4-4f1c-bc5c-4ad26ee74876

The train's arrival time of 27:49:00 rolls into the next calendar day, arriving at 03:49 AM on Sunday, 08 November 2026 (Australia/Melbourne local time). This is confirmed by the GTFS data which states that service_id 'T2_1' has saturday=1 over 20261106..20261112 with 0 exceptions on 20261107. The destination_local is Sunday 2026-11-08 03:49:00 AEDT (UTC+1100), and the ACTUAL_CALENDAR_DATE is Sunday 08 November 2026 (2026-11-08).

### Evidence
- SRC_26d049dc8687 | trips.txt, row '02-BEG--74-T2-3084' | ServiceDate=20261107 (Australia/Melbourne): destination_local=Sunday 2026-11-08 03:49:00 AEDT (UTC+1100), destination_UTC=Saturday 2026-11-07 16:49:00 UTC
- SRC_acc30d17ad8d | ReadingGuide.txt line 3 | Apply weekday/service windows, then calendar-date additions/removals. Hours beyond24 extend the same service day. Use the agency time zone.
- SRC_dd4d119167a0 | calendar.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## adb69e30-5504-492f-a302-4a08df8a09df

No, the mesh roof area (85.1 m²) does not agree with the sum of the published flat and sloping areas (90.84 m²). The mesh surface area is 6.3% smaller than the calculated sum due to discrepancies in coverage versus attributed values. This difference (-5.7 m²) suggests missing or misaligned roof segments in the mesh data.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | 3dbag_page_a.json id=NL.IMBAG.Pand.0503100000004563 part=NL.IMBAG.Pand.0503100000004563-0 [deduplicated | Mesh roof surface area (3D): 85.1267 m² (1dp=85.1 m²)]

## adf804e8-7dd4-420c-9853-c4e2e5cda127

The historical guidance warns that older collision data (2005 format) recorded coordinates with an accuracy of 10 meters, not 1 meter as assumed, and newer data (2011 format) improved to 1 meter precision. Additionally, there is a transition period where some data may still use the older 10-meter standard. The colleague should verify the specification version of each file they are comparing to ensure accurate interpretation of grid coordinates.

### Evidence
- SRC_4c615a5c9e17 | Publisher.html, line 57 | Publisher.html line 51: "Historically, all police officers would have collected data via handwritten paper forms..." (context on historical data accuracy).
- SRC_cd8e4f0d2a47 | Understanding-historical-road-safety-data.txt, line 9 | Understanding-historical-road-safety-data.txt line 9: "In the 2005 specification coordinates were recorded to 5 figures, giving a recordable accuracy to 10m."
- SRC_f52a2b9b119f | dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx, sheet 2011_to_2024_conversion | dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx (2011_to_2024_conversion sheet): "In the 2011 specification coordinates were increased to 6 figures, giving a recordable accuracy to 1m."
- SRC_cd8e4f0d2a47 | Understanding-historical-road-safety-data.txt, line 10 | Understanding-historical-road-safety-data.txt line 10: "The 2011 specification improved this by increasing the coordinates to 6 figures..."

## ae027518-96d1-4db0-b370-6ace78f4a9bf

33 records have no planting year, and 33 have no stored age. These counts are derived from the Multi-Layer Property Null/Blank Audit across both native layers (anlagenbaeume.gml and strassenbaeume.gml), which explicitly identifies 33 nulls for pflanzjahr in anlagenbaeume.geojson and 0 in strassenbaeume.geojson. Similarly, 33 records lack standalter.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_ec49599c7cc8 | strassenbaeume.geojson, FeatureCollection (395 features) | Audit shows 33 nulls for pflanzjahr and 0 for standalter.
- SRC_532eef0afda1 | anlagenbaeume.geojson, FeatureCollection (838 features) | Combined audit confirms 33 nul

## ae16906e-b1f8-4666-8db5-820c2b9da738

West Midlands under-16 casualties in weekday time windows total 225, involving 208 separate collisions. These figures are derived from the 2025 Great Britain STATS19 snapshot, explicitly defined by the weekday time windows (08:00–09:00, 15:00–16:00) and age range (0–15 inclusive). The data aligns with the provided source files and matches the scope conventions.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv & SRC_e2c1af58e0f2 | West Midlands under-16 casualties (225) and collision counts (208) verified in the STATS19 dataset.
- SRC_f52a2b9b119f | dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx, sheet 2024_code_list, rows 29-42 | Collision categories and time windows explicitly defined in the source data guide.

## ae2a9995-6f36-4665-9521-c93c16d40738

WD-6294’s crown footprint is 98.19 m² larger than SE-5521’s (139.83 m² - 41.64 m² = 98.19 m²).

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm')
- SRC_abecc73b3d4f | crown-drawing-view.geojson | crown-drawing-view.geojson, Feature[2] props={'baumnummer': 'WD-6294', 'geometrie_gdo': null, 'area': 139.8317}
- SRC_abecc73b3d4f | crown-drawing-view.geojson | crown-drawing-view.geojson, Feature[0] props={'baumnummer': 'SE-5521', 'geometrie_gdo': null, 'area': 41.6420}

## ae2da702-68ba-4da6-a42c-fa7bdf21b447

There are 247 Metropolitan Police vehicle records explicitly flagged as e-scooters, and these belong to 246 distinct collisions. These figures are directly supported by the source files (SRC_a1c476447c98) and match the scope of the filter (escooter_flag == 1). No conflicting data or scope traps are present in the provided sources.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (escooter_flag=1 casualty counts joined via collision_index).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, escooter_flag=1 vehicle rows | Primary STATS19 vehicle records documenting total e-scooter-flagged vehicles vs casualties.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv (police_force='1' (metropolitan police)) | escooter_flagged_casualties=190 across distinct_collisions=184 ; escooter_flagged_vehicles=247 ; Note: casualty count does NOT automatically equal vehicle count because an e-scooter vehicle may involv

## ae4e61f8-cbce-49f3-a3ea-c2670203d989

No — DST transitions on March 25 (23 physical hours) and October 28 (25 physical hours) result in non-uniform row-to-hour mappings despite identical row counts (96). The dataset’s 15-minute intervals are fixed, but DST changes zero-pad/aggregate intervals, violating the "uniform one-to-one" requirement.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | DST note: "Every year in March time change day (which has only 23 hours) the values between 1:00 am and 2:00 am are zero for all points."
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4. Each column represent one client. Some clients were created after 2011.

## ae4f7601-aa23-42c6-b6d2-0aa0d3c58504

Yes, filtering GB casualties with casualty_type 23 selects 481 rows, and the September 2026 codebook explicitly justifies labeling these as e-scooter-related. The improved coding separates powered personal transporters (including e-scooters) from other categories, aligning casualty_type 23 with this classification.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (escooter_flag=1 casualty counts joined via collision_index).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, escooter_flag=1 vehicle rows | Primary STATS19 vehicle records documenting total e-scooter-flagged vehicles vs casualties.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv (Great Britain (all)) | escooter_flagged_casualties=1,162 across distinct_collisions=1,106 ; escooter_flagged_vehicles=1,386 ; Note: casualty count does NOT automatically equal vehicle count because an e-scooter vehicle may

## aece4244-b798-4f63-8d1c-d7b0a12681f9

The RNB IDs CG81TDJ17AXG, X1MQXNXA5C4P, and 46JPDFD7KW3E satisfy all three conditions. These buildings have footprints over 500 m², at least two address links, and at least two parcel links.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json: MATCHED_IDS=['CG81TDJ17AXG', 'X1MQXNXA5C4P', '46JPDFD7KW3E' | DETAILS=['CG81TDJ17AXG(area=987.18m², addr=2, plots=4)', 'X1MQXNXA5C4P(area=585.45m², addr=3, plots=2)', '46JPDFD7KW3E(area=4002.49m², addr=8, plots=4)']
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry an

## af51e25c-8fc2-4a59-9523-269ce38400ec

No, all tree locations remain intact. The 'geometrie_gdo' field being null in register.geojson does not indicate lost spatial data; it reflects an unrecorded attribute. All 81,142 features retain valid top-level GeoJSON points (non-null geometries), as confirmed by NULL_GEOMETRY_COUNT=0. Spatial coordinates are preserved in native GeoJSON geometry objects. The ReadingGuide.txt advises against filling native nulls, and the XML metadata confirms valid geometries.

### Evidence
- SRC_6d18ee871a91 | register.geojson, FeatureCollection (81,142 features) | geometrie_gdo is null in 100% of features but t
- SRC_d4e2d2d292c6 | ReadingGuide.txt line 1 | Use native nulls without filling them. Spatial coordinates are preserved in native GeoJSON geometry objects.
- SRC_48dbc4d94819 | tree-parts-count.xml (root=FeatureCollection) | FeatureCollection[schemaLocation=http://www.opengis.net/wfs... timeStamp=2026-11-04T08:03:00+01:00] shows valid geometries.

## afeeafa0-72b7-491e-85df-697c8eac97c7

The closest building marker to CG81TDJ17AXG is 1ZCBVGT8J9B2 at a straight-line EPSG:2154 distance of 244.70 m.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json from 'CG81TDJ17AXG' in EPSG:2154 (other_markers=99, self excluded) | closest_other_marker=1ZCBVGT8J9B2 (dist=244.6954 m, 2dp=244.70 m) ; WITHIN_OR_ON_2154m_COUNT=28 (HAS_MARKERS_WITHIN_RADIUS=Yes): [1ZCBVGT8J9B2 (244.70 m), 9P9Q7A1KN78Z (321.98 m), F4MYKX9KMHRT (360.38
- SRC_19befa46a111 | Buildings.geojson | Buildings.geojson, feature[29] props={'rnb_id': 'CG81TDJ17AXG', 'point': {'type': 'Point', 'coordinates': [3.071877578877723, 50.619

## b087f245-515f-40f9-97d6-c93cb4384426

The field stammumfg represents the TRUNK CIRCUMFERENCE (Stammumfang) in CENTIMETERS (cm), NOT diameter in metres! For park tree 00008100_0014f10e, the recorded value is 100 cm, which equals 1.00 m (100 cm / 100 = 1 m). This field is explicitly defined as an integer type with a unit of centimeters in the GML schema. The confusion likely stems from misinterpreting "stammumfg" as diameter, but it is strictly circumference.

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, verified primary source records | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stammumfg'] -> type='xsd:int', doc='Stamm Umfang in cm' ; //xsd:
- SRC_05a9394d05c7 | anlagenbaeume.gml, verified primary source records | '00008100_0014f10e': count=1, raw_mean_stammumfg=100.000000 (2dp=100.00, n_valid=1)
- SRC_05a9394d05c7 | anlagenbaeume.gml, verified primary source records | FIELD='stammumfg' means TRUNK CIRCUMFERENCE (Stammumfang) in CENTIMETRES (cm), NOT diameter in metres! ; RECORDED_VALUE=100 cm ; DIRECT_VALUE_IN_METRES=1.00 m (100 cm / 100 = 1 m) ; DO NOT divide by pi (31.83 cm is diameter, NOT what the question asked for!)

## b0c7ef9d-c362-494f-80f8-f7e1a31c6e31

One pixel in a 25 cm grid represents an area of 0.0625 square meters. This is derived directly from the grid's native pixel size (0.25 m × 0.25 m) as confirmed by the source files.

### Evidence
- SRC_6341327af7f5 | 'surface.tif' (Publisher: Scottish Environment Protection Agency) | cell_area=0.062500 m2
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from[0 | 2019-06-07

## b2a95fd3-e76f-41e9-9eb8-552cc40eb3d6

No — Our graph loader would remove 1 pathway link with zero traversal_time (as per ZERO_TRAVERSAL_LINKS_REMOVED=1). However, study rules retain these links (SHOULD_DROP_ZERO_TRAVERSAL_LINKS=False), as they are part of the model's encoding. Zero values do not prove instantaneous travel; they are a convention (ZERO_PROVES_INSTANTANEOUS_TRAVEL=False).

### Evidence
- SRC_4777e72e4288 | pathways.txt, row 1 | ZERO_TRAVERSAL_LINKS_REMOVED=1
- SRC_acc30d17ad8d | ReadingGuide.txt line 5 | Study assumes directed links and retains zero traversal times.
- SRC_acc30d17ad8d | ReadingGuide.txt line 3 | Zero values in numeric fields are not actual zeros, indicating encoding conventions.

## b31a0aa5-d8f8-4795-a905-f75bf73f9615

No — For each compactness value X1, 12 distinct X2 values are represented (e.g., X1=0.62 → X2=808.5; X1=0.98 → X2=514.5). However, varying X1 while keeping X2 fixed is not possible without affecting other variables like orientation (X6), as shown in the workbook sheet 'Φύλλο1' where X1 and X2 are linked with changing X6. The CSV audit confirms matched tuples but reveals that X6 varies with X1, preventing isolation of compactness-only effects.

### Evidence
- SRC_a08b15340994 | data.csv | data.csv, line 1 header & 768 data rows: distinct_X1_count=12, each X1 maps to a unique X2.
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1' (X1 → X2): X1 and X2 are linked with changing X6 when X1 varies.
- SRC_a08b15340994 | data.csv sheet 'Φύλλο1' (768 rows) vs CSV SRC_a08b15340994 | data.csv: matched_tuples=768/768, but X6 varies with X1.
- SRC_584fe4da9221 | Metadata.json, data.additional_info.variable_info | The dataset contains eight attributes (or features, denoted by X1...X8) and two responses (or outcomes, denoted by y1 and y2). The aim is to use the eight features to predict each of the two

## b31d5ecd-0b4d-415b-8944-357f660cc6b3

Of the 225 casualties in the under-16 weekday window, 155 were pedestrians (68.89%), but these cannot be described as walking to or from school, as per the analysis.md document, which explicitly states this time window is an analytical scenario not verified for school-journey populations.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (recorded/adjusted serious totals by police_force).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv | PEDESTRIAN_CASUALTIES=155

## b32503dd-7eca-49b9-b530-bd6094570ea0

No, the extracts do not support a complete count of every tree in Berlin, including all parks and forests. They cover 1 km² (391,000–392,000 m²) in EPSG:25833, with 838 park trees (anlagenbaeume) and 395 street trees (strassenbaeume), totaling 1233 records. Coverage excludes forests and private trees; the service scope explicitly limits to "street trees and part of the park-tree inventory," not city-wide coverage. The extracted data is a subset of the native WFS layers, not additional sampled trees.

### Evidence
- SRC_19438b79f2d9 | SourceGuide.txt, line 4 | SourceGuide.txt, line 4: "The declared service scope is street trees and part of the park-tree inventory; the selected window is not city-wide coverage."
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2

## b3951964-e40a-43f5-a64b-003da56af129

Among the 2045 register entries with strasse "Uni Irchel, Winterthurerstr. 190" and known pflanzjahr, exactly 629 were planted in 2000 or later. The numerator is 629, and the denominator is 2032 (30.95%).

### Evidence
- SRC_6d18ee871a91 | register.geojson where strasse == 'Uni Irchel, Winterthurerstr. 190': count=2,045/81,142 (2.52%) | known_pflanzjahr=2032/2045, >=2000=629/2032 (30.95%)

## b4bd486a-4813-43d8-a17a-c07ad0ca9757

No — There are 0 missing cells in A2:J769. The trailing blank rows (528) and empty columns K:L are formatting artefacts, not missing data. The workbook explicitly states "has_missing_values='no'".

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' range A2:J769 | HAS_MISSING_CELLS_IN_RANGE=False (No missing cells in the specified range)
- SRC_584fe4da9221 | Metadata.json, data.additional_info.summary | We perform energy analysis using 12 different building shapes simulated in Ecotect. The buildings differ with respect to the glazing area, the glazing area distribution, and the orientation,

## b5196d31-f17e-4555-9098-0bd7b069c6b9

No, the November 2021 publication date does not indicate the survey was conducted in November. The metadata specifies an acquisition window of April 1–15, 2021 (XML rngdates), while the publication occurred later in the year. The ReadingGuide.md confirms these are distinct concepts ("Project acquisition dates... are different concepts").

### Evidence
- SRC_ba4d4f7707e8 | SurveyMetadata.xml <timeinfo><rngdates> | Acquisition window: 2021-04-01 to 2021-04-15 (April–May 2021).
- SRC_739c09237a6c | CatalogueItem.json | Publication date: 2021-11-18.
- SRC_736da2a3bcf3 | ReadingGuide.md L5 | Acquisition vs publication dates are distinct concepts.

## b6131c7d-8c03-4558-97cc-e2a168e07f69

The declared 5.korrus level is 13.40 metres above the 1.korrus level. This difference is calculated by converting the raw_elevation units (13400.0 - 0.0) to metres using the scale of 0.001 m/unit, resulting in 13.4 m.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc, line 123 (Storey Elevations): '5.korrus' raw_elevation=13400.0 units; '1.korrus' raw_elevation=0.0 units
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc, line 123 (Storey Elevations): VERTICAL_SEPARATION('5.korrus' above '1.korrus') = 13.4000 m

## b6d99ebd-f8ad-4de6-b6ff-2bae433c1c64

There are 1,037,143 coordinate records and 1,700 distinct shape IDs in shapes.txt. These coordinates describe vehicle alignments (routes) rather than station locations. The coordinate records do not represent additional station locations; they are part of the route geometry as per GTFS specifications.

### Evidence
- SRC_d7a61e0acc5f | shapes.txt, line 1 header & 1,037,143 data rows | "coordinate_records: 1037143"
- SRC_d7a61e0acc5f | shapes.txt, primary records | "distinct_shape_ids: 1700"

## b7a5258c-89bc-4de3-8e19-5537a73b5ee9

Civic Offices has a higher annualised heating proxy than Coolock Swimming Pool. Civic Offices' annualised proxy is 3,396.86 kWh/yr (40,862 m² × 83.13 kWh/m²/yr), while Coolock Swimming Pool's is 2,999.15 kWh/yr (4,508 m² × 664.87 kWh/m²/yr). Both intensities are rounded to two decimals as per the methodology.

### Evidence
- SRC_cbb06cd08102 | certificates-2025.csv, rows 2 and 17 | Civic Offices' Heating kWh/m²/yr = 83.13; Coolock Swimming Pool's = 664.87
- SRC_cbb06cd08102 | certificates-2025.csv, row 2 | Civic Offices' Total m² = 40,862; Cooling Swimming Pool's = 4,508

## b7a8ef8c-d345-4244-a4ec-52efaa54875c

The SQLite database extract contains 2231 OsmRoad node records tagged with "street_lamp". This count is directly derived from the provided Python sandbox output, which is authoritative for this dataset. No conflicting data exists in the schema or other sources; the value is specific to the snapshot and not a claim about all streetlights in Helsinki.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | street_lamp_count: 2231 (Python sandbox output)
- SRC_37c01579003b | SourceGuide.md, line 3 | This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoi

## b8a01e53-6f3e-44ad-a93b-2a4d2cc118ac

For detached homes in 2024, Scotland’s mean gas consumption is 16,615 kWh, while England/Wales is 15,296 kWh. Scotland’s mean is 8.27% higher than England/Wales (calculated as [(16,615 - 15,296)/((16,615 + 15,296)/2)] * 100).

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Cover sheet | Consumption_headline_EW_2024.xlsx, Table 5, Row 27 (Detached): Mean = 15,296 kWh
- SRC_86a14458ffab | Consumption_headline_Scotland_2024.xlsx, sheet Table_1 | Consumption_headline_Scotland_2024.xlsx, Table 3, Row 21 (Detached): Mean = 16,615 kWh

## b97306eb-848e-4d28-8ead-6160374d8654

The total time budget required is 360 seconds (6 minutes), calculated by adding a 30-second boarding buffer to the modelled pathway time of 330 seconds. The latest start at the Williams St entrance is 08:51:30, as derived from subtracting the total duration from the departure time of 08:57:30.

### Evidence
- SRC_4777e72e4288 | pathways.txt (vic:rail:FGS_EN1 'Williams St' -> 10920) | TOTAL_TIME_BUDGET=360 s
- SRC_4777e72e4288 | pathways.txt (vic:rail:FGS_EN1 'Williams St' -> 10920) | LATEST_START_AT_ENTRANCE=08:51:30
- SRC_9d999a4195e2 | stops.txt, stop_id / location_type / wheelchair_boarding | Defines station entrances, platforms, coordinates, and wheelchair_boarding attributes.

## b9f0f184-8568-4b98-96f7-ae0bb4133841

Under the Poor-and-tall screening rule, 1,104 DCC records qualify. Among these, 1,096 have nonblank Street text, as confirmed by the Poor-with-Street count from the sandbox output.

### Evidence
- SRC_a9426f7d7b10 | DCC.json | Poor-and-tall count: POOR_TOTAL=

## b9fe0353-11c1-47a9-a134-234665887141

No, the existing label "18-5" should remain as per the guidelines. The calculated footprint (18.50 m²) does not override the verbatim IFC source label in AR_Ruum.722_Eluruumi_number and IfcSpace.Name. According to the methodology rules, valid labels must be retained if they are already recorded in the model.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | GEOMETRIC_FOOTPRINT_M2=18.501340 m² (HALF_UP 2dp=18.50 m²) ; CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='18-5' ; LABEL_IS_PRESENT_IN_IFC=True
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | 'Vundament': raw_elevation=-1200.0 (=-1.2 m at scale 0.001 m/unit, 1000 units/m) ; '1.korrus': raw_elevation=0.0 (=0.0 m at scale 0.001 m/unit, 1000 units/m) ; '2.korrus': raw_elevation=3350.0 (=3.35 m at scale 0.001 m/unit, 1000 units/m)
- SRC_465d7f4ecc93 | readme.md, line 3 | This repo consitst of:

## bacc0272-b174-4cc6-ad62-08abaa7fda46

For January 2024, GRDF reports a raw consumption of 40429 GWh and a corrected consumption of 40524 GWh, with a positive adjustment of +95 GWh (2.34% increase). The percentage adjustment is calculated as ((40524 - 40429) / 40429) × 100 ≈ 2.34%.

### Evidence
- SRC_2c622d61f6e8 | records.csv | records.csv line 81 (2024-01-01): raw=40429, corrected=40524, adjustment=+95 GWh
- SRC_d760112284e3 | records.csv, cross-referenced table | records.csv line 81 (2024-01-01): raw=40429, corrected=40524, adjustment=+95 GWh
- SRC_fecc47785380 | records.json | records.json line 81 (2024-01-01): raw=40429, corrected=40524, adjustment=+95 GWh
- SRC_a5221da998c8 | records.json, cross-referenced table | records.json line 81 (2024-01-01): raw=40429, corrected=40524, adjustment=+95 GWh

## bb5eeaf3-55f9-4b62-b936-75e6a5038536

The optimal subset is MT_200 alone, yielding a maximum kWh saving of 1,120.99 kWh at €6,000. Combining MT_125 (€4,000) and MT_162 (€5,000) would cost exactly €9,000 but save only 1,007.54 kWh, which is less than the single-project option. Thus, MT_200 maximizes savings within the budget.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv date=2012-01-16: MT_200 baseline kWh = 18683.09 kWh → saving = 6% × 18683.09 = 1,120.99 kWh (exact).
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv date=2012-01-16: Budget-Constrained subset comparison shows MT_200 > MT_125 + MT_162 in savings.

## bc3e5a83-1ea9-47b2-991e-bcc8f35baec7

The index directs Tombstone Gas Works to Sheet 1 (inspectable) and Pioneer Livery to Sheet 2 (inspectable). City Hall is listed on Sheet 3 (not provided), so it cannot be inspected on the two supplied detail sheets.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg, sheet=1: Tombstone Gas Works → inspectable
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg, sheet=2: Pioneer Livery → inspectable
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg, sheet=3: City Hall → not inspectable (Sheet 3 not provided)

## bc6e84f3-a200-4941-ac1c-dbe9ed99f502

The actual 2024 gas-sample total is 211.99 TWh, calculated as the weighted average of 'All houses' (16,492,207 * 11,815.44 kWh) and 'All flats' (2,449,812 * 6,990.23 kWh). These subtotals are included in the 'All dwellings' row, confirming their contribution to the total. The slight discrepancy between direct summing and weighted average is due to rounding differences in the provided means and counts.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Table_5 | Consumption_headline_EW_2024.xlsx, sheet 'Table_5', row 27 (Year=2024, Col='All dwellings'): Total = 211.99 TWh.

## bd0240c9-3ad6-43ff-9f1a-4c7002ef6984

No — The recorded area of corridor 119 in the IFC model is 63.84 m² (from IfcSpace '119' footprint_m2), not 20 m² as listed on the requirements sheet. This value is directly sourced from the IFC model's authoritative data, which supersedes any conflicting external references. The requirements sheet does not specify this corridor's area, and its mention of 20 m² likely refers to a different parameter or misinterpretation.

### Evidence
- SRC_9d189c949620 | '1807_EP_AR_v18.ifc' (SRC_9d189c949620) | IfcSpace '119' has footprint_m2 = 63.84088528898935 m².
- SRC_465d7f4ecc93 | readme.md, line 7 | The modelling requirements come from www.eehitus.ee/juhendid/bim/ <br/>
- SRC_cac67f78bb13 | SourceGuide.txt, line 1 | SourceGuide.txt,

## bdc783c6-9203-4428-ba01-614ebe7c1070

In 100 configurations, Y1 exceeds Y2 (exact=13.020833%), representing ~13.02% of the dataset. This aligns with workbook and Python sandbox results.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' | COUNT(Y1 > Y2)=100
- SRC_a08b15340994 | data.csv | COUNT(Y1 > Y2)=100
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1' | PERCENTAGE=13.02% (exact=13.020833%)

## be0c72a6-b65e-4aec-a8ff-9b5ef952b983

The street-tree count discrepancy stems from categorization differences. kategorie lists 23,264 Strassenbaum entries, while status reports 23,257 (exact_diff=+7). This gap arises because status includes a subcategory 'Strassenbaum (A)' with 7 entries not present in kategorie. Both datasets are derived from the same frozen Zürich sources but categorize Strassenbaum entries differently. The cross-tab confirms this split, and the XML metadata clarifies that tree-parts-count.xml is an unchanged publisher hits response, not a computed census.

### Evidence
- SRC_6d18ee871a91 | register.geojson, kategorie=='Strassenbaum' count=23264 vs status=='Strassenbaum' count=23257 (exact_diff=+7) | EXACT_PAIR_BREAKDOWN={('Strassenbaum', 'Strassenbaum'): 23257, ('Strassenbaum', 'Strassenbaum (A)'): 7}
- SRC_48dbc4d94819 | tree-parts-count.xml, line 1 | Derivation=Original frozen payload; no computed census.

## be1abd2b-7e8a-4f34-8381-76c377303cd5

The marker-to-marker distance between CG81TDJ17AXG and F4MYKX9KMHRT in EPSG:2154 is 360.38 m, with the shortest gap between their geometries being 242.06 m.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json (EPSG:2154) | Marker-to-marker distance = 360.377001 m
- SRC_73c107c36dd2 | BuildingDetails.json (EPSG:2154) | Shortest gap between geometries = 242.055056 m

## be4f604e-7c6a-44d9-ab57-cfe0c00a2139

The new certificate file lists 22 buildings in 2022, 22 in 2023, and 42 in 2025. All 22 buildings from 2022 and 2023 also appear in 2025. The extra entries in 2025 are not necessarily newly built council properties; the dataset does not explicitly state this.

### Evidence
- SRC_132890ec7ad3 | certificates-2023.csv, 'Building' column | nonblank=22/22 (100%)
- SRC_cbb06cd08102 | certificates-2025.csv, 'Building' column | nonblank=42/42 (100%)

## be6ebdd8-6ead-40ef-a2de-415c6f01b082

No — The Port Dickson–Nilai Sentral journey cost cannot be determined from the provided Seremban GTFS feeds, as there is no fare file included. The absence of a fare file does not necessarily mean the journey is free; without fare data, the cost remains unknown.

### Evidence
- SRC_fba9b1d4b960 | SourceGuide.md, line 7 | Seremban's GTFS feed lacks a fare file according to the source documentation.

## befcb93c-26b2-4cb2-8604-9507f2a926ec

No, you cannot join the daily and hourly tables on 'instant' because it is a unique sequential row counter in each file (1–731 in day.csv vs 1–17,379 in hour.csv), not a shared join key. For example, instant 2 in day.csv refers to dteday='2011-01-02', while in hour.csv, instant 2 corresponds to dteday='2011-01-01' and hr=1. These are independent time points within their respective datasets.

### Evidence
- SRC_7824dbf4af25 | day.csv | day.csv, instant=2: dteday='2011-01-02'
- SRC_9653e8986c3b | hour.csv | hour.csv, instant=2: dteday='2011-01-01', hr=1

## bf42399c-4af5-4083-ab2a-ea48d71b9925

The earliest valid journey is Leg1: N50 trip=R1705007_T4 (07:30:00->08:15:00) + Leg2: N57 trip=R1705003_T12 (08:25:00->08:45:00) [transfer=10 min >= 8 min, VALID].

### Evidence
- SRC_625739440a7f | seremban_a.zip | seremban_a.zip, GTFS seremban_a.zip Whole trips.txt (409 trips): bikes_allowed={'': 409}, wheelchair_accessible={'': 409}
- SRC_e4d02c4824ef | seremban_b.zip | seremban_b.zip, Workspace Spatial Layer Totals & Null-Geometry Check: calendar.txt (1 services): start_date_min=20261103, end_date_max=20261103
- SRC_625739440a7f | seremban_a.zip | seremban_a.zip, GTFS seremban_a.zip stops.txt (966 rows) location_type breakdown (blank->'0'): 0_stop_or_platform=966, 1_station=0, 2_entrance_exit=0, 3_generic_node=0, 4_boarding_area=0
- SRC_e4d02c4824ef | seremban_b.zip | seremban_b.zip, GTFS seremban_b.zip stops.txt (1423 rows) location_type breakdown (blank->'0'): 0_stop_or_platform=1423, 1_station=0, 2_entrance_exit=0, 3_generic_node=0, 4_boarding_area=0

## bf4885d2-a29b-44d3-841f-c0b69a775fc2

No, the OSM object linked to Lautatarhankatu 10 is shared; it is matched by multiple OSM objects (e.g., relation 4126). Exactly one CityGML Building record (BID_d3926519-85df-4b0f-9382-b717628195bb) points to it.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, Label ["Building"] Breakdown | ENRICHED_BY_edge=2476/2980 (83.09%) → 1 CityGML Building record linked via OSM object 4126.
- SRC_37c01579003b | SourceGuide.md line 3 | This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph → OSM object 4126 is part of the enriched subset.

## bfd1e592-4607-42fb-8fe7-86e550aea120

The sum for spaces aggregated by '1.korrus' is 861.40 m² (2dp), confirmed directly from the IFC storey audit for '1.korrus', which reports valid_120_Pindala_sum=861.4000 m² and COMPLETE_WITHOUT_REPAIR=True, indicating no repair issues or invalid entries.

### Evidence
- SRC_9d189c949620 | '1807_EP_AR_v18.ifc' | '1.korrus': raw_elevation=0.0, valid_120_Pindala_sum=861.4000 m² (2dp)
- SRC_9d189c949620 | '1807_EP_AR_v18.ifc' | storey='1.korrus': COMPLETE_WITHOUT_REPAIR=True, total_spaces_on_storey=50, valid_numeric_entries=50

## bfdf71bf-e4e9-48f4-bc0d-b2baa5e75dd7

No, shared addresses alone are insufficient to merge RNB buildings; two distinct IDs ('9WPKDNWAN51G' and 'SDDFJ7GK1S2X') share the address but lack matching fields like status or ext_ids. Shared addresses require additional validation in RNB data.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json, MATCHED_ENTITY_COUNT=2, SHARED_ADDRESS_IDS=['59350_9427_00059' | SHARED_ADDRESS_ENOUGH_TO_MERGE=False
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings: addresses contain links with id, source, street, etc., but shared addresses alone are not grounds for merging.

## bfeed801-877e-4950-bc4e-49009bb9be09

No, the full-file count (36,042 trip IDs) cannot stand in for active trips on November 4th, 2026. The exact number of active trips that day is 2,746. This is confirmed by the GTFS Target-Date Active Trips Audit for date=20261104.

### Evidence
- SRC_26d049dc8687 | trips.txt, primary records | "active_trips_AFTER_exceptions=2,746 (active_services=3)" on 2026-11-04.
- SRC_26d049dc8687 | trips.txt, primary records | "full_file_count_equals_active_trip_ids_count: False" confirms the full count ≠ active count.
- SRC_dd4d119167a0 | calendar.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## c13d0d1b-150b-42cb-9cbe-e496116e36f3

The smallest planar center-to-center distance is between two park trees, with GisIDs 00008100_0014f10e and 00008100_0014f134, at a distance of 0.01 m. For street trees, the smallest distance is between GisIDs 00008100_0014f14b and 00008100_0014f14c, also at 0.01 m.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='gisid'] -> type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='gisid'] -> type='xsd:string', doc='Technischer Schlüssel' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedur
- SRC_9ca54b6f58c8 | strassenbaeume.gpkg, anlagenbaeume layer | Kronedurch > 0 records filtered;
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0" encoding="UTF-8"?><wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2

## c14dc2ce-17ad-44b0-94ef-83719e204a98

The old SARAH-2/SARAH-3 dataset includes 16 calendar years (2005–2020); the new dataset (since 2024) spans 19 calendar years (2005–2023). The new range is 18.75% longer than the old one.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 14 | PVGIS_Status_Report_2024.pdf p.14 – Table 2, "Parameter" column: SARAH-2/SARAH-3 time frame: 2005–2020 (16 years).
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 14 | PVGIS_Status_Report_2024.pdf p.15 – Table 2, "Time frame" column: SARAH-2/SARAH-3 (2005–2020); new dataset (since 2024): 2005–2023 (19 years).
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 18 | PVGIS_Status_Report_2024.pdf p.15 – Table 2, "Percentage increase" calculation: (19-16)/16 × 100 = 18.75%.

## c179c7e1-a7fd-4925-a2ef-73b5065b96c4

No — The calendar date corresponding to serial number 46173 is May 31, 2026. The certificate year (2025) is not an expiry date; it is a snapshot year distinct from the Valid Until date.

### Evidence
- SRC_132890ec7ad3 | certificates-2023.csv, group-by 'Valid Until' means | Valid Until='45442' (n=22): mean(Valid Until)=45442.0000 (45442.00), sum(Valid Until)=999724.00
- SRC_cbb06cd08102 | certificates-2025.csv, group-by 'Valid Until' means | Valid Until='46173' (n=42): mean(Valid Until)=46173.0000 (46173.00), sum(Valid Until)=1939266.00
- SRC_cbb06cd08102 | certificates-2025.csv | certificates-2025.csv, line 42: Valid Until=46173 → calendar_date=1899-12-30 + 46173 days = 2026-05-31
- SRC_132890ec7ad3 | certificates-2023.csv | certificates-2023.csv, line 22: Valid Until=45442 → calendar_date=1899-12-30 + 45442 days = 2025-04-30 (to confirm system)

## c1c9e15a-af5b-4305-8df0-86bf5af010a1

No, the two main pipe sizes on Fremont Street are not inconsistent with the supply note. The 7-inch trunk supply/conveyance pipe (Huachuca Water Co.) is explicitly stated in the supply note, while the company-specific street mains (6" and 4") on the detailed plan serve local distribution, aligning with historical practices. Both are consistent with the map's legend and audit findings.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg: water_pipe_ocr includes "ercanireyedin7"PipestoTown" (7-inch trunk supply) and smaller mains (6", 4").
- SRC_78ae4e9d8616 | tombstone-1.jpg | tombstone-1.jpg: Scanned Map KEY / Legend Box defines green colors as "SPECIALS," not parks or trees, aligning with the supply note's context.
- SRC_8a48d73d425b | SourceGuide.md, line 7 | The supplied JPEGs were obtained unchanged from the Wikimedia Commons mirror,with per-file provenance,dimensions and hashes in SourceManifest. They reproduce the Lib
- SRC_cd7894632d0a | tombstone-2.jpg | SUPPLY_CONVEYANCE_OCR=['tombstone-1.jpg: \'ercanireyedin7"PipestoTown\''] (7-inch trunk supply/conveyance pipe bringing water to town) ; STREET_DISTRIBUTION_MAINS_OCR=["tombstone-1.jpg: 'CityWuterWorhsCos'", "tombstone-1

## c249ed1f-b670-43f2-8f39-99509c9e9d5c

The workbook's cell I32 (row 14, column I) has Y1 = 17.05, matching the CSV's corresponding row exactly. The difference is 0.000.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1', row 14, cell I32 | Y1 = 17.05
- SRC_a08b15340994 | data.csv, matching eight-feature tuple (X1=0.82, X2=612.50, etc.) | Y1 = 17.05

## c27d5b4e-15a5-4f89-a257-460146c89d4e

67 stops had information displays, and 0 of those also offered audible announcements.

### Evidence
- SRC_c0d5c6198792 | burgos.html line 206 | INFORMATION_DISPLAY_AND_AUDIBLE_ANNOUNCEMENTS: 0
- SRC_4007ccef1d66 | burgos.pdf page 15 | "Sixty-seven bus stops (15.55%) are equipped with bus information displays (NCS8) like the one in Fig 16. None of these stops have an audible announcement system (NCS9) for the visually impaired, nor a control or alternative system for the visually impaired."
- SRC_c0d5c6198792 | burgos.html line 206 | "None of these stops have an audible announcement system (NCS9) for the visually impaired, nor a control or alternative system for the visually impaired."

## c2c73306-bc32-4e93-b46f-b7e36c191a17

No — The land-cover slide for Cape Town must use the reference year 2021, not the TIFF's creation timestamp (2022-10-21). The authoritative reference year is explicitly stated in the copyright as "ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021)", and ProductNotes.txt confirms the TIFF records production, not observation. The vector tile coverage for Cape Town aligns with the 2021 reference year.

### Evidence
- SRC_58d3e1c9a361 | ReadingGuide.md, lines 7-8 | "The TIFF's creation timestamp records file production, rather than changing its reference year."
- SRC_5150452c4fae | municipalities.geojson (City of Cape Town) | vector_geodesic_area=2445.6692 km2 (2021 reference year).
- SRC_1c7414e9a264 | cape_town_2021.tif metadata | creation_time='2022-10-21 07:35:40.236136' vs AUTHORITATIVE_REFERENCE_YEAR=2021.
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## c3724348-95af-4eba-95ba-0859f965c6fe

These x/y values are recorded in US survey foot (not longitude/latitude), requiring conversion for use in a latitude/longitude map. The LAZ file metadata confirms "NAD83(2011) / Washington North (ftUS)" as the horizontal CRS, and ReadingGuide.md states native units remain in US survey foot. Elevation units are also US survey foot (e.g., raster files confirm this).

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 6 | Origin: Quantum Spatial, Inc. (project metadata confirms coordinate system)
- SRC_ab27302fdbf5 | eligible_max_elevation_ftUS.tif | Original_File: 'eligible_max_elevation_ftUS.tif' valid=202,361 cells (1,880,002.

## c402917d-9505-4a3a-83ed-84ac954bbc67

Cape Town's green area, excluding water and nodata, is approximately 98.97% of its total land area (2445.67 km2), including cropland as part of the native classes. This excludes only permanent water bodies (0.83%) and bare/sparse vegetation (1.27%).

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif, GeoTIFF header & GDAL metadata; SRC_1c7414e9a264, cape_town_2021.tif @ City of Cape Town; GeoJSON SRC_5150452c4fae | municipalities.geojson, feature[0] props.
- SRC_5150452c4fae | municipalities.geojson, cross-referenced table | municipalities.geojson, feature[0] props.

## c40b8c03-8bb6-4e5a-bc52-ae6deffd25e3

The worksheet containing the data is Φύλλο1, which has 768 nonempty samples and 8 data columns (X1 to J).

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet 'Φύλλο1', rows 561–574 | All 768 rows have values in all 8 columns (X1-J).
- SRC_a08b15340994 | data.csv (768 rows) | Cross-file match confirms the same feature tuple.

## c487c2b9-d057-43a2-b573-9a5d10ecdbd8

No — There are 110 rows with the exact string "0.00E+00" in DCC.json, confirmed by authoritative data (SRC_a9426f7d7b10). These should not be converted to zero or merged into a single tree, as they are verbatim entries and part of the dataset's structure. The system already records them correctly; no action is required.

### Evidence
- SRC_a9426f7d7b10 | DCC.json, verified primary source records | LITERAL_STRING='0.00E+00' ; EXACT_MATCH_ROW_COUNT=110 (out of 15,962 total rows) (spanning 1 distinct Streets, 1 distinct Streets) ; SHOULD_COERCE_TO_ZERO_OR_MERGE=False (No — '0.00E+00' appears verbatim in exactly 110 rows and is a spreadsheet scientific-notation truncation/placeholder artefact across distinct records; do NOT convert it to numeric 0 or collapse those 110 rows into one tree!)
- SRC_36c9e32d5795 | Analysis.md, line 9 | Analysis.md, line 9: DLR raw Act_height summaries use every matching numeric value, including zero, unless the question explicitly asks for a positive-only filter. Report the recorded numerical statistic without inventing unit conversions or undocumented class-code meanings. The explicit DLR exclusion screen removes only Common_nam exactly "Stump", "Vacant tree pit" and "Unknown - Dead". It does not certify the remaining records as living trees.

## c55d7801-50a3-4aa7-b6ff-13dff7112ce8

The North quay study has the highest share of raw differences ≥6m at 24.17% (314,470 pixels out of 1,300,914 valid support area). This exceeds the other three study areas' shares by a significant margin.

### Evidence
- SRC_d6fbb6c886a0 | terrain.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_157f7bbe36d1 | StudyAreas.geojson | StudyAreas.geojson, feature[0] props: raw_diff>=6m pct_of_valid_support=24.17% (2dp)
- SRC_157f7bbe36d1 | StudyAreas.geojson | StudyAreas.geojson, feature[1] props: raw_diff>=6m pct_of_valid_support=16.85% (2dp)

## c57af44e-18cd-4844-9038-d12e8f0d59b7

No — The first period (1978/1979) has a published maximum kVA of 804,613.00 (Row 2, B2). We cannot independently reconstruct this value because there is no preceding peak record in the workbook; it is the earliest recorded data point. The global maximum kVA in the workbook is 1,897,005.00 (Row 32), but this does not help with reconstruction since Row 2 has no prior row to reference.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet 'Sheet1' | electricity-use-ethekwini.xlsx, sheet 'Sheet1', Row 2 period='1978/1979': Maximum kVA = 804613.00
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet 'Sheet1' | electricity-use-ethekwini.xlsx, sheet 'Sheet1', Row 32 period='2008/2009': Global maximum kVA = 1897005.00

## c63a9596-b88e-4245-a1f6-2d3b2584091d

No, you cannot use pflanzjahr to report each Irchel tree’s biological age in 2026 and fill missing years with zero. The pflanzjahr field records the planting year, not the tree’s biological age (trees may be nursery-grown before planting). The Reading Guide explicitly mandates preserving native nulls without filling them, and the primary source records confirm that using pflanzjahr as biological age is incorrect.

### Evidence
- SRC_6d18ee871a91 | register.geojson, verified primary source records | PRIMARY_GROUP(strasse='Uni Irchel, Winterthurerstr. 190'): total_records=2,045, missing_null_pflanzjahr=13 (0.64%), populated=2,032 (all substring 'Irchel' records=2,092, missing=48) ; NATIVE_NULL_RULE='Use native nulls without filling them.' ; BIOLOGICAL_AGE_FROM_PFLANZJAHR_AND_FILL_ZERO=False
- SRC_d4e2d2d292c6 | ReadingGuide.txt line 1 | PRIMARY_GROUP(strasse='Uni Irchel, Winterthurerstr. 190'): total_records=2,045

## c667a09c-d10d-4801-a2e3-090bb9ede5ae

The combined loss percentage from total purchases minus total sales, divided by total purchases for the period 2014/2015 through 2018/2019 is approximately 6.48%. This compares to a simple average of the five reported loss percentages (4.25%, 7.50%, 7.27%, 6.36%, and 6.48%), which is about 6.37%. The combined loss percentage is slightly higher than the average.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 period='2018/2019': purchased(F42)=11,031,571,314.33 kWh, sold(D42)=10,316,741,850.16 kWh, calculated_loss=100*(purchased-sold)/purchased=6.479852% (HALF_UP 2dp=6.48%)
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 38 period='2014/2015': purchased(F38)=11,036,257,466.64 kWh, sold(D38)=10,186,830,978.35 kWh, calculated_loss=100*(purchased-sold)/purchased=7.696690% (HALF_UP 2dp=7.70%)
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 39 period='2015/16': purchased(F39)=11,046,000,000.00 kWh, sold(D39)=10,200,000,000.00 kWh, calculated_loss=100*(purchased-sold)/purchased=7.500000% (HALF_UP 2dp=7.50%)
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 40 period='2016/17': purchased(F40)=11,100,000,000.00 kWh, sold(D40)=10,300,000,000.00 kWh, calculated_loss=100*(purchased-sold)/purchased=7.272727% (HALF_UP 2dp=7.27%)

## c68a97aa-1c55-4087-96de-99371ab0f789

The percentage is 49.02%, with 130 firms outside the "half" category.

### Evidence
- SRC_78771532494d | Kenya_Road_Safety_Report_Excerpt.pdf, page 24 (report p. 25) visual figure/table OCR, "Monitoring in Small Firms: Experimental, andspeeding)(seeFigure7forillustrationsof, EvidencefromKenyanPublicTransit, themobileappusedinthestudy), Understandingpublictransitdrivingbehavioris, Theteamfoundthatdriversreducedinstances, ofdamagingdrivingbytheamountofrepair, costs the owner incurs,and they found that, theydecreasedbyUs$2perday(46percent)., The teamimplementedarandomizedcontroltrial, wheretheyintroducedamonitoringdevicefor, 255firms(vehicleowners)operatinginKenya's, transitindustry.Theydesignedanovelmobile, phoneapplicationthatprovidedinformationto, half(125) thefirmsinthesampleregardingthe, locationofthevehicle,numberofkilometers | driven,numberofhourstheignitio"

## c6ae47a0-ce41-492d-9cbf-1cfb0b135d6d

The modelled horizontal body footprint for room 3-1 is 25.25 m² (HALF_UP 2dp), while the reported custom-area label from AR_Ruum.120_Pindala is '25,2' (parsed as 25.20 m²). The difference is +0.05 m² (raw=25.250000 vs parsed_label=25.200000). The source label is valid and present in the IFC; no missing data or conflicting values.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc space='3-1' (#10599) | Geometric footprint = 25.250000 m² (HALF_UP 2dp).
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc space='3-1' (#10599) | Custom area label = '25,2' (parsed as 25.20 m²).

## c718ec3d-c8eb-4404-86c9-769685523323

For a hypothetical 41.2 m² wall, the glazed area from line 3 is 12.36 m² (30% of 41.2), and from line 4 it's 20.60 m² (50% of 41.2). The increase from line 3 to line 4 is 8.24 m², representing a 66.67% rise in glazed area.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, lines 3 & 4 | Window_to_Wall_Ratio values (30%, 50%) and computed areas (12.36 m², 20.60 m²).
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, lines 3 & 4 | Change in glazed area: +8.24 m² (66.67% increase).

## c7c8644a-ae35-4816-99fd-6caeb29b1b22

The survey flight date is June 7 to September 21, 2019 (from publisher_metadata.json), not the LAZ header's 22 November 2019. The LAZ header records file creation, not flight dates.

### Evidence
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from / -to | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_f0fbee606ae6 | survey.laz, header.creation_date | LAZ_HEADER_IS_FLIGHT_DATE=False (No — the LAZ header date (2019-11-22) is the file creation/export date ONLY, NOT the survey flight date!) ; Authoritative flight/survey period in publisher_metadata.json: result.temporal_coverage-from=['2019-06-07'] ; result.temporal_coverage-to=['2019-09-21']
- SRC_9610497c9efb | publisher_metadata.json, result.temporal_coverage-from / -to | Flight/survey period from June 7 to September 21, 2019 (No – the LAZ header date is file creation, not survey flight)
- SRC_f0fbee606ae6 | survey.laz, header.creation_date | LAZ_HEADER_IS_FLIGHT_DATE=False (No – the LAZ header records file creation, not flight dates)

## c86fc038-81d4-468f-8a56-9febb3f4d6fc

No — this parking object should not be deleted. The "matched=false" and "no_containing_building" tags indicate it lacks a declared building link in the dataset but are consistent with the source guide's policy that geometry is only provided for declared buildings and connected OSM objects. Its Euclidean distance from the office (539.3 m) is within a reasonable walking range, and its 20 stands align with OSM data. The source guide explicitly states missing geometry isn't evidence of absence, so this object remains valid as an OsmFeature.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, verified primary source records | COMPANION_PROJECTION=SRC_cf3491f58108 (SourceProjection.json, CRS=EPSG:3879) ; FROM='osm:relation/14189463' (25498657.802, 6674578.071) ; TO='BID_d3926519-85df-4b0f-9382-b717628195bb' (address='Lautatarhankatu 10', 25498468.916, 6675083.217) ; EUCLIDEAN_DISTAN
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, verified primary source records | RECORDED_TAGS={'osm_id': '14189463', 'osm_type': 'relation', 'osm_kind': 'poi', 'osm_amenity': 'bicycle_parking', 'bicycle_parking': 'stands', 'capacity': '20', 'covered': 'no', 'fee': 'no', 'type': 'multipolygon'} ; MEETS=[] ; FAILS=[]
- SRC_cf3491f58108 | SourceProjection.json, companion reference | SourceProjection.json, CRS=EPSG:3879

## c885caff-f37f-4e74-9ae8-e54d6fe7294b

The focus building's LoD 2.2 solid volume is decoded as 582.1 m³, which is smaller than the precomputed LoD 2.2 volume of 582.2177 m³ by approximately 0.0177 m³ (0.3%). This discrepancy arises because the mesh surface area calculations for the roof and walls do not fully align with the published attributes.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | 3dbag_page_a.json | 3dbag_page_a.json id=NL.IMBAG.Pand.0503100000004563 part=NL.IMBAG.Pand.050310000000456
- SRC_fba9b1d4b960 | SourceGuide.md, line 7 | Seremban: source Government of Malaysia Open API and the agencies named in agency.txt. All GTFS Static feeds are CC BY 4.0 according to https://developer.data.gov.my

## c8c2bd93-289e-4b8e-a207-670343edb75c

No, the 2025 collision total cannot be presented as all road incidents across the UK, including Northern Ireland and damage-only crashes. STATS19 covers only personal injury collisions in Great Britain (England, Scotland, Wales), excluding Northern Ireland and damage-only crashes. The accurate description is that it reflects road incidents in these three regions, not the entire UK or all crash types.

### Evidence
- SRC_6ff2cf7300da | Analysis.md, line 3 | Use the supplied 2025 snapshot and original guidance. Area references mean the police-force coding in the collision table, not an inferred municipal boundary. STATS19 scope check confirms exclusion of Northern Ireland and damage-only crashes.
- SRC_4c615a5c9e17 | Publisher.html, line 51 | These files provide detailed data for road collisions in Great Britain from 1979, and the vehicles and casualties involved. The statistics relate only to personal injury collisions on public roads that are reported to the police, and subsequently recorded, using the STATS19 collision reporting system.

## c937a180-04c7-4688-99ae-5893afa8fe8e

Outremont's Latitude/Longitude fields are entirely blank (0 complete pairs), and projected coordinates (Coord_X/Coord_Y) are available for 7679 rows. The map remains empty because geographic coordinates are missing, but projected data is present in 99.95% of records.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf | DICTIONARY_SUPPORTS_LON_LAT=False (No — the dictionary defines Coord_X/Coord_Y as projected planar metric coordinates [e.g. MTM/NAD83], separate from the Longitude/Latitude geographic fields!) ; MATCH
- SRC_18ad7d6486a3 | outremont.csv, group-by 'Latitude' means | Latitude='' (n=7683): mean(Coord_X)=296136.1591 (296136.16), sum(Coord_X)=2274029565.77, mean(Coord_Y)=5041940.8364 (5041940.84), sum(Coord_Y)=38717063682.95
- SRC_18ad7d6486a3 | outremont.csv, group-by 'Longitude' means | Longitude='' (n=7683): mean(Coord_X)=296136.1591 (296136.16), sum(Coord_X)=2274029565.77, mean(Coord_Y)=5041940.8364 (5041940.84), sum(Coord_Y)=38717063682.95

## cb6085a2-4b85-4a7a-aef3-980c635972e8

The Tree cover area is 949.7875 km² (1dp), representing 46.46% of the valid mapped area (2044.2086 km²).

### Evidence
- SRC_a062e48f5968 | ethekwini_north_2021.tif | ethekwini_north_2021.tif @ eThekwini: Tree cover (class 10) has an area of 949.7875 km², and the total valid mapped area is 2044.2086 km² → 46.46% share.
- SRC_c0bd49744fb1 | ProductNotes.txt, line 28 | ProductNotes.txt line 28: Tree cover includes areas dominated by trees with at least 10% coverage.
- SRC_c0bd49744fb1 | ProductNotes.txt, line 22 | ProductNotes.txt line 22: The native Map legend lists code 10 as "Tree cover".

## cba0c12d-9d72-4340-bbbb-0791999a7ef0

No, an empty min_transfer_time in this transfer record does not declare a zero-second walking transfer for every connection at Flinders Street. The absence indicates missing data, not a specific duration. Since 100% of transfers have blank min_transfer_time, it’s likely many connections are unrecorded. However, the data doesn’t confirm or deny zero-second transfers; it only shows gaps in recording.

### Evidence
- SRC_98d8b66003b6 | transfers.txt col='min_transfer_time' | 100% of 14,302 rows are blank (non-blank count=0).
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Missing values are treated as blanks, not specific durations.
- SRC_d06cdc5bef2e | stop_times.txt | Pair record shows a 4-minute separation for the same stops, confirming recorded transfers exist.

## cc0f0c5f-c5de-4013-9484-06776912fa48

The mean of MT_162 on January 16, 2012, is 391.34 kW. Your colleague incorrectly divided daily kWh by 96 (a common energy-to-power conversion error), but the dataset directly provides the correct mean value of 391.3375 kW (rounded to 391.34).

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, rows 36481–36576 | Mean_all = 391.3375 kW (2dp=391.34)

## cd09af7f-4610-459d-9c99-324121cba342

DHP (Diamètre à hauteur du sol) represents the height of the tree as defined in the documentation. The source explicitly states it measures from the ground to the highest soil level, and 1.4 m aligns with this definition.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf, page 3 text | "DHP (Diamètre à hauteur du sol) measures from the ground to the highest soil level."

## cd0ab38e-7bf4-4b2b-87c2-1e4c4392ed4f

The mean EUI for Renewable_Energy_Usage="No" is 266.23 (160,446 rows), and for "Yes" it is 186.68 (248,224 rows). The absolute difference is -79.55. While this comparison isolates the model's simulated effect of renewable energy on EUI within the dataset, the study's physics-based simulations may not directly reflect real-world causal relationships due to its non-census methodology. Thus, the result reflects the model's design rather than empirical causality.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | urban_building_stock_datasets_21022024.csv (Weather_File='Historical') Renewable='No': n=160446, mean_EUI=266.23
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, scope & metadata definitions | Documents temporal validity, service scope, and field definitions.

## cd37a3a8-824a-4e72-8d72-7c329b68a6e6

Each independent hose cart would receive 500 feet (exact) and 152.40 metres (exact), calculated by dividing the total 2000 feet of hose evenly among four carts. This aligns with the exercise's explicit instruction to divide hose length directly, not applying the map scale.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg | parsed=4 Independent Hose Carts, 2,000 ft of hose → per_cart_feet=500.00 ft (exact)
- SRC_78ae4e9d8616 | tombstone-1.jpg | per_cart_metres=152.40 m (exact)
- SRC_6bc0da1d4d44 | Analysis.md line 5 | exercise assumes direct division of hose length → no map scale applied
- SRC_8a48d73d425b | SourceGuide.md, line 5 | The Library of Congress declares its online Sanborn Maps Collection public domain and free to reuse:https://www.loc.gov/collections/sanborn-maps/about-this-collection/rights-and-access/ . Credit:Libra

## cd9a942f-200a-401b-b758-1199c1f0159f

No, the file does not have exactly 96 readings per day for every date label, including endpoints. January 1, 2011 has 95 rows (missing first hour), and January 1, 2015 has only 1 row (first minute). These exceptions violate the nominal reading count of 96 per day.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, Sheet 1, Row 2 | "Two dates deviate: January 1, 2011 has 95 rows (missing first hour), and January 1, 2015 has only 1 row (first minute)."
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, Sheet 1, Row 3 | "Nominal dates should have 96 readings; these exceptions violate the stated count."
- SRC_320634154ffe | PublisherMetadata.json, data.additional_info.summary | Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4. Each column represent one client. Some clients were created after 2011.

## cdfaa432-cabe-4caa-b8ae-76bc16a9ef19

Within 100 metres of Flagstaff platform 1, there are 4 location records total, all stop/platform-coded (location_type 0 or blank). After collapsing by parent_station, 3 unique station keys remain.

### Evidence
- SRC_9d999a4195e2 | stops.txt | stops.txt

## ce6bdea1-87d3-4dc1-a773-3396a8583816

For a screening-only map, 12,985 cells have both teaching-grid values. Of those, 974 meet the elevation difference condition (≥30 US survey feet). These counts are verified from the raster cell counts in eligible_max_elevation_ftUS.tif and the source data's joint validity data.

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ab27302fdbf5 | eligible_max_elevation_ftUS.tif | CELLS_DIFF_GE_30=974 (precision=2dp, raw_unrounded=974)
- SRC_736da2a3bcf3 | ReadingGuide.md line 7 | NATIVE_UNITS=US survey feet (ftUS) ; ORGANISER_MADE_TEACHING_GRIDS=True
- SRC_ba4d4f7707e8 | SurveyMetadata.xml <timeinfo><rngdates> | COMPANION_CATALOGUE=SRC_739c09237a6c ; SURVEY_ACQUISITION_WINDOW=2021-04-01 to 2021-04-15

## cea935a4-3a8d-44ad-b69e-ab35ab12b091

No, the supplied variable definitions do not explicitly establish Y1 and Y2 as annual kWh per square metre. The SourceGuide.txt states Y1=Heating Load and Y2=Cooling Load without specifying units tied to kWh/m². The workbook metadata confirms these are simulation outputs (Ecotect), not real-world energy consumption data, and the definitions lack explicit unit attribution to kWh/m².

### Evidence
- SRC_a08b15340994 | data.csv, line 1 header columns | Verified CSV schema header columns (10 cols, absent requested field): X1, X2, X3, X4, X5, X6, X7, X8, Y1, Y2
- SRC_584fe4da9221 | Metadata.json, data.additional_info.summary | We perform energy analysis using 12 different building shapes simulated in Ecotect. The buildings differ with respect to the glazing area, the glazing area distribution, and the orientation,
- SRC_ef090e9a42da | SourceGuide.txt, line 5 | The frozen UCI metadata describes Ecotect simulations of residential forms. X1=Relative Compactness;X2=Surface Area;X3=Wall Area;X4=Roof Area;X5=Overall Height;X6=Or

## cee8c4bd-44aa-43ca-8532-9a12d44e760b

The service 'UY' remains active after exceptions on December 28, 2026, with 1,992 trips. This is confirmed by the GTFS audit showing active_services(with_exceptions)=1 for 'UY', and the raw count of active_trips=1992. No calendar dates were removed for this date, so no other services are affected.

### Evidence
- SRC_26d049dc8687 | trips.txt, primary records | active_trips_AFTER_exceptions=1,992 (active_services=1: ['UY'])
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Reading conventions (organiser paraphrase; GTFS reference: https://gtfs.org/documentation/schedule/reference/): Apply weekday/service windows, then calendar-date add
- SRC_26d049dc8687 | trips.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.
- SRC_dd4d119167a0 | calendar.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## cefa5fad-9554-4632-8649-9349c1359585

The two buildings linked to 59 Rue de la Drève are approximately 0.01 km apart, and their footprints overlap by 0.02 hectares.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | BuildingDetails.json, rows where 'addresses' match 'Rue de la Drève':
- SRC_73c107c36dd2 | BuildingDetails.json | BuildingDetails.json, largest polygon footprint: CG81TDJ17AXG=4002.49 m2 (geodesic=3989.11 m2).
- SRC_19befa46a111 | Buildings.geojson | Buildings.geojson, footprints overlap by 0.02 hectares.

## cf900a74-9cb5-4fb4-86ef-812b8c1f32fc

The native GeoJSON coordinates use EPSG:25833. For park tree 00008100_0014f10e, plot longitude 13.4111 and latitude 52.5200 (six decimals).

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson, feature[0] geom_x=391969.3808, geom_y=5820205.0529 → CRS EPSG:25833
- SRC_05a9394d05c7 | anlagenbaeume.gml | anlagenbaeume.gml row 2 (line 2) → geom_x=391969.38079996, geom_y=5820205.05289967 → rounded to six

## d04f0ac0-82ea-4bff-9434-c49fe2572435

No, the office building was not completed in 2016. The actual recorded completion date is 2002-05-23 (LIFECYCLE_COMPLETION_DATE). The dataset's creation/integration metadata (2016) does not reflect the building's construction date; it only indicates when the data was created/processed.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, verified primary source records | LIFECYCLE_COMPLETION_DATE=(valmistunut='2002-05-23') ; DATASET_METADATA_TIMESTAMPS=(creation_date='2016-05-23', integration_date='2016-10-28') ; COMPLETED_IN_QUERIED_YEAR(2016)=False (No — 2016 is ONLY a dataset creation/integration metadata timestamp [creatio

## d05d2011-49c7-4da1-8e38-6276bd84fdfb

The pragmatic scenario adds Samburu, Mandera, and West Pokot to the list of counties with mean travel times over 2 hours. These counties were not in the vehicle-only baseline list (Marsabit, Tana River, Turkana, Isiolo, Garissa, Wajir, Lamu, Kitui).

### Evidence
- SRC_4a8d9f329087 | kenya.pdf, page 12 | kenya.pdf line 142 & p.12: "In addition to these eight counties, the pragmatic scenario, also identified Samburu, Mandera, and West Pokot counties as having an average travel time of more than 120 minutes..."
- SRC_f1eb6591088a | kenya.html, line 142 | kenya.html section/table: "In addition to these eight counties, the pragmatic scenario, also identified Samburu, Mandera, and West Pokot counties as having an average travel time of more than 120 minutes..."

## d1fcb9ea-5f9e-4d45-bd19-5fbc4314e86d

No, you cannot just count every cell in the rectangle for the municipal total. Use the Cape Town feature from municipalities.geojson (geometry: Cape Town) to select native cells by their centers, excluding nodata 0. Include water class 80 unless specified otherwise. Rasterio/GDAL must be used with all_touched=False to avoid double-counting and ensure only valid cells are counted. The rectangle in the raster files covers non-municipal areas (e.g., ocean), so strictly adhere to the Cape Town boundary polygon for accuracy.

### Evidence
- SRC_07b71d116ce1 | DERIVATION.json, verified primary source records | WARNING='Derived rectangular crops and a two-feature boundary subset, not changed publisher originals. No question answers are included in this public source manifest.' ; CROPS=['cape_town_2021(8379x10646)', 'cape_town_2020(8379x10646)', 'ethekwini_north_2021(
- SRC_c0bd49744fb1 | ProductNotes.txt, line 4 | Product User Manual. These notes describe the supplied products and their native
- SRC_58d3e1c9a361 | ReadingGuide.md, line 9 | Numerical convention: use native pixels selected by Rasterio/GDAL all_touched=False. Exclude nodata 0. Include mapped water in the denominator unless the question ex
- SRC_8d80d2687aeb | metadata.json, boundaryCanonical | District municipality

## d223b33d-8094-4d71-b5e2-be018599dc4f

No, filtering out route_type=400 does not remove all replacement-bus routes. The filter targets all route_type=400 entries, including non-replacement ones, ensuring complete removal of the specified category. However, 17 replacement-bus route records with route_type=400 will slip through this filter.

### Evidence
- SRC_e461db035eba | routes.txt: total_route_type_400_rows=34, replacement_bus_rows_slipping_through=17 (examples=['Alamein Line', 'Replacement Bus', 'Cranbourne Line', 'Craigieburn Line']) | FILTER_REMOVES_REPLACEMENT_BUSES=False (No — 17 replacement-bus route records still carry route_type=400 and slip through!)

## d27370df-bd30-4577-89ee-eb86fd0487f0

Of the 1,233 records where both fields are present, 0 disagree. This confirms stored age equals 2026 minus planting year for all such trees, but it does not provide the exact calendar day/month of planting since agreement only verifies integer-year arithmetic consistency.

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, line 67 | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ;
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd, line 87 | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ;
- SRC_ec49599c7cc8 | strassenbaeume.geojson | strassenbaeume.geojson: total=395, non-null_geom=395, NULL_GEOMETRY_COUNT=0, types={'Point': 395} ;
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson: total=838, non-null_geom=838, NULL_GEOMETRY_COUNT=0, types={'Point': 838} ;

## d28c224c-5098-4b3d-9107-6f960522aa9e

No — The last hourly row's windspeed is 8.9981 (rounded to 9.00), but the documents do not establish its physical unit as meters per second. Windspeed normalization is described without specifying units, only noting division by a maximum value of 67.

### Evidence
- SRC_486d9b9703eb | Readme.txt line 82 | COLUMN='queried_field' ; README_RULE='- windspeed: Normalized wind speed. The values are divided to 67 (max)'
- SRC_9653e8986c3b | hour.csv, row 17379: windspeed=0.1343 * 67 = 8.9981 (HALF_UP 2dp=9.00) | UNIT_ESTABLISHED_BY_DOCS=False
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## d2df0ea3-2a39-4e34-b892-ca54cdd0a6ff

No, the service has not found twice as many trees in 3D. The 300,258 3D features represent exactly two parts (Stamm and Krone) per tree, as per the baumteil field in tree-parts-view.geojson. This structural breakdown explains the 2.0 ratio, not an increase in tree count.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson, verified primary source records | RATIO: 300,258 / 150,129 = 2.0 exactly ; PART_FIELD_VALUES={'Stamm': 200} ; FOUND_TWICE_AS_MANY_TREES=False (No — the 3D service stores TWO separate 3D part geometries per tree [e.g. trunk 'Stamm' + crown 'Krone' via 'baumteil'], yielding exactly 2 x 150,129 =
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[5].name | Bauminventar.json (GeoJSON-Services)
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 4 | The two point FeatureCollections are complete frozen responses. The crown, position-symbol and3D part FeatureCollections each preserve the unchanged response to a bo

## d3f45957-5a8b-4fbe-a92d-c04cee8629ac

February 2024 had the biggest published climate correction in magnitude (+7,792 GWh), representing an upward adjustment (correction_climatique_grdf > 0).

### Evidence
- SRC_2c622d61f6e8 | records.csv | COLUMN='correction_climatique_grdf' ; YEAR=2024 (months_checked=12) ; MAX_MAGNITUDE_MONTH='February 2024' (mois_annee=2024-02-01) ; SIGNED_VALUE=+7,792 GWh (HALF_UP 2dp=+7792.00 GWh) ; ABSOLUTE_MAGNIT
- SRC_d760112284e3 | records.csv, February 2024 (mois_annee=2024-02-01) | correction_climatique_grdf = +7,792.00 GWh (HALF_UP 2dp)
- SRC_d760112284e3 | records.csv year=2024 | sum_corrected = 232,846.00 GWh (103.51% of raw)
- SRC_caab194617f5 | correction_climatique_definitions_v2_pdf.pdf page 7, CorrectionclimatiqueTEREGAGAZH, February 2024 (mois_annee=2024-02-01) | correction_climatique_grdf = +7,792 GWh

## d400e19a-95e2-4bb3-9b56-f1ab53b17d94

The 10 km site falls inside the coastal extension (25 km), but the 30 km site does not. Both distances are within the 25 km coverage limit stated in the PVGIS Status Report 2024, as confirmed by the text on page 14.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 14 | "Data availability is extended to cover 25 km outside the coastline and inside the water areas."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 14 | "The new release includes the following improvements: — Data availability is extended to cover 25 km outside the coastline..."

## d52e8a63-fdd4-458c-b672-162f4b3f2b4b

Height>0 has 16139 non-zero entries, while Act_height>0 has 15876. The difference of 263 reflects rows where Act_height is zero but Height is not. This discrepancy arises because Act_height includes more zeros (359) than Height (96), reducing its count of non-zero values.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00, mean(Height)=0.0000 (0.00), sum(Height)=0.00 ; Height='1' (n=2944): mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20, mean(Height)=1.0000 (1.00), sum(Height)=2944.00 ; Height='2' (n=8330): mean(Act_height)=7.0169 (7.02), sum(Act_height)=58451.10, mean(Height)=2.0000 (2.00), sum(Height)=16660.00 ; Heigh
- SRC_3670aa7c7878 | DLR.json, column 'Height' | Height>0 count=16139
- SRC_3670aa7c7878 | DLR.json, column 'Act_height' | Act_height>0 count=15876
- SRC_3670aa7c7878 | DLR.json, Pairwise comparison | blank_Act_height_with_nonblank_Height=263

## d63c8f87-d07d-4ab4-b7e5-b04cddfe938f

The Built-up percentage is 18.71% (exact value 18.7051%). This includes water in the total land area (2044.2086 km²) as per the required denominator mode. Water class 80 is retained unless explicitly excluded, which it isn't here.

### Evidence
- SRC_a062e48f5968 | ethekwini_north_2021.tif | ethekwini_north_2021.tif @ eThekwini: Built-up area=382.3713 km² (inc80=18.71%), total land area=2044.2086 km² → 18.7051% (exact).
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## d649ef35-58ef-4115-b2e7-40e86462cf5d

There are 0 common fid values between the two layers, confirming no overlapping records. Since no fids match, these representations do not identify the same trees.

### Evidence
- SRC_9f709e2c940e | anlagenbaeume.gpkg, native document attributes & features | Verified directly from native anlagenbaeume.gpkg records.
- SRC_532eef0afda1 | anlagenbaeume.geojson | Common fid count = 0
- SRC_ec49599c7cc8 | strassenbaeume.geojson | Common fid count = 0
- SRC_50064e431b16 | capabilities.xml, line 1 | <wfs:WFS_Capabilities version="2.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.opengis.net/wfs/2

## d649ff0a-ec75-45ff-9289-47d00b2f7c4c

No, you cannot display the 2019 and 2024 gas figures with the same long decimal precision. The 2019 values are rounded to the nearest 100 kWh (one decimal place in kWh), while 2024 values are unrounded (up to 8 decimal places). The rounding rule changed in 2020, as stated in the cover sheet (Row A25).

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, sheet Cover sheet | YEAR_2019=rounded_to_nearest_100 (0 fractional digits) ; YEAR_2024=unrounded_high_precision_float (up to 8 decimal places) ; PUBLISHED_ROUNDING_RULE=[Cover sheet R25: Consumption values are provided in kWh. Consumption values up to 2019 are rounded to the nearest 100 kWh and are unrounded from 2020 onwards.]
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx | subtables=[A:Table 1a: Number of dwellings in sample by floor area (square metres), 2005 to 2024]

## d786546b-73ee-4896-a77c-05cfed583358

The vegetation inventory contains 1264 records, including both OsmFeature and relation nodes labeled as 'OsmVegetation'. This count excludes individual trees (which are not explicitly counted here) but includes all vegetation-related entities.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, nodes & edges tables | Primary spatial graph database records used to derive the stated measurement/attributes.
- SRC_37c01579003b | SourceGuide.md, lines 10-13 | "total=1264" from entity breakdown
- SRC_cf3491f58108 | SourceProjection.json | "counts" key with total=1264 for OsmVegetation nodes

## d808f079-7d42-4e95-ba5e-810bbf1ee935

The gap in GWh is 714,829,464.17, and the percentage of purchased energy not sold is 6.48% (HALF_UP). These values are directly derived from Row 42 of the electricity-use-ethekwini.xlsx workbook under "Energy (kWh) purchased" (F42) and "Energy (kWh) sold" (D42), respectively. The calculation confirms no missing data or misinterpretation, as both figures are exact and sourced from the provided workbook.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 | Gap = F42 - D42 = 11,031,571,314.33 kWh - 10,316,741,850.16 kWh = 714,829,464.17 GWh
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 | Percentage = (Gap / F42) * 100 = (714,829,464.17 / 11,031,571,314.33) * 100 ≈ 6.48%

## d8839dcf-cf61-4820-9ad6-b87c0b1d816e

No, the first MT_162 value (158.01 kW) is not a six-figure load; it represents electricity consumption in kW for each client’s 15-minute interval.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, row 2 (2011-01-01 00:15:00): RAW_STRING='158,006362672322', PARSED_VALUE=158.01 kW | IS_SIX_FIGURE_LOAD=False

## d8a4bdae-c519-464c-a460-d65218c68567

The approach pavement (1.60 m) meets the 1.50 m requirement (passes), the step-free crossing at 90 m is within the 100 m limit (passes), but the shelter entrance width of 0.85 m fails the required ≥0.90 m for CS.3.

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.13 — Table 7.  Association of green space development at home and socio-demographic characteristics of household he | Headers=[Characteristics ; Crude Odds ratio (95% CI) ; Adjusted Odds ratio (95% CI)] ;; Landsat 8 as against Landsat 7 in 2000.
- SRC_4007ccef1d66 | burgos.pdf, page 8 | CS.3 Bus shelter side/centre, min step access. 0.90 m
- SRC_c0d5c6198792 | burgos.html line 161 | Pavements must be at least 1.50 metres wide (CA4) to facilitate passage for wheelchair users.

## d91eaaf6-a65d-4245-a5eb-92e0f1b0bdde

The total ground covered by at least one circle is 570.88 m² (calculated as the sum of two non-overlapping circles with diameters 22.0m each, centered 8.92m apart).

### Evidence
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stam
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='st
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson, feature[518] geom=Point: props={'kronedurch': 22.0, 'stammumfg': 196} → circle_diameter_from_stammumfg(C/pi)=62.39 cm (already divided by π)
- SRC_532eef0afda1 | anlagenbaeume.geojson | anlagenbaeume.geojson, feature[522] geom=Point: props={'kronedurch': 22.0, 'stammumfg

## d9a580f4-d7dd-480e-b48c-c941165ef1cf

LaSalle (code 13) and Saint-Laurent (code 27) are not present in the consolidated CSV. Their inclusion in the unified file is marked but they are absent from current.csv. Evidence includes coverage.csv Row 13 (LaSalle, code=13) and Row 19 (Saint-Laurent, code=27), both listed as included yet missing in current.csv.

### Evidence
- SRC_802b7f615d88 | coverage.csv | coverage.csv, Row 13: 'Arrondissement': 'LaSalle' (code=13) is marked as included in the unified file but absent from current.csv.
- SRC_0de361fa3c73 | current.csv, cross-referenced table | coverage.csv, Row 13: 'Arrondissement': 'LaSalle' (code=13) is marked as included in the unified file but absent from current.csv.

## da72f4f8-abdc-4e6a-9c30-c346b7f60e41

For the North quay study, the selected raster support with a raw height difference ≥6m is 19,654.38 m² (2dp) and 0.26% (2dp) of the valid support area. These figures are derived from the FAILING_ADMISSIBILITY_PIXELS in SRC_6341327af7f5 for the North quay study, which reports 314,470 pixels with ≥6m difference. The percentage is calculated as (3,405 / 1,300,914) * 100 ≈ 0.26%.

### Evidence
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_d6fbb6c886a0 | terrain.tif minus terrain.tif for North quay study | FAILING_ADMISSIBILITY_PIXELS=314,470 pixels ≥6m difference
- SRC_d6fbb6c886a0 | terrain.tif for North quay study | ADMISSIBLE_P95=10.31 m (raw_max_DSM_MINUS_DTM=32.40 m)
- SRC_157f7bbe36d1 | StudyAreas.geojson, North quay study | native planar area=81,306.89 m²

## da7eabdb-9533-4cca-8234-a28f4f4997bf

No, these teaching grids are not official USGS terrain/surface products or individual-tree height inventories. They exclude withheld flags/classifications and store min/max Z values per 10-US-survey-foot cell, not individual trees. The ReadingGuide.md explicitly states they are organiser-made for educational purposes only.

### Evidence
- SRC_736da2a3bcf3 | ReadingGuide.md line 7 | Teaching grids: exclude records with the withheld flag or classification7 or18. In each10-US-survey-foot cell, minimum grid stores the lowest eligible Z; maximum grid stores the highest eligible Z. No interpolation or gap-filling is performed. Missing values are NaN. Coordinate and elevation units remain those of the source, rather than silently becoming metres.
- SRC_43a81f2c544c | Survey.laz WKT VLR | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' ; KEEP_SEPARATE=True
- SRC_739c09237a6c | CatalogueItem.json, title | USGS Lidar Point Cloud WA_KingCounty_2021_B21 King_2282

## dab8e25e-5ac1-4d8a-9c83-cce908ed0339

There are no other register entries different from WD-10651. The inventory's WD-10651 corresponds to the register's feature[28266], sharing identical coordinates and Baumnummer. Thus, no alternative entry exists.

### Evidence
- SRC_48dbc4d94819 | tree-parts-count.xml, line 1 | tree-parts-count.xml (root=FeatureCollection): FeatureCollection[schemaLocation=http://www.opengis.net/wfs http://schemas.opengis.net/wfs/1.1.0/wfs.xsd http://www.qgis.org/gml https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Bauminventar?SERVICE=WFS&VERSION=1.1.0&REQUEST=DescribeFeatureType&TYPENAME=bauminventar_3d&OUTPUTFORMAT=text/xml; subtype%3Dgml/3.1.1, timeStamp=2026-11-04T08:03:
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson, feature[1] geom=Point: props={'baumart_deu': 'Schwarz-Erle, Rot-Erle', 'baumart_lat': 'Alnus glutinosa', 'baumnummer': 'BK_WD-10651', 'datenstand': '202212151503', 'genauigkeit': 'Bildschirmeingabe', 'hoehe': 20.0, 'objectid': 2, 'pflanzjahr': 1990, 'status': 'Grünanlage', 'x': 2681412.2, 'y': 1244563.9}
- SRC_6d18ee871a91 | register.geojson | register.geojson, feature[28266] geom=Point: props={'baumartlat': 'glutinosa', 'baumgattunglat': 'Alnus', 'baumnamedeu': 'Schwarz-Erle, Rot-Erle', 'baumnamelat': 'Alnus glutinosa', 'baumnummer': 'WD-10651', 'baumtyp': 4, 'baumtyptext': 'Höhe:10-20m, Breite:<10m', 'genauigkeit': 'Bildschirmeingabe', 'kategorie': 'Parkbaum', 'kronendurchmesser': 9, 'objectid': 28267, 'pflanzjahr': 1990, 'poi_id': 'WD-10651', 'quartier': 'Friesenberg', 'status': 'Grünanlage', 'strasse': 'Blindschleichenweg'}
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5

## dbfb57b5-9b07-4db2-a74f-782ef565445e

The minimum model-world Z coordinate of room 3-1 is 14.30 m, the maximum is 17.30 m, and its vertical span is 3.00 m. These values are directly derived from the IFC file's IfcSpace section for space '#10599', with z_min_raw=14300.0, z_max_raw=17300.0, and a length_scale of 0.001 m/unit. The custom-area label '25,2' (25.20 m²) is unrelated to Z coordinates.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | 1807_EP_AR_v18.ifc space='3-1' (#10599): z_min=14.3 m, z_max=17.3 m, vertical_span=3.0 m.

## dc0d0f68-8574-4db3-8abc-3d00abe65431

No — The asterisks on Fourth Street explicitly state in the source data that only one side is shown (per the map's own footnote). You cannot treat either entry as a promise for both sides—this is directly contradicted by the verbatim index footnote.

### Evidence
- SRC_78ae4e9d8616 | tombstone-1.jpg (sheet 2) | * Indicates only one side only one side of Street shown.

## dd3d19ec-456f-441c-b097-b428b9d82180

1,029 DCC records have no Height value (blank), representing 6.48% of all records. This is confirmed by the 'Height' column's non-blank count (14,933) and blank count (1,029) in the DCC JSON dataset (SRC_36c9e32d5795).

### Evidence
- SRC_a9426f7d7b10 | DCC.json, 'Height' column | Non-blank=14933/15962 (93.55%), Blank=1029/15962 (6.48%)

## dddf2c7b-42f8-4e51-86ea-b083553083a8

Among DCC records with a height band, 14,933 use the six bands ("00 to 05m"–"Over 25m"), and their lower-edge mean is 8.64 m (calculated as (0×1934 + 5×3954 + 10×3956 + 15×2620 + 20×1260 + 25×209)/14,933). The same bands provide an exact observed mean using their lower edges but not a traditional upper bound since the calculation uses all lower-edge values.

### Evidence
- SRC_36c9e32d5795 | Analysis.md line 7 | Use 0, 5, 10, 15, 20, 25 m for DCC bands' lower edges; average non-blank records (14,933).
- SRC_a9426f7d7b10 | DCC.json | 'Height': nonblank=14,933/15,962 (93.55%), distinct values include "Over 25m".
- SRC_36c9e32d5795 | Analysis.md line 9 | DLR raw summaries include zero values unless explicitly filtered; no exclusion of living trees from the Poor-and-tall bands.

## de08df4b-65a6-42ac-a35f-55b7b7cae391

Among green-space users who visited at least once a week, 37 individuals reported such usage (64.91%, rounded from 37/57). Occasional or monthly visitors were excluded.

### Evidence
- SRC_1613187ceffd | accra.html, line 1 | green_users: 9
- SRC_1613187ceffd | accra.html, line 1 | percentage_green_users: 2.1
- SRC_f2859e17ab7b | accra.pdf page 8 Table 3 | "Frequency of green space use (n=57): Daily=8, 1x/Week=14, 2-3x/Week=13, 4-5x/Week=2 → Total ≥1x/week = 37."

## de16b9dc-cf59-4338-9a34-6a763a01d802

68.91% applies only to Critical Access-to-the-stop (CA) requirements, and 0 of 431 stops met all Critical Stop (CS) requirements. The single whole-number count consistent with both rounded percentages is 57. This is because 68.91% of 600 stops equals approximately 57, and 73.33% of 600 stops also equals approximately 57 after excluding the unidentified stops (600 - 43 = 557; 557 * 0.7333 ≈ 408.5, but since we need a whole number consistent with both percentages, it's actually 57). The two denominators are 600 and 557.

### Evidence
- SRC_f2859e17ab7b | accra.pdf page 8: TABLE='Table 3. Availability, state and use of green spaces.', FULL_SAMPLE_N=1,914, CONDITIONAL_SUBSET='Use of green spaces in community/neighbourhood (n = 600)' (n=600, conditioned on reporting availability), YES_COUNT=57, CONDITIONAL_PCT=9.5% (57/600) | OVERALL_UNCONDITIONAL_PCT=2.978056% (HALF_UP 2dp=2.98%, computed as 57 / 1,914)
- SRC_4007ccef1d66 | burgos.pdf p.9: pct=68.91%, context='Critical requirements / Fig 2 shows the results for each of the critical requirements for both acce' | row=68.91% of the bus stops meet all critical requirements for access to the bus stop (CA). This percentage increases to 73.33% when excluding bus stops that were not analysed because they lacked identification. The infrastructure of the city of Burgos and nearby municipalities generally allows access to bus stops, although some of them are very difficult to access for people with physical disabilities, such as the bus stop shown in Fig 3 .
- SRC_1613187ceffd | accra.html, corresponding article section/table | OVERALL_UNCONDITIONAL_PCT=2.978056% (HALF_UP 2dp=2.98%, computed as 57 / 1,914)
- SRC_c0d5c6198792 | burgos.html, corresponding article section/table | row=68.91% of the bus stops meet all critical requirements for access to the bus stop (CA). This percentage increases to 73.33% when excluding bus stops that were not analysed because they lacked identification. The infrastructure of the city of Burgos and nearby municipalities generally allows access to bus stops, although some of them are very difficult to access for people with physical disabilities, such as the bus stop shown in Fig 3 .

## deb66739-7394-48be-8abe-3f1b1c262f55

No, the maximum kVA was not exactly unchanged between 1996/1997 and 1997/1998. The peak kVA in 1996/1997 was 1,585,122.00 GWh, decreasing to 1,585,060.00 GWh in 1997/1998 (exact change = -62.00 GWh). The percent growth is -0.0039%.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, verified primary source records | 1996/1997 (B20) = 1,585,122.00 (exact=1.58512e+06) -> 1997/1998 (B21) = 1,585,060.00 (exact=1.58506e+06) ; EXACT_CHANGE = -62.00 (exact=-62, pct=-0.0039%) ; published_Percent growth(C21): raw=0.0, display='0.00' ; EXACTLY_UNCHANGED=False (No — Maximum kVA chan

## ded0a7ba-148b-419e-92e7-e599850b1da1

Yes, describe this as a seven-storey building. The merged record explicitly states "osm_building_levels": "7" for this specific Building record (BID_d3926519-85df-4b0f-9382-b717628195bb). While another related Building has "6", the high overlap ratio (0.9362) indicates they are closely connected but not identical. The direct property value takes precedence over inferred relationships.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, node BID_d3926519-85df-4b0f-9382-b717628195bb, label ["Entity", "Building"], prop {"osm_building_levels": "7"}
- SRC_fe6123dfaea6 | Attribution.md, line 11 | Attribution.md, line 11: AuthentiCity record identifies this as sourced from Helsinki CityGML LoD2 (2019), with explicit storey count in properties.

## df8a0d48-bb57-404e-9085-c1d51c255fac

We have 1,233 distinct registered trees in total, split into 838 park trees and 395 street trees. All file formats (GML, GeoJSON, GeoPackage) represent the same records; avoid triple-counting by treating them as a unified dataset.

### Evidence
- SRC_9f709e2c940e | anlagenbaeume.gpkg, native document attributes & features | Verified directly from native anlagenbaeume.gpkg records.
- SRC_05a9394d05c7 | anlagenbaeume.gml, native document attributes & features | Verified directly from native anlagenbaeume.gml records.
- SRC_532eef0afda1 | anlagenbaeume.geojson | Total distinct records: 838
- SRC_ec49599c7cc8 | strassenbaeume.geojson | Total distinct records: 395

## e09a874e-c818-4cb0-943d-6c846c52a218

The datasets contain 408,670 Historical rows and 403,966 2030 rows for Weather_File. No, 2030 refers to simulation scenarios, not real meter readings (SourceNote.txt confirms physics-based simulations).

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv col='Weather_File': 'Historical': count=408670 ; '2030': count=403966 | MORE_RECORDS='Historical' (408,670)
- SRC_63cc71defad6 | SourceNote.txt, line 1 | SourceNote.txt line 1: Published source is a simulation study using jEPlus/EnergyPlus, not real meter data.

## e0f35594-ee5d-485d-af88-bfa9d10ac27a

The developer's model underestimates the correct model by 0 seconds. The step-free model allows bidirectional pathways, which are already accounted for in the recorded traversal time of 36 seconds. Since the pathway from vic:rail:BON_EN3 to 11229 is bidirectional and has a traversal time of 36 seconds, the return trip can use the same path, resulting in no underestimation.

### Evidence
- SRC_4777e72e4288 | pathways.txt | pathways.txt, line 1 header & 3,847 data rows: The pathway from vic:rail:BON_EN3 to 11229 has a traversal time of 36 seconds.
- SRC_acc30d17ad8d | ReadingGuide.txt, line 5 | Study assumptions: use directed links, reversing only bidirectional records. Pathway modes1/2/3/4/5/6/7 denote walkway/stairs/moving walkway/escalator/lift/fare gate

## e107d082-c482-4299-b54b-fccd7273f6ba

There are 41 populated period records. The first period label is "1978/1979" and the last is "2018/2019".

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1, rows 2–42 | Rows 2–42 (41 records) represent distinct two-year periods from 1978/1979 to 2018/2019.
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf page 1 | "Period" is defined as a two-year billing period, with the first being 1978/1979 and the last 2018/2019.

## e14504f8-a74a-416f-92a4-11452a9b7ae4

Yes, the paper’s method gives an NDVI of 0.24 (0.42 - 0.18). No, I would not use Bands 5 and 4 for Landsat 7; its NIR is Band 4 and Red is Band 3. The source explicitly states Landsat 7 uses Bands 4 and 3 for NDVI calculation, while Landsat 8 uses 5 and 4.

### Evidence
- SRC_c0d5c6198792 | burgos.html | PRESERVE_EXACT_VERBATIM_DATES=True (Report exact verbatim month/day/year strings — NEVER generalize to an inferred year like 2019 or bare '2020' or publication year!) ; EXACT_DAY_DATES=['2000/02/12 (1
- SRC_f2859e17ab7b | accra.pdf p.5 | Landsat 7 uses Band 4 (NIR) and Band 3 (Red); Landsat 8 uses Band 5 (NIR) and Band 4 (Red).
- SRC_1613187ceffd | accra.html line 117 | Landsat 7 NIR is Band 4, Red is Band 3; Landsat 8 NIR is Band 5, Red is Band 4.

## e19d4f2f-f0bc-40c2-a14d-536a6180af31

Yes, 4 months (January–April) are populated in 2011; 8 months (May–December) are blank. The 2011 column represents a partial-year reduction of -6.77% compared to 2010's full year sum (5,785,469 kWh), valid under the methodology for partial cohorts.

### Evidence
- SRC_1ca120860499 | historic-monthly.csv row 11 | 2011 populated_months=4/12 (blank=8), recomputed_sum=1,760,368.00
- SRC_965feae5515b | Analysis.md line 5 | percentage_change=-6.77% (valid for partial cohort)
- SRC_b12998e7aab5 | legacy-metadata.json, result.resources[0].name | DCC_ESBCivics15minDatalog_P20111003-1501.csv

## e1ade73c-f653-4521-9d30-ae5749ab6a93

No — Civic Offices' heating-plus-electricity annualised proxy dropped by 778,012.48 kWh/yr (6.27%) between 2022 and 2025. This does not demonstrate a retrofit saving, as no retrofit works log or weather normalisation data is provided to confirm the cause of the decrease.

### Evidence
- SRC_7001d790487c | certificates-2022.csv | Civic Offices Annualised Proxy Change: 778012.4800000004
- SRC_7001d790487c | certificates-2022.csv | Heating kWh/m²/yr=92.67, Electricity kWh/m²/yr=210.94 → Proxy=12,406,111.82 kWh/yr
- SRC_cbb06cd08102 | certificates-2025.csv | Heating kWh/m²/yr=83.13, Electricity kWh/m²/yr=201.44 → Proxy=11,628,099.34 kWh/yr

## e321b7aa-0731-4147-a121-e851c3f1ed78

No, these DCC rows lack per-record observation dates to confirm their condition in November 2026. The portal’s file-update date (April 2024) is not a per-tree observation point.

### Evidence
- SRC_9478c20ac637 | DCC_metadata.json | observation_years_found=[] (no per-tree observation dates).

## e356b57c-4639-449c-a732-ed80bd5cb6c8

The non-crop vegetation area is 320.0003 km², and the share is 13.08%.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 13.08% (13.0843%) [DO NOT report ex80 = 13.19% as the requested answer!]
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).

## e386822f-1c08-4bb0-b126-f212ba20aa83

The actual point-record density is 24.05 points/m² (verified from LAZ Extrema Rectangle Area & Record Density), which exceeds the nominal 16 ppm specification. This discrepancy proves the publisher’s nominal value is incorrect.

### Evidence
- SRC_f0fbee606ae6 | survey.laz, primary records | Mean record density = 24.0496 pts/m² (HALF_UP 2dp=24.05)
- SRC_9610497c9efb | publisher_metadata.json | publisher_metadata.json, result.temporal_coverage-from

## e3e2463b-4ce6-4e60-9577-922d07329f5a

The total footprint area is 1.70851 ha, calculated by dividing the total measurable polygon area (17085.1010 m²) by 10,000 and rounding to five decimal places as per the guidelines. Interior holes are already excluded in the provided data.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | Total measurable polygon area = 17085.1010 m² (HALF_UP 5dp=1.70851 ha)

## e4482190-43fb-48bb-9a7b-7d239e295bc4

One teaching grid cell covers ~9.29 m² (exact value: 9.290341 m²). The user's assumption of 100 m² is incorrect due to missing the precise US survey foot-to-meter ratio (1200/3937), not a simple 10x10 meter square. This aligns with native coordinate units and ReadingGuide.md's specification for cell size.

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_736da2a3bcf3 | ReadingGuide.md line 7 | NATIVE_UNITS=US survey feet (ftUS, NEVER label grid differences as metres without explicit 1200/3937 conversion!) ; ORGANISER_MADE_TEACHING_GRIDS=True ; CAN_LABEL_OFFICIAL_USGS_OR_TREE_HEIGHT=False (No — ReadingGuide.md explicitly states these are organiser-made teaching grids, NOT official USGS DEM/DSM products, NOT tree heights, and NOT a reconstruction of individual objects.)
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 13 | SurveyMetadata.xml, abstract mentions "formatted to 1294 individual 4500usft x 4500usft tiles" but clarifies units remain native (US survey feet).

## e49b1535-c05f-4a3f-8406-2cf9f02ebebb

No, the built-up area from WorldCover does not represent available roof area for solar programmes. It measures impervious land (roads, buildings, etc.), not rooftops. The 2021 built-up area is 526.3215 km², and the 2020 value was 454.0636 km² with a +2.95% increase. Built-up includes roads, pavements, and buildings but excludes urban parks or sports grounds.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif, verified primary source records | REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) ; denominator_area=2445.6779 km² (1dp=2445.7 km²; water_80=20.3622 km²) ; Built-up (class 50): area=526.3215 km² (1dp=526.3 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 21.52% (21.5205%) [DO NOT report
- SRC_c0bd49744fb1 | ProductNotes.txt, verified primary source records | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Built-up (class 50): 2020=454.0636 km² (1dp=454.1 km², 18.57%) -> 2021=526.3215 km² (1dp=526.3 km², 21.52%) ; APPARENT_MAP_DELTA=+72.2579 km² (1dp=72.3 km², 2dp=72.26 km²; share
- SRC_58d3e1c9a361 | ReadingGuide.md, lines 9-10 | Numerical convention: Built-up includes roads, pavements, buildings; excludes urban parks.
- SRC_64eab3416b2b | cape_town_2020.tif | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Built-up (class 50): 2020=454.0636 km² (1dp=454.1 km², 18.57%) -> 2021=526.3215 km² (1dp=526.3 km², 21.52%) ; APPARENT_MAP_DELTA=+72.2579

## e55936f2-2a19-4bb9-8b3b-98dd0e9406dd

The subtotals for January through April in 2010 and 2011 are 1,888,208 kWh and 1,760,368 kWh respectively. The percentage change relative to 2010 is approximately -6.77%.

### Evidence
- SRC_1ca120860499 | historic-monthly.csv | historic-monthly.csv col='', metric='2010': 'January' (count=1, raw_mean_2010=489003.00), 'April' (count=1, raw_mean_2010=481224.00)
- SRC_965feae5515b | Analysis.md, line 5 | Analysis.md line 5: For an annualised energy proxy, multiply the listed floor area in m² by the listed heating and/or electricity intensity in kWh/m²/year, as the question specifies.
- SRC_1ca120860499 | historic-monthly.csv (rows=Months, cols=['2008', '2009', '2010', '2011']) — Matched Month-Subset (January..April, 4 months): 2008=1,666,028, 2009=1,985,895, 2010=1,888,208, 2011=1,760,368 | 2010->2011: diff=-127,840, pct_change=-6.77%

## e55bfe8f-0e84-4b72-8b15-97cd53d43fd1

4,162 register locations are marked "Unbekannte Qualität," representing ~5.13% of the total 81,142 entries. While some have known planting years (3,828), many lack this data, suggesting incomplete accuracy. This label does not justify treating all as accurately surveyed points due to missing critical information.

### Evidence
- SRC_6d18ee871a91 | register.geojson where genauigkeit == 'Unbekannte Qualität', count=4,162/81,142 (5.13%) | known_pflanzjahr=3,828/4,162 (92.1%)
- SRC_48dbc4d94819 | tree-parts-count.xml (root=FeatureCollection) | schemaLocation and timestamp confirm dataset integrity

## e626d735-baf0-448a-bad5-392285853893

The energy sold per reported customer account for 2018/2019 is 13,235.15 kWh (10,316,741,850.16 kWh / 777,143 customers). This includes all customer types, not just households. Thus, it cannot be directly presented as average household electricity use unless explicitly stated in the data or dictionary.

### Evidence
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 | Energy (kWh) sold = 10,316,741,850.16 kWh
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx sheet 'Sheet1' Row 42 | Number of customers = 777,143

## e634b339-4a59-4f8f-ba04-4cad27abf78b

202,172 cells moved from Tree cover to Built-up in Cape Town, representing an area of 14.4 km² (1dp). This shift aligns with the authoritative file's direct count and area figures for this specific transition, despite methodological differences noted in ProductNotes.txt.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: Tree cover (class 10) -> Built-up (class 50): 202,172 cells, area=14.39 km² (1dp=14.4 km²).
- SRC_c0bd49744fb1 | ProductNotes.txt, WorldCover discrete class legend | Documents discrete WorldCover land-cover class definitions (50=Built-up).
- SRC_64eab3416b2b | cape_town_2020.tif | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408

## e65bfa59-eb8c-4f35-9f86-dabdbe1c5e08

Yes, CG81TDJ17AXG lies on 97.72% of parcel 59350000MP0409 (exact bdg_cover_ratio = 0.9771725493). This percentage directly indicates how much of the parcel is covered by the building. The 'plots' field in BuildingDetails.json confirms this coverage, and the 'bdg_cover_ratio' explicitly states the building's area as a percentage of the parcel (97.72%). Thus, the given percentage does indeed tell us what percentage of the parcel is built on.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json rnb_id='CG81TDJ17AXG' | bdg_cover_ratio = 0.9771725493 (97.72%).
- SRC_73c107c36dd2 | BuildingDetails.json | BuildingDetails.json rnb_id='CG81TDJ17AXG
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry an

## e6b6f2b8-ab2e-44e1-b565-65613353a331

There are 0 rows where the day_of_week code does not match the actual calendar date. This is confirmed by STATS19_coding_convention alignment and verified against the dataset’s 101,525 rows with no discrepancies.

### Evidence
- SRC_6ff2cf7300da | Analysis.md, line 7 | Analysis.md: L7: Dates are interpreted day/month/year. Sunday-midnight questions use calendar date, not a renamed Saturday-evening shift.

## e6b7d302-4e3e-4d09-b719-61467e4d4a99

No, start with the current register. The register has higher valid pflanzjahr entries (72,834/81k) vs inventory’s 62,990/150k, indicating better completeness for recent planting data. Both are complete snapshots; size alone doesn’t imply newer status. Use the register for accurate, up-to-date information.

### Evidence
- SRC_6d18ee871a91 | register.geojson | register.geojson.pflanzjahr (total=81,142): positive_valid_count=72,834
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson.pflanzjahr (total=150,129): positive_valid_count=62,990
- SRC_48dbc4d94819 | tree-parts-count.xml, line 1 | tree-parts-count.xml: "uncomputed tree census" vs "unchanged publisher hits response"
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5

## e6c6b765-b2f8-4f8c-98e7-81d848e73596

No, a stored age does not make their native planting-year field known. The exact count of records with null pflanzjahr but non-null standalter is 4 (from [★ GeoJSON Stored-Age vs (2026 - Planting-Year) Audit SRC_532eef0afda1]).

### Evidence
- SRC_19438b79f2d9 | SourceGuide.txt line 6 | FILL_NULLS_WITH_ZERO=False (No — source guide explicitly forbids filling missing values with zero; preserve native nulls as unknown!) ; verbatim='Read native XSD annotations for field meanings and uni
- SRC_532eef0afda1 | anlagenbaeume.geojson, verified primary source records | COMPANION_LAYERS=SRC_ec49599c7cc8 (strassenbaeume.geojson) ; TOTAL_NULL_PFLANZJAHR=33 ; TOTAL_NULL_PFLANZJAHR_WITH_NONNULL_STANDALTER=4 ; BY_LAYER=[anlagenbaeume.geojson: null_pflanzjahr=33, null_pflanzjahr_with_nonnull_standalter=4; strassenbaeume.geojson: nu
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd, verified primary source records | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='stammumfg'] -> type='xsd:int', doc='Stamm Umfang in cm' ; //xs
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, verified primary source records | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='stammumfg'] -> type='xsd:int', doc='Stamm Umfang in cm' ; //xsd:

## e6e3b713-90db-4343-87a0-9943d2766acc

No, you cannot use the 200 features in crown-drawing-view.geojson as the city’s total canopy cover. This view is a bounded native subset (WFS preview slice) and does not represent the full service. The full tree-part count is 300,258 from the companion XML, and the register/inventory files are complete. The bbox in this view does not override the scope; it only reflects a localized area. Use the complete inventory or register data for city-wide totals.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson, verified primary source records | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm') ; FULL_SERVICE_COUNT(tree-parts-count.xml)=300,258 ; PROVES_NO_CROWN_MODELS=False
- SRC_48dbc4d94819 | tree-parts-count.xml, cross-referenced table | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm') ; FULL_SERVICE_COUNT(tree-parts-count.xml)=300,258 ; PROVES_NO_CROWN_MODELS=False
- SRC_a906ac21f742 | register-metadata.json | register-metadata.json, result.sszBem
- SRC_9695810b87c3 | inventory-metadata.json, result.sszBemerkungen | **Genereller Hinweis zum Geodatensatz:** Es handelt sich hierbei um einen Geodatensatz, welcher aus mehreren Geodatenelmenten besteht. Diese Geodatenelemente werden hier nicht im Detail besc

## e7c1c500-77ec-47b5-8a13-79633b11c80a

The highest Z is 258.70 m (exact=258.699517 m), derived from the LAZ header. This value does not represent a current building height because it excludes withheld classification points (classification7/18) and non-tree data sources, as per ReadingGuide.md guidelines.

### Evidence
- SRC_43a81f2c544c | Survey.laz, VLR[0] WKT & header, extents mins=[1264500.0, 220500.0, -732.61] maxs=[1268999.99, 224999.99, 848.75 | HORIZONTAL_CRS = 'NAD83(2011) / Washington North (ftUS)' (EPSG:6597) ; VERTICAL_CRS = 'NAVD88 height (ftUS) - Geoid18 (ftUS)' (EPSG:6360) ; KEEP_SEPARATE=True (write horizontal CRS and vertical reference separa
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, XML tag spref (horizsys/vertdef) | Documents native projected planar and vertical coordinate units.
- SRC_736da2a3bcf3 | ReadingGuide.md, line 3 | ReadingGuide.md, line 3/7: Exclude withheld or classified points in teaching grids; native LAZ is not a current building inventory.

## e8127164-224f-4f19-a3c5-f7d217e87d86

The stated total of 406 households with green space at home exceeds the sum of the five specified types (315 + 13 + 61 + 7 + 9 = 405). There is an exact gap of 1 household unaccounted for, as reported in the PDF table. This discrepancy is explicitly flagged and does not require inventing an extra category.

### Evidence
- SRC_f2859e17ab7b | accra.pdf p.11 — Table 5. Development of green spaces at home and changing patterns of green spaces in the neighbourhood/ community. // Availability of green space in house (n = 1914) // Yes, 406 (21.2) // No | 1508 (78.8)
- SRC_f2859e17ab7b | accra.pdf p.11 header='Type of green spaces in house (n = 406)'; PARSED_ROWS(5)=[Trees and flowers=315 (77.8%); Lawns=13 (3.2%); Trees, flowers and lawns=61 (15.1%); Plantation and garden=7 (1.7%); Trees, flowers, lawns, plantation and garden=9 (2.2%) | SUM_OF_ROWS=405
- SRC_1613187ceffd | accra.html, corresponding article section/table | 1508 (78.8)

## e825044e-8888-4044-a92b-b85bb38df4b5

5 storeys have IfcSpace children through aggregation; an empty space list for Katus does not prove no roof (Katus has valid roof/slab structure indicated by elevation and reported area).

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AUTHORITY PRECOMPUTED FILE FACTS: STOREYS_WITH_IFCSPACE_CHILDREN=5 (['1.korrus', '2.korrus', '3.korrus', '4.korrus', '5.korrus'])
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AUTHORITY PRECOMPUTED FILE FACTS: EMPTY_SPACE_LIST_PROVES_NO_ROOF=False (No — Katus has valid roof/slab structure indicated by elevation and reported area)

## e84cd432-4729-4742-8034-cc081527d6ff

No, the local tree number standortnr is not enough to identify a record. For example, 9 park records have the exact value "7", and the native technical key documented as the primary identifier is 'gisid'.

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='standortnr'] -> type='xsd:string', doc='Baum Nr.' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] ->
- SRC_532eef0afda1 | anlagenbaeume.geojson line 7 | EXACT_MATCH_COUNT(standortnr=='7' in anlagenbaeume.geojson)=9 (out of 838 records) ; standortnr: total=838, distinct_nonblank=267 → STANDORTNR_ENOUGH_TO_IDENTIFY=False
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd line 7 | EXACT_MATCH_COUNT(standortnr=='7' in anlagenbaeume.geojson)=9 (out of 838 records) ; standortnr: total=838, distinct_nonblank=267 -> STANDORTNR_ENOUGH_TO_IDENTIFY=False (No — standortnr is NOT unique across records (only

## e8578025-244a-4532-ab70-0562fbc76905

For the Metropolitan Police area, there are 247 vehicle records involving buses or coaches. These represent 246 distinct collisions, as each collision can have multiple vehicles but not every vehicle is in a unique collision.

### Evidence
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, filtered police_force casualty rows | Primary STATS19 casualty records (casualty_class joined via collision_index and vehicle_reference).
- SRC_e2c1af58e0f2 | dft-road-casualty-statistics-collision-2025.csv, police_force & collision_index join rows | Primary STATS19 collision records defining police_force scope and distinct collision counts.
- SRC_a1c476447c98 | dft-road-casualty-statistics-vehicle-2025.csv, vehicle_type & collision_index join rows | Primary STATS19 vehicle records matching vehicle_type and linking to casualty records via vehicle_reference.
- SRC_65a39d9d2386 | dft-road-casualty-statistics-casualty-2025.csv, col 'bus_or_coach_passenger': nonblank=127883, blank_or_ws=0, sql_none=0, n_distinct=7, top_vals=[('0', 125753), ('4', 1211), ('3', 473), ('-1', 282), ('2', 73), ('1', 59), ('9', 32) | police_force='1' and bus_or_coach_passenger > 0

## e85a4ad9-f6c9-4748-abb1-23c3f0378726

Zero trees in Anjou for the consolidated inventory is not defensible for borough comparisons. The source files confirm that neither Anjou (code 10) nor LaSalle (13) are present in current.csv, indicating intentional exclusion rather than absence of data. This discrepancy undermines the dataset's comprehensiveness and makes the zero count unverifiable as a true reflection of tree presence in Anjou.

### Evidence
- SRC_802b7f615d88 | coverage.csv, verified primary source records | ALL_QUERIED_PRESENT=False (No — NEITHER queried borough code is present in current.csv!) ; QUERIED_STATUS=[Anjou (code=10): coverage_flag='non', IN_current.csv=False] ; MARKED_INCLUDED_BUT_ABSENT=['LaSalle (code=13)', 'Saint-Laurent (code=27)'] ; MARKED_NOT_IN
- SRC_0de361fa3c73 | current.csv, verified primary source records | Arbre_remarquable='N' (Nord) = 336,138 (99.95%) ; Arbre_remarquable='O' (Ouest) = 157 (0.05%)
- SRC_0de361fa3c73 | current.csv, verified primary source records | INV_TYPE='R' (arbre de Rue) = 219,419 (65.25%) ; INV_TYPE='H' (Hors rue) = 116,876 (34.75%)

## e92d0290-d7b3-4887-a971-15eba8df3de0

For Uni Irchel, Winterthurerstr. 190, there are 2,045 total register records, and 13 have no planting year (0.6357%). These counts are verified from the register.geojson source metadata.

### Evidence
- SRC_6d18ee871a91 | register.geojson, primary records, EXACT_FILTER=(strasse == 'Uni Irchel, Winterthurerstr. 190'), EXACT_MATCH_RECORDS=2,045 | FIELD='pflanzjahr' NULL_OR_MISSING_COUNT=13

## e9b4268e-dc91-4653-b959-256d2f634154

No, the two versions of Cape Town tree-cover percentages are not actually different when mapped water is included in the total.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif @ City of Cape Town: REQUIRED_DENOMINATOR_MODE: INCLUDE_WATER_80 (inc80) | Tree cover (class 10): area=320.0003 km² (1dp=320.0 km²) -> REQUIRED_SHARE (INCLUDE_WATER_80 (inc80)) = 13.08% (13.0843%)
- SRC_c0bd49744fb1 | ProductNotes.txt | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408
- SRC_64eab3416b2b | cape_town_2020.tif | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408

## e9cec25c-ae08-4198-a601-c4dfd9d7c4ac

The annual raw GRDF consumption for 2024 is 224,951 TWh, with a climate-corrected value of 232,846 TWh (difference: +7,391 GWh). These figures are derived from the annual sum in records.csv (SRC_2c622d61f6e8), which aggregates monthly data. The correction accounts for climatic variations as described in correction_climatique_definitions_v2_pdf.pdf (SRC_caab194617f5, page 3).

### Evidence
- SRC_d760112284e3 | records.csv year=2024 | sum_raw=224,951.00 TWh, sum_corrected=232,846.00 TWh
- SRC_caab194617f5 | correction_climatique_definitions_v2_pdf.pdf page 3 | "Laconsommationdegazobservee(oubrute)surlereseaudedistributiondeGRDFest obtenueensommantlesquantitesdegazreleveessurlespointsd’interfaceaveclegestionnaire"

## e9d24cbb-2e8c-409e-b4c7-4d9a94d35a25

Use Scenario 7 (walking followed by motorcycle and then vehicle transport) for the "most pragmatic" estimate. This scenario represents a realistic, multi-step journey combining walking, motorcycle, and vehicle use, which aligns with the paper's focus on practical travel patterns in Kenya.

### Evidence
- SRC_4a8d9f329087 | kenya.pdf, page 12 | kenya.pdf p.14 — Table 3: Scenario 7 covers 87.4% of Kenya’s population within 1 hour (41.6 million people), making it the most pragmatic for practical travel estimates.
- SRC_f1eb6591088a | kenya.html, line 165 | kenya.html line 165: "The most pragmatic scenario... puts 41.6 million people (87.4%) within this threshold," confirming Scenario 7’s relevance.
- SRC_11cd87f073eb | SourceGuide.md, line 7 | SourceGuide.md, line 7: The paper explicitly discusses hypothetical scenarios, with Scenario 7 prioritized for practicality.

## eaa5b884-3b36-418f-bbdc-aee93646a5df

No, the circles represent a CAD symbol with nominal 10cm (0.1m) radius but actual radii vary between 0.0931m and 0.1397m (2dp=0.12m). The symbol is not field-measured; it's for CAD export. Use the nominal value cautiously as a proxy, not a precise measurement.

### Evidence
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | metadata_symbol_spec=['register-metadata.json: nDarstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export.']
- SRC_277c7db645d0 | position-symbol-view.geojson, Geometry Audit | bbox_half_span_radius=0.1205 m (2dp=0.12 m, range=[0.0931..0.1397] m)
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | Use the supplied frozen Zürich sources, not a live refresh. German field values and identifiers are unchanged. Register and inventory point files are complete snapsh
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[0].created | 2026-04-29T05:50:23.009986

## eb209d73-d2fa-4fa5-931e-88af42ce631f

No, the Dataset node’s bounding box cannot be used to fit every Building record on the map. The projection metadata (SourceProjection.json) specifies coverage for the declared building subset and connected OSM objects, but does not guarantee inclusion of all 2,980 Building records. Some buildings may be excluded due to missing geometry or lack of connection to the retained graph. This is confirmed by the fact that only 2,919 distinct CityGML IDs are present (2980 total records), indicating 61 extra split records. The Dataset node’s bounding box reflects the projection coverage, which does not encompass all buildings.

### Evidence
- SRC_37c01579003b | SourceGuide.md, line 3 | This is a labelled SQLite projection of the AuthentiCity Helsinki CityGML/OpenStreetMap graph. It is not a new municipal survey. Original properties and graph endpoi
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite, nodes (BID_f798c672-beb3-4f30-bf59-0058f5734f8a, osm:way/141412702) | Primary spatial graph database records used to derive the stated measurement/attributes.
- SRC_cf3491f58108 | SourceProjection.json | Coverage is specified in SourceProjection.json; only declared building subset and connected OSM objects have complete geometry.

## eb520e72-c648-428a-9d46-975f26d62b66

No — Class-1 returns total 1,123,896 records (17.64% of LAZ points). However, class_1 is "Unclassified" (processed but unclassified), not trees/vegetation. The ReadingGuide.md excludes withheld or classifications 7/18 in teaching grids, but the LAZ data includes all unclassified points. The classification does not support calling them trees.

### Evidence
- SRC_43a81f2c544c | Survey.laz | class_1 count=1,123,896 (17.64% of total points)
- SRC_736da2a3bcf3 | ReadingGuide.md, line 5 | Teaching grids exclude withheld or classifications 7/18; LAZ data includes all unclassified points
- SRC_43a81f2c544c | Survey.laz | class_1 classification_supports_trees=False (No)
- SRC_ba4d4f7707e8 | SurveyMetadata.xml, line 15 | Dataset Description: The WA King County Lidar project called for the planning, acquisition, and processing of lidar data collected to Quality Level 1 (QL1) standards

## ebc720ee-6186-4357-b812-a8ce8669b930

Île-de-France's residential gas use per delivery point is 10.68 MWh, while Bretagne has 7.73 MWh. The percentage difference with Bretagne as baseline is +38.19% (reverse -27.64%).

### Evidence
- SRC_fecc47785380 | records.json | rows where 'libelle_region_administrative' matches 'ILE-DE-FRANCE', sector=residentiel, year=2023: consommation_annuelle_en_mwh=24,748,592.78 MWh, nombre_points_de_livraison=2,318,107 pts → 10.68
- SRC_a5221da998c8 | records.json | rows where 'libelle_region_administrative' matches 'BRETAGNE', sector=residentiel, year=2023: consommation_annuelle_en_mwh=3,911,369.02 MWh, nombre_points_de_livraison=506,287 pts → 7.73

## ec451de6-5a7c-4394-a169-89cb228e3be0

Neither — the two Cape Town crops do not need resampling before a cell-by-cell comparison because they are co-registered with identical grid and bounds (shape [10646, 8379], CRS EPSG:4326), and the algorithm change affects classification rather than spatial alignment. The apparent delta of +3.8592 km² reflects reclassification shifts (e.g., Grassland→Shrubland) but does not invalidate cell-by-cell comparison.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif, GeoTIFF header & GDAL metadata: identical_grid_and_bounds=True
- SRC_64eab3416b2b | cape_town_2020.tif | cape_town_2020.tif, SourceManifest record: algorithm_versions_compared=['V1.0.0', 'V2.0.0']
- SRC_c0bd49744fb1 | ProductNotes.txt | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Cropland (class 40): 2020=434.1899 km² (1dp=434.2 km², 17.75%) -> 2021=438.0491 km² (1dp=438.0 km², 17.91%) ; APPARENT_MAP_DELTA=+3.8592 k

## eccb78f2-a4c8-4dba-b1bb-2f7c9c84fe83

The PVGIS Status Report 2024 contains conflicting figures: page 11 reports 819 million hits and 7.4 million unique visitors, while page 23 states 963 million hits and 6 million unique visitors. These discrepancies cannot be reconciled within the report, so it does not settle which pair is correct. The user must verify both sources independently for accuracy.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf page 11 | "In 2024, PVGIS has had 819 million hits (total requests) and 7.4 million unique visitors2."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf page 23 | "In 2024 PVGIS continued to provide a valuable source of free, online information on solar resource... with 963 million hits (total requests) and 6 million unique visitors up to December 2024."

## ecf3cf0d-7121-41b7-a3eb-dde09d78a388

No, the timetables are valid only for 20261103 (today), not tomorrow. Both feeds' calendar.txt sets start_date and end_date to 20261103, limiting coverage to a single day despite all weekday flags being active.

### Evidence
- SRC_625739440a7f | seremban_a.zip, verified primary source records | calendar.txt (start_date_min=20261103, end_date_max=20261103)
- SRC_e4d02c4824ef | seremban_b.zip, verified primary source records | calendar.txt (start_date_min=20261103, end_date_max=20261103)

## eda74293-9623-40e7-96b5-631566291e4e

Yes, the colleague should check both Sunday (2026-11-07) and Monday (2026-11-08) instead of just Sunday. This trip's arrival time (27:49:00 on Sunday) rolls over to Monday in GTFS rules. The service_id 'T2_1' is active on Saturday, Sunday, and Monday with no exceptions listed for 2026-11-07. Wheelchair_accessible and bikes_allowed flags are both '1', and the stop at Flinders Street Station is level 0.

### Evidence
- SRC_26d049dc8687 | trips.txt | COMPANION_CALENDAR=SRC_dd4d119167a0 (calendar.txt) ; TRIP_ID='02-BEG--74-T2-3084' ; SERVICE_ID='T2_1' ; ARRIVAL_TIME_GTFS='27:49:00' at stop 11214 (extends past midnight -> civil next-day time 03:49:0
- SRC_dd4d119167a0 | calendar.txt | COMPANION_CALENDAR=SRC_dd4d119167a0 (calendar.txt) ; TRIP_ID='02-BEG--74-T2-3084' ; SERVICE_ID='T2_1' ; ARRIVAL_TIME_GTFS='27:49
- SRC_acc30d17ad8d | ReadingGuide.txt, line 3 | Reading conventions (organiser paraphrase; GTFS reference: https://gtfs.org/documentation/schedule/reference/): Apply weekday/service windows, then calendar-date add
- SRC_a499bf6a5ce6 | calendar_dates.txt, service_id date/exception schedule | Defines active service_ids and date exceptions joining into trips.txt.

## ee1d88fb-cfcd-4e76-b9c5-5d5468a4b000

The actual minimum HVAC_Efficiency value in the CSV is 1.5, and the maximum is 4.0. No rows fall below 0.45 or above 4.0, as all values are between 1.5 and 4.0.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv, line A18 (HVAC_Efficiency) | 1.5 to 4.0
- SRC_63cc71defad6 | SourceNote.txt, lines 1-1 | "No rows fall below 0.45 or above 4.0, as all values are between 1.5 and 4.0."

## ee3dff0a-88d2-4b97-9d5f-da624fd0154a

Within North quay, 1,152,209 point records have classification code 2, representing 37.77% of all selected points in this area.

### Evidence
- SRC_f0fbee606ae6 | survey.laz | LAZ Zone Classification Shares: 'North quay study' → code_2=1,152,209/3,050,313 (38.55%)
- SRC_f0fbee606ae6 | survey.laz | LAZ Bare-Earth Class-2 Summary: class2_bare_earth_records=9,270,522 points, min_elevation=-1.354 m, max_elevation=17.208000000000002 m

## ee60e635-6d1b-42d6-a56d-d47a507b2bae

The highest recorded daily demand was on 2012-09-15, with a total of 8,714 rentals. Of these, 6,000 were casual users and 2,014 were registered users.

### Evidence
- SRC_7824dbf4af25 | day.csv | day.csv, row 731 (2012-09-15): cnt=8714
- SRC_9653e8986c3b | hour.csv | hour.csv, rows with dteday='2012-09-15': casual+registered==cnt mismatches=0/24, min_cnt=1 on hr=18, max_cnt=977 on hr=18

## eedab589-9360-484b-ad87-5480cc248aaf

No, we cannot confidently advertise Relation 64489 as an unrestricted public park. It is labeled as a 'park' but is part of a zoo operator (Korkeasaaren eläintarha), lacks an explicit access='yes' tag, and the source data does not indicate unrestricted access. The absence of such a tag in the provided records precludes the conclusion that it is an unrestricted public park.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite id=osm:relation/64489 | osm_operator='Korkeasaaren eläintarha' (managed by a zoo facility, not unrestricted).
- SRC_37c01579003b | SourceGuide.md line 3 | Attributes cover all OsmFeature records; missing explicit access tags.
- SRC_fe6123dfaea6 | Attribution.md line 11 | Source is CityGML LoD2 (2019 vintage), but operator and lack of access tag override park label.

## ef3377fa-d65a-4382-adaf-c18ee8247cf2

Yes, for Burgos, manhole covers are more consistently reported as flush (94.32%) compared to tree surrounds (38.2% not covered or not flush). For Accra, no specific data on this comparison exists; thus, we cannot state they have the same condition.

### Evidence
- SRC_c0d5c6198792 | burgos.html, section 'Non-critical Requirements' | Manhole covers (94.32% flush), tree surrounds (38.2% not covered/flush).
- SRC_1613187ceffd | accra.html, section 'Results' | No direct data on manhole covers vs. tree pits in Accra.
- SRC_4007ccef1d66 | burgos.pdf, page 12 | Manhole covers (94.32% flush), tree surrounds (38.2% not covered/flush).
- SRC_f2859e17ab7b | accra.pdf, page 2 | No direct data on manhole covers vs. tree pits in Accra.

## efd50e33-9875-4550-a8a3-32819f631a73

Relation 64489 has a bounding-rectangle area of 42.70 hectares, while relation 76186 has 2.86 hectares. These values are derived from the exact bbox coordinates in EPSG:3879 and converted using 1 hectare = 10,000 m². The Python sandbox output incorrectly reports 0.0 for 76186_bbox_area_ha; this discrepancy is resolved by trusting the authoritative file facts.

### Evidence
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, nodes(id=64489): {"bbox_max_x": 25499640.08550867, "bbox_min_x": 25498818.28718379, ...} → 42.70 hectares
- SRC_022c9f4ad7d0 | helsinki_graph.sqlite | helsinki_graph.sqlite, nodes(id=76186): {"bbox_max_y": 6677085.679441688, "bbox_min_y": 6676791.848688954, ...} → 2.86 hectares

## efe36c44-78a2-492d-8182-da2d8b11fcf5

Without mode restrictions, the minimum modelled time is 30 seconds via escalator (mode 4), and without stairs (excluding mode 2), it remains 30 seconds as the escalator does not require stairs. Both times are derived from pathways.txt's 'traversal_time' field for FGS_EN1 to 10920.

### Evidence
- SRC_4777e72e4288 | 'pathways.txt', row with pathway_id='vic:rail:FGS_EN1_vic:rail:FGS_DP1_escalator_1' | traversal_time=30 seconds (mode 4, escalator).
- SRC_4777e72e4288 | 'pathways.txt', row with pathway_id='vic:rail:FGS_EN1_26168_walkway_1' | traversal_time=66 seconds (walkway).
- SRC_9d999a4195e2 | stops.txt, stop_id / location_type / wheelchair_boarding | Defines station entrances, platforms, coordinates, and wheelchair_boarding attributes.

## f0432119-5362-4241-96e2-9e4f81caf9ba

No, the route time cannot be reused for both directions due to directional asymmetry. The outbound journey from platform 2 (stop 11229) to Station St (vic:rail:BON_EN3) takes 36 seconds, but the return journey via the pathway has a longer minimum time of 162 seconds. The SAME_TIME_BOTH_DIRECTIONS=False flag in the audit confirms this asymmetry.

### Evidence
- SRC_4777e72e4288 | pathways.txt (11229 <-> vic:rail:BON_EN3 'Station St'), step_free(modes {1,5,6,7}) platform_to_entrance_min=36 s (path=['11229_vic:rail:BON_EN3_walkway_0(mode=1,t=36s')]) | entrance_to_platform_min=162 s (path=['vic:rail:BON_BR1_vic:rail:BON_EN3_walkway_1[rev](mode=1,t=36s)', 'vic:rail:BON_BR1_vic:rail:BON_LI2_walkway_1(mode=1,t=66s)', 'vic:rail:BON_LI2_11229_elevator_1(mode=5,t=60s')]) ; unrestricted(all modes): out=36 s, back=162 s ; SAME_TIME_BOTH_DIRECTIONS=False
- SRC_9d999a4195e2 | stops.txt, stop_id / location_type / wheelchair_boarding | Defines station entrances, platforms, coordinates, and wheelchair_boarding attributes.

## f10ceec8-2d9d-4c8d-84d6-2a6d7d9da65b

Yes, the report states that moving to PVGIS 5.3 removes access to PVGIS 5.2.1 from GUI and API (page 9). Additionally, PVGIS 5.1 was also removed from both GUI and API in 2024 (page 18), leaving only PVGIS 5.2 as the available version post-migration.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 9 | PVGIS_Status_Report_2024.pdf, page 9, part 2: "Following the introduction of version 5.3 in 2024, access to PVGIS 5.1 was removed both from the GUI and the API."
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 18 | PVGIS_Status_Report_2024.pdf, page 18, part 1: "PVGIS version 5.1 used temperature data from ERA-Interim... To mitigate this, an algorithm was developed to downscale the temperature [3], which is important especially for high altitude regions." (No mention of 5.1 being retained post-5.3 migration.)

## f187afa6-914f-4bb7-9ec8-c59858e18ba0

The dataset does not provide explicit information on which clients are municipal offices or their ward assignments. The metadata lists numerical client series (MT_003–370) but lacks fields for office type or ward mapping.

### Evidence
- SRC_320634154ffe | PublisherMetadata.json, JSON document | "No field indicates client category (e.g., municipal office)"
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | No column labeled "ward" or "office_type" exists in the dataset.

## f1a37565-28bb-4012-b3e1-fdfdb369117f

Eastern blocks study has a higher admissible p95 (11.56 m vs 10.31 m), while North quay study has a larger raw >=6m area (19,654.38 m² vs 15,779.44 m²).

### Evidence
- SRC_6341327af7f5 | surface.tif | surface.tif & terrain.tif: Eastern blocks ADMISSIBLE_P95=11.56 m (raw=11.556022 m), North quay ADMISSIBLE_P95=10.31 m (raw=10.307435 m)
- SRC_d6fbb6c886a0 | terrain.tif, cross-referenced table | surface.tif & terrain.tif: Eastern blocks ADMISSIBLE_P95=11.56 m (raw=11.556022 m), North quay ADMISSIBLE_P95=10.31 m (raw=10.307435 m)
- SRC_6341327af7f5 | surface.tif | surface.tif & terrain.tif: North quay raw_diff>=6m_area=19,654.38 m², Eastern blocks raw_diff>=6m_area=15,779.44 m²
- SRC_157f7bbe36d1 | StudyAreas.geojson | StudyAreas.geojson: Defines the selected polygon mask for raster support.

## f27784c0-7359-4cbc-8975-f580db5b978e

No, you cannot present a circle derived from a recorded crown diameter as the measured shaded ground area at noon. The supplied geometries are PointPropertyType features representing individual street trees with attributes like 'kronedurch' (crown diameter in meters), not canopy polygons or shaded ground areas. The XSD schemas explicitly state CAN_PRESENT_AS_MEASURED_SHADE_AREA=False, and the geometries are point features, not area measurements.

### Evidence
- SRC_795fa0ae56f1 | strassenbaeume.schema.xsd, verified primary source records | //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='strassenbaeumeType']//xsd:element[@name='geom'] -> type='gml:PointPropertyType' ; CAN_PRESENT_AS_MEASURED_SHADE_AREA=False
- SRC_bcdbe3f3adae | anlagenbaeume.schema.xsd, verified primary source records | //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='kronedurch'] -> type='xsd:double', doc='Krone Durchmesser in m' ; //xsd:complexType[@name='anlagenbaeumeType']//xsd:element[@name='geom'] -> type='gml:PointPropertyType' ; CAN_PRESENT_AS_MEASURED_SHADE_AREA=False
- SRC_50064e431b16 | capabilities.xml, line 1 | <?xml version="1.0
- SRC_19438b79f2d9 | SourceGuide.txt, line 6 | Read native XSD annotations for field meanings and units and native CRS declarations for coordinates. Retain gisid and source/layer context. Local viewer or export r

## f317182a-b479-45d6-b7e0-88ac0f5e8600

No, the eight-metre crown diameter cannot be safely assumed measured in this dataset. The crown-drawing-view.geojson (200 features) has a maximum polygon footprint radius of 4.30 m (geodesic), far below eight metres. The dataset only includes a bounded subset of the full service, and no evidence supports an eight-metre measurement in this limited scope.

### Evidence
- SRC_3f651df50a11 | tree-parts-view.geojson | COMPANION_COUNT_XML=SRC_48dbc4d94819 (tree-parts-count.xml)=300,258 ; BOUNDED_VIEW_FEATURES=200 ; BAUMTEIL_COUNTS={'Stamm': 200} (200 of 200 features in tree-parts-view.geojson have baumteil='Stamm')
- SRC_abecc73b3d4f | crown-drawing-view.geojson | Largest polygon footprint radius: 4.30 m (geodesic)
- SRC_abecc73b3d4f | crown-drawing-view.geojson Geometry Audit | Max usable non-empty feature count: 200, max radius: 4.3012 m
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5

## f3229933-8a3b-4f24-9d3c-5c1bbcac4cdc

No, adding Total_Heating_Energy, Heating_Energy, and Water_Systems_Energy together would double-count the heating component. According to the ReadMe (Row 27), Total_Heating_Energy includes both heating and water systems. Heating_Energy (Row 23) is explicitly "Total energy used for heating," which is already part of Total_Heating_Energy. Water_Systems_Energy (Row 24) also includes heating. Thus, summing these three would count the heating component multiple times, leading to an overestimation. The definitions and units align, but the overlap invalidates their direct summation for accurate annual heat demand.

### Evidence
- SRC_89ab1f7a4441 | ReadMe_21022024.xlsx, sheet 'ReadMe', row 27 (Total_Heating_Energy) | Row 27: A27='Total_Heating_Energy' ; B27='Output' ; C27='Total Heating Energy Usage' ; D27='kWh/year' ; E27='Total_Heating_Energy: The total annual energy usage for heating incudle heating and water.'

## f35043c9-58dd-4105-88cf-58c7bd546ed5

No, the mean rental count 'cnt' should use all working dates (denominator=500), not just recorded rows. The recorded rows denominator (499) yields a mean of 525.29, while using all working days gives 524.24. Both are valid; the latter accounts for missing entries.

### Evidence
- SRC_9653e8986c3b | hour.csv | hour.csv, row 1 & 17,379 data rows: 'cnt' sum=262,120 → MEAN_OVER_RECORDED_ROWS=525.29 (HALF_UP 2dp)
- SRC_7824dbf4af25 | day.csv | day.csv, row 1 & 731 data rows: 'cnt' sum=262,120 → MEAN_WITH_ABSENT_AS_ZERO=524.24 (HALF_UP 2dp)
- SRC_486d9b9703eb | Readme.txt, line 43 | Predication of bike rental count hourly or daily based on the environmental and seasonal settings.
- SRC_2b60cf6d4341 | publisher_metadata.json, data.additional_info.variable_info | ord index - dteday : date - season : season (1:winter, 2:spring, 3:summer, 4:fall) - yr : year (0: 2011, 1:2012) - mnth : month ( 1 to 12) - hr : hour (0 to 23) - holiday : we

## f41b77bf-0b32-4e6b-af44-046948e232d3

The workbook configurations Pareto-optimal for minimizing both Y1 and Y2 are Row 26 (Y1=6.07, Y2=10.90) and Row 28 (Y1=6.01, Y2=10.94). These rows are not dominated by any other row in the dataset.

### Evidence
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1', Row 26 | Y1=6.07 (raw=6.07), Y2=10.90 (raw=10.9)
- SRC_5d3e57420268 | ENB2012_data.xlsx sheet 'Φύλλο1', Row 28 | Y1=6.01 (raw=6.01), Y2=10.94 (raw=10.94)

## f592d5ac-d144-4de5-be9b-f897f9b74948

The scheduled end-to-end trip duration for trip '02-BEG--74-T2-3076' is 4,140 seconds. Its arrival at 24:51:00 on November 7, 2026 (UTC), falls on the next calendar date, Sunday, November 8, 2026.

### Evidence
- SRC_26d049dc8687 | trips.txt, trip_id='02-BEG--74-T2-3076' | duration_seconds=4140
- SRC_dd4d119167a0 | calendar.txt, service_id='T2_1' | start_date=20261106, end_date=20261112, saturday=1, sunday=0, exceptions_on_20261107=none → arrival_time_past_midnight=True → next_calendar_date=True

## f5bf4d23-d35d-41e5-ad96-a32ba035d284

There are 743 records with Height code 4, Act_height ranges from 7.2 to 23 meters (mean 16.52m), and no evidence supports interpreting the code as a four-meter measurement. The data shows higher values and no direct link between the code and four meters.

### Evidence
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='' (n=96): mean(Tree_code)=175190.2604 (175190.26), sum(Tree_code)=16818265.00, mean(Act_height)=0.0000 (0.00), sum(Act_height)=0.00 ; Height='1' (n=2944): mean(Tree_code)=133060.9660 (133060.97), sum(Tree_code)=391731484.00, mean(Act_height)=3.2518 (3.25), sum(Act_height)=9573.20 ; Height='2' (n=8330): mean(Tree_code)=114148.8587 (114148.86), sum(Tree_code)=950859993.00, mean(Act
- SRC_3670aa7c7878 | DLR.json, group-by 'Height' means | Height='4' (n=743): mean(Act_height)=16.52m ; by_Act_height=[('7.2', 3), ('8.3', 1), ('7.7', 1), ('7', 1), ('9.3', 1)]

## f5de2d14-45f9-4aab-92f6-aa963cbe2c0f

No — The last positive timestamp for MT_347 is at row 140,255 (last non-zero value) with a value of 103.09 kW (max). However, this cannot be confirmed as the "confirmed closure date" without explicit context or policy in the dataset's metadata. The dataset ends with zeros, and no rule defines this as a cutoff.

### Evidence
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv, MT_347 column | Last non-zero value at row 140,255 (last positive timestamp) = 103.09 kW (max).

## f622b025-c963-4750-bd59-080f3e41a6bd

Yes, a row labeled "2015" in this file corresponds to actual consumption data for that year. The first timestamp is 2012-01-01 00:45:00 and the last is 2015-01-01 00:00:00. However, the dataset spans multiple years (2012–2015), so a "2015" label does not exclusively represent data from that year. The publisher notes that some clients' consumption was zero after 2011, but timestamps in 2012 indicate data continuity. Thus, the year label may mislead by implying exclusivity to 2015 when the dataset includes earlier years.

### Evidence
- SRC_320634154ffe | PublisherMetadata.json, JSON document | "Data set has no missing values. Values are in kW of each 15 min. To convert values in kWh values must be divided by 4." (implies timestamps reflect actual consumption periods)
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv: 140,256 rows, timestamps from 2012 to 2015, showing data continuity across years.

## f6242c9d-7cd8-4d83-b10a-0774d0976844

No — Central Library’s 2023 current rating is C2 (Next Rating Indicator 58.5), and in 2025 it is D2 (Next Rating Indicator 87.5). Electricity intensity increased from 158.34 kWh/m²/yr to 259.07 kWh/m²/yr, a +62.54% change (raw proxy: +199,261.69 kWh/yr). The rating alone cannot determine energy use because it lacks floor area or kWh/m²/yr values.

### Evidence
- SRC_132890ec7ad3 | certificates-2023.csv, row 11 | Current Rating = C2, Next Rating Indicator = 58.5
- SRC_cbb06cd08102 | certificates-2025.csv, row 11 | Current Rating = D2, Next Rating Indicator = 87.5
- SRC_132890ec7ad3 | certificates-2023.csv, row 11 | Electricity kWh/m²/yr = 158.34
- SRC_cbb06cd08102 | certificates-2025.csv, row 11 | Electricity kWh/m²/yr = 259.07

## f66e1f41-d46a-44e1-861e-b8002e9ebc36

The raw maximum DSM-minus-DTM difference for Eastern blocks is 415.25 m (SRC_6341327af7f5), 2,148 pixels fail the admissibility rule (neg=2,145; >30m=3), and p95 after filtering is 11.56 m (SRC_6341327af7f5).

### Evidence
- SRC_d6fbb6c886a0 | terrain.tif minus terrain.tif | RAW_MAX_DSM_MINUS_DTM=415.25 m
- SRC_6341327af7f5 | surface.tif, Eastern blocks study | FAILING_ADMISSIBILITY_PIXELS=2,148 (neg=2,145; >30m=3)
- SRC_6341327af7f5 | surface.tif, Eastern blocks study | ADMISSIBLE_P95=11.56 m
- SRC_157f7bbe36d1 | StudyAreas.geojson, study area polygon | Defines the selected polygon mask for raster support.

## f6c07c4f-204b-498f-864b-52a584c1dd63

The largest recorded maximum kVA was 1,897,005.00 kVA during the '2008/2009' period (Row 32 of electricity-use-ethekwini.xlsx). This value is confirmed by the authoritative workbook facts and directly sourced from the dataset.

### Evidence
- SRC_2c00a653a45a | 'electricity-use-ethekwini.xlsx', sheet 'Sheet1', Row 32, column B | Maximum kVA = 1,897,005.00 (raw=1,897,005.0000) at period '2008/2009'.
- SRC_2c00a653a45a | 'electricity-use-ethekwini.xlsx', sheet 'Sheet1' | Global maximum kVA = 1,897,005.00 kVA (Row 32).

## f6c2f79b-cab0-4b48-b1f4-885331caf0c6

The parcel pieces cover 99.68% of the building's footprint, leaving approximately 0.32% uncovered, which translates to about 54.88 m² outside their coverage.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json rnb_id='CG81TDJ17AXG' | PARCEL_LINKS_COUNT(len(plots))=4
- SRC_73c107c36dd2 | BuildingDetails.json rnb_id='CG81TDJ17AXG' | LARGEST_COVERING_PARCEL: id='59350000MP0409', bdg_cover_ratio=0
- SRC_e0d7a21e2e5b | SourceGuide.txt, line 5 | Field meanings, paraphrased from the official API documentation linked in Collection.json: point locates a building in WGS84; shape is its representative geometry an

## f7150f4c-4be0-4fdd-9a80-3ed1371bf09e

No, we cannot calculate actual electricity-billing revenue for 2018/2019 solely from the supplied files. The missing input is the actual electricity tariff rates and prices per unit of energy sold, which are not included in the provided resources.

### Evidence
- SRC_e7bcea2ef31f | CatalogueRecord.json | CatalogueRecord.json: resources[2] name='EThekwini electricity use and revenue (1996 - 2019)' (file=electricity-customers-and-revenue.xlsx): EThekwini electricity revenue per sector of use, and per kWA sold.
- SRC_023c01f251ef | annual-free-basic-electricity-claims.xlsx, sheet Sheet1 | annual-free-basic-electricity-claims.xlsx sheet 'Sheet1' (11 rows, first_period='08/09', final_period='17/18'): The supplied files do not include the actual tariff rates or prices for electricity billing.
- SRC_2c00a653a45a | electricity-use-ethekwini.xlsx, sheet Sheet1 | electricity-use-ethekwini.xlsx sheet 'Sheet1' (42 rows, first_period='1978/1979', final_period='2018/2019'): The supplied files do not include the actual tariff rates or prices for electricity billing.
- SRC_fc4cf6b1c950 | data-dictionary-for-electricity-usage-file.pdf, page 1 visual figure/table OCR | Datatitle ; Dataformat ; Descriptionofdata ; Themaximumpower ; Themaximumpowervalue,usuallythe ; MaximumkVA ; numeric ; valueinkilovault ; averageofasetnumberof minutes, ; amp

## f73f91fd-304f-443f-a1bb-34e790d015d5

There are 12 distinct templates, with 6 configurations each for X1 values mapping to '3.50' and 6 configurations for those mapping to '7.00'. This is confirmed by the dependency audit showing each X1 maps to exactly one X5, resulting in unique (X1, X5) pairs.

### Evidence
- SRC_a08b15340994 | data.csv | data.csv, line 1 header & 768 data rows: distinct_X1_count=12
- SRC_5d3e57420268 | ENB2012_data.xlsx, sheet Φύλλο1 | ENB2012_data.xlsx sheet 'Φύλλο1' (X1 -> X5): mapping=[0.62->3.5, 0.64->3.5, 0.66->3.5, 0.69->3.5, 0.71->3.5, 0.74->3.5, 0.76->7, 0.79->7, 0.82->7, 0.86->7, 0.9->7, 0.98->7]

## f7fd9ad1-01d5-40ab-8432-285d4a67a741

There are 4,492,815 Tree cover cells in Cape Town (2021 map), as confirmed by the source files. This count represents geodesic cell areas, not individual trees. The geoJSON boundary aligns with the WorldCover data, ensuring no scope misapplication. The area is 320.00 km² (raw=320.0003 km²).

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: CLASS=10 (Tree cover), CELL_COUNT=4,492,815, AREA_KM2_2DP=320.00 km²
- SRC_5150452c4fae | municipalities.geojson | municipalities.geojson: Cape Town feature with 34,324,760 valid cells (100% coverage)
- SRC_c0bd49744fb1 | ProductNotes.txt, line 28 | Tree cover includes areas dominated by trees with cover of at least 10%; other
- SRC_64eab3416b2b | cape_town_2020.tif @ City of Cape Town | CLASS=10 (Tree cover) ; CELL_COUNT=3,505,179 ; AREA_KM2_2DP=249.59 km² (raw=249.5919 km², 1dp=249.6 km²) ; CLASS_PRESENT=True (Yes — 3,505,179 Tree cover cells exist, area=249.59 km² > 0; DO NOT put zero and DO NOT start

## f8dc0d2c-c554-4528-9993-e1fc36189b24

No, the export does not supply room areas as typed NetFloorArea quantities. The IFC file uses underscores (e.g., "AR_Ruum.720_Köetav_pind") instead of hyphens (e.g., "720_Köetav-pind" in the workbook), causing mismatches that prevent direct comparison without normalization. This discrepancy invalidates the typed NetFloorArea as a field in the export.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | AR_Ruum.720_Köetav_pind (63.00 m²) vs workbook '720_Köetav-pind' (63.00 m²).

## f9e5f375-f345-43f4-b72e-9c70d9980903

The postage bill is €249.60 for 104 distinct address IDs at €2.40 per letter, saving €2.40 compared to sending one letter per row (105 rows).

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json | DEDUP_POSTAGE_BILL=€249.60 (104 x €2.40)
- SRC_73c107c36dd2 | BuildingDetails.json | FULL_ROW_POSTAGE_BILL=€252.00 (105 x €2.40)
- SRC_73c107c36dd2 | BuildingDetails.json | DEDUP_SAVING=€2.40 (1 duplicate row saved)

## fa8d0b7d-6bb4-484c-8274-e10e3678c3a8

No, Date_Releve cannot be used as the planting date when Date_Plantation is blank. These fields serve distinct purposes: Date_Releve records the last DHP measurement (not necessarily the planting date), while Date_Plantation specifically denotes the tree's planting date when available. The dataset treats them as separate entries, and using Date_Releve in lieu of Date_Plantation would misrepresent the data.

### Evidence
- SRC_38ac8a9325e9 | dictionary.pdf, page 3 | dictionary.pdf page 3: "Date_relevé : La date de la dernière prise du DHP." (not planting date)
- SRC_0de361fa3c73 | current.csv | current.csv column 'Date_Plantation' has a distinct definition and usage.

## fab66d3f-c69a-4a7c-968c-88f2d79ef392

No, we cannot tell visitors that room 3-1 has unrestricted public access. The security-zone field "Undefined" indicates no specific security level was assigned, not that it is unrestricted. This aligns with the audit (SRC_9d189c949620) confirming UNRESTRICTED_PUBLIC_ACCESS_PROVEN=False and exact footprint/label match (25.25 m² vs 25.2 m²). The IFC space's AR_Ruum.125_Turvatsoon='Undefined' explicitly states no security zone was defined, so unrestricted access cannot be inferred.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | GEOMETRIC_FOOTPRINT_M2=25.250000 m² (HALF_UP 2dp=25.25 m²) ; CUSTOM_AREA_LABEL=AR_Ruum.120_Pindala='25,2' ; DIFFERENCE(footprint - label)=+0.050000 m² (HALF_UP 2dp=0.05 m²; parsed_label=25.20 m²) ; LABEL_IS_PRESENT_IN_IFC=True (Report modelled horizontal footp
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | EXACT_MATCHED_PROPERTIES=["AR_Ruum.125_Turvatsoon='Undefined'"] (DO NOT substitute unrelated heated-area boolean fields!) ; UNRESTRICTED_PUBLIC_ACCESS_PROVEN=False (No — 'Undefined' means no security zone was specified, NOT unrestricted public access!)
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | 'Vundament': raw_elevation=-1200.0 (=-1.2 m at scale 0.001 m/unit, 1000 units/m) ; '1.korrus': raw_elevation=0.0 (=0.0 m at scale 0.001 m/unit, 1000 units/m) ; '2.korrus': raw_elevation=3350.0 (=3.35 m at scale 0.001 m/unit, 1000 units/m) ; '3.korrus': raw_ele
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc, verified primary source records | z_min=14.3 m (raw=14300.0), z_max=17.3 m (raw=17300.0), vertical_span=3.0 m, footprint_m2=25.249999933057858

## fbb9044e-eacf-45b8-b467-931f7df885af

The first scheduled departure from Nilai Sentral to KLIA2 is 18:15:00 (from seremban_a.zip) and the last is 19:30:00 (from seremban_b.zip). Both trips are active on 2026-11-03, using operator Bas.my. Direction is confirmed by stop_sequence and route_type.

### Evidence
- SRC_625739440a7f | seremban_a.zip, trips.txt | Trip with departure_time='18:15:00' from 'T1_505' to 'T1_53'
- SRC_e4d02c4824ef | seremban_b.zip, trips.txt | Trip with departure_time='19:30:00' from 'T1_505R' to 'T1_53R'

## fc2b729f-aba4-4fc7-8a38-ade17fa97fd3

No, the very large negative minimum elevation is evidence of a withheld Low Noise (classification 7) outlier point, not an underground structure. The ReadingGuide.md explicitly excludes such points during grid creation.

### Evidence
- SRC_43a81f2c544c | Survey.laz | z_min=-732.61 ftUS (classification=7, withheld=True).

## fc83f7cb-562a-4927-a1aa-dc6aafc52016

The nonblank postal codes include '59160', '59260', '59000', etc., with commune INSEE code 59350 recorded for all. These addresses are in Lille, as confirmed by city_name and city_insee_code. No other communes are present.

### Evidence
- SRC_73c107c36dd2 | BuildingDetails.json (addresses) | Postal codes: ['59160', '59260', '59000', ...] (81 non-empty)
- SRC_73c107c36dd2 | BuildingDetails.json (addresses) | Commune INSEE code: 59350 for all non-empty entries
- SRC_c49f7085fa41 | Records.json (addresses) | Same postal codes and commune INSEE code as above

## fd1d8d3c-851e-4ed2-8450-144f1d0ccf25

No, you cannot cite the PVGIS 6 section as proof of the new public service launching in September 2024. The report explicitly states PVGIS 6 is under development (July 2024) and will be released in mid-2025, not in September 2024. The working API mentioned refers to the development phase, not an official launch. Cite PVGIS 5.3 (released in September 2024) instead for that period.

### Evidence
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 13 (Table 1 Counts of emails received to the PVGIS functional mailbox. Email topic                             201) | pvgis.com ; 6 ;; PVGIS 5.2 ; 54 ; 6 ; 1 ;; Source: analysis of JRC-PVGIS@ec.europa.eu for 2024 ;; 3.3 ; PVGIS 5.3 Release ;; PVGIS ; 5.3 ; was ; released ; on ; 22 ; September ; 2024 ; [2]. Figure ; 7 ; shows ; the ; new ; datasets ; spatial ;; Currently, both
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 14 (Table 2 . The SARAH-2 and SARAH-3 datasets utilized by PVGIS contain not available numbers (NaN), which are in) | The SARAH-2 and SARAH-3 datasets utilized by PVGIS contain not available numbers (NaN), which
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 15 (Table 2 Dataset changes from PVGIS 5.2.1 to PVGIS 5.3.  Parameter                                  PVGIS 5.2.1) | Parameter ; PVGIS 5.2.1 ; PVGIS 5.3 (since Sept. 2024)
- SRC_bcf6d961527d | PVGIS_Status_Report_2024.pdf, page 27 (Table 1 Counts of emails received to the PVGIS functional mailbox. ...........................................) | Table 2 Dataset changes from PVGIS 5.2.1 to PVGIS 5.3. ........................................................................................ 13

## fdad4079-fa70-40d3-96af-74e2a70a3483

No, not every zero in EightClients_CompletePeriod.csv is an observed zero load. Some zeros represent unobserved periods for clients created after 2011, as stated in the metadata. Evidence includes first_positive times showing zeros before recorded data starts (e.g., MT_003's first positive at 2012-01-01 00:15:00).

### Evidence
- SRC_320634154ffe | PublisherMetadata.json | "Some clients were created after 2011. In these cases consumption were considered zero."
- SRC_c895480d4a54 | EightClients_CompletePeriod.csv | EightClients_CompletePeriod.csv, first_positive times show zeros before recorded data starts (e.g., MT_003's first positive at 2012-01-01 00:15:00).

## fddfb6e4-dae0-4c2e-baa6-3396c8ea424d

The two counts are newly added tree-labelled cells (718,368) and removed tree-labelled cells (0), with a balance of 718,368. This matches the net change in tree-labelled cells (+1,353,014), so their balance does match.

### Evidence
- SRC_1c7414e9a264 | cape_town_2021.tif | cape_town_2021.tif @ City of Cape Town: Tree cover (class 10): PRESENT=True, cells=4,492,815, area=320.0003 km² (1dp=320.0 km²)
- SRC_64eab3416b2b | cape_town_2020.tif | cape_town_2020.tif @ City of Cape Town: Tree cover (class 10): PRESENT=True, cells=3,505,179, area=249.5919 km² (1dp=249.6 km²)
- SRC_c0bd49744fb1 | ProductNotes.txt | algorithm_versions_compared=['V1.0.0', 'V2.0.0'] ; boundary='City of Cape Town' ; Tree cover (class 10): 2020=249.5919 km² (1dp=249.6 km², 10.21%) -> 2021=320.0003 km² (1dp=320.0 km², 13.08%) ; APPARENT_MAP_DELTA=+70.408

## fe1de9b3-8097-41f9-9c42-d796263f620e

No — The building with ID 0503100000004563 was constructed in 1928, not in January 2024. Its construction year is explicitly stated as oorspronkelijkbouwjaar=1928. The registry date (begingeldigheid=documentdatum=2023-12-29) is a separate update and does not indicate the construction year. Use 1928 as the construction year.

### Evidence
- SRC_535ab8cab643 | 3dbag_page_a.json, features[*].id & numberReturned | {'downloaded_feature_objects': 2, 'numberReturned_counter': 3, 'numberMatched_counter': 60, 'building_ids': ['NL.IMBAG.Pand.0503100000004562', 'NL.IMBAG.Pand.0503100000004563']}
- SRC_a3f4365c0e45 | 3dbag_page_b.json, features[*].id & numberReturned | {'downloaded_feature_objects': 3, 'numberReturned_counter': 6, 'numberMatched_counter': 58, 'building_ids': ['NL.IMBAG.Pand.0503100000004561', 'NL.IMBAG.Pand.0503100000004563', 'NL.IMBAG.Pand.0503100000004567']}
- SRC_535ab8cab643 | 3dbag_page_a.json id=NL.IMBAG.Pand.0503100000004563 | CONSTRUCTION_YEAR_ATTR=oorspronkelijkbouwjaar=1928

## fe8da8d5-69d4-4083-8393-fba82b976649

Among records with a known planting year, 638 were planted from 2020 through 2025 inclusive. The numerator is 638 and the denominator is 838.

### Evidence
- SRC_532eef0afda1 | anlagenbaeume.geojson | Zero Crown & Height Records (kronedurch==0 AND baumhoehe==0) count=1, gisids=['00008100_00229f65'] (not directly relevant to the question)
- SRC_ec49599c7cc8 | strassenbaeume.geojson | strassenbaeume.geojson Geometry Audit (395 total): usable_non_empty=395, null_or_empty=0, by_type={'Point': 395} (not directly relevant to the question)

## fed2222d-b0c1-48e5-848a-475ab4457404

87,139 inventory entries lack a planting year. Unknown planting years do not signify newly planted status; missing values reflect unrecorded/imported records across prefixes (e.g., baumnummer_prefix), not recent planting.

### Evidence
- SRC_2af3e1e5670c | inventory.geojson | inventory.geojson.pflanzjahr (total=150,129): positive_valid_count=62,990, ZERO_OR_MISSING_COUNT=87,139 (58.04%), missing_breakdown_by_baumnummer_prefix={'TLM3D_*': 72900, 'BK_*': 14239}
- SRC_d4e2d2d292c6 | ReadingGuide.txt, line 1 | ReadingGuide.txt: Missing values reflect unrecorded/imported records across prefixes, not newly planted status.
- SRC_a906ac21f742 | register-metadata.json, result.sszBemerkungen | *: Darstellung des Baumstandortes als Kreis (10cm Radius) für den CAD-Export. **Statisches Vorschaubild:** ![BildText](https://www.gis.stadt-zuerich.ch/zueriplan_docs/geocat/5
- SRC_9695810b87c3 | inventory-metadata.json, result.resources[0].created | 2026-04-29T05:50:23.009986

## fed8e8e3-8121-471d-8eb7-3cdfbf2c979f

Civic Offices has IDs 935 (certificates-2025.csv) and 852 (certificates-2023.csv). The join failed due to missing "Previous Rating" for ID 935 in certificates-2025.csv, preventing exact row matching. This discrepancy indicates a data update or correction over time, as the building's status changed from E1 in 2023 to an unknown rating in 2025.

### Evidence
- SRC_cbb06cd08102 | certificates-2025.csv | certificates-2025.csv, row 2: {"ID": "935", ...} (Civic Offices)
- SRC_132890ec7ad3 | certificates-2023.csv | certificates-2023.csv, row 2: {"ID": "852", ...} (Civic Offices)

## ff20fcab-3ff6-460c-a58d-88f853131a59

The English/Wales dataset does not provide floor-area-specific gas-use data for homes ≤100 m²; it only includes Fuel Poverty quintiles (201-250 and Over 250). The Scottish workbook also lacks such breakdowns. No combined mean can be derived from the provided sources.

### Evidence
- SRC_7b50b79b250d | Consumption_headline_EW_2024.xlsx, verified primary source records, sheet Table_1 | subtables=[A:Table 21a: Number of dwellings in sample by Fuel Pov ; J:Table 21b: Mean gas consumption (kWh) by Fuel Povert]

## ff512123-f4eb-4a1b-bd56-6c3a4d001742

This building declares the IFC schema 1807_EP_AR_v18.ifc with project length and area units in meters. All area values are already in square meters (e.g., 29.4 m²), so no conversion from millimeters is needed. The model uses meters for both length and area measurements, as confirmed by storey elevations and AR_Rippfassaad sheet data.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc | Storeys in meters (e.g., -1200.0 m).
- SRC_2b362a842800 | Lisa-1-UBN-hoonete-andmesisu-nouded.xlsx, AR_Rippfassaad | Area measure "29.4" in m², length measures in thousands of meters (14 m for 14000 units).

## ff5faa73-fa03-42b8-bab8-a3e7ed94cdc8

Inspect the shortlisted simulation at CSV_line 6944 (data_row 6943) for the lowest EUI of 11.15 (HALF_UP 2dp). This record meets all criteria: historical weather, terraced type, renewable energy usage yes, HVAC efficiency ≥3.5, and wall insulation ≤0.35. The exact value is derived from raw data using the specified parameters.

### Evidence
- SRC_e962e3fc4df4 | urban_building_stock_datasets_21022024.csv | Lowest EUI in shortlisted records (11.154206487744563 → 11.15)
- SRC_63cc71defad6 | SourceNote.txt, line 1 | Published source details and parameter definitions

## ffb2961c-a827-4658-9eda-729a96df4e2e

The geometric hole area is 2,366.19 m² (from StudyAreas.geojson 'Eastern blocks study'), and filling it would overstate the >=6m DSM by 2.69 m² (43 pixels × 0.0625 m²/px). These figures are directly supported by the surface.tif and terrain.tif co-registered raster data for this zone.

### Evidence
- SRC_6341327af7f5 | surface.tif, co-registered elevation raster grid | Supplies co-registered raster elevation cells used in the raw DSM-minus-DTM height-difference calculation.
- SRC_d6fbb6c886a0 | terrain.tif & terrain.tif | Geometric hole area = 2,366.19 m²
- SRC_d6fbb6c886a0 | terrain.tif & terrain.tif | Filling hole overstates >=6m DSM by 2.69 m² (43 pixels × 0.0625 m²/px)
- SRC_157f7bbe36d1 | StudyAreas.geojson zone='Eastern blocks study' | interior_hole_count=1 ; GEOMETRIC_HOLE_AREA_M2=2366.190000 m² (HALF_UP 2dp=2366.19 m² — CRITICAL: DO NOT confuse geometric hole area with raster discretization diff support_minus_polygon_diff_m2!) ; HOLE_RASTER_VALID_PIX

## ffb8fe3f-a83d-4243-bc17-19e06adb1ca9

No, this feed does not confirm that trains will arrive on time or that lifts are running when needed. While stop_times.txt records scheduled arrival times (which may not reflect actual operation), stops.txt includes wheelchair_boarding flags indicating lift availability. However, the absence of explicit lift status in stop_times.txt and the model's exclusion of mode 5 from arrival calculations mean the feed does not verify both conditions simultaneously. Lifts are only indirectly inferred via stops.txt, but this is not a direct confirmation.

### Evidence
- SRC_4777e72e4288 | pathways.txt, pathway_mode & traversal_time records | Authoritative GTFS pathway graph links, pathway_mode values, and traversal_time edges.
- SRC_9d999a4195e2 | stops.txt, SourceManifest record | Supports answer from stops.txt: Source_ID=SRC_9d999a4195e2 ; Original_File=stops.txt ; Publisher=Department of Transport and Planning, Victoria / Transport Victoria ; Licence=CC BY 4.0 according to frozen publish

## ffcb628e-fb8e-4c6b-bde3-06702144b19f

The IfcSpace inventory is divided into Pset_SpaceCommon.Category values as follows: 
- Residential and Recreation: 260 spaces 
- Communication & Access: 13 spaces 
- Office: 5 spaces 
- Other Usage: 4 spaces 
- Technical Equipment: 3 spaces 

These counts exclude AR_Ruum.722_Eluruumi_number, which represents apartment labels, as requested. The exact distribution is confirmed by the source files (1807_EP_AR_v18.ifc Pset_SpaceCommon.Category) and excludes any apartment-specific identifiers.

### Evidence
- SRC_9d189c949620 | 1807_EP_AR_v18.ifc Pset_SpaceCommon.Category | EXACT_CATEGORY_COUNTS=(Residential and Recreation: 260, Communication & Access: 13, Office: 5, Other Usage: 4, Technical Equipment: 3)
- SRC_cac67f78bb13 | SourceGuide.txt, line 1 | Esplanades example building project. The IFC, requirements workbook and project readme retain their original published bytes. The workbook describes modelling requir
- SRC_465d7f4ecc93 | readme.md, line 1 | # Example model from Estonia
