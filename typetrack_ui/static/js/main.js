import { request, refreshCsrf, logout, q, pathId } from './api.js';

import {
    $,
    $$,
    formValues,
    unwrap,
    object,
    rows,
    pick,
    show,
    percent,
    el,
    message,
    report,
    metrics,
    table,
    options,
    action,
    submit,
    chart,
    classLabel,
    studentName,
    demoName,
    attemptColumns,
    rankColumns,
} from './dom.js';

import { saveAttempt, initTyping } from './typing.js';

// ==========================================
// APPLICATION CONFIGURATION
// ==========================================

const page = document.body.dataset.page;
const required = document.body.dataset.requiredRole;
const preview = document.body.dataset.preview === 'true';

const fail = (e) => report('#global-notice', e);

const userRole = (u) => String(u.role ?? '').toLowerCase();

const dashboard = (role) =>
    role === 'student'
        ? '/student/dashboard'
        : role === 'instructor'
          ? '/instructor/dashboard'
          : null;

const classes = async () => rows(await request('/api/classes'), 'classes');

const classPath = (id, part) => `/api/classes/${pathId(id)}/${part}`;

// ==========================================
// PERFORMANCE METRICS
// ==========================================

const progressMetrics = (d) => {
    const s = object(d, 'summary', 'statistics');

    return [
        ['Best speed', pick(s, 'best_wpm', 'max_wpm'), 'WPM'],
        ['Average accuracy', pick(s, 'average_accuracy', 'avg_accuracy', 'mean_accuracy'), '%'],
        [
            'Completed attempts',
            pick(s, 'total_attempts', 'attempt_count', 'completed_attempts', 'count'),
            'TESTS',
        ],
        ['WPM change', pick(s, 'wpm_change', 'improvement'), 'WPM'],
    ];
};

// ==========================================
// AUTHENTICATION
// ==========================================

const authPages = () => {
    // Password visibility
    $$('[data-password]').forEach((b) => {
        b.onclick = () => {
            const i = b.parentElement.querySelector('input');

            i.type = i.type === 'password' ? 'text' : 'password';

            b.textContent = i.type === 'password' ? 'Show' : 'Hide';
        };
    });

    // Preview mode
    if (preview) {
        for (const f of $$('form')) {
            f.addEventListener('submit', (e) => {
                e.preventDefault();

                message(
                    '#form-message',
                    'Connect this frontend to the Flask backend to enable authentication.',
                    'error',
                );
            });
        }

        return;
    }

    // Login
    if (page === 'login') {
        submit('#login-form', async (data) => {
            await request('/api/auth/login', {
                method: 'POST',
                body: data,
            });

            await refreshCsrf();

            const u = object(await request('/api/me'), 'user');

            const dest = dashboard(userRole(u));

            if (!dest) {
                throw new Error('Unrecognized account role. Verify the /api/me contract.');
            }

            location.assign(dest);
        });
    }

    // Registration
    if (page === 'register') {
        submit('#register-form', async (data) => {
            await request('/api/users', {
                method: 'POST',
                body: data,
            });

            location.assign('/login');
        });
    }
};

// ==========================================
// SHARED NAVIGATION
// ==========================================

function common() {
    // Active navigation
    $$('[data-match]').forEach((a) => {
        if (a.dataset.match.split(',').includes(page)) {
            a.classList.add('active');
            a.setAttribute('aria-current', 'page');
        }
    });

    // Mobile sidebar
    $('#menu-toggle')?.addEventListener('click', () => {
        const open = $('#sidebar').classList.toggle('open');

        $('#menu-toggle').setAttribute('aria-expanded', String(open));
    });

    // Dictionary dialog
    const open = () => $('#dictionary-dialog').showModal();

    $('#open-dictionary')?.addEventListener('click', open);

    $$('[data-dictionary]').forEach((b) => {
        b.addEventListener('click', open);
    });

    // Dictionary API
    if ($('#dictionary-form')) {
        submit(
            '#dictionary-form',
            async ({ word }) => {
                if (preview) {
                    throw new Error('Dictionary API not connected.');
                }

                const d = object(
                    await request(`/api/dictionary/${pathId(word.trim())}`),
                    'dictionary',
                    'entry',
                );

                const out = $('#dictionary-output');

                out.replaceChildren(el('h3', d.word ?? word), el('p', d.phonetic ?? ''));

                let defs = rows(d, 'definitions');

                if (!defs.length && Array.isArray(d.meanings)) {
                    defs = d.meanings.flatMap((m) => m.definitions ?? []);
                }

                for (const item of defs.slice(0, 3)) {
                    out.append(
                        el('p', typeof item === 'string' ? item : pick(item, 'definition', 'text')),
                    );
                }

                out.append(
                    el(
                        'p',
                        `Source: ${show(pick(d, 'source', 'provider'))} · Cached: ${show(d.cached)} · Stale: ${show(d.stale)}`,
                    ),
                );
            },
            '#dictionary-output',
        );
    }

    // Logout
    $('#logout')?.addEventListener('click', async () => {
        if (preview) {
            location.assign('/login');
            return;
        }

        try {
            await logout();

            for (const k of Object.keys(sessionStorage)) {
                if (k.startsWith('tt.active.')) {
                    sessionStorage.removeItem(k);
                }
            }

            location.assign('/login');
        } catch (e) {
            fail(e);
        }
    });
}

