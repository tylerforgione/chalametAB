import pandas
import pandas as pd
from pybaseball import statcast
from datetime import datetime, timedelta, date
import warnings
from tqdm import tqdm

opening_day = '2017-04-02'
td = str(date.today())

warnings.filterwarnings('ignore',
                        message="errors='ignore' is deprecated",
                        category=FutureWarning)


def get_data(start_date, end_date):
    """
    Query baseball savant database between start_date and end_date.
    Returns a pandas dataframe
    """
    data = statcast(start_date, end_date)
    df = pd.DataFrame(data)
    return df


def get_from_csv(filepath):
    df = pd.read_csv(filepath)
    return df


def download_all_years(begin=2008, end=2025):
    """
    Download data for each year from 2017 to 2025 and save to separate CSV files
    """
    years = list(range(begin, end))  # 2017 to 2025 inclusive

    for year in tqdm(years, desc="Downloading yearly data"):
        try:
            # Define date range for the year
            if year == 2017:
                start_date = '2017-04-02'  # Opening day 2017
            else:
                start_date = f'{year}-03-01'  # Start early to catch spring training/opening day

            if year == 2025:
                end_date = str(date.today())  # Current date for 2025
            else:
                end_date = f'{year}-11-30'  # End of season

            print(f"\nDownloading {year} data ({start_date} to {end_date})...")

            # Get the data
            df = get_data(start_date, end_date)

            # Save to CSV
            filename = f'baseball_savant_{year}.csv'
            df.to_csv(filename, index=False)

            print(f"Saved {len(df)} records to {filename}")

        except Exception as e:
            print(f"Error downloading {year} data: {e}")
            continue


# Uncomment the line below to download all years
# download_all_years()

def all_strikeouts(df):
    df_modified = df.copy()

    ab_groups = df_modified.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])

    modified_count = 0
    for name, group in tqdm(ab_groups, desc="Processing at-bats for strikeouts"):
        if len(group) == 3:
            group_sorted = group.sort_values('pitch_number')
            last_pitch_events = group_sorted.iloc[-1]['events']

            if last_pitch_events == 'strikeout':
                ab_indices = group.index
                df_modified.loc[ab_indices, 'events'] = 'strikeout'
                modified_count += 1

    print(f"Modified {modified_count} three-pitch strikeout at-bats")
    return df_modified


def filter(df):
    """
    Filters the dataframe for specific ABs.
    Specifically: LHP strikes out RHB
    """
    filtered_df = df[
        (df['p_throws'] == 'L') &
        (df['stand'] == 'R') &
        (df['events'] == 'strikeout')
        ]

    return filtered_df


def find_sequence(df, pitch_sequence=['SL', 'KC', 'FF']):
    """
    Finds a specific pitch sequence (eg: slider, curverball, fastball)
    returns matching ABs else returns the dataframe
    """
    groups = df.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])
    matching_abs = []

    for name, group in tqdm(groups, desc="Searching for pitch sequences"):
        group_sorted = group.sort_values('pitch_number')

        if len(group_sorted) == 3:
            pitches = group_sorted['pitch_type'].tolist()

            if pitches == pitch_sequence:
                descriptions = group_sorted['description'].tolist()

                if (descriptions[0] == 'called_strike' or
                        descriptions[1] == 'swinging_strike' or
                        descriptions[2] == 'called_strike'):
                    matching_abs.append(group_sorted)

    if matching_abs:
        results = pd.concat(matching_abs, ignore_index=True)
        print(f"Found {len(matching_abs)} matching at-bats")
        return results
    else:
        print('No matches found')
        return pd.DataFrame()


def grade_sequence(df):
    grades = []
    groups = df.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])

    for name, group in tqdm(groups, desc="Grading sequences"):
        grade = 0
        group_sorted = group.sort_values('pitch_number')

        zone = group_sorted['zone'].tolist()
        if zone[0] == 3.0 or zone[0] == 6.0 or zone[0] == 9.0:
            grade += 1

        description = group_sorted['description'].tolist()
        if description[1] == 'swinging_strike' and (zone[1] == 13.0 or zone[1] == 14.0):
            grade += 1

        velo = group_sorted['release_speed'].tolist()
        if velo[2] >= 97.0:
            grade += 1

        if zone[2] == 1.0 or zone[2] == 4.0 or zone[2] == 7.0:
            grade += 1
            if zone[2] == 1.0 or zone[2] == 7.0:
                grade += 1

        grades.append(grade)

    return grades

# download_all_years(2008, 2017)
# data = get_data('2025-03-01', '2025-09-08')
# data.to_csv('baseball_savant_2025.csv', index=False)

print("Loading data from CSV...")
df = pandas.read_csv('baseball_savant_2025.csv')

print("Processing strikeouts...")
df_modified = all_strikeouts(df)

print("Filtering data...")
filtered_df = filter(df_modified)
print(f"Filtered to {len(filtered_df)} pitches")

print("Finding sequences...")
result = find_sequence(filtered_df, ['SL', 'KC', 'FF'])

if not result.empty:
    print("Matching at-bats:")
    print(result[['game_pk', 'at_bat_number']])
    print(result[['batter', 'pitcher', 'player_name']])

    print("Grading sequences...")
    grades = grade_sequence(result)
    print("Grades:", grades)
else:
    print("No sequences found to grade")