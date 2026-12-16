# NYC 311 (2023) — Random Flagged Row Samples (Refined Rules)

- **Source file:** `nyc311_2023_sampled.csv`
- **Random seed:** `42`
- **Sample size:** up to `30` flagged rows per category (PII masked)

## PII in Text Fields (phone/email/SSN; agency contacts excluded) (total flagged: `23`, shown: `23`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `56526186` | resolution_description:phone | resolution_description: The condition you reported was investigated.  The results are pending.   If you need more information, you may call [PHONE]. |
| 2 | `57066881` | resolution_description:phone | resolution_description: The Department of Sanitation (DSNY) found an open Service Request already exists for the same location.   DSNY's system can't accept more than one complaint per address at a time.  |
| 3 | `57163843` | resolution_description:phone | resolution_description: HPD attempted to conduct an inspection in response to this complaint, but was unable to complete the inspection. Please submit a new service request with 311 if the condition still |
| 4 | `57988505` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact the New York State Education Department's Office o |
| 5 | `58290814` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact the New York State Education Department's Office o |
| 6 | `58388891` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact the New York State Education Department's Office o |
| 7 | `58601761` | resolution_description:phone | resolution_description: The Department of Sanitation (DSNY) found an open Service Request already exists for the same location.   DSNY's system can't accept more than one complaint per address at a time.  |
| 8 | `58665414` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the New York State Office of the Attorney General.  |
| 9 | `58792841` | resolution_description:phone | resolution_description: The Department of Sanitation (DSNY) found an open Service Request already exists for the same location.   DSNY's system can't accept more than one complaint per address at a time.  |
| 10 | `58851540` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact the New York State Education Department's Office o |
| 11 | `58947082` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the U.S. Department of Transportation Office of Avi |
| 12 | `59018106` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the New York State Department of Public Service. Ca |
| 13 | `59074077` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the Department of Motor Vehicles. Call [PHONE] or [ |
| 14 | `59144380` | resolution_description:phone | resolution_description: The NYC Health Department (DOHMH) closed your service request. They referred your complaint to the Port Authority of New York and New Jersey. To learn more, contact the Port Author |
| 15 | `59325591` | resolution_description:phone | resolution_description: The Department of Housing Preservation and Development was not able to gain access to inspect the conditions. If the conditions still exist and an inspection is required, please co |
| 16 | `59389613` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact the New York State Education Department's Office o |
| 17 | `59568936` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the New York State Department of Agriculture and Ma |
| 18 | `59581560` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the U.S. Department of Transportation Office of Avi |
| 19 | `59685504` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the New York State Gaming Commission. Call [PHONE]  |
| 20 | `59788908` | resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.  You should contact the Department of Motor Vehicles. Call [PHONE] or [ |
| 21 | `59822685` | resolution_description:phone | resolution_description: The Department of Housing Preservation and Development was not able to gain access to inspect the conditions. If the conditions still exist and an inspection is required, please co |
| 22 | `59818084` | resolution_description:phone | resolution_description: You were mailed a notice of complaint inactivation which detailed why this complaint was inactivated.  If you need more information, you may call [PHONE] |
| 23 | `59824003` | resolution_description:phone | resolution_description: The Department of Transportation found the lost item. If you have not been contacted, please contact the Staten Island Ferry Office at [PHONE]. |

## Status Contradicting Resolution Text (total flagged: `100`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `59109707` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 2 | `57069684` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 3 | `56616883` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 4 | `59803363` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 5 | `57951322` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 6 | `57877802` | status=In Progress but resolution mentions 'completed' | The Department of Consumer and Worker Protection (DCWP) sent you a complaint form.  To help you, DCWP must get the completed form and any requested documents within 30 days.  You c |
| 7 | `57786091` | status=In Progress but resolution mentions 'completed' | The Department of Consumer and Worker Protection (DCWP) sent you a complaint form.  To help you, DCWP must get the completed form and any requested documents within 30 days.  You c |
| 8 | `57318282` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 9 | `57041332` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 10 | `59206627` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 11 | `58873939` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 12 | `56970488` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 13 | `58961157` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 14 | `58407967` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 15 | `56622256` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 16 | `59845456` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 17 | `59308743` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 18 | `57753888` | status=In Progress but resolution mentions 'completed' | The Department of Consumer and Worker Protection (DCWP) sent you a complaint form.  To help you, DCWP must get the completed form and any requested documents within 30 days.  You c |
| 19 | `57851787` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 20 | `58680316` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 21 | `59010037` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 22 | `59180051` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 23 | `58920406` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 24 | `57642721` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 25 | `59470623` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 26 | `58396153` | status=In Progress but resolution mentions 'completed' | NYC Parks will inspect the site to determine if it is suitable for a new street tree, including a review of potential conflicts with other infrastructure. If the site is found to b |
| 27 | `59735994` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 28 | `58442968` | status=Closed but resolution mentions 'open' (no closed keyword) | The following complaint conditions are still open. HPD may attempt to contact you to verify the correction of the condition or may conduct an inspection. |
| 29 | `59803282` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 30 | `56526186` | status=Closed but resolution mentions 'pending' (no closed keyword) | The condition you reported was investigated.  The results are pending.   If you need more information, you may call [PHONE]. |

## Near Duplicate Candidates (<= 600s from cluster anchor) (total flagged: `2,663`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `56864405` | same_type_desc_zip_addr_within_600s (gap=0s from 56859798) | type=PAINT/PLASTER, desc=WALL, zip=11207, addr=587 DUMONT AVENUE |
| 2 | `58365462` | same_type_desc_zip_addr_within_600s (gap=187s from 58375011) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=10452, addr=1395 NELSON AVENUE |
| 3 | `57752202` | same_type_desc_zip_addr_within_600s (gap=0s from 57752200) | type=UNSANITARY CONDITION, desc=GARBAGE/RECYCLING STORAGE, zip=10453, addr=1807 PHELAN PLACE |
| 4 | `57466294` | same_type_desc_zip_addr_within_600s (gap=345s from 57463367) | type=NOISE - HELICOPTER, desc=OTHER, zip=10028, addr=1150 MADISON AVENUE |
| 5 | `56849439` | same_type_desc_zip_addr_within_600s (gap=45s from 56846307) | type=ILLEGAL PARKING, desc=POSTED PARKING SIGN VIOLATION, zip=10025, addr=981 COLUMBUS AVENUE |
| 6 | `58364593` | same_type_desc_zip_addr_within_600s (gap=344s from 58371459) | type=ILLEGAL PARKING, desc=COMMERCIAL OVERNIGHT PARKING, zip=11365, addr=HORACE HARDING EXPRESSWAY |
| 7 | `57716745` | same_type_desc_zip_addr_within_600s (gap=105s from 57717720) | type=NOISE - COMMERCIAL, desc=LOUD MUSIC/PARTY, zip=11220, addr=4414 8 AVENUE |
| 8 | `58466251` | same_type_desc_zip_addr_within_600s (gap=180s from 58465194) | type=AIR QUALITY, desc=AIR: ODOR/FUMES, VEHICLE IDLING (AD3), zip=10036, addr=640 8 AVENUE |
| 9 | `59603894` | same_type_desc_zip_addr_within_600s (gap=0s from 59601132) | type=AIR QUALITY, desc=AIR: SMOKE, VEHICULAR (AA4), zip=11366, addr=78-15 PARSONS BOULEVARD |
| 10 | `58052228` | same_type_desc_zip_addr_within_600s (gap=267s from 58056288) | type=NOISE - RESIDENTIAL, desc=LOUD TALKING, zip=11378, addr=52-22 72 PLACE |
| 11 | `56685094` | same_type_desc_zip_addr_within_600s (gap=0s from 56680111) | type=UNSANITARY CONDITION, desc=PESTS, zip=10456, addr=975 SHERMAN AVENUE |
| 12 | `57888781` | same_type_desc_zip_addr_within_600s (gap=347s from 57886188) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11234, addr=1252 EAST 53 STREET |
| 13 | `57777454` | same_type_desc_zip_addr_within_600s (gap=178s from 57777359) | type=UNSANITARY CONDITION, desc=PESTS, zip=11210, addr=1402 BROOKLYN AVENUE |
| 14 | `59549152` | same_type_desc_zip_addr_within_600s (gap=0s from 59542379) | type=APPLIANCE, desc=ELECTRIC/GAS RANGE, zip=11212, addr=41 LOTT AVENUE |
| 15 | `59695940` | same_type_desc_zip_addr_within_600s (gap=228s from 59701994) | type=NOISE - HELICOPTER, desc=OTHER, zip=10016, addr=401 EAST 34 STREET |
| 16 | `56492022` | same_type_desc_zip_addr_within_600s (gap=86s from 56491713) | type=NOISE - COMMERCIAL, desc=LOUD MUSIC/PARTY, zip=11226, addr=1877 NOSTRAND AVENUE |
| 17 | `58698891` | same_type_desc_zip_addr_within_600s (gap=0s from 58692559) | type=UNSANITARY CONDITION, desc=GARBAGE/RECYCLING STORAGE, zip=11220, addr=430 61 STREET |
| 18 | `59016258` | same_type_desc_zip_addr_within_600s (gap=18s from 59456376) | type=WATER LEAK, desc=HEAVY FLOW, zip=11226, addr=1213 ROGERS AVENUE |
| 19 | `56808665` | same_type_desc_zip_addr_within_600s (gap=19s from 56801329) | type=NOISE - HOUSE OF WORSHIP, desc=LOUD MUSIC/PARTY, zip=11366, addr=78-15 PARSONS BOULEVARD |
| 20 | `58061372` | same_type_desc_zip_addr_within_600s (gap=73s from 58052303) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11236, addr=1444 EAST 89 STREET |
| 21 | `56615194` | same_type_desc_zip_addr_within_600s (gap=561s from 56616504) | type=DOOR/WINDOW, desc=WINDOW FRAME, zip=10461, addr=2025 CONTINENTAL AVENUE |
| 22 | `59179949` | same_type_desc_zip_addr_within_600s (gap=0s from 59173043) | type=ENCAMPMENT, desc=N/A, zip=10012, addr=19 WEST 4 STREET |
| 23 | `57465044` | same_type_desc_zip_addr_within_600s (gap=577s from 57466555) | type=NOISE - HELICOPTER, desc=OTHER, zip=11414, addr=88-12 151 AVENUE |
| 24 | `59720909` | same_type_desc_zip_addr_within_600s (gap=0s from 59715124) | type=EMERGENCY RESPONSE TEAM (ERT), desc=AFTER HOURS WORK - ILLEGAL, zip=10075, addr=1487 1 AVENUE |
| 25 | `59742836` | same_type_desc_zip_addr_within_600s (gap=202s from 59745448) | type=BIKE/ROLLER/SKATE CHRONIC, desc=N/A, zip=10003, addr=334 EAST 14 STREET |
| 26 | `57902924` | same_type_desc_zip_addr_within_600s (gap=360s from 57907419) | type=NOISE, desc=NOISE: CONSTRUCTION EQUIPMENT (NC1), zip=10003, addr=200 EAST 11 STREET |
| 27 | `59520886` | same_type_desc_zip_addr_within_600s (gap=96s from 59520887) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=10004, addr=54 STONE STREET |
| 28 | `59707437` | same_type_desc_zip_addr_within_600s (gap=218s from 59710159) | type=NOISE - HELICOPTER, desc=OTHER, zip=11201, addr=1 PIERREPONT STREET |
| 29 | `56889566` | same_type_desc_zip_addr_within_600s (gap=165s from 56885955) | type=ILLEGAL PARKING, desc=BLOCKED BIKE LANE, zip=11201, addr=355 ADAMS STREET |
| 30 | `56671796` | same_type_desc_zip_addr_within_600s (gap=6s from 56671764) | type=NOISE - RESIDENTIAL, desc=BANGING/POUNDING, zip=11201, addr=177 SANDS STREET |

## ZIP Not Matching Borough (total flagged: `0`, shown: `0`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |

## Rare Combinations: complaint_type / descriptor (<= 5x, not errors) (total flagged: `697`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `59795919` | rare_combo_count<=5 (seen 3x) | type='General Construction/Plumbing', descriptor='Landmark Bldg - Illegal Work', agency=DOB |
| 2 | `57647568` | rare_combo_count<=5 (seen 5x) | type='General Construction/Plumbing', descriptor='Wall/Retaining Wall - Bulging/Cracked', agency=DOB |
| 3 | `57968776` | rare_combo_count<=5 (seen 1x) | type='Street Sign - Damaged', descriptor='One Way', agency=DOT |
| 4 | `56913350` | rare_combo_count<=5 (seen 3x) | type='Traffic Signal Condition', descriptor='Veh Signal Lens', agency=DOT |
| 5 | `57692281` | rare_combo_count<=5 (seen 3x) | type='Residential Disposal Complaint', descriptor='Refrigerator or Freezer Door Attached', agency=DSNY |
| 6 | `56985376` | rare_combo_count<=5 (seen 1x) | type='Broken Parking Meter', descriptor='Parking Card Stuck in Meter', agency=DOT |
| 7 | `58412828` | rare_combo_count<=5 (seen 1x) | type='Smoking', descriptor='Flavored Tobacco', agency=DOHMH |
| 8 | `57906421` | rare_combo_count<=5 (seen 4x) | type='Animal in a Park', descriptor='Dead Animal', agency=DPR |
| 9 | `58740265` | rare_combo_count<=5 (seen 2x) | type='BEST/Site Safety', descriptor='Safety Netting/Guard Rails - Damaged/Inadequate/None (Over 6 Stories/75 Feet)', agency=DOB |
| 10 | `59583182` | rare_combo_count<=5 (seen 3x) | type='Water Quality', descriptor='unknown odor/taste in drinking water (QA6)', agency=DEP |
| 11 | `58359599` | rare_combo_count<=5 (seen 1x) | type='OUTSIDE BUILDING', descriptor='GUTTER/LEADER', agency=HPD |
| 12 | `57314912` | rare_combo_count<=5 (seen 5x) | type='Broken Parking Meter', descriptor='Graffiti', agency=DOT |
| 13 | `58392367` | rare_combo_count<=5 (seen 3x) | type='Food Establishment', descriptor='Food Contains Foreign Object', agency=DOHMH |
| 14 | `58328513` | rare_combo_count<=5 (seen 2x) | type='Illegal Animal Kept as Pet', descriptor='Farm Animal', agency=DOHMH |
| 15 | `57547379` | rare_combo_count<=5 (seen 4x) | type='Outdoor Dining', descriptor='Unauthorized Restaurant', agency=DOT |
| 16 | `59817386` | rare_combo_count<=5 (seen 1x) | type='Animal in a Park', descriptor='Domestic Strays', agency=DPR |
| 17 | `57852376` | rare_combo_count<=5 (seen 2x) | type='Noise', descriptor='Noise: Manufacturing Noise (NK1)', agency=DEP |
| 18 | `59673799` | rare_combo_count<=5 (seen 2x) | type='Noise - House of Worship', descriptor='Loud Talking', agency=NYPD |
| 19 | `56868885` | rare_combo_count<=5 (seen 1x) | type='Calorie Labeling', descriptor='Failure to Post Calorie Information', agency=DOHMH |
| 20 | `59369189` | rare_combo_count<=5 (seen 4x) | type='Traffic Signal Condition', descriptor='Support Bracket', agency=DOT |
| 21 | `57341865` | rare_combo_count<=5 (seen 5x) | type='Broken Parking Meter', descriptor='Graffiti', agency=DOT |
| 22 | `59453416` | rare_combo_count<=5 (seen 5x) | type='Appliance', descriptor='Refrigerator', agency=HPD |
| 23 | `57757897` | rare_combo_count<=5 (seen 3x) | type='Water Quality', descriptor='unknown odor/taste in drinking water (QA6)', agency=DEP |
| 24 | `57316006` | rare_combo_count<=5 (seen 5x) | type='Broken Parking Meter', descriptor='Graffiti', agency=DOT |
| 25 | `58770542` | rare_combo_count<=5 (seen 4x) | type='Hazardous Materials', descriptor='Oil Spill On Street, Small (HQS)', agency=DEP |
| 26 | `58414563` | rare_combo_count<=5 (seen 5x) | type='Street Light Condition', descriptor='New Con Ed Service Request', agency=DOT |
| 27 | `57874102` | rare_combo_count<=5 (seen 5x) | type='Sidewalk Condition', descriptor='Pedestrian Ramp Defective', agency=DOT |
| 28 | `59611881` | rare_combo_count<=5 (seen 2x) | type='Noise', descriptor='Noise: Boat(Engine,Music,Etc) (NR10)', agency=DEP |
| 29 | `59452227` | rare_combo_count<=5 (seen 5x) | type='Plumbing', descriptor='Bathtub/Shower', agency=HPD |
| 30 | `57617806` | rare_combo_count<=5 (seen 3x) | type='Street Light Condition', descriptor='Street Light Lamp Dim', agency=DOT |

