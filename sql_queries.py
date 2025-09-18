import configparser

# CONFIG
config = configparser.ConfigParser()
config.read('dwh.cfg')

# DROP TABLES
staging_events_table_drop = "DROP TABLE IF EXISTS staging_events"
staging_songs_table_drop = "DROP TABLE IF EXISTS staging_songs"
songplay_table_drop = "DROP TABLE IF EXISTS songplays"
user_table_drop = "DROP TABLE IF EXISTS users"
song_table_drop = "DROP TABLE IF EXISTS songs"
artist_table_drop = "DROP TABLE IF EXISTS artists"
time_table_drop = "DROP TABLE IF EXISTS time"

# CREATE TABLES

staging_events_table_create= ("""
CREATE TABLE staging_events (
    artist          VARCHAR(256),
    auth            VARCHAR(256),
    firstName       VARCHAR(256),
    gender          VARCHAR(1),
    itemInSession   INTEGER,
    lastName        VARCHAR(256),
    length          DECIMAL(12,5),
    level           VARCHAR(256),
    location        VARCHAR(256),
    method          VARCHAR(25),
    page            VARCHAR(256),
    registration    DECIMAL(12,0),
    sessionId       INTEGER,
    song            VARCHAR(256),
    status          INTEGER,
    ts              BIGINT,
    userAgent       VARCHAR(256),
    userId          INTEGER
);
""")

staging_songs_table_create = ("""
CREATE TABLE staging_songs (
    num_songs        INTEGER,
    artist_id        VARCHAR(256),
    artist_latitude  DECIMAL(10,5),
    artist_longitude DECIMAL(10,5),
    artist_location  VARCHAR(256),
    artist_name      VARCHAR(256),
    song_id          VARCHAR(256),
    title            VARCHAR(256),
    duration         DECIMAL(12,5),
    year             INTEGER
);
""")

songplay_table_create = ("""
CREATE TABLE songplays (
    songplay_id    BIGINT IDENTITY(0,1) PRIMARY KEY,
    start_time     TIMESTAMP NOT NULL SORTKEY,
    user_id        INTEGER NOT NULL,
    level          VARCHAR(256),
    song_id        VARCHAR(256),
    artist_id      VARCHAR(256),
    session_id     INTEGER,
    location       VARCHAR(256),
    user_agent     VARCHAR(256)
) DISTSTYLE KEY DISTKEY(user_id);
""")

user_table_create = ("""
CREATE TABLE users (
    user_id        INTEGER PRIMARY KEY,
    first_name     VARCHAR(256),
    last_name      VARCHAR(256),
    gender         VARCHAR(1),
    level          VARCHAR(256)
) DISTSTYLE ALL;
""")

song_table_create = ("""
CREATE TABLE songs (
    song_id        VARCHAR(256) PRIMARY KEY,
    title          VARCHAR(256),
    artist_id      VARCHAR(256),
    year           INTEGER,
    duration       DECIMAL(12,5)
) DISTSTYLE ALL;
""")

artist_table_create = ("""
CREATE TABLE artists (
    artist_id      VARCHAR(256) PRIMARY KEY,
    name           VARCHAR(256),
    location       VARCHAR(256),
    latitude       DECIMAL(10,5),
    longitude      DECIMAL(10,5)
) DISTSTYLE ALL;
""")

time_table_create = ("""
CREATE TABLE time (
    start_time     TIMESTAMP PRIMARY KEY SORTKEY,
    hour           INTEGER,
    day            INTEGER,
    week           INTEGER,
    month          INTEGER,
    year           INTEGER,
    weekday        INTEGER
) DISTSTYLE ALL;
""")

# STAGING TABLES

staging_events_copy = ("""
COPY staging_events
FROM {}
IAM_ROLE {}
JSON {}
REGION 'us-west-2';
""").format(
    config.get('S3', 'LOG_DATA'),
    config.get('IAM_ROLE', 'ARN'),
    config.get('S3', 'LOG_JSONPATH')
)

staging_songs_copy = ("""
COPY staging_songs
FROM {}
IAM_ROLE {}
JSON 'auto'
REGION 'us-west-2';
""").format(
    config.get('S3', 'SONG_DATA'),
    config.get('IAM_ROLE', 'ARN')
)

# FINAL TABLES

songplay_table_insert = ("""
INSERT INTO songplays (start_time, user_id, level, song_id, artist_id, session_id, location, user_agent)
SELECT 
    TIMESTAMP 'epoch' + se.ts/1000 * INTERVAL '1 second' as start_time,
    se.userId,
    se.level,
    ss.song_id,
    ss.artist_id,
    se.sessionId,
    se.location,
    se.userAgent
FROM staging_events se
LEFT JOIN staging_songs ss ON (se.song = ss.title AND se.artist = ss.artist_name)
WHERE se.page = 'NextSong'
  AND se.userId IS NOT NULL;
""")

