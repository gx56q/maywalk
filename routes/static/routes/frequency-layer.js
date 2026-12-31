"use strict";

// Один холст для всей сетки. При движении карты проектируем только видимые квадраты.
class FrequencyLayer extends L.Layer {
    constructor(legend) {
        super();
        this.legend = legend;
        this.canvas = L.DomUtil.create("canvas", "frequency-layer");
    }

    setRoutes(routes) {
        this.grid = frequency(routes);
        let peak = 0;
        for (const cell of this.grid.values()) peak = Math.max(peak, cell.count);
        const bands = frequencyBands(peak);
        for (const cell of this.grid.values()) {
            cell.color = bands.find(b => b.max >= cell.count).color;
        }
        this.legend.replaceChildren(element("strong", "Маршрутов на 250 × 250 м"));
        for (const {min, max, color} of bands) {
            const label = element("span", min === max ? min : min + "–" + max);
            label.style.borderColor = color;
            this.legend.append(label);
        }
        if (this.map) this.draw();
    }

    onAdd(map) {
        this.map = map;
        map.getPane("overlayPane").append(this.canvas);
        this.draw();
    }

    onRemove() {
        this.canvas.remove();
        this.map = null;
    }

    getEvents() {
        return {move: this.draw, click: this.showCount};
    }

    showCount({latlng}) {
        const cell = this.grid.get(cellKey(latlng.lat, latlng.lng));
        if (cell) this.map.openPopup("Треков в квадрате — " + cell.count, latlng);
    }

    draw() {
        const map = this.map;
        const {x: width, y: height} = map.getSize();
        const canvas = this.canvas;
        L.DomUtil.setPosition(canvas, map.containerPointToLayerPoint([0, 0]));
        if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
        }
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0, 0, width, height);
        const bounds = map.getBounds();
        const south = bounds.getSouth() - latStep, west = bounds.getWest() - lonStep;
        const north = bounds.getNorth(), east = bounds.getEast();
        for (const {lat, lon, color} of this.grid.values()) {
            if (lat < south || lat > north || lon < west || lon > east) continue;
            const a = map.latLngToContainerPoint([lat + latStep, lon]);
            const b = map.latLngToContainerPoint([lat, lon + lonStep]);
            ctx.fillStyle = color;
            ctx.fillRect(a.x, a.y, Math.max(1, b.x - a.x), Math.max(1, b.y - a.y));
        }
    }
}
