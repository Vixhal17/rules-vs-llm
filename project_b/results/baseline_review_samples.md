# NYC 311 (2023) — Random Flagged Row Samples for Manual Review

- **Source file:** `nyc311_2023_sampled.csv`
- **Random seed:** `42`
- **Sample size:** up to `30` flagged rows per category (PII masked)

## PII in Text Fields (agency phones excluded) (total flagged: `2,460`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `56922381` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 2 | `56533138` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 3 | `57594263` | resolution_description:caller_name | resolution_description: The Department of Environmental Protection requires contact [NAME] complainant to investigate this complaint. The complaint was closed because attempts made to contact [NAME] by ph |
| 4 | `57436139` | resolution_description:caller_name | resolution_description: The Department of Environmental Protection has determined that this issue was previously reported by [NAME] The original complaint is being addressed. If the condition persists, pl |
| 5 | `57378104` | resolution_description:caller_name | resolution_description: NYC Parks does not perform tree work for phone or cable service. Please contact [NAME] service provider. |
| 6 | `57025514` | resolution_description:caller_name | resolution_description: The New York City Economic Development Corporation determined that this issue is not within its jurisdiction because the helicopter did not belong to a tour company departing from  |
| 7 | `56867411` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 8 | `59582394` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 9 | `56793733` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 10 | `59835538` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 11 | `58822635` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 12 | `56583467` | resolution_description:caller_name | resolution_description: The Department of Environmental Protection has determined that this issue was previously reported by [NAME] The original complaint is being addressed. If the condition persists, pl |
| 13 | `56560837` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 14 | `56835745` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 15 | `57357596` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 16 | `57406518` | resolution_description:caller_name | resolution_description: Your request can not be processed at this time because of insufficient contact [NAME]. Please create a new Service Request on NYC.gov and provide more detailed contact [NAME]. |
| 17 | `59399323` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 18 | `56551714` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 19 | `59672973` | resolution_description:email | resolution_description: The NYC Health Department has responded to your service request. For inspection results, please call [PHONE] or email [EMAIL] to request an inspection report. This service request  |
| 20 | `57268959` | resolution_description:caller_name | resolution_description: The New York City Economic Development Corporation determined that this issue is not within its jurisdiction because the helicopter did not belong to a tour company departing from  |
| 21 | `59585515` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 22 | `58851540` | resolution_description:caller_name, resolution_description:phone | resolution_description: The Department of Consumer and Worker Protection (DCWP) determined this issue isn't within its jurisdiction.   You should contact [NAME] York State Education Department's Office of |
| 23 | `57377851` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 24 | `59083854` | resolution_description:caller_name | resolution_description: The Department of Consumer and Worker Protection (DCWP) closed your NYC311 Service Request.   DCWP couldn't take action on your complaint because it didn't include important detail |
| 25 | `59834677` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 26 | `57610272` | resolution_description:caller_name | resolution_description: The Department of Environmental Protection has determined that this issue was previously reported by [NAME] The original complaint is being addressed. If the condition persists, pl |
| 27 | `56463033` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 28 | `57089108` | resolution_description:caller_name | resolution_description: The New York City Economic Development Corporation determined that this issue is not within its jurisdiction because the helicopter did not belong to a tour company departing from  |
| 29 | `58864471` | resolution_description:caller_name | resolution_description: The New York City Economic Development Corporation determined that this issue is not within its jurisdiction because the helicopter did not belong to a tour company departing from  |
| 30 | `58044007` | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |

## Status Contradicting Resolution Text (total flagged: `1,113`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `57988317` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 2 | `56959417` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 3 | `57203201` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 4 | `59073194` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 5 | `56755542` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 6 | `56713911` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 7 | `59314287` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 8 | `56735337` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 9 | `59275154` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 10 | `59124748` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 11 | `57628481` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 12 | `56592085` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 13 | `59556066` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 14 | `59847466` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 15 | `56860806` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 16 | `59303434` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 17 | `56710593` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 18 | `58337439` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 19 | `59286937` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 20 | `57081846` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 21 | `56702314` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 22 | `56616883` | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location. |
| 23 | `57294605` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 24 | `58263268` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 25 | `56715898` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 26 | `57352037` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 27 | `56749686` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 28 | `59551574` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 29 | `59287050` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |
| 30 | `56977577` | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA |

