import psycopg2
from psycopg2.extras import RealDictCursor
import os

def get_connection():
    return psycopg2.connect(os.environ.get("DATABASE_URL"))

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            username VARCHAR(255),
            language VARCHAR(10) DEFAULT 'en',
            verified BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS platforms (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL UNIQUE
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS anime (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            platform_id INTEGER REFERENCES platforms(id) ON DELETE CASCADE
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS seasons (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            season_number INTEGER NOT NULL,
            anime_id INTEGER REFERENCES anime(id) ON DELETE CASCADE
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS episodes (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            episode_number INTEGER NOT NULL,
            season_id INTEGER REFERENCES seasons(id) ON DELETE CASCADE
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id SERIAL PRIMARY KEY,
            episode_id INTEGER REFERENCES episodes(id) ON DELETE CASCADE,
            dubbed_language VARCHAR(10) NOT NULL DEFAULT 'ENG',
            quality VARCHAR(50) NOT NULL,
            file_id VARCHAR(255) NOT NULL,
            title VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cur.execute("""
        ALTER TABLE videos ADD COLUMN IF NOT EXISTS dubbed_language VARCHAR(10) DEFAULT 'ENG'
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pending_messages (
            id SERIAL PRIMARY KEY,
            chat_id BIGINT NOT NULL,
            message_id BIGINT NOT NULL,
            delete_at TIMESTAMP NOT NULL
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admin_states (
            admin_id BIGINT PRIMARY KEY,
            state VARCHAR(50),
            data JSONB DEFAULT '{}'
        )
    """)
    
    conn.commit()
    cur.close()
    conn.close()

def get_or_create_user(user_id, username=None):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()
    if not user:
        cur.execute(
            "INSERT INTO users (user_id, username) VALUES (%s, %s) RETURNING *",
            (user_id, username)
        )
        user = cur.fetchone()
        conn.commit()
    cur.close()
    conn.close()
    return user

def update_user_language(user_id, language):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET language = %s WHERE user_id = %s", (language, user_id))
    conn.commit()
    cur.close()
    conn.close()

def update_user_verified(user_id, verified):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET verified = %s WHERE user_id = %s", (verified, user_id))
    conn.commit()
    cur.close()
    conn.close()

def get_platforms():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM platforms ORDER BY name")
    platforms = cur.fetchall()
    cur.close()
    conn.close()
    return platforms

def get_anime_by_platform(platform_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM anime WHERE platform_id = %s ORDER BY name", (platform_id,))
    anime_list = cur.fetchall()
    cur.close()
    conn.close()
    return anime_list

def get_all_anime():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM anime ORDER BY name")
    anime_list = cur.fetchall()
    cur.close()
    conn.close()
    return anime_list

def delete_anime(anime_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM anime WHERE id = %s", (anime_id,))
    conn.commit()
    cur.close()
    conn.close()

def get_seasons_by_anime(anime_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM seasons WHERE anime_id = %s ORDER BY season_number", (anime_id,))
    seasons = cur.fetchall()
    cur.close()
    conn.close()
    return seasons

def get_episodes_by_season(season_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM episodes WHERE season_id = %s ORDER BY episode_number", (season_id,))
    episodes = cur.fetchall()
    cur.close()
    conn.close()
    return episodes

def get_video(episode_id, dubbed_language, quality):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT * FROM videos WHERE episode_id = %s AND dubbed_language = %s AND quality = %s",
        (episode_id, dubbed_language, quality)
    )
    video = cur.fetchone()
    cur.close()
    conn.close()
    return video

def get_available_dubbed_languages(episode_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT DISTINCT dubbed_language FROM videos WHERE episode_id = %s",
        (episode_id,)
    )
    languages = [row['dubbed_language'] for row in cur.fetchall()]
    cur.close()
    conn.close()
    return languages

def add_pending_message(chat_id, message_id, delete_at):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO pending_messages (chat_id, message_id, delete_at) VALUES (%s, %s, %s)",
        (chat_id, message_id, delete_at)
    )
    conn.commit()
    cur.close()
    conn.close()

def get_expired_messages():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM pending_messages WHERE delete_at <= NOW()")
    messages = cur.fetchall()
    cur.close()
    conn.close()
    return messages

def delete_pending_message(msg_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM pending_messages WHERE id = %s", (msg_id,))
    conn.commit()
    cur.close()
    conn.close()

def get_or_create_platform(name):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM platforms WHERE name = %s", (name,))
    platform = cur.fetchone()
    if not platform:
        cur.execute("INSERT INTO platforms (name) VALUES (%s) RETURNING *", (name,))
        platform = cur.fetchone()
        conn.commit()
    cur.close()
    conn.close()
    return platform

def get_or_create_anime(name, platform_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM anime WHERE name = %s AND platform_id = %s", (name, platform_id))
    anime = cur.fetchone()
    if not anime:
        cur.execute("INSERT INTO anime (name, platform_id) VALUES (%s, %s) RETURNING *", (name, platform_id))
        anime = cur.fetchone()
        conn.commit()
    cur.close()
    conn.close()
    return anime

def get_or_create_season(name, season_number, anime_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM seasons WHERE anime_id = %s AND season_number = %s", (anime_id, season_number))
    season = cur.fetchone()
    if not season:
        cur.execute(
            "INSERT INTO seasons (name, season_number, anime_id) VALUES (%s, %s, %s) RETURNING *",
            (name, season_number, anime_id)
        )
        season = cur.fetchone()
        conn.commit()
    cur.close()
    conn.close()
    return season

def get_or_create_episode(name, episode_number, season_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM episodes WHERE season_id = %s AND episode_number = %s", (season_id, episode_number))
    episode = cur.fetchone()
    if not episode:
        cur.execute(
            "INSERT INTO episodes (name, episode_number, season_id) VALUES (%s, %s, %s) RETURNING *",
            (name, episode_number, season_id)
        )
        episode = cur.fetchone()
        conn.commit()
    cur.close()
    conn.close()
    return episode

def save_video(episode_id, dubbed_language, quality, file_id, title):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT * FROM videos WHERE episode_id = %s AND dubbed_language = %s AND quality = %s", 
        (episode_id, dubbed_language, quality)
    )
    existing = cur.fetchone()
    if existing:
        cur.execute(
            "UPDATE videos SET file_id = %s, title = %s WHERE id = %s RETURNING *",
            (file_id, title, existing['id'])
        )
    else:
        cur.execute(
            "INSERT INTO videos (episode_id, dubbed_language, quality, file_id, title) VALUES (%s, %s, %s, %s, %s) RETURNING *",
            (episode_id, dubbed_language, quality, file_id, title)
        )
    video = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return video

def get_admin_state(admin_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM admin_states WHERE admin_id = %s", (admin_id,))
    state = cur.fetchone()
    cur.close()
    conn.close()
    return state

def set_admin_state(admin_id, state, data=None):
    conn = get_connection()
    cur = conn.cursor()
    import json
    data_json = json.dumps(data or {})
    cur.execute("""
        INSERT INTO admin_states (admin_id, state, data) VALUES (%s, %s, %s)
        ON CONFLICT (admin_id) DO UPDATE SET state = %s, data = %s
    """, (admin_id, state, data_json, state, data_json))
    conn.commit()
    cur.close()
    conn.close()

def clear_admin_state(admin_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM admin_states WHERE admin_id = %s", (admin_id,))
    conn.commit()
    cur.close()
    conn.close()