// ==========================================
// STUDENT DASHBOARD
// ==========================================

async function student(u) {
    if ($('#welcome')) {
        $('#welcome').textContent = `WELCOME, ${u.full_name ?? u.name ?? 'STUDENT'}.`;
    }

    metrics('#student-metrics', progressMetrics({}));

    async function loadClasses() {
        const c = await classes();
        const target = $('#student-classes');

        target.replaceChildren();

        if (!c.length) {
            target.append(el('p', 'No joined classes.'));
        } else {
            c.forEach((x) => {
                target.append(el('p', classLabel(x)));
            });
        }
    }

    // Join classroom
    submit(
        '#join-form',
        async (data) => {
            await request('/api/class-memberships', {
                method: 'POST',
                body: data,
            });

            message('#join-message', 'Class joined.', 'success');

            $('#join-form').reset();

            await loadClasses();
        },
        '#join-message',
    );

    // Load dashboard analytics
    await Promise.allSettled([
        loadClasses().catch((e) => report('#student-classes', e)),

        request('/api/me/progress')
            .then((d) => {
                metrics('#student-metrics', progressMetrics(d));

                chart('#dashboard-chart', '/api/me/charts/wpm.png');
            })
            .catch((e) => {
                message('#dashboard-chart', `Analytics unavailable: ${e.message}`, 'error');
            }),
    ]);
}

// ==========================================
// PRACTICE SETUP AND TYPING SESSION
// ==========================================

async function practice() {
    const f = $('#practice-form');

    const wanted = new URLSearchParams(location.search).get('mode');

    if (wanted === 'ranked') {
        f.elements.mode.value = 'ranked';
    }

    let loadVersion = 0;

    // Update available passages and settings
    async function change() {
        const data = formValues(f);
        const ranked = data.mode === 'ranked';

        $('#passage-field').hidden = ranked;

        f.elements.text_id.disabled = ranked;
        f.elements.text_id.required = !ranked;
        f.elements.class_id.required = ranked;

        $('#class-hint').textContent = ranked ? '(required)' : '(optional)';

        if (ranked) {
            f.elements.duration_seconds.value = '60';
        }

        f.elements.duration_seconds.disabled = ranked;

        message(
            '#mode-notice',
            ranked
                ? 'Ranked: fixed 60 seconds, server-selected benchmark. At least 90% accuracy required for eligibility.'
                : 'Practice: choose a passage and 30, 60 or 120 seconds.',
        );

        const version = ++loadVersion;

        if (!ranked && !preview) {
            try {
                const d = await request(
                    q('/api/practice-texts', {
                        difficulty: data.difficulty,
                        mode: 'practice',
                    }),
                );

                if (version === loadVersion) {
                    options(
                        '#practice-text',
                        rows(d, 'practice_texts', 'texts', 'passages'),
                        (x) => x.title ?? x.name,
                    );
                }
            } catch (e) {
                if (version === loadVersion) {
                    report('#form-message', e);
                }
            }
        }
    }

    // Monitor mode and difficulty
    f.addEventListener('change', (e) => {
        if (['mode', 'difficulty'].includes(e.target.name)) {
            void change();
        }
    });

    // ==========================================
    // START TYPING TEST
    // ==========================================

    submit(f, async (data) => {
        if (preview) {
            throw new Error('Typing engine not connected.');
        }

        const body = {
            mode: data.mode,
            difficulty: data.difficulty,

            duration_seconds: data.mode === 'ranked' ? 60 : Number(data.duration_seconds),
        };

        if (data.class_id) {
            body.class_id = Number(data.class_id);
        }

        if (data.mode === 'practice') {
            body.text_id = Number(data.text_id);
        }

        // Wait for user confirmation before starting.
        // No attempt is created if the user cancels.

        const confirmed = window.confirm(
            'Ready to start your typing test?\n\n' +
                'Mode: ' +
                body.mode.toUpperCase() +
                '\n' +
                'Difficulty: ' +
                body.difficulty.toUpperCase() +
                '\n' +
                'Duration: ' +
                body.duration_seconds +
                ' seconds\n\n' +
                'The timer starts when the server creates your attempt.\n\n' +
                'Select OK when you are ready.',
        );

        if (!confirmed) {
            return;
        }

        // Create the server-controlled typing attempt
        const a = await request('/api/attempts', {
            method: 'POST',
            body,
        });

        // Save attempt information
        const id = saveAttempt(a, body);

        // Redirect to typing arena
        location.assign(`/typing-test/${pathId(id)}`);
    });

    await change();

    if (!preview) {
        options('#practice-class', await classes(), classLabel);
    }
}

