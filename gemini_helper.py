# gemini_helper.py
# Vocabulary Quest - Gemini API functions
# Author: Everett Carvalho
# CIS 117 - Python Programming, College of San Mateo
#
# This file handles everything that talks to the Gemini API:
#   - getting 10 vocabulary words for a language and topic
#   - building a multiple-choice quiz from those words
# Gemini is asked to answer in JSON so Python can turn the reply
# into lists and dictionaries.

import json
import os
import random

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load GEMINI_API_KEY from the .env file in this folder
load_dotenv()

# Change this if your class uses a different Gemini model
MODEL = "gemini-3.5-flash-lite"

# Keys every vocabulary dictionary must have
WORD_KEYS = ["word", "translation", "sentence", "sentence_translation"]


def get_client():
    """Create and return a Gemini client using the key in the .env file.

    Raises RuntimeError if the key is missing.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY not found. Create a .env file with "
            "GEMINI_API_KEY=your_key_here"
        )
    return genai.Client(api_key=api_key)


def parse_json(text):
    """Turn Gemini's text reply into Python data (list or dict).

    Removes ``` code fences first in case Gemini added them.
    """
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text)

def clean_text(value):
    """Turn a value into clean text with normal single spaces.

    Gemini sometimes uses invisible or unusual space characters
    that tkinter doesn't display, which makes words run together.
    """
    text = str(value).replace("\u200b", " ").replace("\u200c", " ")
    return " ".join(text.split())


def ask_gemini(prompt):
    """Send a prompt to Gemini and return the reply as Python data.

    Asks Gemini to answer in JSON format so the reply can be parsed.
    """
    client = get_client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )
    return parse_json(response.text)


def get_list_from_reply(data):
    """Return the list inside Gemini's reply.

    Gemini sometimes wraps the list in a dictionary, like
    {"words": [...]}. This finds the list either way.
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, list):
                return value
    raise ValueError("Gemini did not return a list.")


def get_vocabulary(language, topic, count=10):
    """Ask Gemini for vocabulary words about a topic in a language.

    Returns a list of dictionaries. Each dictionary has the keys:
    word, translation, sentence, sentence_translation.
    """
    prompt = f"""
Generate exactly {count} {language} vocabulary words about the topic "{topic}"
for a beginner learner.

Return a JSON list. Each item must be an object with these keys:
- "word": the word in {language}
- "translation": the English translation of the word
- "sentence": a short, simple sentence in {language} that uses the word
- "sentence_translation": the English translation of that sentence
"""
    data = ask_gemini(prompt)
    items = get_list_from_reply(data)

    # Keep only complete entries and clean up extra spaces
    vocab = []
    for item in items:
        if isinstance(item, dict) and all(key in item for key in WORD_KEYS):
            vocab.append({key: clean_text(item[key]) for key in WORD_KEYS})

    if len(vocab) < count:
        raise ValueError(
            f"Gemini only returned {len(vocab)} usable words. Try again."
        )
    return vocab[:count]


def get_quiz(vocab, language, num_questions=5):
    """Ask Gemini to write a multiple-choice quiz from the vocabulary list.

    Returns a list of dictionaries with the keys:
    question, options (list of 4 strings), answer (one of the options).
    """
    word_lines = "\n".join(
        f"- {item['word']} = {item['translation']}" for item in vocab
    )
    prompt = f"""
Here are {len(vocab)} {language} vocabulary words with English meanings:
{word_lines}

Write a multiple-choice quiz with exactly {num_questions} questions that only
uses these words. Mix these three question types:
1. Select the correct English translation of a {language} word.
2. Pick the {language} word that completes a {language} sentence
   (show the blank as ____).
3. Match an English meaning to the correct {language} word.

Return a JSON list. Each item must be an object with these keys:
- "question": the question text
- "options": a list of exactly 4 answer choices
- "answer": the correct choice, copied exactly from "options"
"""
    data = ask_gemini(prompt)
    items = get_list_from_reply(data)

    quiz = []
    for item in items:
        if not isinstance(item, dict):
            continue
        question = clean_text(item.get("question", ""))
        options = [clean_text(opt) for opt in item.get("options", [])]
        answer = clean_text(item.get("answer", ""))

        # Skip broken questions where the answer is not one of the choices
        if question and len(options) >= 2 and answer in options:
            random.shuffle(options)  # so the answer isn't always first
            quiz.append({"question": question, "options": options,
                         "answer": answer})

    if len(quiz) < num_questions:
        raise ValueError(
            f"Gemini only returned {len(quiz)} usable questions. Try again."
        )
    return quiz[:num_questions]


def grade_quiz(quiz, user_answers):
    """Compare the user's answers to the correct answers.

    quiz is the list from get_quiz(). user_answers is a list of strings
    in the same order (empty string if a question was skipped).
    Returns (score, results) where results is a list of dictionaries
    with question, your_answer, correct_answer, and is_correct.
    """
    score = 0
    results = []
    for question, user_answer in zip(quiz, user_answers):
        is_correct = user_answer == question["answer"]
        if is_correct:
            score += 1
        results.append({
            "question": question["question"],
            "your_answer": user_answer or "(no answer)",
            "correct_answer": question["answer"],
            "is_correct": is_correct,
        })
    return score, results