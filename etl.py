import os
import glob
import psycopg2
import pandas as pd
from sql_queries import *


def process_song_file(cur, filepath):
    
    """
    Summary: This function reads a song JSON file and inserts records into the song and artist tables.
    
    Detail: Extracts song data (song_id, title, artist_id, year, duration) and artist data (artist_id, artist_name,
    artist_location, artists_latitude, artist_longitude) and inserts them into their respective dimension tables.
    
    Args: 
        cur: psycopg2 cursor object used to execute SQL queries
        filepath (str): Path to JSON file containing song and artist data
    
    Returns: NONE
    
    """
    # open song file
    df = pd.read_json(filepath, lines = True)

    # insert song record
    song_data = df[['song_id', 'title', 'artist_id', 'year', 'duration']].values[0].tolist()
    cur.execute(song_table_insert, song_data)
    
    # insert artist record
    artist_data = df[['artist_id', 'artist_name', 'artist_location', 'artist_latitude', 'artist_longitude']].values[0].tolist()
    cur.execute(artist_table_insert, artist_data)


def process_log_file(cur, filepath):
    
    """
    Summary: This function reads a JSON file and inserts records in the time, users, and songplay tables.
    
    Detail: Filters events by the NextSong action, converts timestamp to datetime, derives time fields (hour, day, week, month, year
    weekday), looks up song_id and artist_id from songs and artists tables, insert song and artist info into the songplay table
    
    Args: 
        cur: psycopg2 cursor object used to execute SQL queries
        filepath (str): Path to JSON file containing user activity log data
        
    Returns: NONE
    """
    # open log file
    df = pd.read_json(filepath, lines = True)

    # filter by NextSong action
    df = df[df['page'] == 'NextSong']

    # convert timestamp column to datetime
    t = pd.to_datetime(df['ts'], unit = 'ms')
    
    # insert time data records
    time_data = (t, t.dt.hour, t.dt.day, t.dt.week, t.dt.month, t.dt.year, t.dt.weekday)
    column_labels = ('timestamp','hour', 'day', 'week', 'month', 'year', 'weekday')
    time_df = pd.DataFrame(dict(zip(column_labels, time_data)))

    for i, row in time_df.iterrows():
        cur.execute(time_table_insert, list(row))

    # load user table
    user_df = df[['userId', 'firstName', 'lastName', 'gender', 'level']]

    # insert user records
    for i, row in user_df.iterrows():
        cur.execute(user_table_insert, row)

    # insert songplay records
    for index, row in df.iterrows():
        
        # get songid and artistid from song and artist tables
        cur.execute(song_select, (row.song, row.artist, row.length))
        results = cur.fetchone()
        
        if results:
            songid, artistid = results
        else:
            songid, artistid = None, None

        # insert songplay record
        songplay_data = (pd.to_datetime(row.ts, unit = 'ms'), row.userId, row.level, songid, artistid, row.sessionId, row.location, row.userAgent)
        cur.execute(songplay_table_insert, songplay_data)


def process_data(cur, conn, filepath, func):
    
    """
    Summary: Walks a given directory to find all JSON files, count files found, and process them using a given function 
    
    Detail: Loops through to search the given filepath for all JSON files, appends them to the given array. Then, iterates over each file
    applying the provided ETL function. Commits the transaction to the database after each file is processed and prints progress to the
    console.
    
    Args: 
        cur: psycopg2 cursor object used to execute SQL queries
        conn: psycopg2 connection object used to commit transactions.
        filepath (str): Path to root directory to search JSON objects
        func (callable): ETL function to apply to each file. Expected signature: func(cur, filepath)
        
    Returns: NONE
    """
    # get all files matching extension from directory
    all_files = []
    for root, dirs, files in os.walk(filepath):
        files = glob.glob(os.path.join(root,'*.json'))
        for f in files :
            all_files.append(os.path.abspath(f))

    # get total number of files found
    num_files = len(all_files)
    print('{} files found in {}'.format(num_files, filepath))

    # iterate over files and process
    for i, datafile in enumerate(all_files, 1):
        func(cur, datafile)
        conn.commit()
        print('{}/{} files processed.'.format(i, num_files))


def main():
    conn = psycopg2.connect("host=127.0.0.1 dbname=sparkifydb user=student password=student")
    cur = conn.cursor()

    process_data(cur, conn, filepath='data/song_data', func=process_song_file)
    process_data(cur, conn, filepath='data/log_data', func=process_log_file)

    conn.close()


if __name__ == "__main__":
    main()