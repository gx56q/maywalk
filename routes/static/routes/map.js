"use strict";

const byId = id => document.getElementById(id);
const routes = JSON.parse(byId("data").textContent);
const years = [...new Set(routes.map(r => r.year))].sort((a,b) => b-a);
const palette = ["#1459cc", "#da471d", "#078055", "#9742b5", "#dc2779",
    "#008599", "#af6322", "#4955aa", "#427b16", "#b52d34", "#603599", "#23242b"];
const colors = new Map(years.map((year, i) => [year, palette[i % palette.length]]));
const mobile = matchMedia("(max-width:760px), (max-height:520px)");
const map = L.map("map", {
    zoomControl: false, zoomSnap: 1, minZoom: 9, maxZoom: 19,
    // Запас по широте оставляет место для карточки маршрута на узком экране.
    preferCanvas: true, zoomAnimation: false, maxBounds: [[56.53,60], [57.1,61.36]],
    maxBoundsViscosity: 0.9
}).setView([56.84, 60.64], 11);
map.attributionControl.setPrefix(false);
map.attributionControl.addAttribution('© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>');
L.control.scale({imperial:false, maxWidth:95}).addTo(map);
const overview = L.imageOverlay(byId("map").dataset.city, [[56.65,60], [57.04,61.36]], {pane:"tilePane"});
const streets = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, updateWhenIdle: true, keepBuffer: 2, className: "streets",
    referrerPolicy: "strict-origin-when-cross-origin"
});
const drawing = L.layerGroup().addTo(map);
const starts = byId("start");
const omitted = new Set();
const groups = new Map();
let kind = "";
let matches = [];
let visible = [];
let heat = false;
let selected = null;
const detail = byId("detail");

function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

const places = [
    [56.824,60.567,"Екатеринбург","city"], [56.91,60.812,"Берёзовский"],
    [56.883,60.59,"Уралмаш"], [56.972,60.574,"Верхняя Пышма"], [56.75,60.705,"Химмаш"],
    [56.78,60.516,"Академический"], [56.757,60.814,"Кольцово"], [56.696,60.833,"Арамиль"],
    [56.865,60.711,"Шарташ","lake"], [56.853,60.49,"Верх-Исетский пруд","lake"],
    [56.792,60.61,"Ботанический"], [56.746,60.565,"Солнечный"], [56.804,60.772,"Компрессорный"],
    [56.878,60.49,"Сортировка"], [56.805,60.46,"Широкая Речка"], [56.924,60.45,"Шувакиш"],
    [56.894,60.975,"Старопышминск"], [56.78,60.913,"Исток"], [56.842,60.323,"Северка"]
];
const names = L.layerGroup();
for (const [lat, lon, name, style = "district"] of places) {
    const icon = L.divIcon({className: "place " + style, html: element("span", name), iconSize:[0,0]});
    L.marker([lat,lon], {icon, keyboard:false, interactive:false}).addTo(names);
}

const base = byId("base");
let fallbackTimer;
function useStreets(enabled) {
    clearTimeout(fallbackTimer);
    base.textContent = enabled ? "Обзорная карта" : "Подробная карта";
    if (enabled) {
        map.removeLayer(overview).removeLayer(names).setMaxZoom(19);
        fallbackTimer = setTimeout(() => useStreets(false), 6000);
        streets.addTo(map);
    } else {
        map.removeLayer(streets).setMaxZoom(14);
        overview.addTo(map);
        names.addTo(map);
    }
}
streets.on("tileload", () => clearTimeout(fallbackTimer));
streets.on("load", () => {
    if (map.hasLayer(streets) && !streets.getContainer().querySelector(".leaflet-tile-loaded")) {
        // Leaflet ещё обращается к карте после обработки события load.
        queueMicrotask(() => useStreets(false));
    }
});
base.onclick = () => useStreets(!map.hasLayer(streets));
map.on("zoomend resize", () => {
    byId("map").classList.toggle("overview", map.getZoom() < 10.3 || (mobile.matches && map.getZoom() < 11.4));
});

