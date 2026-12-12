import { request, pathId } from './api.js';
import { $, message, report, object } from './dom.js';

// ==========================================
// CONFIGURATION
// ==========================================

const ALLOW_BACKSPACE = false;

const MAX_EVENTS = 10000;

const MAX_BYTES = 1048576;

const SUBMISSION_GRACE_MS = 5000;

const WINDOW_SIZE = 240;

const STEP_SIZE = 120;

const LOOK_BEHIND = 40;

export const attemptKey = (id) => `tt.active.${id}`;

const clientClock = () => performance.timeOrigin + performance.now();

// ==========================================
// SAVE SERVER-ISSUED ATTEMPT
// ==========================================

export function saveAttempt(data, config) {
    const a = object(data, 'attempt');

    if (
        a.id == null ||
        typeof a.target_text !== 'string' ||
        !a.started_at ||
        !a.deadline_at ||
        !a.server_now
    ) {
        throw new Error('Start response is missing required attempt information.');
    }

    const serverTime = Date.parse(a.server_now);

    if (!Number.isFinite(serverTime)) {
        throw new Error('Invalid server clock.');
    }

    const active = {
        ...a,

        mode: a.mode ?? config.mode,

        difficulty: a.difficulty ?? config.difficulty,

        serverClockMs: serverTime,

        clientClockMs: clientClock(),
    };

    sessionStorage.setItem(attemptKey(a.id), JSON.stringify(active));

    sessionStorage.removeItem(attemptKey(a.id) + '.events');

    return a.id;
}

// ==========================================
// INITIALIZE TYPING ARENA
// ==========================================

