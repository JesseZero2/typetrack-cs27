"""Developer: Codex. Activity: first-pass standalone TypeTrack prototype.

Independent of the main application. No database, external services or imports
from the parent project. Scores here are practice estimates, not ranked results.
"""
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16384

PASSAGE = (
    'A little progress every day adds up to something remarkable. '
    'Find a quiet place, take a steady breath, and let your hands settle on the keyboard. '
    'Good typing is a balance of rhythm and attention. Speed comes with practice, '
    'but accuracy begins with noticing each letter. When you make a mistake, pause '
    'and correct it before moving on. Outside the window, the city is waking up. '
    'Bicycles roll past the park, warm bread fills the corner shop, and sunlight '
    'reaches across the tables. Every small detail tells part of the story. '
    'Keep your eyes on the words ahead and enjoy the simple satisfaction of improvement.'
)


@app.after_request
def prevent_caching(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/')
def index():
    return render_template('index.html', passage=PASSAGE)


@app.post('/api/score')
def score():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {'typed', 'elapsed_ms'}:
        return jsonify(error='Send typed text and elapsed_ms.'), 400
    typed = data['typed']
    elapsed_ms = data['elapsed_ms']
    if (not isinstance(typed, str) or len(typed) > len(PASSAGE)
            or any(not 32 <= ord(char) <= 126 for char in typed)
            or type(elapsed_ms) is not int or not 1 <= elapsed_ms <= 60000):
        return jsonify(error='Invalid text or elapsed time.'), 400
    correct = sum(actual == expected for actual, expected in zip(typed, PASSAGE))
    return jsonify(
        wpm=round((correct / 5) / (elapsed_ms / 60000), 1),
        accuracy=round(correct / len(typed) * 100, 1) if typed else 0,
        characters=len(typed), correct=correct, errors=len(typed) - correct,
        elapsed_ms=elapsed_ms,
    )


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5057, debug=False)