function range(field) {
    const root = byId(field);
    const low = byId(field + "From");
    const high = byId(field + "To");
    const values = [...new Set(routes.map(r => r[field]))].sort((a,b) => a-b);
    const last = values.length - 1;
    root.hidden = last < 1;
    low.max = high.max = Math.max(last, 0);
    const includes = n => n >= values[low.value] && n <= values[high.value];
    const label = i => values[i].toLocaleString("ru", {useGrouping:false});

    function paint() {
        if (last < 1) return;
        const a = +low.value, b = +high.value;
        root.querySelector("output").textContent = (a === b ? label(a) : label(a) + " – " + label(b))
            + (field === "km" ? " км" : "");
        root.style.setProperty("--from", a / last * 100 + "%");
        root.style.setProperty("--to", b / last * 100 + "%");
        low.setAttribute("aria-valuetext", label(a));
        high.setAttribute("aria-valuetext", label(b));
        low.style.zIndex = a === last ? 2 : 1;
        for (const [i, bar] of root.querySelectorAll("button").entries()) {
            bar.setAttribute("aria-pressed", i >= a && i <= b);
        }
    }

    if (field === "year" && last < 16) {
        const counts = values.map(year => routes.filter(r => r.year === year).length);
        const max = Math.max(...counts);
        values.forEach((value,i) => {
            const bar = element("button");
            bar.title = value + " год · маршрутов: " + counts[i];
            bar.setAttribute("aria-label", "Показать только " + value + " год");
            bar.style.setProperty("--size", counts[i] / max * 100 + "%");
            bar.append(element("span", String(value).slice(-2)));
            bar.onclick = () => {
                if (+low.value === i && +high.value === i) {
                    low.value = 0;
                    high.value = last;
                } else low.value = high.value = i;
                paint();
                filter();
            };
            byId("histogram").append(bar);
        });
    }

    low.oninput = high.oninput = event => {
        if (+low.value > +high.value) {
            if (event.target === low) high.value = low.value;
            else low.value = high.value;
        }
        paint();
    };
    low.onchange = high.onchange = filter;

    // Захват всей полосы позволяет двигать любую границу, даже если ручки совпали.
    const slider = root.querySelector(".slider");
    slider.onpointerdown = event => {
        if (event.button !== 0 || !event.isPrimary) return;
        event.preventDefault();
        const {left, width} = slider.getBoundingClientRect();
        const index = e => (e.clientX - left) * last / width;
        const middle = (+low.value + +high.value) / 2;
        let handle;
        slider.setPointerCapture(event.pointerId);
        slider.onpointermove = e => {
            if (e.pointerId !== event.pointerId) return;
            const value = index(e);
            if (!handle) handle = value < middle ? low : high;
            handle.value = Math.round(value);
            handle.dispatchEvent(new Event("input"));
        };
        slider.onlostpointercapture = () => {
            slider.onpointermove = null;
            filter();
        };
        if (low.value !== high.value || Math.abs(index(event) - middle) > 0.5) {
            slider.onpointermove(event);
        }
    };
    return {
        includes,
        reset() { low.value = 0; high.value = last; paint(); }
    };
}

const yearRange = range("year");
const distanceRange = range("km");
for (const start of new Set(routes.map(r => r.start))) starts.add(new Option(start, start));

function distance(r) {
    return r.km.toLocaleString("ru") + " км";
}

function linkFor(r, compact = false) {
    const label = r.url ? "Скачать GPX" : "Открыть источник";
    const link = element("a");
    link.href = r.url || r.source;
    if (r.url) link.download = r.file;
    else {
        link.target = "_blank";
        link.rel = "noopener";
    }
    link.innerHTML = '<svg aria-hidden="true"><use href="#' + (r.url ? "download" : "arrow") + '"/></svg>';
    if (!compact) link.append(label);
    link.title = [label, r.name, r.year, distance(r)].join(", ");
    link.setAttribute("aria-label", link.title);
    return link;
}

