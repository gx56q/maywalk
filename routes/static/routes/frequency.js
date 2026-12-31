// Сетка 250 м на широте Екатеринбурга.
const latStep = 250 / 111320;
const lonStep = latStep / Math.cos(56.84 * Math.PI / 180);

function crossings(a, b, cuts) {
    for (let edge = Math.floor(Math.min(a, b)) + 1; edge < Math.max(a, b); edge++) {
        cuts.push((edge - a) / (b - a));
    }
}

function cellKey(lat, lon) {
    return Math.floor(lon / lonStep) + "," + Math.floor(lat / latStep);
}

// Геометрия после загрузки не меняется. При смене фильтров пересчитываем только суммы.
const coverage = new WeakMap();

function addSegment(cells, start, end) {
    const x = start[1] / lonStep, y = start[0] / latStep;
    const dx = end[1] / lonStep - x, dy = end[0] / latStep - y;
    const cuts = [0, 1];
    crossings(x, end[1] / lonStep, cuts);
    crossings(y, end[0] / latStep, cuts);
    if (cuts.length > 2) cuts.sort((a, b) => a - b);

    // Между пересечениями границ весь отрезок лежит в одной ячейке.
    for (let j = 1; j < cuts.length; j++) {
        if (cuts[j] === cuts[j - 1]) continue;
        const t = (cuts[j - 1] + cuts[j]) / 2;
        const col = Math.floor(x + dx * t);
        const row = Math.floor(y + dy * t);
        const key = col + "," + row;
        if (!cells.has(key)) cells.set(key, {lat: row * latStep, lon: col * lonStep});
    }
}

function routeCells(route) {
    if (coverage.has(route)) return coverage.get(route);
    const cells = new Map();
    for (const line of route.lines) {
        for (let i = 1; i < line.length; i++) addSegment(cells, line[i - 1], line[i]);
    }
    coverage.set(route, cells);
    return cells;
}

function frequency(routes) {
    const cells = new Map();
    for (const route of routes) {
        for (const [key, point] of routeCells(route)) {
            const cell = cells.get(key);
            if (cell) cell.count++;
            else cells.set(key, {lat: point.lat, lon: point.lon, count: 1});
        }
    }
    return cells;
}

function frequencyBands(peak) {
    if (!peak) return [];
    const colors = ["#ffda67", "#ffae3d", "#f67428", "#db392c", "#aa1644", "#630d3e"];
    // Узкие интервалы у начала шкалы сохраняют различия между редкими маршрутами.
    const starts = colors.map((_, i) => 1 + Math.round((peak - 1) * (i / colors.length) ** 2));
    return [...new Set(starts)].map((min, i, limits) => ({
        min,
        max: (limits[i + 1] ?? peak + 1) - 1,
        color: colors[Math.round(i * (colors.length - 1) / Math.max(1, limits.length - 1))]
    }));
}

if (typeof module !== "undefined") module.exports = {frequency, cellKey, frequencyBands};
