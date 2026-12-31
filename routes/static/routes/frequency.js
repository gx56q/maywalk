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

function frequency(routes) {
    const cells = new Map();
    for (const route of routes) {
        for (const line of route.lines) {
            for (let i = 1; i < line.length; i++) {
                const x = line[i - 1][1] / lonStep, y = line[i - 1][0] / latStep;
                const endX = line[i][1] / lonStep, endY = line[i][0] / latStep;
                // Между соседними пересечениями границ весь отрезок лежит в одной ячейке.
                const cuts = [0, 1];
                crossings(x, endX, cuts);
                crossings(y, endY, cuts);
                cuts.sort((a, b) => a - b);
                for (let j = 1; j < cuts.length; j++) {
                    if (cuts[j] === cuts[j - 1]) continue;
                    const t = (cuts[j - 1] + cuts[j]) / 2;
                    const col = Math.floor(x + (endX - x) * t);
                    const row = Math.floor(y + (endY - y) * t);
                    const key = col + "," + row;
                    if (!cells.has(key)) cells.set(key, {lat: row * latStep, lon: col * lonStep, count: 0});
                    const cell = cells.get(key);
                    if (cell.last !== route) {
                        cell.count++;
                        cell.last = route;
                    }
                }
            }
        }
    }
    return cells;
}
if (typeof module !== "undefined") module.exports = {frequency, cellKey};