function checkBox(label, change) {
    const input = element("input");
    input.type = "checkbox";
    input.setAttribute("aria-label", label);
    input.onchange = () => change(input.checked);
    return input;
}

function setSelected(items, checked) {
    for (const r of items) {
        if (checked) omitted.delete(r);
        else omitted.add(r);
    }
    redraw(true);
}

function makeRow(r) {
    const row = element("div", undefined, "row");
    const label = [r.name, r.year, distance(r)].join(", ");
    r.check = checkBox("Показать " + label, checked => setSelected([r], checked));
    const button = element("button");
    button.append(element("span", r.name), element("b", distance(r)));
    button.title = "Приблизить — " + label;
    button.onclick = () => {
        hidePanel();
        omitted.delete(r);
        heat = false;
        redraw(false);
        selectRoute(r);
    };
    row.append(r.check, button, linkFor(r, true));
    return row;
}

function filter() {
    for (const button of document.querySelectorAll(".tabs button")) {
        button.setAttribute("aria-pressed", button.value === kind);
    }
    matches = routes.filter(r => yearRange.includes(r.year) && distanceRange.includes(r.km)
        && (!starts.value || starts.value === r.start) && (!kind || kind === r.kind));
    groups.clear();
    const list = byId("list");
    list.replaceChildren();
    for (const year of years) {
        const items = matches.filter(r => r.year === year);
        if (!items.length) continue;
        const section = element("section");
        const header = element("label", undefined, "year");
        const check = checkBox("Все маршруты за " + year, checked => setSelected(items, checked));
        groups.set(year, {check, items});
        section.style.setProperty("--route", colors.get(year));
        const start = items.every(r => r.start === items[0].start) ? items[0].start : "Разные старты";
        header.append(check, element("strong", year), element("i"), element("small", start));
        section.append(header, ...items.map(r => r.row));
        list.append(section);
    }
    if (!matches.length) list.append(element("p", routes.length
        ? "Нет маршрутов. Измените фильтры или сбросьте их." : "В архиве пока нет опубликованных маршрутов."));
    list.scrollTop = 0;
    redraw(true);
}

function fit(items) {
    if (!items.length) return;
    const bounds = L.latLngBounds([]);
    for (const r of items) bounds.extend(r.path.getBounds());
    const bottom = (mobile.matches ? 96 : 32) + detail.offsetHeight;
    map.fitBounds(bounds, {animate:false, maxZoom:16, paddingTopLeft:[16,68],
        paddingBottomRight:[mobile.matches ? 58 : 70, Math.min(bottom, map.getSize().y / 2)]});
}

function closeDetail() {
    if (!selected) return;
    selected.row.classList.remove("active");
    for (const item of visible) item.path.setStyle({opacity:0.88, weight:3.3});
    selected = null;
    detail.hidden = true;
}

function selectRoute(r) {
    closeDetail();
    selected = r;
    r.row.classList.add("active");
    for (const item of visible) item.path.setStyle({opacity:0.14});
    r.path.bringToFront().setStyle({opacity:1, weight:5});
    byId("description").replaceChildren(element("h2", r.name), r.year + " · " + distance(r),
        element("p", "Старт — " + r.start), linkFor(r));
    detail.hidden = false;
    fit([r]);
}

function drawFrequency() {
    const levels = [[1,"#2078bd","1"],[2,"#008763","2–3"],[4,"#e79b04","4–6"],
        [7,"#e85b24","7–9"],[10,"#ad1644","10+"]];
    const legend = byId("legend");
    legend.replaceChildren("Треков на 250 × 250 м");
    const areas = levels.map(([,color,label]) => {
        const swatch = element("i");
        swatch.style.background = color;
        const item = element("span",label);
        item.prepend(swatch);
        legend.append(item);
        return [];
    });
    const grid = new Map();
    for (const {lat,lon,count} of frequency(visible)) {
        const level = levels.findLastIndex(([min]) => count >= min);
        areas[level].push([[lat,lon],[lat+latStep,lon],[lat+latStep,lon+lonStep],[lat,lon+lonStep]]);
        grid.set(Math.round(lat/latStep) + "," + Math.round(lon/lonStep),count);
    }
    for (const [i, polygons] of areas.entries()) {
        if (!polygons.length) continue;
        L.polygon(polygons, {color:levels[i][1],weight:0.5,fillOpacity:0.88,smoothFactor:0,
            bubblingMouseEvents:false}).on("click", ({latlng}) => {
            const key = Math.floor(latlng.lat/latStep) + "," + Math.floor(latlng.lng/lonStep);
            if (grid.has(key)) map.openPopup("Треков в квадрате — " + grid.get(key), latlng);
        }).addTo(drawing);
    }
}