user_table_insert = ("""
INSERT INTO users (user_id, first_name, last_name, gender, level)
SELECT DISTINCT
    userId,
    firstName,
    lastName,
    gender,
    level
FROM staging_events
WHERE userId IS NOT NULL
  AND page = 'NextSong';
""")

song_table_insert = ("""
INSERT INTO songs (song_id, title, artist_id, year, duration)
SELECT DISTINCT
    song_id,
    title,
    artist_id,
    year,
    duration
FROM staging_songs
WHERE song_id IS NOT NULL;
""")

artist_table_insert = ("""
INSERT INTO artists (artist_id, name, location, latitude, longitude)
SELECT DISTINCT
    artist_id,
    artist_name,
    artist_location,
    artist_latitude,
    artist_longitude
FROM staging_songs
WHERE artist_id IS NOT NULL;
""")

time_table_insert = ("""
INSERT INTO time (start_time, hour, day, week, month, year, weekday)
SELECT DISTINCT
    start_time,
    EXTRACT(hour FROM start_time) as hour,
    EXTRACT(day FROM start_time) as day,
    EXTRACT(week FROM start_time) as week,
    EXTRACT(month FROM start_time) as month,
    EXTRACT(year FROM start_time) as year,
    EXTRACT(dow FROM start_time) as weekday
FROM (
    SELECT DISTINCT TIMESTAMP 'epoch' + ts/1000 * INTERVAL '1 second' as start_time
    FROM staging_events
    WHERE page = 'NextSong'
      AND ts IS NOT NULL
);
""")

# QUERY LISTS

create_table_queries = [staging_events_table_create, staging_songs_table_create, songplay_table_create, user_table_create, song_table_create, artist_table_create, time_table_create]
drop_table_queries = [staging_events_table_drop, staging_songs_table_drop, songplay_table_drop, user_table_drop, song_table_drop, artist_table_drop, time_table_drop]
copy_table_queries = [staging_events_copy, staging_songs_copy]
insert_table_queries = [songplay_table_insert, user_table_insert, song_table_insert, artist_table_insert, time_table_insert]

# ANALYTICAL QUERIES FOR VALIDATION AND INSIGHTS

# Data validation queries
validation_queries = [
    ("Total staging events loaded:", "SELECT COUNT(*) FROM staging_events;"),
    ("Total staging songs loaded:", "SELECT COUNT(*) FROM staging_songs;"),
    ("Total songplays created:", "SELECT COUNT(*) FROM songplays;"),
    ("Total unique users:", "SELECT COUNT(*) FROM users;"),
    ("Total songs:", "SELECT COUNT(*) FROM songs;"),
    ("Total artists:", "SELECT COUNT(*) FROM artists;"),
    ("Total time records:", "SELECT COUNT(*) FROM time;")
]

# Business intelligence queries
analytics_queries = [
    ("Most played song:", """
        SELECT s.title, a.name as artist, COUNT(*) as plays
        FROM songplays sp
        JOIN songs s ON sp.song_id = s.song_id
        JOIN artists a ON sp.artist_id = a.artist_id
        GROUP BY s.title, a.name
        ORDER BY plays DESC
        LIMIT 5;
    """),
    
    ("Peak usage hours:", """
        SELECT t.hour, COUNT(*) as plays
        FROM songplays sp
        JOIN time t ON sp.start_time = t.start_time
        GROUP BY t.hour
        ORDER BY plays DESC
        LIMIT 10;
    """),
    
    ("Most active users:", """
        SELECT u.first_name, u.last_name, COUNT(*) as songs_played
        FROM songplays sp
        JOIN users u ON sp.user_id = u.user_id
        GROUP BY u.user_id, u.first_name, u.last_name
        ORDER BY songs_played DESC
        LIMIT 10;
    """),
    
    ("User level distribution:", """
        SELECT level, COUNT(*) as user_count
        FROM users
        GROUP BY level;
    """),
    
    ("Popular locations:", """
        SELECT location, COUNT(*) as plays
        FROM songplays
        WHERE location IS NOT NULL
        GROUP BY location
        ORDER BY plays DESC
        LIMIT 10;
    """),
    
    ("Activity by day of week:", """
        SELECT 
            CASE weekday
                WHEN 0 THEN 'Sunday'
                WHEN 1 THEN 'Monday'
                WHEN 2 THEN 'Tuesday'
                WHEN 3 THEN 'Wednesday'
                WHEN 4 THEN 'Thursday'
                WHEN 5 THEN 'Friday'
                WHEN 6 THEN 'Saturday'
            END as day_name,
            COUNT(*) as plays
        FROM songplays sp
        JOIN time t ON sp.start_time = t.start_time
        GROUP BY weekday, day_name
        ORDER BY plays DESC;
    """),
    
    ("Song matches ratio:", """
        SELECT 
            COUNT(CASE WHEN song_id IS NOT NULL THEN 1 END) as matched_songs,
            COUNT(*) as total_songplays,
            ROUND(
                COUNT(CASE WHEN song_id IS NOT NULL THEN 1 END) * 100.0 / COUNT(*), 2
            ) as match_percentage
        FROM songplays;
    """)
]