## Near Duplicates (within 10 minutes) (total flagged: `2,762`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `57855579` | same_type_desc_zip_addr_within_10min (gap=89s from 57854857) | type=NOISE - COMMERCIAL, desc=LOUD MUSIC/PARTY, zip=10465, addr=2920 BRUCKNER BOULEVARD |
| 2 | `57741008` | same_type_desc_zip_addr_within_10min (gap=0s from 57738908) | type=ILLEGAL PARKING, desc=BLOCKED HYDRANT, zip=10466, addr=4129 GRACE AVENUE |
| 3 | `59136859` | same_type_desc_zip_addr_within_10min (gap=439s from 59126672) | type=NOISE - STREET/SIDEWALK, desc=LOUD MUSIC/PARTY, zip=11225, addr=2116 BEEKMAN PLACE |
| 4 | `59865036` | same_type_desc_zip_addr_within_10min (gap=0s from 59865031) | type=ENCAMPMENT, desc=N/A, zip=10037, addr=126 EAST 131 STREET |
| 5 | `57325349` | same_type_desc_zip_addr_within_10min (gap=555s from 57323136) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=10472, addr=1106 BOYNTON AVENUE |
| 6 | `59700814` | same_type_desc_zip_addr_within_10min (gap=258s from 59699965) | type=NOISE - STREET/SIDEWALK, desc=LOUD TALKING, zip=10019, addr=525 WEST 56 STREET |
| 7 | `56548034` | same_type_desc_zip_addr_within_10min (gap=124s from 56556358) | type=ILLEGAL PARKING, desc=BLOCKED BIKE LANE, zip=11201, addr=355 ADAMS STREET |
| 8 | `59587114` | same_type_desc_zip_addr_within_10min (gap=555s from 59593291) | type=HEAT/HOT WATER, desc=ENTIRE BUILDING, zip=10467, addr=3133 ROCHAMBEAU AVENUE |
| 9 | `59599426` | same_type_desc_zip_addr_within_10min (gap=394s from 59596616) | type=NOISE - RESIDENTIAL, desc=LOUD TELEVISION, zip=10472, addr=1106 BOYNTON AVENUE |
| 10 | `56869665` | same_type_desc_zip_addr_within_10min (gap=63s from 56866512) | type=NOISE - RESIDENTIAL, desc=BANGING/POUNDING, zip=11385, addr=71-18 65 PLACE |
| 11 | `58979937` | same_type_desc_zip_addr_within_10min (gap=169s from 59449155) | type=SAFETY, desc=WINDOW GUARD BROKEN/MISSING, zip=10452, addr=935 SUMMIT AVENUE |
| 12 | `57192316` | same_type_desc_zip_addr_within_10min (gap=507s from 57191296) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11209, addr=103 BATTERY AVENUE |
| 13 | `56848482` | same_type_desc_zip_addr_within_10min (gap=0s from 56845121) | type=UNSANITARY CONDITION, desc=PESTS, zip=11368, addr=108-42 53 AVENUE |
| 14 | `58580742` | same_type_desc_zip_addr_within_10min (gap=173s from 58576908) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11420, addr=116-20 132 STREET |
| 15 | `57931436` | same_type_desc_zip_addr_within_10min (gap=0s from 57925565) | type=DOOR/WINDOW, desc=DOOR, zip=10128, addr=1600 3 AVENUE |
| 16 | `57345750` | same_type_desc_zip_addr_within_10min (gap=0s from 57338492) | type=PAINT/PLASTER, desc=CEILING, zip=10467, addr=3433 GATES PLACE |
| 17 | `59632851` | same_type_desc_zip_addr_within_10min (gap=128s from 59632852) | type=ILLEGAL PARKING, desc=BLOCKED CROSSWALK, zip=11354, addr=29 AVENUE |
| 18 | `59019888` | same_type_desc_zip_addr_within_10min (gap=21s from 59436348) | type=ELECTRIC, desc=POWER OUTAGE, zip=11415, addr=85-28 118 STREET |
| 19 | `59621455` | same_type_desc_zip_addr_within_10min (gap=175s from 59620366) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11224, addr=2832 WEST 23 STREET |
| 20 | `59737116` | same_type_desc_zip_addr_within_10min (gap=260s from 59741076) | type=NOISE - HELICOPTER, desc=OTHER, zip=11357, addr=160-21 13 AVENUE |
| 21 | `56510245` | same_type_desc_zip_addr_within_10min (gap=0s from 56508741) | type=UNSANITARY CONDITION, desc=PESTS, zip=10034, addr=1795 RIVERSIDE DRIVE |
| 22 | `58364592` | same_type_desc_zip_addr_within_10min (gap=3122s from 58371459) | type=ILLEGAL PARKING, desc=COMMERCIAL OVERNIGHT PARKING, zip=11365, addr=HORACE HARDING EXPRESSWAY |
| 23 | `58105776` | same_type_desc_zip_addr_within_10min (gap=14s from 58111164) | type=DRUG ACTIVITY, desc=USE OUTSIDE, zip=11432, addr=82-68 164 STREET |
| 24 | `58959505` | same_type_desc_zip_addr_within_10min (gap=249s from 58956427) | type=NOISE - RESIDENTIAL, desc=BANGING/POUNDING, zip=11224, addr=2832 WEST 23 STREET |
| 25 | `58104808` | same_type_desc_zip_addr_within_10min (gap=88s from 58108213) | type=SANITATION WORKER OR VEHICLE COMPLAINT, desc=SPILLED GARBAGE, zip=11412, addr=118-44 189 STREET |
| 26 | `58975922` | same_type_desc_zip_addr_within_10min (gap=79s from 58971097) | type=NOISE - RESIDENTIAL, desc=BANGING/POUNDING, zip=11226, addr=330 EAST 19 STREET |
| 27 | `56531670` | same_type_desc_zip_addr_within_10min (gap=622s from 56533823) | type=HEAT/HOT WATER, desc=ENTIRE BUILDING, zip=10467, addr=250 EAST GUN HILL ROAD |
| 28 | `57065625` | same_type_desc_zip_addr_within_10min (gap=178s from 57066409) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=10034, addr=109 POST AVENUE |
| 29 | `59123535` | same_type_desc_zip_addr_within_10min (gap=221s from 59125655) | type=NOISE - RESIDENTIAL, desc=LOUD TALKING, zip=11210, addr=1425 BROOKLYN AVENUE |
| 30 | `57467099` | same_type_desc_zip_addr_within_10min (gap=356s from 57461617) | type=NOISE - RESIDENTIAL, desc=LOUD TELEVISION, zip=11229, addr=2147 EAST 17 STREET |