function redraw(zoom) {
    map.closePopup();
    closeDetail();
    drawing.clearLayers();
    visible = matches.filter(r => !omitted.has(r));
    for (const r of matches) r.check.checked = !omitted.has(r);
    for (const {items, check} of groups.values()) {
        check.checked = items.every(r => r.check.checked);
        check.indeterminate = !check.checked && items.some(r => r.check.checked);
    }
    const all = matches.length > 0 && visible.length === matches.length;
    byId("count").textContent = visible.length + " из " + matches.length;
    byId("toggle").textContent = all ? "Снять все" : "Выбрать все";
    byId("toggle").disabled = !matches.length;
    byId("showFilters").querySelector("span").textContent = visible.length;
    byId("showMap").textContent = "На карту (" + visible.length + ")";
    if (!visible.length) heat = false;
    byId("heatmap").disabled = !visible.length;
    byId("tracks").setAttribute("aria-pressed", !heat);
    byId("heatmap").setAttribute("aria-pressed", heat);
    byId("legend").hidden = !heat;
    const notice = byId("notice");
    notice.hidden = visible.length > 0;
    if (!visible.length) {
        notice.textContent = matches.length ? "Выберите маршруты в списке" : "По этим фильтрам маршрутов нет";
        return;
    }
    if (heat) {
        drawFrequency();
    } else {
        for (const r of [...visible].reverse()) r.path.addTo(drawing);
    }
    if (zoom) fit(visible);
}

function reset() {
    omitted.clear();
    starts.value = kind = "";
    yearRange.reset();
    distanceRange.reset();
    filter();
}

function hidePanel() {
    byId("panel").classList.remove("open");
    if (mobile.matches) byId("showFilters").focus({preventScroll:true});
}

byId("tracks").onclick = () => { heat = false; redraw(false); };
byId("heatmap").onclick = () => { heat = true; redraw(false); };
byId("plus").onclick = () => map.zoomIn();
byId("minus").onclick = () => map.zoomOut();
byId("fit").onclick = () => { map.closePopup(); closeDetail(); fit(visible); };
byId("closeDetail").onclick = closeDetail;
map.on("click", closeDetail);
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !byId("help").open) {
        if (byId("panel").classList.contains("open")) hidePanel();
        else closeDetail();
    }
});
byId("about").onclick = () => byId("help").showModal();
document.querySelector(".tabs").hidden = new Set(routes.map(r => r.kind)).size < 2;
byId("showFilters").onclick = () => {
    byId("panel").classList.add("open");
    byId("hide").focus({preventScroll:true});
};
byId("hide").onclick = byId("showMap").onclick = hidePanel;
byId("reset").onclick = reset;
byId("toggle").onclick = () => setSelected(matches, visible.length !== matches.length);
starts.onchange = filter;
for (const button of document.querySelectorAll(".tabs button")) {
    button.onclick = () => { kind = button.value; filter(); };
}
map.on("resize", () => fit(selected ? [selected] : visible));
for (const r of routes) {
    r.row = makeRow(r);
    r.path = L.polyline(r.lines, {color:colors.get(r.year), weight:3.3, opacity:0.88,
        dashArray:r.kind === "bike" ? "7 5" : null, bubblingMouseEvents:false});
    r.path.on("click", () => {
        selectRoute(r);
        r.row.scrollIntoView({block:"nearest"});
    });
}
reset();
useStreets(navigator.onLine);
