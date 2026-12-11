import { request, pathId } from './api.js';
import { $, message, report, object } from './dom.js';

export const attemptKey = (id) => `tt.active.${id}`;

// ==========================================
// SAVE SERVER-ISSUED ATTEMPT
// ==========================================

export function saveAttempt(data, config) {
    const a = object(data, 'attempt');

    if (a.id == null || typeof a.target_text !== 'string' || !a.started_at || !a.deadline_at) {
        throw new Error('Start response is missing required attempt information.');
    }

    const active = {
        ...a,
        mode: a.mode ?? config.mode,
        difficulty: a.difficulty ?? config.difficulty,
    };

    sessionStorage.setItem(attemptKey(a.id), JSON.stringify(active));

    return a.id;
}

// ==========================================
// INITIALIZE TYPING ARENA
// ==========================================

export function initTyping() {
    const id = document.body.dataset.attemptId;

    const key = attemptKey(id);
    const eventKey = key + '.events';

    const input = $('#typing-input');
    const submit = $('#submit-attempt');
    const cancel = $('#cancel-attempt');
    const status = $('#typing-status');

    const targetBox = $('#target');
    const countBox = $('#character-count');
    const progressBox = $('#typing-progress');
    const timerBox = $('#timer');

    let active;

    input.disabled = true;
    submit.disabled = true;

    try {
        active = JSON.parse(sessionStorage.getItem(key));
    } catch {}

    if (!active || String(active.id) !== String(id)) {
        message(
            status,
            'No active attempt in this tab. Return to setup or view a stored result.',
            'error',
        );

        const link = document.createElement('a');

        link.href = `/results/${pathId(id)}`;
        link.textContent = ' View stored result';

        status.append(link);
        return;
    }

    // ==========================================
    // SERVER TARGET AND TIMING
    // ==========================================

    const target = active.target_text;
    const start = Date.parse(active.started_at);
    const deadline = Date.parse(active.deadline_at);

    const now = () => Date.now();

    if (
        typeof target !== 'string' ||
        !target.length ||
        !Number.isFinite(start) ||
        !Number.isFinite(deadline) ||
        deadline <= start
    ) {
        message(status, 'Invalid server target or timing. Cancel and start again.', 'error');

        cancel.disabled = false;

        cancel.addEventListener('click', async () => {
            try {
                await request(`/api/attempts/${pathId(id)}`, { method: 'DELETE' });

                sessionStorage.removeItem(key);
                sessionStorage.removeItem(eventKey);

                location.assign('/practice');
            } catch (e) {
                report(status, e);
            }
        });

        return;
    }

    // ==========================================
    // SESSION CONFIGURATION
    // ==========================================

    // Backend replay counts wrong keystrokes even after valid corrections in both modes.

    const maxEvents = 10000;
    const MAX_BYTES = 1048576;

    const encoder = new TextEncoder();

    let events = [];
    let typed = '';

    let busy = false;
    let finished = false;

    let tickHandle;
    let saveHandle = null;

    let dirty = false;
    let storageWarned = false;
    let lastTime = 0;
    let recoveryInvalid = false;

    // ==========================================
    // RESTORE PREVIOUS EVENTS
    // ==========================================

    try {
        const old = JSON.parse(sessionStorage.getItem(eventKey));

        if (Array.isArray(old)) {
            if(old.length>maxEvents)recoveryInvalid=true;
            for (const e of old.slice(0, maxEvents)) {
                if (
                    !e ||
                    (e.type === 'char' && typed.length >= target.length) ||
                    e.seq !== events.length + 1 ||
                    !Number.isInteger(e.t_ms) ||
                    e.t_ms < lastTime ||
                    e.t_ms > deadline - start ||
                    !(
                        e.type === 'backspace' ||
                        (e.type === 'char' &&
                            typeof e.char === 'string' &&
                            /^[\x20-\x7E]$/.test(e.char))
                    )
                ) {
                    recoveryInvalid = true;
                    break;
                }

                events.push(e);

                typed = e.type === 'backspace' ? typed.slice(0, -1) : typed + e.char;

                lastTime = e.t_ms;
            }
        }
    } catch {}

    let payloadBytes = encoder.encode(JSON.stringify({ events })).length;

    // ==========================================
    // OPTIMIZED PASSAGE RENDERING
    // ==========================================

    const WINDOW_SIZE = 240;
    const STEP_SIZE = 120;
    const LOOK_BEHIND = 40;

    let viewStart = -1;
    let viewEnd = -1;

    let spans = [];
    let lastRenderedText = null;

    function characterAt(index) {
        return target[index] ?? typed[index] ?? '';
    }

    // ==========================================
    // SUBMISSION AVAILABILITY
    // ==========================================

    function canSubmitEarly() {
        return active.mode === 'practice' && typed.length >= target.length;
    }

    function updateSubmitState() {
        const time = now();

        submit.disabled =
            recoveryInvalid || busy || finished || time > deadline + 5000 || !(time >= deadline || canSubmitEarly());
    }

    // ==========================================
    // UPDATE TYPING DISPLAY
    // ==========================================

    function update() {
        const cursor = typed.length;

        // Restore authoritative input buffer.
        if (input.value !== typed) {
            input.value = typed;
        }

        if (input.selectionStart !== cursor || input.selectionEnd !== cursor) {
            input.setSelectionRange(cursor, cursor);
        }

        input.scrollTop = input.scrollHeight;

        // Avoid unnecessary rendering.
        if (typed !== lastRenderedText) {
            const total = Math.max(target.length, typed.length);

            let nextStart = Math.max(0, Math.floor(cursor / STEP_SIZE) * STEP_SIZE - LOOK_BEHIND);

            // Avoid starting in the middle of a word.
            const floor = Math.max(0, nextStart - 24);

            while (nextStart > floor && characterAt(nextStart - 1) !== ' ') {
                nextStart--;
            }

            const nextEnd = Math.min(total, nextStart + WINDOW_SIZE);

            // Rebuild only when visible window changes.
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

            // Apply character feedback.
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

            // ==========================================
            // AUTOMATIC PASSAGE SCROLLING
            // ==========================================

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

            // Update progress indicators.
            countBox.textContent = `${cursor} / ${target.length}`;

            progressBox.value = Math.min(100, (cursor / target.length) * 100);
        }

        updateSubmitState();
    }

    // ==========================================
    // OPTIMIZED EVENT STORAGE
    // ==========================================

    function flushEvents() {
        if (saveHandle !== null) {
            clearTimeout(saveHandle);
            saveHandle = null;
        }

        if (!dirty) return;

        try {
            sessionStorage.setItem(eventKey, JSON.stringify(events));

            dirty = false;
        } catch {
            if (!storageWarned) {
                storageWarned = true;

                message(
                    status,
                    'Local event recovery storage unavailable. Keep this tab open.',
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

    document.addEventListener('visibilitychange', onVisibilityChange);

    // ==========================================
    // CLEAR ATTEMPT STORAGE
    // ==========================================

    function clean() {
        if (saveHandle !== null) {
            clearTimeout(saveHandle);
        }

        saveHandle = null;
        dirty = false;

        window.removeEventListener('pagehide', flushEvents);

        document.removeEventListener('visibilitychange', onVisibilityChange);

        sessionStorage.removeItem(key);
        sessionStorage.removeItem(eventKey);
    }

    // ==========================================
    // STOP TYPING SESSION
    // ==========================================

    function stop() {
        finished = true;

        clearInterval(tickHandle);

        input.disabled = true;
        submit.disabled = true;
        cancel.disabled = true;
    }

    // ==========================================
    // CANCEL ATTEMPT
    // ==========================================

    async function cancelAttempt() {
        if (busy || finished) return;

        busy = true;

        cancel.disabled = true;
        input.disabled = true;
        submit.disabled = true;

        try {
            await request(`/api/attempts/${pathId(id)}`, { method: 'DELETE' });

            clean();
            stop();

            location.assign('/practice');
        } catch (e) {
            report(status, e);

            busy = false;

            cancel.disabled = false;

            input.disabled = recoveryInvalid || now() >= deadline;

            updateSubmitState();
        }
    }

    // ==========================================
    // SUBMIT TYPING EVENTS
    // ==========================================

    async function submitAttempt() {
        if (recoveryInvalid || busy || finished || now() > deadline + 5000) {
            return;
        }

        if (now() < deadline && !canSubmitEarly()) {
            return;
        }

        busy = true;

        input.disabled = true;
        submit.disabled = true;
        cancel.disabled = true;

        clearInterval(tickHandle);

        flushEvents();

        message(status, 'Submitting recorded events…');

        try {
            // Only raw events are submitted.
            // Official scoring happens on the backend.

            await request(`/api/attempts/${pathId(id)}`, {
                method: 'PUT',
                body: { events },
            });

            clean();
            stop();

            location.assign(`/results/${pathId(id)}`);
        } catch (e) {
            // Recover results if storage succeeded
            // but the response failed.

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

            report(status, e);

            busy = false;

            cancel.disabled = false;
            input.disabled = now() >= deadline;

            updateSubmitState();

            message(status, `${e.message}. Check stored result before retrying.`, 'error');

            if (now() < deadline) {
                tickHandle = setInterval(tick, 100);
            }
        }
    }

    // ==========================================
    // SERVER-CONTROLLED COUNTDOWN TIMER
    // ==========================================

    let lastDisplayedSecond = -1;

    function tick() {
        const time = now();

        const left = Math.max(0, Math.ceil((deadline - time) / 1000));

        // Update only when displayed seconds change.
        if (left !== lastDisplayedSecond) {
            const minutes = String(Math.floor(left / 60)).padStart(2, '0');

            const seconds = String(left % 60).padStart(2, '0');

            timerBox.textContent = `${minutes}:${seconds}`;

            lastDisplayedSecond = left;
        }

        // Automatic submission at server deadline.
        if (time >= deadline && !busy && !finished) {
            input.disabled = true;

            if (time <= deadline + 5000) {
                void submitAttempt();
            } else {
                clearInterval(tickHandle);

                submit.disabled = true;

                message(
                    status,
                    'Deadline grace period expired. Check stored results or cancel.',
                    'error',
                );
            }
        }
    }

    // ==========================================
    // CAPTURE KEYSTROKE EVENTS
    // ==========================================

    function capture(type, char) {
        const time = now();

        if (recoveryInvalid || busy || finished || time >= deadline || time < start || events.length >= maxEvents) {
            return;
        }

        // Full targets still allow backspace and correction, never overflow.
        if (type === 'char' && typed.length >= target.length) return;
        // ==========================================
        // PRESERVE AUTHORIZED CORRECTIONS
        // ==========================================

        // Accept only supported event types.
        if (type !== 'char' && type !== 'backspace') {
            return;
        }

        // Validate printable ASCII characters.
        if (type === 'char' && (typeof char !== 'string' || !/^[\x20-\x7E]$/.test(char))) {
            return;
        }

        const t = Math.min(deadline - start, Math.max(lastTime, 0, time - start));

        const e = {
            seq: events.length + 1,
            t_ms: t,
            type,
            ...(type === 'char' ? { char } : {}),
        };

        // Track payload size incrementally.
        const addedBytes = encoder.encode(JSON.stringify(e)).length + (events.length ? 1 : 0);

        if (payloadBytes + addedBytes > MAX_BYTES) {
            message(status, 'Event payload limit reached. Wait for submission.', 'error');

            return;
        }

        events.push(e);

        payloadBytes += addedBytes;
        lastTime = t;

        typed = type === 'backspace' ? typed.slice(0, -1) : typed + char;

        scheduleSave();
        update();
    }

    // ==========================================
    // PHYSICAL KEYBOARD INPUT
    // ==========================================

    input.addEventListener('keydown', (e) => {
        // Preserve keyboard accessibility.
        if (e.key === 'Tab' || e.key === 'Escape') {
            return;
        }

        e.preventDefault();

        // Prevent shortcuts and arbitrary edits.
        if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) {
            return;
        }

        // Manual corrections remain part of the authoritative event stream.
        if (e.key === 'Backspace') {
            capture('backspace');
            return;
        }

        // Accept valid typing characters only.
        if (/^[\x20-\x7E]$/.test(e.key)) {
            capture('char', e.key);
        }
    });

    // ==========================================
    // PREVENT PASTE, DROP AND CUT
    // ==========================================

    for (const name of ['paste', 'drop', 'cut']) {
        input.addEventListener(name, (e) => e.preventDefault());
    }

    // ==========================================
    // MOBILE KEYBOARD INPUT
    // ==========================================

    input.addEventListener('beforeinput', (e) => {
        e.preventDefault();

        if (e.isComposing) return;

        if (e.inputType === 'deleteContentBackward') {
            capture('backspace');
            return;
        }

        if (e.inputType === 'insertText' && /^[\x20-\x7E]$/.test(e.data ?? '')) {
            capture('char', e.data);
        }
    });

    // Restore input if a browser changes it directly.
    input.addEventListener('input', update);

    // Keep the cursor at the end.
    input.addEventListener('click', () => {
        input.setSelectionRange(typed.length, typed.length);
    });

    // ==========================================
    // START TYPING SESSION
    // ==========================================

    $('#test-difficulty').textContent = active.difficulty ?? '—';

    // Disable browser spelling correction.
    input.setAttribute('autocomplete', 'off');
    input.setAttribute('autocorrect', 'off');
    input.setAttribute('autocapitalize', 'off');

    input.spellcheck = false;

    submit.addEventListener('click', submitAttempt);

    cancel.addEventListener('click', cancelAttempt);

    if(recoveryInvalid){
        input.disabled=true;
        submit.disabled=true;
        cancel.disabled=false;
        message(status,'Saved events are invalid. Cancel this attempt and start again.','error');
        return;
    }

    input.disabled = now() >= deadline;

    cancel.disabled = false;

    message(
        status,
        'Type the target in order. Backspace corrections are recorded; paste and automatic corrections are disabled. The server deadline controls submission.',
    );

    update();

    if (!input.disabled) {
        input.focus({
            preventScroll: true,
        });
    }

    tickHandle = setInterval(tick, 100);

    tick();
}