## ZIP Not Matching Borough (total flagged: `22`, shown: `22`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `56525088` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=150 WEST  225 STREET |
| 2 | `56720752` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=11 JACOBUS PLACE |
| 3 | `56791903` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=1 JACOBUS PLACE |
| 4 | `56941032` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=PLUMBING, addr=1 ADRIAN AVENUE |
| 5 | `57427829` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Dead/Dying Tree, addr=67 ADRIAN AVENUE |
| 6 | `57988317` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=109 WEST  225 STREET |
| 7 | `58334359` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Water System, addr= |
| 8 | `58369001` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Noise - Street/Sidewalk, addr=164 WEST  225 STREET |
| 9 | `58473450` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Illegal Parking, addr=JACOBUS PLACE |
| 10 | `58503071` | zip_prefix_not_in_BRONX (('104',)) | borough=BRONX, zip=11370, type=Water System, addr=19-19 HAZEN STREET |
| 11 | `58699435` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Illegal Parking, addr=64 ADRIAN AVENUE |
| 12 | `59446938` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=Heat/Hot Water, addr=109 WEST  225 STREET |
| 13 | `58971430` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=109 WEST  225 STREET |
| 14 | `59119563` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=PAINT/PLASTER, addr=108 WEST  227 STREET |
| 15 | `59119637` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=WATER LEAK, addr=108 WEST  227 STREET |
| 16 | `59156868` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=135 WEST  225 STREET |
| 17 | `59246424` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=18 JACOBUS PLACE |
| 18 | `59552430` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=UNSANITARY CONDITION, addr=99 MARBLE HILL AVENUE |
| 19 | `59555210` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=ELEVATOR, addr=99 MARBLE HILL AVENUE |
| 20 | `59669546` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=70 MARBLE HILL AVENUE |
| 21 | `59871416` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=99 MARBLE HILL AVENUE |
| 22 | `59879024` | zip_prefix_not_in_MANHATTAN (('100', '101', '102')) | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=99 MARBLE HILL AVENUE |

## Rare Combinations: complaint_type / descriptor (<= 5x, not errors) (total flagged: `697`, shown: `30`)