// ==========================================
// TYPING RESULTS
// ==========================================

async function results() {
    const id = document.body.dataset.attemptId;

    const a = object(await request(`/api/attempts/${pathId(id)}`), 'attempt', 'result');

    const s = a.metrics ?? a.scores ?? a;

    metrics('#result-metrics', [
        ['Speed', pick(s, 'wpm', 'words_per_minute'), 'WPM'],

        ['Accuracy', pick(s, 'accuracy', 'accuracy_percent'), '%'],

        [
            'Keystrokes',
            pick(s, 'total_keystrokes', 'keystrokes', 'total_scored_keystrokes'),
            'KEYS',
        ],

        ['Correct', pick(s, 'correct_keystrokes', 'correct_count', 'correct_chars'), 'KEYS'],

        [
            'Incorrect',
            pick(s, 'incorrect_keystrokes', 'incorrect_count', 'incorrect_chars'),
            'KEYS',
        ],

        [
            'Rank eligibility',
            pick(a, 'rank_eligible', 'eligible', 'eligible_for_ranking') ??
                pick(s, 'rank_eligible', 'eligible'),
            'RANKED',
        ],
    ]);

    message('#result-state', `Stored attempt ${id} · ${show(a.status)} · ${show(a.mode)}`);

    table(
        '#result-errors',
        [
            ['Expected', 'expected'],
            ['Actual', 'actual'],
            ['Count', 'count'],
        ],
        rows(a, 'character_errors', 'errors', 'error_pairs'),
        'No character errors returned.',
    );
}

// ==========================================
// STUDENT PROGRESS AND ANALYTICS
// ==========================================

async function progress() {
    let current = 1;

    const f = $('#progress-filter');

    metrics('#progress-metrics', progressMetrics({}));

    async function load() {
        const filters = formValues(f);

        const d = unwrap(
            await request(
                q('/api/me/progress', {
                    ...filters,
                    page: current,
                }),
            ),
        );

        metrics('#progress-metrics', progressMetrics(d));

        table('#history', attemptColumns, rows(d, 'history', 'attempts'));

        const p = d.pagination ?? d.history ?? d;

        $('#page-number').textContent = `Page ${current}`;

        $('#previous-page').disabled = current <= 1;

        $('#next-page').disabled = !(p.has_next ?? Number(p.total_pages ?? p.pages) > current);

        // Performance charts
        for (const kind of ['wpm', 'accuracy', 'errors']) {
            chart(`#chart-${kind}`, q(`/api/me/charts/${kind}.png`, filters));
        }
    }

    submit(
        f,
        async () => {
            current = 1;
            await load();
        },
        '#global-notice',
    );

    // Previous page
    $('#previous-page').onclick = async () => {
        current--;

        try {
            await load();
        } catch (e) {
            current++;
            fail(e);
        }
    };

    // Next page
    $('#next-page').onclick = async () => {
        current++;

        try {
            await load();
        } catch (e) {
            current--;
            fail(e);
        }
    };

    await load();
}

