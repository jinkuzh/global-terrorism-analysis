from pathlib import Path
import argparse
import pandas as pd

# Define the source fields required by the existing Neo4j graph model.
COLUMNS = [
    'eventid', 'iyear', 'imonth', 'iday', 'country', 'country_txt',
    'region', 'region_txt', 'provstate', 'city', 'latitude', 'longitude',
    'gname', 'attacktype1', 'attacktype1_txt', 'targtype1', 'targtype1_txt',
    'weaptype1', 'weaptype1_txt', 'extended', 'success', 'suicide',
    'nkill', 'nwound', 'nkillter', 'property', 'claimed', 'doubtterr'
]


def require(condition, message):
    """Stop the pipeline if a required data quality check fails."""
    if not condition:
        raise ValueError(message)


def clean_gtd(raw_file, output_file, report_file):
    # 1. Load the source data and create a separate working dataset.
    raw = pd.read_csv(raw_file, encoding='ISO-8859-1', low_memory=False)
    validation = []

    def record_pass(check, criteria):
        validation.append((check, criteria, 'PASS'))

    missing = set(COLUMNS) - set(raw.columns)
    require(not missing, f'Missing required source columns: {sorted(missing)}')
    record_pass('Required source columns', f'All {len(COLUMNS)} required source columns exist.')
    df = raw[COLUMNS].copy()
    rows = len(df)
    require(rows > 0, 'The source dataset is empty.')
    record_pass('Non-empty source dataset', 'Source dataset contains at least one incident.')
    require(df['eventid'].notna().all() and df['eventid'].is_unique,
            'Event IDs must be unique and non-null.')
    record_pass('Primary key integrity', 'Event IDs are non-null and unique in the source.')
    audit = [('Source incidents', rows), ('Source columns', len(raw.columns)),
             ('Selected source columns', len(COLUMNS))]

    # 2. Standardize surrounding whitespace without changing names or spelling.
    text_cols = ['country_txt', 'region_txt', 'provstate', 'city', 'gname',
                 'attacktype1_txt', 'targtype1_txt', 'weaptype1_txt']
    for col in text_cols:
        original = df[col].astype('string')
        stripped = original.str.strip()
        audit.append((f'{col}: whitespace changes', int(original.ne(stripped).sum())))
        df[col] = stripped.replace('', pd.NA)

    # 3. Verify one-to-one mappings and preserve original historical geography.
    for code, label in [('country', 'country_txt'), ('region', 'region_txt'),
                        ('attacktype1', 'attacktype1_txt'), ('targtype1', 'targtype1_txt'),
                        ('weaptype1', 'weaptype1_txt')]:
        require(df[[code, label]].notna().all().all(), f'Missing {code} or {label}.')
        require(df.groupby(code)[label].nunique().le(1).all(), f'Conflicting {code} mapping.')
        require(df.groupby(label)[code].nunique().le(1).all(), f'Conflicting {label} mapping.')
        audit.append((f'Unique {label} values', df[label].nunique()))
        mapping_names = {'country': 'Country', 'region': 'Region', 'attacktype1': 'Primary attack type',
                         'targtype1': 'Primary target type', 'weaptype1': 'Primary weapon type'}
        record_pass(f'{mapping_names[code]} code-label mapping',
                    f'{code} and {label} are non-null and map one-to-one.')
    require(df.groupby('country')['region'].nunique().le(1).all(),
            'A country maps to multiple regions.')
    audit.append(('Country-to-region mapping conflicts', 0))
    record_pass('Country-to-region mapping', 'Each country code maps to only one region code.')

    # 4. Convert unknown date components to null and construct complete dates only.
    for col in ['imonth', 'iday']:
        audit.append((f'{col}: unknown zero values', int(df[col].eq(0).sum())))
        df[col] = df[col].replace(0, pd.NA).astype('Int64')
    require(df['iyear'].notna().all(), 'Missing incident year.')
    complete = df[['iyear', 'imonth', 'iday']].notna().all(axis=1)
    dates = pd.Series(pd.NaT, index=df.index, dtype='datetime64[ns]')
    dates.loc[complete] = pd.to_datetime(
        df.loc[complete, ['iyear', 'imonth', 'iday']].rename(
            columns={'iyear': 'year', 'imonth': 'month', 'iday': 'day'}).astype('int64'),
        errors='coerce')
    require(dates[complete].notna().all(), 'Invalid complete calendar dates detected.')
    record_pass('Date validity', 'Incident year is present; all complete dates are valid calendar dates.')
    df['event_date'] = dates.dt.strftime('%Y-%m-%d')
    audit.append(('Complete event dates', int(dates.notna().sum())))

    # 5. Keep incidents with missing coordinates; nullify unusable coordinate pairs.
    missing_coords = df[['latitude', 'longitude']].isna().any(axis=1)
    valid_coords = df['latitude'].between(-90, 90) & df['longitude'].between(-180, 180)
    audit.append(('Missing coordinate pairs', int(missing_coords.sum())))
    audit.append(('Out-of-range coordinate pairs with both values present',
                  int((~missing_coords & ~valid_coords).sum())))
    df.loc[~valid_coords, ['latitude', 'longitude']] = float('nan')
    audit.append(('Valid coordinate pairs', int(valid_coords.sum())))

    # 6. Use one unknown city per country; retain the original province information.
    unknown_city = df['city'].isna() | df['city'].str.casefold().eq('unknown').fillna(False)
    df.loc[unknown_city, 'city'] = 'Unknown'
    df['city_provstate'] = df['provstate'].fillna('Unknown')
    df.loc[unknown_city, 'city_provstate'] = 'Unknown'
    for col in ['country_txt', 'city_provstate', 'city']:
        require(not df[col].str.contains('|', regex=False).any(), f'City key delimiter in {col}.')
    df['city_key'] = df['country_txt'] + '|' + df['city_provstate'] + '|' + df['city']
    require(df.groupby('city_key')['country'].nunique().le(1).all(), 'City key collision.')
    record_pass('City key integrity', 'City key components contain no reserved delimiter; each key maps to one country.')
    audit.append(('Incidents assigned to an unknown city', int(unknown_city.sum())))
    audit.append(('Distinct city keys', df['city_key'].nunique()))

    # 7. Preserve unknown group labels; the loader must omit their group relationship.
    df['gname'] = df['gname'].fillna('Unknown')
    df.loc[df['gname'].str.casefold().eq('unknown'), 'gname'] = 'Unknown'
    named_group = df['gname'].ne('Unknown')
    audit.append(('Incidents with an unknown group', int((~named_group).sum())))
    audit.append(('Incidents with a named group', int(named_group.sum())))
    audit.append(('Distinct named groups', df.loc[named_group, 'gname'].nunique()))

    # 8. Handle documented unknown codes and preserve missing casualty values.
    for col in ['property', 'claimed', 'doubtterr']:
        audit.append((f'{col}: unknown codes converted to null', int(df[col].eq(-9).sum())))
        df[col] = df[col].replace(-9, pd.NA).astype('Int64')
        require(df[col].dropna().isin([0, 1]).all(), f'Unexpected value in {col}.')
    record_pass('Special value handling', 'Property, claimed and doubtterr contain only 0, 1 or null after cleansing.')
    for col in ['extended', 'success', 'suicide']:
        require(df[col].notna().all() and df[col].isin([0, 1]).all(), f'Invalid binary field: {col}.')
    record_pass('Binary field validity', 'Extended, success and suicide contain only 0 or 1, with no nulls.')
    for col in ['nkill', 'nwound', 'nkillter']:
        require(df[col].dropna().ge(0).all(), f'Negative casualty value in {col}.')
        audit.append((f'{col}: missing values retained', int(df[col].isna().sum())))
        audit.append((f'{col}: non-integer values retained for review',
                      int(df[col].dropna().mod(1).ne(0).sum())))

    record_pass('Casualty value range', 'All non-null casualty values are non-negative.')

    # 9. Create the short weapon name while preserving the original source label.
    df['weapon_name'] = df['weaptype1_txt'].where(
        ~df['weaptype1_txt'].str.startswith('Vehicle ('), 'Vehicle')
    require(df.groupby('weapon_name')['weaptype1'].nunique().le(1).all(),
            'Weapon name normalization created a code collision.')

    record_pass('Weapon name normalization', 'Each derived weapon name maps to only one weapon code.')

    # 10. Validate row preservation and key invariants before exporting.
    require(len(df) == rows and df['eventid'].equals(raw['eventid']), 'Incident IDs or rows changed.')
    record_pass('Incident record retention', 'Output row count and ordered Event IDs exactly match the source.')
    require(df['country'].equals(raw['country']), 'Country codes changed.')
    require(df['region'].equals(raw['region']), 'Region codes changed.')
    record_pass('Geographical code preservation', 'Country and region code values are unchanged from the source.')
    for col in ['nkill', 'nwound', 'nkillter']:
        require(df[col].equals(raw[col]), f'Casualty data changed: {col}.')
    record_pass('Casualty data preservation', 'Casualty columns exactly match the source, including nulls and non-integer values.')
    require(df[['latitude', 'longitude']].notna().all(axis=1).equals(valid_coords),
            'Coordinate cleaning validation failed.')
    record_pass('Coordinate pair validity', 'Rows with complete coordinates after cleansing match the source rows with both coordinates within valid ranges.')
    audit.append(('Output incidents', len(df)))
    audit.append(('Output columns', len(df.columns)))
    audit.append(('Duplicate event IDs', int(df['eventid'].duplicated().sum())))

    # 11. Export the clean data and verify that the CSV can be read back.
    output_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False, encoding='utf-8')
    exported = pd.read_csv(output_file, usecols=['eventid'], encoding='utf-8')
    require(exported['eventid'].equals(df['eventid']), 'CSV round-trip ID check failed.')
    audit.append(('CSV round-trip ID validation', 'PASS'))
    record_pass('CSV round-trip validation', 'Event IDs read back from the exported CSV exactly match the cleansed dataset.')

    # 12. Record measured results and decisions for the project documentation.
    lines = ['# GTD Data Cleansing Report', '',
             '## Results', '', '| Check | Result |', '| --- | --- |']
    lines += [f'| {name} | {value} |' for name, value in audit]
    lines += ['', '## Data Cleansing Methodology and Implementation', '',
              'The data cleansing process was designed based on the initial data profiling results, analytical requirements, and the proposed Neo4j database structure. Python and Pandas were used to automate data selection, standardization, missing value handling, and validation while preserving the integrity of the original dataset.', '',
              f'- **Data Selection:** Selected {len(COLUMNS)} relevant columns from the original {len(raw.columns)} columns based on the proposed database design and dashboard requirements. All {rows:,} incident records were retained.',
              '- **Text Standardization:** Removed unnecessary leading and trailing whitespace to improve consistency and prevent duplicate entities during database ingestion.',
              f'- **Geographical Data Validation:** Verified the consistency of country and region mappings. Retained all {df["country_txt"].nunique()} geographical classifications, including historical countries and territories, to preserve historical accuracy.',
              '- **Missing City Handling:** Standardized missing and unknown city values using a country-specific identifier to maintain geographical relationships without excluding incident records. Retained the original province field and derived city_provstate and city_key for graph ingestion.',
              '- **Date Transformation:** Converted unknown month and day values into null values and generated a standardized event date for records with complete and valid date information.',
              '- **Coordinate Validation:** Validated latitude and longitude ranges and converted incomplete or out-of-range coordinate pairs to null while retaining the associated incident records. Range checks do not establish location accuracy.',
              '- **Group Identification:** Retained incidents with unidentified groups but standardized their labels to Unknown so the Neo4j loader can omit corresponding Group nodes and relationships.',
              '- **Categorical Data Standardization:** Preserved primary attack, target, and weapon classifications. Derived a shorter weapon label for graph representation while retaining the original description.',
              '- **Special Value Handling:** Converted documented unknown-value codes (-9) in property, claimed, and doubtterr into null values to distinguish missing information from valid categorical values.',
              '- **Numerical Data Integrity:** Preserved original casualty values and missing information without introducing artificial estimates, zero replacements, or rounding. Unusual numerical values were retained for further review.',
              '- **Historical Data Preservation:** Maintained the original historical coverage of the dataset without generating artificial records for missing periods, including 1993.',
              '- **Data Integrity Verification:** Performed automated validation to confirm record retention, event ID uniqueness, geographical consistency, and successful CSV export. All automated cleansing checks passed.',
              '', '## Automated Data Cleansing Validation', '',
              'The following checks are recorded after their corresponding automated assertions succeed. These tests verify compliance with the defined cleansing rules; they do not establish factual accuracy or successful Neo4j ingestion.', '',
              '| Validation Check | Passing Criteria | Result |',
              '| --- | --- | --- |']
    lines += [f'| {check} | {criteria} | {result} |' for check, criteria, result in validation]
    lines += ['', f'**Validation summary: {len(validation)} of {len(validation)} checks passed.**', '',
              'If a mandatory assertion fails, execution stops with an error before a new success report is written. This report describes a successful run only.',
              '', '## Remaining checks', '',
              '- Review unusual casualty values against source documentation; no external factual verification was performed.',
              '- Verify the graph load, relationship counts and dashboard map matching after ingestion.',
              '', '**Automated cleansing checks: PASS**', '']
    report_file.write_text('\n'.join(lines), encoding='utf-8')
    print('\n--- GTD Data Cleansing Results ---')
    for name, value in audit:
        print(f'{name}: {value}')
    print(f'\nClean CSV: {output_file}')
    print(f'Cleansing report: {report_file}')
    print('Automated cleansing checks: PASS')


if __name__ == '__main__':
    project = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description='Clean and validate the GTD dataset.')
    parser.add_argument('--input', type=Path, default=project / 'data/raw/globalterrorismdb_0718dist.csv')
    parser.add_argument('--output', type=Path, default=project / 'data/clean/gtd_cleaned.csv')
    parser.add_argument('--report', type=Path, default=project / 'docs/cleansing_report.md')
    args = parser.parse_args()
    require(args.input.resolve() != args.output.resolve(), 'Output must not overwrite the raw CSV.')
    clean_gtd(args.input, args.output, args.report)
