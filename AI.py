import json
import random
from flask import Flask, session, request, redirect, url_for, render_template

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Template pertanyaan
QUESTION_TEMPLATES = [
    "Apakah karakter ini seorang {category}?",
    "Apakah karakter ini sering tampil di {context}?",
    "Apakah karakter ini memiliki ciri khas {trait}?"
]

class Akinator:
    def __init__(self, json_file):
        self.json_file = json_file
        self.characters = self.load_characters()

    def load_characters(self):
        try:
            with open(self.json_file, 'r') as file:
                return json.load(file)
        except FileNotFoundError:
            return []

    def calculate_scores(self, answers):
        scores = {}
        for character in session.get('active_characters', self.characters):
            scores[character['name']] = 0
            for question in character['questions']:
                question_text = question['question']
                if question_text in answers and answers[question_text] == 'Yes':
                    scores[character['name']] += question.get('weight', 0)
        return scores

    def guess_character(self, scores):
        if scores:
            best_guess = max(scores, key=scores.get)
            if scores[best_guess] > 75:  # Tebak karakter jika skor > 75
                return best_guess
        return None

akinator = Akinator("characters.json")


@app.route('/', methods=['GET', 'POST'])
def mainmenu():
    return render_template('mainmenu.html')

# def create_character():
#     if request.method == 'POST':
#         name = request.form.get('name')
#         description = request.form.get('description')
#         category = request.form.get('category')
#         context = request.form.get('context')
#         trait = request.form.get('trait')

@app.route('/index', methods=['GET', 'POST'])
def index():
    if 'active_characters' not in session or 'answers' not in session:
        session['active_characters'] = akinator.characters
        session['answers'] = {}

    active_characters = session['active_characters']
    scores = akinator.calculate_scores(session['answers'])

    total_score = 0
    if scores:
        max_score = max(scores.values())
        total_score = (max_score / 100) * 100

    if not active_characters:
        guessed_character = akinator.guess_character(scores)
        if guessed_character:
            return redirect(url_for('result', character=guessed_character))
        else:
            return redirect(url_for('learn_character'))

    all_questions = []
    for character in active_characters:
        all_questions.extend(character['questions'])

    unanswered_questions = [q for q in all_questions if q['question'] not in session['answers']]
    random.shuffle(unanswered_questions)

    if unanswered_questions:
        question = unanswered_questions[0]
        return render_template('index.html', question=question['question'], scores=scores, total_score=total_score, active_characters=active_characters)
    else:
        best_guess = max(scores, key=scores.get)
        if best_guess:
            return redirect(url_for('result', character=best_guess))
        else:
            return redirect(url_for('learn_character'))

@app.route('/answer', methods=['POST'])
def answer():
    answer = request.form.get('answer')
    question = request.form.get('question')

    session['answers'][question] = answer
    active_characters = session['active_characters']

    if answer == 'No':
        session['active_characters'] = [char for char in active_characters if not any(q['question'] == question for q in char['questions'])]
    elif answer == 'Yes':
        session['active_characters'] = [char for char in active_characters if any(q['question'] == question for q in char['questions'])]

    return redirect(url_for('index'))

@app.route('/result/<character>', methods=['GET', 'POST'])
def result(character):
    if request.method == 'POST':
        correct = request.form.get('correct')
        if correct == 'yes':
            message = "Hore, saya benar!"
            return render_template('result.html', guessed_character=character, message=message)
        else:
            return redirect(url_for('learn_character'))

    return render_template('result.html', guessed_character=character)

@app.route('/learn_character', methods=['GET', 'POST'])
def learn_character():
    if request.method == 'POST':
        name = request.form.get('name')

        try:
            with open(akinator.json_file, 'r') as file:
                characters = json.load(file)
        except FileNotFoundError:
            characters = []

        existing_character = next((char for char in characters if char['name'].lower() == name.lower()), None)

        if existing_character:
            return redirect(url_for('add_question', character_name=name))
        else:
            return redirect(url_for('create_character'))

    return render_template('learn.html')

@app.route('/create_character', methods=['GET', 'POST'])
def create_character():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        category = request.form.get('category')
        context = request.form.get('context')
        trait = request.form.get('trait')

        try:
            with open(akinator.json_file, 'r') as file:
                characters = json.load(file)
        except FileNotFoundError:
            characters = []

        if any(char['name'].lower() == name.lower() for char in characters):
            return "Karakter dengan nama ini sudah ada!", 400

        new_character = {
            "name": name,
            "description": description,
            "category": category,
            "context": context,
            "trait": trait,
            "questions": []
        }

        for template in QUESTION_TEMPLATES:
            question = template.format(category=category, context=context, trait=trait)
            new_character['questions'].append({
                "question": question,
                "answer": "yes",
                "weight": 10
            })

        characters.append(new_character)

        with open(akinator.json_file, 'w') as file:
            json.dump(characters, file, indent=4)

        session['active_characters'] = characters

        return redirect(url_for('index'))

    return render_template('create_character.html')

@app.route('/add_question/<character_name>', methods=['GET', 'POST'])
def add_question(character_name):
    if request.method == 'POST':
        question = request.form.get('question')
        answer = 'Yes'
        weight = 25

        try:
            with open(akinator.json_file, 'r') as file:
                characters = json.load(file)
        except FileNotFoundError:
            characters = []

        character = next((char for char in characters if char['name'].lower() == character_name.lower()), None)

        if character:
            character['questions'].append({
                "question": question,
                "answer": answer,
                "weight": weight
            })

            with open(akinator.json_file, 'w') as file:
                json.dump(characters, file, indent=4)

            session['active_characters'] = characters

        return redirect(url_for('index'))

    return render_template('add_question.html', character_name=character_name)

@app.route('/reset')
def reset():
    session.clear()
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(debug=True, port=5001)
