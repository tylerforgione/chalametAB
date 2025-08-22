import pandas
import pandas as pd
from pybaseball import statcast
from datetime import datetime, timedelta, date
import warnings

opening_day = '2025-03-27'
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

# df = get_data(opening_day, td)
# df.to_csv('baseball_savant_data.csv')

def all_strikeouts(df):
    df_modified = df.copy()

    ab_groups = df_modified.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])

    for name, group in ab_groups:
        if len(group) == 3:
            group_sorted = group.sort_values('pitch_number')
            last_pitch_events = group_sorted.iloc[-1]['events']

            if last_pitch_events == 'strikeout':
                ab_indices = group.index
                df_modified.loc[ab_indices, 'events'] = 'strikeout'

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
    Finds a specific pitch sequence (slider, curverball, fastball)
    returns matching ABs else returns the dataframe
    """
    groups = df.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])
    matching_abs = []

    for name, group in groups:
        group_sorted = group.sort_values('pitch_number')

        if len(group_sorted) == 3:
            pitches = group_sorted['pitch_type'].tolist()

            if pitches == pitch_sequence:
                descriptions = group_sorted['description'].tolist()
                events = group_sorted['events'].tolist()

                if (descriptions[0] == 'called_strike' or
                    descriptions[1] == 'swinging_strike' or
                    descriptions[2] == 'called_strike'):

                    matching_abs.append(group_sorted)

    if matching_abs:
        results = pd.concat(matching_abs, ignore_index=True)
        return results
    else:
        print('No matches found')
        return pd.DataFrame()

def grade_sequence(df):
    grades = []
    groups = df.groupby(['game_date', 'pitcher', 'batter', 'at_bat_number'])
    for name, group in groups:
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

df = pandas.read_csv('baseball_savant_data.csv')
df_modified = all_strikeouts(df)
filtered_df = filter(df_modified)
result = find_sequence(filtered_df, ['SL', 'KC', 'FF'])
if not result.empty:
    print(result[['game_pk', 'at_bat_number']])

print(grade_sequence(result))