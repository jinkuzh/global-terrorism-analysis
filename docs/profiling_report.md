# GTD Profiling Report

## 1. Overview

- Rows: 181,691
- Columns: 135
- Years: 1970 to 2017
- Duplicate eventid: 0
- Fully duplicated rows: 0

## 2. Missing values

- Columns more than 90% empty: 62
- Columns more than 50% empty: 77
- Columns with no missing values: 32

## 3. Key fields

| Field | Type | Missing | -9/-99 codes | Distinct |
| --- | --- | --- | --- | --- |
| eventid | int64 | 0.0% | 0 | 181,691 |
| iyear | int64 | 0.0% | 0 | 47 |
| imonth | int64 | 0.0% | 0 | 13 |
| iday | int64 | 0.0% | 0 | 32 |
| extended | int64 | 0.0% | 0 | 2 |
| country_txt | str | 0.0% | 0 | 205 |
| region_txt | str | 0.0% | 0 | 12 |
| provstate | str | 0.2% | 0 | 2,854 |
| city | str | 0.2% | 0 | 36,673 |
| latitude | float64 | 2.5% | 1 | 48,322 |
| longitude | float64 | 2.5% | 0 | 48,039 |
| attacktype1_txt | str | 0.0% | 0 | 9 |
| targtype1_txt | str | 0.0% | 0 | 22 |
| weaptype1_txt | str | 0.0% | 0 | 12 |
| gname | str | 0.0% | 0 | 3,537 |
| success | int64 | 0.0% | 0 | 2 |
| suicide | int64 | 0.0% | 0 | 2 |
| nkill | float64 | 5.7% | 0 | 205 |
| nkillter | float64 | 36.9% | 0 | 96 |
| nwound | float64 | 9.0% | 0 | 238 |
| property | int64 | 0.0% | 21,386 | 3 |
| claimed | float64 | 36.4% | 1,474 | 3 |
| doubtterr | float64 | 0.0% | 13,784 | 3 |

## 4. Date quality

- imonth = 0 (unknown month): 20
- iday = 0 (unknown day): 891
- Years with no records: [1993]

## 5. Casualty fields

| Field | count | mean | std | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nkill | 171378.0 | 2.4 | 11.55 | 0.0 | 0.0 | 0.0 | 2.0 | 1570.0 |
| nwound | 165380.0 | 3.17 | 35.95 | 0.0 | 0.0 | 0.0 | 2.0 | 8191.0 |
| nkillter | 114733.0 | 0.51 | 4.2 | 0.0 | 0.0 | 0.0 | 0.0 | 500.0 |

## 6. Category distributions

### region_txt

| region_txt | Incidents | Share |
| --- | --- | --- |
| Middle East & North Africa | 50474 | 27.8 |
| South Asia | 44974 | 24.8 |
| South America | 18978 | 10.4 |
| Sub-Saharan Africa | 17550 | 9.7 |
| Western Europe | 16639 | 9.2 |
| Southeast Asia | 12485 | 6.9 |
| Central America & Caribbean | 10344 | 5.7 |
| Eastern Europe | 5144 | 2.8 |
| North America | 3456 | 1.9 |
| East Asia | 802 | 0.4 |
| Central Asia | 563 | 0.3 |
| Australasia & Oceania | 282 | 0.2 |

### attacktype1_txt

| attacktype1_txt | Incidents | Share |
| --- | --- | --- |
| Bombing/Explosion | 88255 | 48.6 |
| Armed Assault | 42669 | 23.5 |
| Assassination | 19312 | 10.6 |
| Hostage Taking (Kidnapping) | 11158 | 6.1 |
| Facility/Infrastructure Attack | 10356 | 5.7 |
| Unknown | 7276 | 4.0 |
| Unarmed Assault | 1015 | 0.6 |
| Hostage Taking (Barricade Incident) | 991 | 0.5 |
| Hijacking | 659 | 0.4 |

### targtype1_txt

