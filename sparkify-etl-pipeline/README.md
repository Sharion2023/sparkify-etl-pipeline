# Sparkify ETL Pipeline

A PostgreSQL-backed ETL pipeline built for a fictional music streaming startup, **Sparkify**. The pipeline ingests raw JSON data — song metadata and user activity logs — and loads it into a star schema optimized for song play analysis.

Built as part of the [Udacity Data Engineering Nanodegree](https://www.udacity.com/course/data-engineer-nanodegree--nd027).

---

## Purpose

Sparkify's analytics team wants to understand what songs users are listening to. Raw data lives in JSON files partitioned across nested directories and is not queryable as-is. This pipeline transforms that data into a relational model that supports flexible, fast analytical queries.

---

## Schema Design

A **star schema** was chosen for its simplicity and query performance for aggregation-heavy analytical workloads.

### Fact Table
| Table | Description |
|---|---|
| `songplays` | Records of songs played (NextSong events only) |

### Dimension Tables
| Table | Description |
|---|---|
| `users` | Registered users and their subscription level |
| `songs` | Song metadata from the Million Song Dataset |
| `artists` | Artist metadata including location coordinates |
| `time` | Timestamps decomposed into hour, day, week, month, year, weekday |

**ERD:**
```
songplays (fact)
 ├── user_id    → users.user_id
 ├── song_id    → songs.song_id
 ├── artist_id  → artists.artist_id
 └── start_time → time.start_time
```

---

## Project Files

```
sparkify-etl-pipeline/
│
├── data/
│   ├── song_data/          # Million Song Dataset subset (JSON, nested A/B/C dirs)
│   └── log_data/           # User activity logs by date (JSON)
│
├── sql_queries.py          # All DDL and DML: CREATE, DROP, INSERT, SELECT
├── create_tables.py        # Drops and recreates all tables (run first)
├── etl.py                  # Main ETL pipeline: reads JSON → loads PostgreSQL
├── etl.ipynb               # Step-by-step ETL development notebook
├── test.ipynb              # Validation queries to confirm data loaded correctly
│
├── Export Data for Analytics.ipynb   # Exports fact/dim tables to CSV
├── songplays.csv           # Exported songplays fact table
├── artists.csv             # Exported artists dimension table
├── time.csv                # Exported time dimension table
│
└── Sparkify Data.twbx      # Tableau workbook with usage dashboards
```

---

## How to Run

**Prerequisites:** PostgreSQL running locally with a `studentdb` database and `student/student` credentials (matches Udacity workspace defaults).

```bash
# 1. Install dependencies
pip install psycopg2-binary pandas

# 2. Create the database and tables
python create_tables.py

# 3. Run the ETL pipeline
python etl.py
```

After running, open `test.ipynb` to verify row counts and spot-check loaded records.

---

## ETL Pipeline Logic

### Song Data (`process_song_file`)
- Reads each `.json` file in `data/song_data/`
- Extracts song fields → inserts into `songs`
- Extracts artist fields → inserts into `artists`
- Uses `ON CONFLICT DO NOTHING` for songs; upserts location/coordinates for artists

### Log Data (`process_log_file`)
- Reads each `.json` file in `data/log_data/`
- Filters to `page == 'NextSong'` events only
- Converts Unix millisecond timestamps to datetime; derives time dimension fields
- Upserts users, updating `level` on conflict (free ↔ paid transitions)
- Joins `songs` and `artists` tables to resolve `song_id` and `artist_id` for the fact table
- Inserts enriched records into `songplays`

---

## Sample Queries

```sql
-- Listening activity by gender
SELECT u.gender, COUNT(*) AS plays
FROM songplays s
JOIN users u ON s.user_id = u.user_id
GROUP BY u.gender;

-- Free vs. paid play counts
SELECT level, COUNT(*) AS plays
FROM songplays
GROUP BY level;

-- Top 10 most active users
SELECT u.first_name, u.last_name, COUNT(*) AS plays
FROM songplays s
JOIN users u ON s.user_id = u.user_id
GROUP BY u.user_id, u.first_name, u.last_name
ORDER BY plays DESC
LIMIT 10;
```

A Tableau workbook (`Sparkify Data.twbx`) visualizes these results with dashboards for gender-based usage, free vs. paid plays, and top user activity.

---

## Technologies
- **Python** 3.x — pandas, psycopg2
- **PostgreSQL** — star schema, upsert logic (`ON CONFLICT`)
- **Jupyter Notebooks** — development and validation
- **Tableau** — analytical dashboards on exported data