// ==========================================
// LEADERBOARD AND RANKINGS
// ==========================================

async function rankings() {
    const f = $('#rank-filter');

    const c = await classes();

    options('#rank-class', c, classLabel);

    async function load(data) {
        if (!data.class_id) {
            message('#rank-benchmark', 'Join a class to view rankings.');

            table('#rank-table', rankColumns, []);

            return;
        }

        const d = unwrap(
            await request(
                q(classPath(data.class_id, 'leaderboard'), { difficulty: data.difficulty }),
            ),
        );

        const list = rows(d, 'leaderboard', 'rankings', 'entries');

        const b = d.benchmark ?? d;

        message(
            '#rank-benchmark',
            `Benchmark: ${show(pick(b, 'benchmark_key', 'key'))} · Revision: ${show(pick(b, 'revision', 'benchmark_revision'))}`,
        );

        table('#rank-table', rankColumns, list, 'No eligible ranked attempts.');

        // Top three leaderboard podium
        const node = $('#podium');

        node.replaceChildren();

        for (const n of [2, 1, 3]) {
            const r = list.find((x) => Number(x.rank) === n);

            const item = el('div', String(n).padStart(2, '0'));

            item.append(
                el('small', r ? demoName(r) : 'Unassigned'),

                el('small', r ? `${show(r.wpm)} WPM` : '—'),
            );

            node.append(item);
        }
    }

    submit(f, load, '#rank-benchmark');

    if (c.length) {
        f.elements.class_id.value = c[0].id;

        await load(formValues(f));
    } else {
        await load({});
    }
}

// ==========================================
// INSTRUCTOR DASHBOARD
// ==========================================

async function instructor(u) {
    $('#welcome').textContent = `COMMAND CENTER // ${u.full_name ?? u.name ?? 'INSTRUCTOR'}`;

    const f = $('#statistics-filter');
    const c = await classes();

    options('#statistics-class', c, classLabel);

    const stat = (s) => [
        ['Students', pick(s, 'student_count', 'total_students'), 'STUDENTS'],

        ['Attempts', pick(s, 'attempt_count', 'total_attempts', 'count'), 'TESTS'],

        ['Mean WPM', pick(s, 'mean_wpm', 'avg_wpm'), 'WPM'],

        ['Mean accuracy', pick(s, 'mean_accuracy', 'avg_accuracy'), '%'],

        ['WPM variance', pick(s, 'wpm_variance', 'variance_wpm'), ''],

        ['Accuracy variance', pick(s, 'accuracy_variance', 'variance_accuracy'), ''],
    ];

    metrics('#statistics-metrics', stat({}));

    async function load(data) {
        if (!data.class_id) {
            return;
        }

        const d = unwrap(
            await request(
                q(classPath(data.class_id, 'statistics'), { difficulty: data.difficulty }),
            ),
        );

        metrics('#statistics-metrics', stat(object(d, 'summary', 'statistics')));

        table(
            '#statistics-table',
            [
                ['Student', demoName],

                ['Attempts', (r) => pick(r, 'attempt_count', 'count', 'total_attempts')],

                ['Mean WPM', (r) => pick(r, 'mean_wpm', 'avg_wpm')],

                ['Mean accuracy', (r) => percent(pick(r, 'mean_accuracy', 'avg_accuracy'))],
            ],

            rows(d, 'students', 'per_student', 'student_statistics'),
        );
    }

    submit(f, load, '#global-notice');

    if (c.length) {
        f.elements.class_id.value = c[0].id;

        await load(formValues(f));
    } else {
        table('#statistics-table', rankColumns, [], 'Create a class first.');
    }
}

// ==========================================
// CLASS MANAGEMENT
// ==========================================