| # | `unique_key` | Rule | Detail (PII masked) |
| ---: | --- | --- | --- |
| 1 | `57568171` | rare_combo_count<=5 (seen 1x) | type='Illegal Animal Sold', descriptor='Other', agency=DOHMH |
| 2 | `59737163` | rare_combo_count<=5 (seen 4x) | type='Smoking or Vaping', descriptor='Allowed in Smoke Free Area', agency=DOHMH |
| 3 | `58940717` | rare_combo_count<=5 (seen 4x) | type='Lot Condition', descriptor='Construction Debris', agency=DSNY |
| 4 | `58436088` | rare_combo_count<=5 (seen 5x) | type='Adopt-A-Basket', descriptor='Adopt-A-Basket', agency=DSNY |
| 5 | `59633840` | rare_combo_count<=5 (seen 5x) | type='Taxi Report', descriptor='Driver Report - Non Passenger', agency=TLC |
| 6 | `58746470` | rare_combo_count<=5 (seen 4x) | type='School Maintenance', descriptor='Plumbing Problem', agency=DOE |
| 7 | `57223814` | rare_combo_count<=5 (seen 3x) | type='Air Quality', descriptor='Air: Dust, Other (Use Comments) (AE5)', agency=DEP |
| 8 | `57844359` | rare_combo_count<=5 (seen 2x) | type='Dead Animal', descriptor='Deer', agency=DSNY |
| 9 | `57201007` | rare_combo_count<=5 (seen 2x) | type='General Construction/Plumbing', descriptor='Failure to Comply with Vacate Order', agency=DOB |
| 10 | `57762528` | rare_combo_count<=5 (seen 2x) | type='For Hire Vehicle Report', descriptor='Driver Report - Passenger', agency=TLC |
| 11 | `59038732` | rare_combo_count<=5 (seen 1x) | type='Consumer Complaint', descriptor='Hardware Store', agency=DCWP |
| 12 | `59001086` | rare_combo_count<=5 (seen 4x) | type='Industrial Waste', descriptor='Chemical Spill (IAC)', agency=DEP |
| 13 | `57852155` | rare_combo_count<=5 (seen 1x) | type='Water Quality', descriptor='Taste/Odor, Bitter/Metallic (QA3)', agency=DEP |
| 14 | `59159109` | rare_combo_count<=5 (seen 3x) | type='Traffic Signal Condition', descriptor='Speed Board Sign', agency=DOT |
| 15 | `58618925` | rare_combo_count<=5 (seen 1x) | type='Street Sign - Missing', descriptor='St Name - Over Intersection', agency=DOT |
| 16 | `59153312` | rare_combo_count<=5 (seen 5x) | type='Industrial Waste', descriptor='Grease In Sewer/Catch Basin (IDG)', agency=DEP |
| 17 | `58466089` | rare_combo_count<=5 (seen 2x) | type='For Hire Vehicle Complaint', descriptor='Driver Report - Non Passenger', agency=TLC |
| 18 | `58363385` | rare_combo_count<=5 (seen 1x) | type='Water Conservation', descriptor='Wasting Faucets,Sinks,Flushometer,Urinal,Etc. - Other (CWO)', agency=DEP |
| 19 | `57617806` | rare_combo_count<=5 (seen 3x) | type='Street Light Condition', descriptor='Street Light Lamp Dim', agency=DOT |
| 20 | `57194788` | rare_combo_count<=5 (seen 2x) | type='For Hire Vehicle Report', descriptor='Driver Report - Passenger', agency=TLC |
| 21 | `59441903` | rare_combo_count<=5 (seen 2x) | type='Safety', descriptor='Smoke Detector', agency=HPD |
| 22 | `58917351` | rare_combo_count<=5 (seen 5x) | type='Damaged Tree', descriptor='Tree Trunk Split', agency=DPR |
| 23 | `56930261` | rare_combo_count<=5 (seen 5x) | type='Water System', descriptor='Other Water Problem (Use Comments) (WZZ)', agency=DEP |
| 24 | `56713320` | rare_combo_count<=5 (seen 2x) | type='Consumer Complaint', descriptor='Laundry', agency=DCWP |
| 25 | `57007068` | rare_combo_count<=5 (seen 5x) | type='Street Condition', descriptor='Crash Cushion Defect', agency=DOT |
| 26 | `57347309` | rare_combo_count<=5 (seen 5x) | type='Maintenance or Facility', descriptor='Broken Glass', agency=DPR |
| 27 | `59495075` | rare_combo_count<=5 (seen 5x) | type='Consumer Complaint', descriptor='Dry Cleaner', agency=DCWP |
| 28 | `57314966` | rare_combo_count<=5 (seen 4x) | type='Hazardous Materials', descriptor='Oil Spill On Street, Large (HQL)', agency=DEP |
| 29 | `59876115` | rare_combo_count<=5 (seen 4x) | type='Smoking or Vaping', descriptor='Allowed in Smoke Free Area', agency=DOHMH |
| 30 | `58600801` | rare_combo_count<=5 (seen 4x) | type='Street Light Condition', descriptor='Lamppost Damaged', agency=DOT |

