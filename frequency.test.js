const assert = require("node:assert/strict");
const {frequency, cellKey, frequencyBands} = require("./routes/static/routes/frequency.js");
const line = [[56.8001, 60.6001], [56.8001, 60.621]];
const single = frequency([{lines: [line, line]}]);
assert.ok(single.size >= 5);
assert.equal(single.get(cellKey(...line[0])).count, 1);
assert.ok([...single.values()].every(cell => cell.count === 1));
const shared = frequency([{lines: [line]}, {lines: [line.toReversed()]}]);
assert.equal(shared.size, single.size);
assert.ok([...shared.values()].every(cell => cell.count === 2));
const gap = frequency([{lines: [line, [[56.9, 60.61], [56.9, 60.62]]]}]);
assert.ok([...gap.values()].every(cell => cell.lat < 56.81 || cell.lat > 56.89));

for (const peak of [0, 1, 2, 5, 10, 34, 180]) {
    const bands = frequencyBands(peak);
    assert.ok(bands.length <= 6);
    for (let count = 1; count <= peak; count++) {
        assert.equal(bands.filter(b => b.min <= count && count <= b.max).length, 1);
    }
}
assert.ok(frequencyBands(34).at(-1).min > 10);
assert.ok(frequencyBands(180).at(-1).min > 100);

const archive = Array.from({length: 180}, () => ({lines: [line, line]}));
for (const size of [180, 4, 1, 180]) {
    const grid = frequency(archive.slice(0, size));
    assert.equal(grid.size, single.size);
    assert.ok([...grid.values()].every(cell => cell.count === size));
}
