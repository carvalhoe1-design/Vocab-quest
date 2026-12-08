# main.py
# Vocabulary Quest - GUI (run this file)
# Author: Everett Carvalho
# CIS 117 - Python Programming, College of San Mateo
#
# A tkinter app that uses the Gemini API to teach vocabulary.
#   1. Enter a language and topic, click GET WORDS to see 10 words
#   2. Click TAKE QUIZ to answer 5 multiple-choice questions
#   3. Click HISTORY to review saved words and quiz scores
# Built from the Window starter code in the Week 14 GUI lesson.

from tkinter import *
from tkinter import messagebox

import database
import gemini_helper

NUM_QUESTIONS = 5


class Window():

    def __init__(self):
        """Set up the main window, its widgets, and the database."""
        database.create_tables()

        # Data for the current session
        self.vocab = []          # list of word dictionaries
        self.language = ""
        self.session_id = None

        self.window = Tk()
        self.window.title("Vocabulary Quest")

        # Language and topic inputs
        Label(self.window, text="Enter language: ").grid(
            row=0, column=0, sticky=W)
        self.language_entry = Entry(self.window, width=25)
        self.language_entry.grid(row=0, column=1, sticky=W)

        Label(self.window, text="Enter topic: ").grid(
            row=1, column=0, sticky=W)
        self.topic_entry = Entry(self.window, width=25)
        self.topic_entry.grid(row=1, column=1, sticky=W)

        # Buttons
        button_frame = Frame(self.window)
        button_frame.grid(row=2, column=0, columnspan=2, sticky=W, pady=5)
        Button(button_frame, text="GET WORDS", width=10,
               command=self.handle_click).pack(side=LEFT)
        self.quiz_button = Button(button_frame, text="TAKE QUIZ", width=10,
                                  command=self.start_quiz, state=DISABLED)
        self.quiz_button.pack(side=LEFT, padx=5)
        Button(button_frame, text="HISTORY", width=10,
               command=self.show_history).pack(side=LEFT)

        # Status line
        self.status = Label(self.window, text="Ready", fg="gray")
        self.status.grid(row=3, column=0, columnspan=2, sticky=W)

        # Output box with a scrollbar
        self.output = Text(self.window, width=80, height=25, wrap=WORD)
        self.output.grid(row=5, column=0, columnspan=2, sticky=W)
        scrollbar = Scrollbar(self.window, command=self.output.yview)
        scrollbar.grid(row=5, column=2, sticky=N + S)
        self.output.config(yscrollcommand=scrollbar.set)

        self.window.mainloop()

    def show_text(self, text):
        """Clear the output box and show new text."""
        self.output.delete("1.0", END)
        self.output.insert(END, text)

    def set_status(self, text):
        """Update the status line and redraw the window right away."""
        self.status.config(text=text)
        self.window.update()

    def handle_click(self):
        """GET WORDS button: get 10 words from Gemini, show and save them."""
        language = self.language_entry.get().strip()
        topic = self.topic_entry.get().strip()
        if not language or not topic:
            messagebox.showwarning("Missing info",
                                   "Please enter a language and a topic.")
            return

        self.set_status("Asking Gemini for words...")
        try:
            vocab = gemini_helper.get_vocabulary(language, topic)
        except Exception as error:
            self.set_status("Something went wrong.")
            messagebox.showerror("Error", f"Could not get words:\n{error}")
            return

        # Save to the database and remember for the quiz
        self.vocab = vocab
        self.language = language
        self.session_id = database.save_session(language, topic, vocab)

        lines = [f"{language} vocabulary: {topic}\n"]
        for number, item in enumerate(vocab, start=1):
            lines.append(f"{number}. {item['word']} = {item['translation']}")
            lines.append(f"   {item['sentence']}")
            lines.append(f"   ({item['sentence_translation']})\n")
        lines.append("Review the words, then click TAKE QUIZ.")
        self.show_text("\n".join(lines))

        self.quiz_button.config(state=NORMAL)
        self.set_status("Words saved.")

    def start_quiz(self):
        """TAKE QUIZ button: get questions from Gemini and open the quiz."""
        if not self.vocab:
            messagebox.showinfo("No words", "Click GET WORDS first.")
            return

        self.set_status("Asking Gemini to write your quiz...")
        try:
            quiz = gemini_helper.get_quiz(self.vocab, self.language,
                                          NUM_QUESTIONS)
        except Exception as error:
            self.set_status("Something went wrong.")
            messagebox.showerror("Error", f"Could not make quiz:\n{error}")
            return

        self.set_status("Quiz ready.")
        self.open_quiz_window(quiz)

    def open_quiz_window(self, quiz):
        """Show the quiz questions as radio buttons in a new window."""
        quiz_window = Toplevel(self.window)
        quiz_window.title("Vocabulary Quest - Quiz")

        # One StringVar per question holds the chosen option
        answer_vars = []
        row = 0
        for number, question in enumerate(quiz, start=1):
            Label(quiz_window, text=f"{number}. {question['question']}",
                  font=("Arial", 11, "bold"), wraplength=500,
                  justify=LEFT).grid(row=row, column=0, sticky=W,
                                     padx=10, pady=(10, 2))
            row += 1

            choice = StringVar(value="")
            answer_vars.append(choice)
            for option in question["options"]:
                Radiobutton(quiz_window, text=option, variable=choice,
                            value=option, tristatevalue="none").grid(row=row, column=0,
                                               sticky=W, padx=30)
                row += 1

        Button(quiz_window, text="SUBMIT",
               command=lambda: self.submit_quiz(quiz, answer_vars,
                                                quiz_window)).grid(
            row=row, column=0, pady=10)

    def submit_quiz(self, quiz, answer_vars, quiz_window):
        """Grade the quiz, save the score, and show the correct answers."""
        user_answers = [choice.get() for choice in answer_vars]
        score, results = gemini_helper.grade_quiz(quiz, user_answers)
        database.save_score(self.session_id, score, len(quiz))
        quiz_window.destroy()

        lines = [f"Quiz results: {score} / {len(quiz)}\n"]
        for number, result in enumerate(results, start=1):
            mark = "Correct" if result["is_correct"] else "Wrong"
            lines.append(f"{number}. {result['question']}")
            lines.append(f"   Your answer: {result['your_answer']}  ({mark})")
            lines.append(f"   Correct answer: {result['correct_answer']}\n")
        self.show_text("\n".join(lines))
        self.set_status("Score saved.")
        messagebox.showinfo("Score", f"You got {score} out of {len(quiz)}!")

    def show_history(self):
        """HISTORY button: show every saved session with words and score."""
        sessions = database.get_all_sessions()
        if not sessions:
            self.show_text("No saved sessions yet.")
            return

        lines = ["Saved sessions (newest first)\n"]
        for session in sessions:
            if session["score"] is None:
                score_text = "quiz not taken"
            else:
                score_text = f"score {session['score']}/{session['total']}"
            lines.append(f"{session['created_at']}  |  {session['language']}"
                         f" - {session['topic']}  |  {score_text}")
            for word in database.get_words(session["id"]):
                lines.append(f"   {word['word']} = {word['translation']}")
            lines.append("")
        self.show_text("\n".join(lines))
        self.set_status("Showing history.")


if __name__ == "__main__":
    main_window = Window()