export function initTyping() {
    const id = document.body.dataset.attemptId;

    const key = attemptKey(id);

    const eventKey = key + '.events';

    // ======================================
    // HTML ELEMENTS
    // ======================================

    const input = $('#typing-input');

    const submit = $('#submit-attempt');

    const cancel = $('#cancel-attempt');

    const status = $('#typing-status');

    const targetBox = $('#target');

    const countBox = $('#character-count');

    const progressBox = $('#typing-progress');

    const timerBox = $('#timer');

    const timerLabel = $('#timer-label');

    // ======================================
    // LOAD ACTIVE SESSION
    // ======================================

    let active;

    try {
        active = JSON.parse(sessionStorage.getItem(key));
    } catch {}

    // ======================================
    // INVALID SESSION RECOVERY
    // ======================================

    function invalidSession(reason) {
        input.disabled = true;

        submit.disabled = true;

        cancel.disabled = false;

        message(status, reason, 'error');

        cancel.addEventListener('click', async () => {
            cancel.disabled = true;

            try {
                await request(`/api/attempts/${pathId(id)}`, {
                    method: 'DELETE',
                });

                sessionStorage.removeItem(key);

                sessionStorage.removeItem(eventKey);

                location.assign('/practice');
            } catch (e) {
                report(status, e);

                cancel.disabled = false;
            }
        });

        const link = document.createElement('a');

        link.href = `/results/${pathId(id)}`;

        link.textContent = ' View stored result';

        status.append(link);
    }

    if (!active || String(active.id) !== String(id)) {
        invalidSession('No active attempt in this tab.');

        return;
    }

    // ======================================
    // SERVER TARGET AND CLOCK SYNCHRONIZATION
    // ======================================

    const target = active.target_text;

    const start = Date.parse(active.started_at);

    const deadline = Date.parse(active.deadline_at);

    const serverClock = active.serverClockMs;

    const initialClientClock = active.clientClockMs;

    function now() {
        if (!Number.isFinite(serverClock) || !Number.isFinite(initialClientClock)) {
            return NaN;
        }

        const elapsed = Math.max(0, clientClock() - initialClientClock);

        return Math.floor(serverClock + elapsed);
    }

    if (
        typeof target !== 'string' ||
        !target.length ||
        !Number.isFinite(start) ||
        !Number.isFinite(deadline) ||
        !Number.isFinite(now()) ||
        deadline <= start
    ) {
        invalidSession('Invalid server target or timing. Cancel and start a new attempt.');

        return;
    }

    // ======================================
    // SESSION STATE
    // ======================================

    let events = [];

    let typed = '';

    let busy = false;

    let finished = false;

    let countdownFinished = false;

    let tickHandle;

    let saveHandle = null;

    let dirty = false;

    let storageWarned = false;

    let lastTime = 0;

    let lastDisplayedSecond = -1;

    const encoder = new TextEncoder();

    const durationMs = deadline - start;

    // ======================================
    // DISABLE BROWSER CORRECTIONS
    // ======================================

    input.setAttribute('autocomplete', 'off');

    input.setAttribute('autocorrect', 'off');

    input.setAttribute('autocapitalize', 'off');

    input.spellcheck = false;

    input.maxLength = target.length;

    // ======================================
    // RESTORE PREVIOUS KEYBOARD EVENTS
    // ======================================

    try {
        const saved = sessionStorage.getItem(eventKey);

        const oldEvents = saved ? JSON.parse(saved) : [];

        if (!Array.isArray(oldEvents) || oldEvents.length > MAX_EVENTS) {
            throw new Error('Invalid saved events.');
        }

        for (const e of oldEvents) {
            const validCharacter =
                e?.type === 'char' && typeof e.char === 'string' && /^[\x20-\x7E]$/.test(e.char);

            const validBackspace = e?.type === 'backspace';

            if (
                !e ||
                e.seq !== events.length + 1 ||
                !Number.isInteger(e.t_ms) ||
                e.t_ms < lastTime ||
                e.t_ms > durationMs ||
                !(validCharacter || validBackspace)
            ) {
                throw new Error('Invalid saved event.');
            }

            if (validCharacter && typed.length >= target.length) {
                throw new Error('Saved input exceeds target length.');
            }

            events.push(e);

            if (e.type === 'backspace') {
                typed = typed.slice(0, -1);
            } else {
                typed += e.char;
            }

            lastTime = e.t_ms;
        }
    } catch {
        invalidSession('Saved typing events could not be recovered. Cancel and start again.');

        return;
    }

    // ======================================
    // PAYLOAD SIZE MONITORING
    // ======================================

    let payloadBytes = encoder.encode(JSON.stringify({ events })).length;

    if (payloadBytes > MAX_BYTES) {
        invalidSession('Saved typing events exceed the submission limit.');

        return;
    }

    // ======================================
    // OPTIMIZED PASSAGE RENDERING
    // ======================================

    let viewStart = -1;

    let viewEnd = -1;

    let spans = [];

    let lastRenderedText = null;

    function characterAt(index) {
        return target[index] ?? '';
    }

    // ======================================
    // UPDATE SUBMIT BUTTON
    // ======================================

    function updateSubmitState() {
        const time = now();

        const completedPractice = active.mode === 'practice' && typed.length >= target.length;

        submit.disabled =
            busy ||
            finished ||
            time < start ||
            time > deadline + SUBMISSION_GRACE_MS ||
            !(time >= deadline || completedPractice);
    }

    // ======================================
    // UPDATE TYPING INTERFACE
    // ======================================

    function update() {
        const cursor = typed.length;

        if (input.value !== typed) {
            input.value = typed;
        }

        if (input.selectionStart !== cursor || input.selectionEnd !== cursor) {
            input.setSelectionRange(cursor, cursor);
        }

        input.scrollTop = input.scrollHeight;

        // ==================================
        // RENDER VISIBLE PASSAGE ONLY
        // ==================================

        if (typed !== lastRenderedText) {
            let nextStart = Math.max(
                0,

                Math.floor(cursor / STEP_SIZE) * STEP_SIZE - LOOK_BEHIND,
            );

            const floor = Math.max(0, nextStart - 24);

            while (nextStart > floor && characterAt(nextStart - 1) !== ' ') {
                nextStart--;
            }

            const nextEnd = Math.min(
                target.length,

                nextStart + WINDOW_SIZE,
            );

            if (nextStart !== viewStart || nextEnd !== viewEnd) {
                viewStart = nextStart;

                viewEnd = nextEnd;

                spans = [];

                const fragment = document.createDocumentFragment();

                for (let i = viewStart; i < viewEnd; i++) {
                    const span = document.createElement('span');

                    spans.push(span);

                    fragment.appendChild(span);
                }

                targetBox.replaceChildren(fragment);
            }

            // ==============================
            // CHARACTER HIGHLIGHTING
            // ==============================

            for (let j = 0; j < spans.length; j++) {
                const i = viewStart + j;

                const span = spans[j];

                const char = characterAt(i);

                let cls = '';

                if (i < cursor) {
                    cls = typed[i] === target[i] ? 'correct' : 'wrong';
                } else if (i === cursor) {
                    cls = 'current';
                }

                if (span.textContent !== char) {
                    span.textContent = char;
                }

                if (span.className !== cls) {
                    span.className = cls;
                }
            }

            lastRenderedText = typed;

            // ==============================
            // AUTO-SCROLL TARGET
            // ==============================

            const current = spans[Math.min(cursor - viewStart, spans.length - 1)];

            if (current) {
                const box = targetBox.getBoundingClientRect();

                const rect = current.getBoundingClientRect();

                const padding = 16;

                if (rect.bottom > box.bottom - padding) {
                    targetBox.scrollTop += rect.bottom - box.bottom + padding;
                } else if (rect.top < box.top + padding) {
                    targetBox.scrollTop += rect.top - box.top - padding;
                }
            }

            // ==============================
            // CHARACTER COUNT
            // ==============================

            countBox.textContent = `${cursor} / ${target.length}`;

            progressBox.value = Math.min(
                100,

                (cursor / target.length) * 100,
            );
        }

        updateSubmitState();
    }

    // ======================================
    // SAVE TYPING EVENTS
    // ======================================

    function flushEvents() {
        if (saveHandle !== null) {
            clearTimeout(saveHandle);

            saveHandle = null;
        }

        if (!dirty) return;

        try {
            sessionStorage.setItem(
                eventKey,

                JSON.stringify(events),
            );

            dirty = false;
        } catch {
            if (!storageWarned) {
                storageWarned = true;

                message(
                    status,

                    'Local event recovery unavailable. Keep this tab open.',

                    'error',
                );
            }
        }
    }

    function scheduleSave() {
        dirty = true;

        if (saveHandle === null) {
            saveHandle = setTimeout(flushEvents, 300);
        }
    }

    function onVisibilityChange() {
        if (document.visibilityState === 'hidden') {
            flushEvents();
        }
    }

    window.addEventListener('pagehide', flushEvents);

    document.addEventListener(
        'visibilitychange',

        onVisibilityChange,
    );

    // ======================================
    // CLEAR SESSION STORAGE
    // ======================================

    function clean() {
        if (saveHandle !== null) {
            clearTimeout(saveHandle);
        }

        saveHandle = null;

        dirty = false;

        window.removeEventListener(
            'pagehide',

            flushEvents,
        );

        document.removeEventListener(
            'visibilitychange',

            onVisibilityChange,
        );

        sessionStorage.removeItem(key);

        sessionStorage.removeItem(eventKey);
    }

    // ======================================
    // STOP ACTIVE SESSION
    // ======================================

    function stop() {
        finished = true;

        clearInterval(tickHandle);

        input.disabled = true;

        submit.disabled = true;

        cancel.disabled = true;
    }

    // ======================================
    // CANCEL ATTEMPT
    // ======================================

    async function cancelAttempt() {
        if (busy || finished) return;

        const confirmed = window.confirm('Are you sure you want to cancel this typing assessment?');

        if (!confirmed) return;

        busy = true;

        cancel.disabled = true;

        submit.disabled = true;

        input.disabled = true;

        try {
            await request(
                `/api/attempts/${pathId(id)}`,

                {
                    method: 'DELETE',
                },
            );

            clean();

            stop();

            location.assign('/practice');
        } catch (e) {
            report(status, e);

            busy = false;

            cancel.disabled = false;

            input.disabled = now() < start || now() >= deadline || typed.length >= target.length;

            updateSubmitState();
        }
    }

    // ======================================
    // SUBMIT TYPING ATTEMPT
    // ======================================

    async function submitAttempt() {
        const time = now();

        if (busy || finished || time < start || time > deadline + SUBMISSION_GRACE_MS) {
            return;
        }

        const completedPractice = active.mode === 'practice' && typed.length >= target.length;

        if (time < deadline && !completedPractice) {
            return;
        }

        busy = true;

        input.disabled = true;

        submit.disabled = true;

        cancel.disabled = true;

        clearInterval(tickHandle);

        flushEvents();

        message(
            status,

            'Submitting recorded events...',
        );

        try {
            await request(
                `/api/attempts/${pathId(id)}`,

                {
                    method: 'PUT',

                    body: {
                        events,
                    },
                },
            );

            clean();

            stop();

            location.assign(`/results/${pathId(id)}`);
        } catch (e) {
            // ==============================
            // CHECK ALREADY-STORED RESULTS
            // ==============================

            try {
                const stored = object(
                    await request(`/api/attempts/${pathId(id)}`),

                    'attempt',

                    'result',
                );

                if (
                    stored.status === 'completed' ||
                    stored.completed_at ||
                    (stored.submitted_at && stored.wpm != null)
                ) {
                    clean();

                    stop();

                    location.assign(`/results/${pathId(id)}`);

                    return;
                }
            } catch {}

            // ==============================
            // SUBMISSION ERROR
            // ==============================

            busy = false;

            cancel.disabled = false;

            input.disabled = now() < start || now() >= deadline || typed.length >= target.length;

            updateSubmitState();

            message(
                status,

                `${e.message}. Check stored results before retrying.`,

                'error',
            );

            if (now() < deadline) {
                tickHandle = setInterval(tick, 100);
            }
        }
    }

    // ======================================
    // PREPARATION COUNTDOWN AND EXAM TIMER
    // ======================================

    function tick() {
        const time = now();

        if (busy || finished) return;

        // ==================================
        // PHASE 1: GET READY COUNTDOWN
        // ==================================

        if (time < start) {
            const remaining = Math.ceil((start - time) / 1000);

            input.disabled = true;

            submit.disabled = true;

            if (timerLabel) {
                timerLabel.textContent = 'STARTS IN';
            }

            if (remaining !== lastDisplayedSecond) {
                timerBox.textContent = String(remaining).padStart(2, '0');

                timerBox.style.color = 'var(--accent, #ff4655)';

                message(
                    status,

                    `GET READY — ${remaining}`,
                );

                lastDisplayedSecond = remaining;
            }

            return;
        }

        // ==================================
        // PHASE 2: GO! START THE EXAM
        // ==================================

        if (!countdownFinished && time < deadline) {
            countdownFinished = true;

            lastDisplayedSecond = -1;

            input.disabled = typed.length >= target.length;

            timerBox.style.color = '';

            if (timerLabel) {
                timerLabel.textContent = 'TIME LEFT';
            }

            message(
                status,

                'GO! Start typing.',
            );

            if (!input.disabled) {
                input.focus({
                    preventScroll: true,
                });
            }

            updateSubmitState();
        }

        // ==================================
        // PHASE 3: ACTUAL EXAM TIMER
        // ==================================

        const left = Math.max(
            0,

            Math.ceil((deadline - time) / 1000),
        );

        if (left !== lastDisplayedSecond) {
            const minutes = String(Math.floor(left / 60)).padStart(2, '0');

            const seconds = String(left % 60).padStart(2, '0');

            timerBox.textContent = `${minutes}:${seconds}`;

            lastDisplayedSecond = left;

            // ==============================
            // LAST 10 SECONDS WARNING
            // ==============================

            if (left <= 10) {
                timerBox.style.color = 'var(--accent, #ff4655)';
            } else {
                timerBox.style.color = '';
            }
        }

        // ==================================
        // PHASE 4: AUTOMATIC SUBMISSION
        // ==================================

        if (time >= deadline) {
            input.disabled = true;

            if (timerLabel) {
                timerLabel.textContent = 'TIME LEFT';
            }

            timerBox.textContent = '00:00';

            if (time <= deadline + SUBMISSION_GRACE_MS) {
                void submitAttempt();
            } else {
                clearInterval(tickHandle);

                submit.disabled = true;

                cancel.disabled = false;

                message(
                    status,

                    'Submission deadline expired. Check stored results or cancel.',

                    'error',
                );
            }
        }
    }

    // ======================================
    // CAPTURE KEYBOARD EVENTS
    // ======================================

    function capture(type, char) {
        const time = now();

        // ==================================
        // PREVENT INVALID INPUT
        // ==================================

        if (
            busy ||
            finished ||
            !countdownFinished ||
            time < start ||
            time >= deadline ||
            events.length >= MAX_EVENTS
        ) {
            return;
        }

        // ==================================
        // DISABLE BACKSPACE
        // ==================================

        if (type === 'backspace' && !ALLOW_BACKSPACE) {
            return;
        }

        // ==================================
        // VALIDATE CHARACTER
        // ==================================

        if (type !== 'char' && type !== 'backspace') {
            return;
        }

        if (type === 'char' && (typeof char !== 'string' || !/^[\x20-\x7E]$/.test(char))) {
            return;
        }

        // ==================================
        // PREVENT TYPING BEYOND THE TARGET
        // ==================================

        if (type === 'char' && typed.length >= target.length) {
            return;
        }

        // ==================================
        // INTEGER EVENT TIMESTAMP
        // ==================================

        const elapsedMs = Math.floor(time - start);

        const t = Math.min(
            durationMs,

            Math.max(lastTime, 0, elapsedMs),
        );

        // ==================================
        // CREATE EVENT OBJECT
        // ==================================

        const e = {
            seq: events.length + 1,

            t_ms: t,

            type,

            ...(type === 'char' ? { char } : {}),
        };

        // ==================================
        // PAYLOAD LIMIT
        // ==================================

        const addedBytes = encoder.encode(JSON.stringify(e)).length + (events.length ? 1 : 0);

        if (payloadBytes + addedBytes > MAX_BYTES) {
            message(
                status,

                'Event payload limit reached. Wait for submission.',

                'error',
            );

            return;
        }

        // ==================================
        // STORE KEYSTROKE
        // ==================================

        events.push(e);

        payloadBytes += addedBytes;

        lastTime = t;

        if (type === 'backspace') {
            typed = typed.slice(0, -1);
        } else {
            typed += char;
        }

        scheduleSave();

        update();

        // ==================================
        // TARGET COMPLETED
        // ==================================

        if (typed.length >= target.length) {
            input.disabled = true;

            if (active.mode === 'practice') {
                message(
                    status,

                    'Passage completed! Click Submit to view your results.',
                );
            } else {
                message(
                    status,

                    'Benchmark completed. Wait for the timer to finish.',
                );
            }

            updateSubmitState();
        }
    }

    // ======================================
    // PHYSICAL KEYBOARD INPUT
    // ======================================

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Tab' || e.key === 'Escape') {
            return;
        }

        e.preventDefault();

        if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) {
            return;
        }

        if (e.key === 'Backspace') {
            if (ALLOW_BACKSPACE) {
                capture('backspace');
            }

            return;
        }

        if (/^[\x20-\x7E]$/.test(e.key)) {
            capture('char', e.key);
        }
    });

    // ======================================
    // PREVENT COPY-PASTE INPUT
    // ======================================

    for (const name of ['paste', 'drop', 'cut']) {
        input.addEventListener(
            name,

            (e) => e.preventDefault(),
        );
    }

    // ======================================
    // MOBILE KEYBOARD INPUT
    // ======================================

    input.addEventListener('beforeinput', (e) => {
        e.preventDefault();

        if (e.isComposing) return;

        if (e.inputType === 'deleteContentBackward') {
            if (ALLOW_BACKSPACE) {
                capture('backspace');
            }

            return;
        }

        if (e.inputType === 'insertText' && /^[\x20-\x7E]$/.test(e.data ?? '')) {
            capture('char', e.data);
        }
    });

    // ======================================
    // PREVENT CURSOR MANIPULATION
    // ======================================

    input.addEventListener('input', update);

    input.addEventListener('click', () => {
        input.setSelectionRange(
            typed.length,

            typed.length,
        );
    });

    // ======================================
    // DISPLAY SESSION INFORMATION
    // ======================================

    $('#test-difficulty').textContent = active.difficulty ?? '—';

    // ======================================
    // BUTTON EVENTS
    // ======================================

    submit.addEventListener(
        'click',

        submitAttempt,
    );

    cancel.addEventListener(
        'click',

        cancelAttempt,
    );

    // ======================================
    // INITIAL PREPARATION STATE
    // ======================================

    input.disabled = true;

    submit.disabled = true;

    cancel.disabled = false;

    if (timerLabel) {
        timerLabel.textContent = 'STARTS IN';
    }

    message(
        status,

        'Get ready. Your typing assessment is about to begin.',
    );

    update();

    // ======================================
    // START COUNTDOWN
    // ======================================

    tickHandle = setInterval(tick, 100);

    tick();
}
