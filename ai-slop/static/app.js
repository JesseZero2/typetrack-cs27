// Developer: Codex. Activity: first-pass standalone prototype interaction.
const input = document.querySelector('#typing-input');
const passage = document.querySelector('#passage');
const target = passage.textContent;
const storageKey = 'typetrack.standalone.prototype.history.v1';
const spans = [...target].map(char => {
    const span = document.createElement('span');
    span.textContent = char;
    return span;
});
passage.replaceChildren(...spans);
let history = [];
try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
    if (Array.isArray(saved)) history = saved.filter(item => item &&
        Number.isFinite(item.wpm) && Number.isFinite(item.accuracy) &&
        Number.isFinite(item.characters) && Number.isFinite(item.elapsed_ms) &&
        typeof item.date === 'string').slice(-10);
} catch {}

let started = null, interval = null, finished = false, busy = false;
let run = 0, sequence = 0, lastScoreAt = 0;
const status = document.querySelector('#test-status');
const errorBox = document.querySelector('#error');
const elapsed = () => Math.min(60000, Math.max(1, Math.round(performance.now() - started)));

function paint() {
    const typed = input.value;
    spans.forEach((span, i) => {
        span.className = i < typed.length ? (typed[i] === target[i] ? 'correct' : 'wrong') : i === typed.length ? 'current' : '';
    });
    const current = spans[Math.min(typed.length, spans.length - 1)];
    if (current) {
        const rect = current.getBoundingClientRect(), box = passage.getBoundingClientRect();
        if (rect.bottom > box.bottom - 35) passage.scrollTop += rect.bottom - box.bottom + 35;
    }
    document.querySelector('#progress').style.width = `${typed.length / target.length * 100}%`;
}

function showScore(score) {
    document.querySelector('#wpm').textContent = score.wpm;
    document.querySelector('#accuracy').textContent = score.accuracy;
}

async function getScore(final = false) {
    const thisRun = run, thisSequence = ++sequence;
    const typed = input.value, elapsed_ms = elapsed();
    try {
        const response = await fetch('/api/score', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({typed, elapsed_ms}),
        });
        const score = await response.json();
        if (!response.ok) throw new Error(score.error || 'Unable to calculate your score.');
        if (thisRun !== run || thisSequence !== sequence) return;
        showScore(score);
        errorBox.textContent = '';
        if (final) {
            history.push({...score, date: new Date().toISOString()});
            history = history.slice(-10);
            try { localStorage.setItem(storageKey, JSON.stringify(history)); }
            catch { errorBox.textContent = 'Browser storage is unavailable. Keep this page open to retain your results.'; }
            renderDashboard();
            status.textContent = `Nice work! ${score.wpm} WPM with ${score.accuracy}% accuracy. Ready for another?`;
        }
    } catch (error) {
        if (thisRun === run) errorBox.textContent = `${error.message} Restart to try a new test.`;
    }
}

async function finish() {
    if (finished || busy) return;
    finished = true;
    busy = true;
    clearInterval(interval);
    input.disabled = true;
    status.textContent = 'Finishing your test…';
    await getScore(true);
    busy = false;
}

function tick() {
    const remaining = Math.max(0, 60 - Math.floor((performance.now() - started) / 1000));
    document.querySelector('#timer').textContent = `${String(Math.floor(remaining / 60)).padStart(2, '0')}:${String(remaining % 60).padStart(2, '0')}`;
    if (remaining === 0) void finish();
}

input.addEventListener('beforeinput', event => {
    if (started !== null && performance.now() - started >= 60000) { event.preventDefault(); void finish(); }
    if (event.data && !/^[\x20-\x7E]*$/.test(event.data)) event.preventDefault();
});
for (const name of ['paste', 'drop']) input.addEventListener(name, event => event.preventDefault());
input.addEventListener('input', () => {
    if (finished) return;
    if (started === null && input.value.length) {
        started = performance.now();
        interval = setInterval(tick, 100);
        document.querySelector('#timer-hint').textContent = 'Stay relaxed. Keep your rhythm.';
        status.textContent = 'You’re in the flow. Keep going.';
    }
    paint();
    if (started === null) return;
    if (input.value.length >= target.length) { void finish(); return; }
    if (performance.now() - lastScoreAt > 350) { lastScoreAt = performance.now(); void getScore(); }
});

document.querySelector('#restart').addEventListener('click', () => {
    run++;
    clearInterval(interval);
    started = null; finished = false; busy = false; lastScoreAt = 0;
    input.disabled = false; input.value = ''; passage.scrollTop = 0;
    document.querySelector('#wpm').textContent = '0';
    document.querySelector('#accuracy').textContent = '—';
    document.querySelector('#timer').textContent = '01:00';
    document.querySelector('#timer-hint').textContent = 'Your timer starts when you type';
    status.textContent = 'Fresh start. Find your rhythm.';
    errorBox.textContent = '';
    paint(); input.focus({preventScroll: true});
});

function renderDashboard() {
    if (!history.length) return;
    document.querySelector('#best').textContent = `${Math.max(...history.map(item => item.wpm))} WPM`;
    document.querySelector('#average').textContent = `${(history.reduce((sum, item) => sum + item.accuracy, 0) / history.length).toFixed(1)}%`;
    document.querySelector('#completed').textContent = history.length;
    const chart = document.querySelector('#chart'), table = document.querySelector('#history');
    chart.replaceChildren(); table.replaceChildren();
    const maximum = Math.max(1, ...history.map(item => item.wpm));
    history.forEach((item, index) => {
        const wrap = document.createElement('div'); wrap.className = 'bar-wrap';
        const value = document.createElement('small'); value.textContent = item.wpm;
        const bar = document.createElement('div'); bar.className = 'bar';
        bar.style.height = `${Math.max(3, item.wpm / maximum * 85)}px`;
        bar.title = `Test ${index + 1}: ${item.wpm} WPM`;
        const label = document.createElement('small'); label.textContent = index + 1;
        wrap.append(value, bar, label); chart.append(wrap);
    });
    [...history].reverse().forEach(item => {
        const row = document.createElement('tr');
        [new Date(item.date).toLocaleString(), `${item.wpm} WPM`, `${item.accuracy}%`, item.characters,
            `${(item.elapsed_ms / 1000).toFixed(1)}s`].forEach(value => {
            const cell = document.createElement('td'); cell.textContent = value; row.append(cell);
        });
        table.append(row);
    });
}

paint();
renderDashboard();
