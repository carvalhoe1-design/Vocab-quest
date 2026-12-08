# database.py
# Vocabulary Quest - SQLite functions
# Author: Everett Carvalho
# CIS 117 - Python Programming, College of San Mateo
#
# Saves and loads data in a SQLite file (vocab_quest.db).
# Two tables:
#   sessions - one row per study session (language, topic, date, score)
#   words    - the 10 vocabulary words for each session

import sqlite3
from datetime import datetime

DB_NAME = "vocab_quest.db"


def get_connection():
    """Open and return a connection to the database file."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # lets us read columns by name
    return conn


def create_tables():
    """Create the sessions and words tables if they don't exist yet."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT NOT NULL,
            topic TEXT NOT NULL,
            created_at TEXT NOT NULL,
            score INTEGER,
            total INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            translation TEXT NOT NULL,
            sentence TEXT,
            sentence_translation TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)
    conn.commit()
    conn.close()


def save_session(language, topic, vocab):
    """Save the language, topic, and vocabulary words.

    vocab is the list of word dictionaries from get_vocabulary().
    Returns the new session's id so the quiz score can be added later.
    """
    conn = get_connection()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor = conn.execute(
        "INSERT INTO sessions (language, topic, created_at) VALUES (?, ?, ?)",
        (language, topic, created_at),
    )
    session_id = cursor.lastrowid

    for item in vocab:
        conn.execute(
            """INSERT INTO words
               (session_id, word, translation, sentence, sentence_translation)
               VALUES (?, ?, ?, ?, ?)""",
            (session_id, item["word"], item["translation"],
             item["sentence"], item["sentence_translation"]),
        )
    conn.commit()
    conn.close()
    return session_id


def save_score(session_id, score, total):
    """Save the quiz score for a session."""
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET score = ?, total = ? WHERE id = ?",
        (score, total, session_id),
    )
    conn.commit()
    conn.close()


def get_all_sessions():
    """Return every saved session as a list of dictionaries, newest first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sessions ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_words(session_id):
    """Return the saved words for one session as a list of dictionaries."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM words WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]