async function classManagement() {
    let list = [];
    let reportPage = 1;

    const select = $('#owned-class');
    const f = $('#report-filter');

    const selected = () => list.find((x) => String(x.id) === select.value);

    // Load instructor classrooms
    async function loadClasses() {
        list = await classes();

        options(select, list, classLabel);

        if (!select.value && list.length) {
            select.value = list[0].id;
        }

        await change();
    }

    // Load student attempts
    async function attempts() {
        const c = selected();

        if (!c) return;

        const d = unwrap(
            await request(
                q(classPath(c.id, 'attempts'), {
                    ...formValues(f),
                    page: reportPage,
                }),
            ),
        );

        if (selected()?.id !== c.id) return;

        table(
            '#attempts-table',
            [['Student', demoName], ...attemptColumns],
            rows(d, 'attempts', 'history'),
        );

        const p = d.pagination ?? d;

        $('#report-page').textContent = `Page ${reportPage}`;

        $('#report-prev').disabled = reportPage <= 1;

        $('#report-next').disabled = !(p.has_next ?? Number(p.total_pages ?? p.pages) > reportPage);
    }

    // Load class leaderboard
    async function rank() {
        const c = selected();

        if (!c) return;

        const d = await request(
            q(classPath(c.id, 'leaderboard'), {
                difficulty: $('#class-rank-difficulty').value,
            }),
        );

        if (selected()?.id === c.id) {
            table('#class-rank-table', rankColumns, rows(d, 'leaderboard', 'rankings', 'entries'));
        }
    }

    // Change selected class
    async function change() {
        const c = selected();

        $('#class-code').textContent = show(c?.join_code);

        $('#copy-code').disabled = !c?.join_code;

        reportPage = 1;

        options('#report-student', [], studentName, (x) => x.id, 'All');

        for (const t of ['#members-table', '#attempts-table', '#class-rank-table']) {
            message(t, c ? 'Loading…' : 'No class selected.');
        }

        if (!c) return;

        try {
            const d = await request(classPath(c.id, 'members'));

            if (selected()?.id !== c.id) return;

            const roster = rows(d, 'members', 'students');

            table('#members-table', [['Student', demoName]], roster);

            options(
                '#report-student',
                roster,
                demoName,
                (x) => x.student_id ?? x.user_id ?? x.id,
                'All',
            );
        } catch (e) {
            report('#members-table', e);
        }

        await Promise.allSettled([
            attempts().catch((e) => report('#attempts-table', e)),

            rank().catch((e) => report('#class-rank-table', e)),
        ]);
    }

    // Create class
    submit(
        '#create-class',
        async (data) => {
            await request('/api/classes', {
                method: 'POST',
                body: data,
            });

            $('#create-class').reset();

            message('#create-message', 'Class created.', 'success');

            await loadClasses();
        },
        '#create-message',
    );

    select.onchange = () => change().catch(fail);

    // Copy class join code
    $('#copy-code').onclick = async () => {
        try {
            await navigator.clipboard.writeText(selected().join_code);

            message('#class-message', 'Join code copied.', 'success');
        } catch {
            message(
                '#class-message',
                'Clipboard unavailable; copy displayed code manually.',
                'error',
            );
        }
    };

    // Report filters
    submit(
        f,
        async () => {
            reportPage = 1;
            await attempts();
        },
        '#attempts-table',
    );

    $('#class-rank-difficulty').onchange = () =>
        rank().catch((e) => report('#class-rank-table', e));

    // Pagination
    $('#report-prev').onclick = () => {
        reportPage--;

        attempts().catch((e) => {
            reportPage++;
            report('#attempts-table', e);
        });
    };

    $('#report-next').onclick = () => {
        reportPage++;

        attempts().catch((e) => {
            reportPage--;
            report('#attempts-table', e);
        });
    };

    // ==========================================
    // EXPORT CLASS REPORT AS CSV
    // ==========================================

    $('#export-report').onclick = async () => {
        const c = selected();

        if (!c) return;

        try {
            const response = await fetch(
                q(classPath(c.id, 'report.csv'), formValues(f)),

                {
                    credentials: 'same-origin',
                    headers: {
                        Accept: 'text/csv',
                    },
                },
            );

            if (!response.ok || !response.headers.get('content-type')?.includes('csv')) {
                throw new Error(`CSV unavailable (HTTP ${response.status}).`);
            }

            const url = URL.createObjectURL(await response.blob());

            const a = el('a');

            a.href = url;
            a.download = `class-${c.id}-report.csv`;

            a.click();

            setTimeout(() => URL.revokeObjectURL(url), 1000);
        } catch (e) {
            report('#class-message', e);
        }
    };

    await loadClasses();
}

// ==========================================
// PRACTICE PASSAGE MANAGEMENT
// ==========================================

