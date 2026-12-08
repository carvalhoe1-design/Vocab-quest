# Vocabulary Quest

CIS 117 final project by Everett Carvalho.

A Python desktop app that uses the Gemini API to teach vocabulary in any language. You pick a language and a topic, Gemini gives you 10 words with example sentences, then you take a 5-question quiz. Your words and scores are saved in SQLite so you can review them later.

## Demo video

Watch the demo: https://youtu.be/k8JbvEaasJk

## Files

- `main.py`: the tkinter GUI (run this)
- `gemini_helper.py`: calls Gemini for words and quiz questions, grades the quiz
- `database.py`: saves and loads sessions, words, and scores with SQLite
- `requirements.txt`: packages to install

## Setup

1. Install the packages:
   ```
   pip install -r requirements.txt
   ```
2. Get a free API key from Google AI Studio.
3. Create a file named `.env` and add your key:
   ```
   GEMINI_API_KEY=your_key_here
   ```
4. Run the app:
   ```
   python main.py
   ```

## How to use

1. Type a language (e.g. Spanish) and a topic (e.g. food).
2. Click GET WORDS to see 10 words, their translations, and example sentences.
3. Click TAKE QUIZ, pick your answers, and click SUBMIT to see your score and the correct answers.
4. Click HISTORY to review all saved words and quiz scores.