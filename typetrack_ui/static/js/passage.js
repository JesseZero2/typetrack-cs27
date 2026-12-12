// Developer: Codex; activity: bounded passage rendering with stable character anchors.
export function createPassageView(container, target) {
    const chunks = [];
    const visible = new Map();
    const chunkSize = 120;
    let windowStart = -1;
    let windowEnd = -1;
    let cursor = 0;

    // Keep word boundaries stable independently of the current cursor.
    for (let start = 0; start < target.length;) {
        let end = Math.min(target.length, start + chunkSize);
        if (end < target.length) {
            const space = target.lastIndexOf(' ', end - 1);
            if (space >= start + chunkSize / 2) end = space + 1;
        }
        chunks.push({ start, end });
        start = end;
    }
    container.style.overscrollBehavior = 'contain';

    function keepVisible() {
        const index = Math.min(cursor, target.length - 1);
        const chunk = [...visible.values()].find(item => index >= item.start && index < item.end);
        const current = chunk?.spans[index - chunk.start];
        if (!current) return;
        const box = container.getBoundingClientRect();
        const rect = current.getBoundingClientRect();
        const padding = 16;
        if (rect.bottom > box.bottom - padding) {
            container.scrollTop += rect.bottom - box.bottom + padding;
        } else if (rect.top < box.top + padding) {
            container.scrollTop += rect.top - box.top - padding;
        }
    }

    function update(typed) {
        cursor = typed.length;
        const index = Math.min(cursor, target.length - 1);
        const currentChunk = chunks.findIndex(item => index >= item.start && index < item.end);
        const first = Math.max(0, currentChunk - 1);
        const last = Math.min(chunks.length - 1, currentChunk + 1);

        if (first !== windowStart || last !== windowEnd) {
            // Retain the current block and its wrapping. Removing an old prefix
            // must preserve this block's viewport position, not reset scrolling.
            const anchor = visible.get(currentChunk)?.element;
            const anchorTop = anchor?.getBoundingClientRect().top;
            const blocks = [];
            for (let i = first; i <= last; i++) {
                if (!visible.has(i)) {
                    const { start, end } = chunks[i];
                    const element = document.createElement('span');
                    element.style.display = 'block';
                    element.dataset.start = String(start);
                    const spans = [];
                    for (let position = start; position < end; position++) {
                        const span = document.createElement('span');
                        span.dataset.index = String(position);
                        span.textContent = target[position];
                        spans.push(span);
                        element.appendChild(span);
                    }
                    visible.set(i, { start, end, element, spans });
                }
                blocks.push(visible.get(i).element);
            }
            container.replaceChildren(...blocks);
            if (anchor) container.scrollTop += anchor.getBoundingClientRect().top - anchorTop;
            for (const i of visible.keys()) {
                if (i < first || i > last) visible.delete(i);
            }
            windowStart = first;
            windowEnd = last;
        }
        for (const chunk of visible.values()) {
            for (let j = 0; j < chunk.spans.length; j++) {
                const position = chunk.start + j;
                chunk.spans[j].className = position < cursor
                    ? (typed[position] === target[position] ? 'correct' : 'wrong')
                    : position === cursor ? 'current' : '';
            }
        }
        keepVisible();
    }
    return { update, keepVisible };
}