async function passages() {
    let editId = null;

    const f = $('#passage-form');

    const reset = () => {
        editId = null;

        f.reset();

        $('#passage-heading').textContent = 'Create custom passage';
    };

    $('#cancel-edit').onclick = reset;

    const benchmark = (x) => x.is_benchmark === true || !!x.benchmark_key || x.mode === 'ranked';

    // Load passages
    async function load() {
        const all = rows(
            await request(
                q('/api/practice-texts', {
                    scope: 'owned',
                }),
            ),

            'practice_texts',
            'texts',
            'passages',
        );

        table(
            '#owned-passages',
            [
                ['Title', 'title'],

                ['Difficulty', 'difficulty'],

                [
                    'Status',
                    (x) => (x.active === false || x.is_active === false ? 'Archived' : 'Active'),
                ],

                [
                    'Actions',
                    (x) => {
                        const wrap = el('div', null, 'actions');

                        wrap.append(
                            // Edit passage
                            action('Edit', async () => {
                                try {
                                    const p = object(
                                        await request(`/api/practice-texts/${pathId(x.id)}`),

                                        'practice_text',
                                        'text',
                                    );

                                    editId = x.id;

                                    for (const k of ['title', 'difficulty', 'content']) {
                                        f.elements[k].value = p[k] ?? '';
                                    }

                                    $('#passage-heading').textContent = 'Edit custom passage';

                                    f.scrollIntoView();
                                } catch (e) {
                                    report('#passage-message', e);
                                }
                            }),

                            // Delete or archive passage
                            action('Delete / archive', async () => {
                                if (!confirm('Delete unused or archive used passage?')) {
                                    return;
                                }

                                try {
                                    await request(`/api/practice-texts/${pathId(x.id)}`, {
                                        method: 'DELETE',
                                    });

                                    reset();

                                    await load();
                                } catch (e) {
                                    report('#passage-message', e);
                                }
                            }),
                        );

                        return wrap;
                    },
                ],
            ],

            all.filter((x) => !benchmark(x)),
        );

        // Read-only ranked benchmarks
        try {
            const b = rows(
                await request(
                    q('/api/practice-texts', {
                        mode: 'ranked',
                    }),
                ),

                'practice_texts',
                'texts',
                'passages',
            );

            table(
                '#benchmarks',
                [
                    ['Title', 'title'],

                    ['Difficulty', 'difficulty'],

                    ['Revision', (x) => pick(x, 'revision', 'benchmark_revision')],

                    ['Status', () => 'Read-only'],
                ],

                b,
            );
        } catch (e) {
            report('#benchmarks', e);
        }
    }

    // Save or update passage
    submit(
        f,
        async (data) => {
            await request(
                editId == null ? '/api/practice-texts' : `/api/practice-texts/${pathId(editId)}`,

                {
                    method: editId == null ? 'POST' : 'PUT',

                    body: data,
                },
            );

            reset();

            message('#passage-message', 'Passage saved.', 'success');

            await load();
        },
        '#passage-message',
    );

    await load();
}

// ==========================================
// SIX-STAGE PIPELINE DIAGNOSTICS
// ==========================================