| targtype1_txt | Incidents | Share |
| --- | --- | --- |
| Private Citizens & Property | 43511 | 23.9 |
| Military | 27984 | 15.4 |
| Police | 24506 | 13.5 |
| Government (General) | 21283 | 11.7 |
| Business | 20669 | 11.4 |
| Transportation | 6799 | 3.7 |
| Utilities | 6023 | 3.3 |
| Unknown | 5898 | 3.2 |
| Religious Figures/Institutions | 4440 | 2.4 |
| Educational Institution | 4322 | 2.4 |
| Government (Diplomatic) | 3573 | 2.0 |
| Terrorists/Non-State Militia | 3039 | 1.7 |

### weaptype1_txt

| weaptype1_txt | Incidents | Share |
| --- | --- | --- |
| Explosives | 92426 | 50.9 |
| Firearms | 58524 | 32.2 |
| Unknown | 15157 | 8.3 |
| Incendiary | 11135 | 6.1 |
| Melee | 3655 | 2.0 |
| Chemical | 321 | 0.2 |
| Sabotage Equipment | 141 | 0.1 |
| Vehicle (not to include vehicle-borne explosives, i.e., car or truck bombs) | 136 | 0.1 |
| Other | 114 | 0.1 |
| Biological | 35 | 0.0 |
| Fake Weapons | 33 | 0.0 |
| Radiological | 14 | 0.0 |

## 7. Perpetrator groups

- Incidents with gname = 'Unknown': 45.6%
- Distinct named groups: 3,536

| Group | Incidents |
| --- | --- |
| Taliban | 7478 |
| Islamic State of Iraq and the Levant (ISIL) | 5613 |
| Shining Path (SL) | 4555 |
| Farabundo Marti National Liberation Front (FMLN) | 3351 |
| Al-Shabaab | 3288 |
| New People's Army (NPA) | 2772 |
| Irish Republican Army (IRA) | 2671 |
| Revolutionary Armed Forces of Colombia (FARC) | 2487 |
| Boko Haram | 2418 |
| Kurdistan Workers' Party (PKK) | 2310 |

## 8. Incidents by year

| iyear | Incidents | Fatalities |
| --- | --- | --- |
| 1970 | 651 | 174 |
| 1971 | 471 | 173 |
| 1972 | 568 | 566 |
| 1973 | 473 | 370 |
| 1974 | 581 | 539 |
| 1975 | 740 | 617 |
| 1976 | 923 | 674 |
| 1977 | 1319 | 456 |
| 1978 | 1526 | 1459 |
| 1979 | 2662 | 2100 |
| 1980 | 2662 | 4400 |
| 1981 | 2586 | 4851 |
| 1982 | 2544 | 5136 |
| 1983 | 2870 | 9444 |
| 1984 | 3495 | 10450 |
| 1985 | 2915 | 7094 |
| 1986 | 2860 | 4976 |
| 1987 | 3183 | 6482 |
| 1988 | 3721 | 7208 |
| 1989 | 4324 | 8152 |
| 1990 | 3887 | 7148 |
| 1991 | 4683 | 8429 |
| 1992 | 5071 | 9742 |
| 1994 | 3456 | 7690 |
| 1995 | 3081 | 6103 |
| 1996 | 3058 | 6966 |
| 1997 | 3197 | 10924 |
| 1998 | 934 | 4688 |
| 1999 | 1395 | 3393 |
| 2000 | 1814 | 4403 |
| 2001 | 1906 | 7729 |
| 2002 | 1333 | 4805 |
| 2003 | 1278 | 3317 |
| 2004 | 1166 | 5743 |
| 2005 | 2017 | 6331 |
| 2006 | 2758 | 9380 |
| 2007 | 3242 | 12824 |
| 2008 | 4805 | 9157 |
| 2009 | 4721 | 9273 |
| 2010 | 4826 | 7827 |
| 2011 | 5076 | 8246 |
| 2012 | 8522 | 15497 |
| 2013 | 12036 | 22273 |
| 2014 | 16903 | 44490 |
| 2015 | 14965 | 38853 |
| 2016 | 13587 | 34871 |
| 2017 | 10900 | 26445 |

## 9. Coordinates

- Missing latitude/longitude: 4,556
- Out-of-range coordinates: 2