async function pipeline() {
    const names = ['Acquire', 'Validate', 'Clean', 'Process', 'Store', 'Serve'];

    // Empty pipeline state
    const renderEmpty = () => {
        metrics('#pipeline-metrics', [
            ['Run ID', null, ''],
            ['Origin', null, ''],
            ['Status', null, ''],
        ]);

        const list = $('#pipeline-stages');

        list.replaceChildren();

        names.forEach((n, i) => {
            const row = el('div', null, 'stage');

            row.append(
                el('span', String(i + 1).padStart(2, '0'), 'stage-index'),

                el('strong', n),

                el('span', '— ms'),
            );

            list.append(row);
        });
    };

    renderEmpty();

    // Load latest pipeline execution
    async function load() {
        try {
            const d = unwrap(await request('/api/pipeline/runs/latest'));

            const run = object(d, 'run', 'pipeline_run');

            metrics('#pipeline-metrics', [
                ['Run ID', pick(run, 'id', 'run_id'), ''],
                ['Origin', run.origin, ''],
                ['Status', run.status, ''],
            ]);

            const logs = rows(d, 'stages', 'stage_logs', 'logs').length
                ? rows(d, 'stages', 'stage_logs', 'logs')
                : rows(run, 'stages', 'stage_logs', 'logs');

            const list = $('#pipeline-stages');

            list.replaceChildren();

            for (const [i, n] of names.entries()) {
                const log =
                    logs.find(
                        (l) =>
                            String(pick(l, 'stage', 'stage_name', 'name')).toLowerCase() ===
                            n.toLowerCase(),
                    ) ?? {};

                const row = el('div', null, 'stage');

                const details = el('div');

                details.append(
                    el('strong', n),

                    el(
                        'p',
                        `${show(log.status)} · In: ${show(pick(log, 'input_count', 'in_count'))} · Out: ${show(pick(log, 'output_count', 'out_count'))} · Errors: ${show(pick(log, 'error_count', 'errors'))}`,
                    ),

                    el('p', pick(log, 'message', 'error_message') ?? ''),
                );

                row.append(
                    el('span', String(i + 1).padStart(2, '0'), 'stage-index'),

                    details,

                    el('span', `${show(pick(log, 'runtime_ms', 'duration_ms', 'elapsed_ms'))} ms`),
                );

                list.append(row);
            }

            message('#pipeline-status', 'Latest authorized run loaded.');
        } catch (e) {
            renderEmpty();

            message(
                '#pipeline-status',

                e.status === 404 ? 'No authorized run available.' : e.message,

                e.status === 404 ? '' : 'error',
            );
        }
    }

    $('#refresh-pipeline').onclick = load;

    await load();
}

// ==========================================
// APPLICATION INITIALIZATION
// ==========================================

async function boot() {
    common();

    // Public pages
    if (required === 'public') {
        authPages();

        if (!preview && ['home', 'login'].includes(page)) {
            try {
                const u = object(await request('/api/me'), 'user');

                const dest = dashboard(userRole(u));

                if (dest) {
                    location.replace(dest);
                }
            } catch (e) {
                if (e.status !== 401 && e.status !== 403) {
                    console.warn('Session check unavailable:', e.message);
                }
            }
        }

        return;
    }

    // Local design preview
    if (preview) {
        $$('main form').forEach((f) => {
            f.addEventListener('submit', (e) => {
                e.preventDefault();

                message(
                    '#global-notice',
                    'Preview only. Connect the backend to use this action.',
                    'error',
                );
            });
        });

        message('#global-notice', 'Design preview only. Connect the real backend to load data.');

        $('#connection').textContent = '● PREVIEW';

        if (page === 'student') {
            metrics('#student-metrics', progressMetrics({}));
        }

        if (page === 'practice') {
            await practice();
        }

        if (page === 'pipeline') {
            metrics('#pipeline-metrics', [
                ['Run ID', null, ''],
                ['Origin', null, ''],
                ['Status', null, ''],
            ]);

            $('#pipeline-stages').replaceChildren(
                ...['Acquire', 'Validate', 'Clean', 'Process', 'Store', 'Serve'].map((n) =>
                    el('p', `${n} · — ms`),
                ),
            );
        }

        return;
    }

    // ==========================================
    // SESSION AND ROLE AUTHORIZATION
    // ==========================================

    let u;

    try {
        u = object(await request('/api/me'), 'user');

        const role = userRole(u);

        const dest = dashboard(role);

        if (!dest) {
            throw new Error('Unknown account role.');
        }

        if (required !== 'authenticated' && role !== required) {
            location.replace(dest);

            return;
        }

        $$('[data-nav]').forEach((n) => {
            n.hidden = n.dataset.nav !== role;
        });

        $('#identity').textContent = u.full_name ?? u.name ?? role;

        $('#connection').textContent = '● SESSION ACTIVE';
    } catch (e) {
        if (e.status === 401 || e.status === 403) {
            location.replace('/login');

            return;
        }

        $('#connection').textContent = '● API OFFLINE';

        fail(e);

        return;
    }

    // ==========================================
    // PAGE HANDLERS
    // ==========================================

    const handlers = {
        student: () => student(u),

        practice,

        typing: initTyping,

        results,

        progress,

        leaderboard: rankings,

        instructor: () => instructor(u),

        classes: classManagement,

        passages,

        pipeline,
    };

    try {
        await handlers[page]?.();
    } catch (e) {
        fail(e);
    }
}

// ==========================================
// START APPLICATION
// ==========================================

boot().catch((e) => {
    if (required === 'public') {
        report('#form-message', e);
    } else {
        fail(e);
    }
});
