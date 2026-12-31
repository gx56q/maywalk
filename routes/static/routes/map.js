"use strict";

const byId = id => document.getElementById(id);
const routes = JSON.parse(byId("data").textContent);
const years = [...new Set(routes.map(r => r.year))].sort((a,b) => b-a);
// Золотой угол разводит соседние сезоны. Цвет стабилен при добавлении новых лет.
function seasonColor(year) {
    const hue = (217 + (2026 - year) * 137.508 % 360 + 360) % 360;
    return "hsl(" + hue.toFixed(2) + ", 76%, " + (hue >= 40 && hue < 180 ? 31 : 42) + "%)";
}
const colors = new Map(years.map(year => [year, seasonColor(year)]));
const mobile = matchMedia("(max-width:760px), (max-height:520px)");
const map = L.map("map", {
    zoomControl: false, zoomSnap: 1, minZoom: 7, maxZoom: 19,
    // Запас по широте оставляет место для карточки маршрута на узком экране.
    preferCanvas: true, zoomAnimation: false,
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
const linesPane = map.createPane("routeLines");
linesPane.style.zIndex = 400;
const renderer = L.canvas({pane: "routeLines"});
const drawing = L.layerGroup().addTo(map);
const frequencyLayer = new FrequencyLayer(byId("legend"));
const picker = byId("yearPicker");
const starts = byId("start");
const groups = [];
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

function addYearButtons(years, selectYear) {
    const counts = new Map();
    for (const r of routes) counts.set(r.year, (counts.get(r.year) ?? 0) + 1);
    const max = Math.max(...counts.values());
    const histogram = byId("histogram");
    const dense = years.length > 14;
    const tickStep = Math.ceil((years.length - 1) / 5);
    histogram.classList.toggle("dense", dense);

    years.forEach((year, index) => {
        const bar = element("button");
        bar.title = year + " год · маршрутов: " + counts.get(year);
        bar.setAttribute("aria-label", "Показать только " + year + " год");
        bar.style.setProperty("--size", counts.get(year) / max * 100 + "%");
        const remaining = years.length - index - 1;
        if (!dense || remaining === 0 || (index % tickStep === 0 && remaining >= 5)) {
            bar.append(element("span", dense ? year : String(year).slice(-2)));
        }
        if (dense) bar.tabIndex = -1;
        bar.onclick = () => selectYear(index, true);
        histogram.append(bar);

        const option = element("button", year);
        option.style.setProperty("--route", colors.get(year));
        option.onclick = () => {
            picker.close();
            selectYear(index, false);
        };
        byId("yearGrid").prepend(option);
    });

    byId("chooseYear").onclick = () => {
        const from = byId("yearFrom").valueAsNumber;
        const to = byId("yearTo").valueAsNumber;
        byId("yearGrid").classList.toggle("all", from === 0 && to === years.length - 1);
        for (const [i, button] of [...byId("yearGrid").children].reverse().entries()) {
            button.setAttribute("aria-pressed", i >= from && i <= to);
        }
        picker.showModal();
        byId("yearGrid").querySelector('[aria-pressed="true"]').focus();
    };
    byId("allYears").onclick = () => {
        picker.close();
        yearRange.reset();
        filter();
    };
}

function paintRange(root, labels, from, to) {
    const last = labels.length - 1;
    const text = from === to ? labels[from] : labels[from] + " – " + labels[to];
    if (root.id === "year") byId("period").textContent = text;
    else root.querySelector("output").textContent = text + " км";
    root.style.setProperty("--from", from / last * 100 + "%");
    root.style.setProperty("--to", to / last * 100 + "%");

    for (const [i, bar] of root.querySelectorAll("#histogram button").entries()) {
        bar.setAttribute("aria-pressed", i >= from && i <= to);
    }
}

// Если границы совпали, направление первого движения определяет ручку.
function startRangeDrag(event, low, high) {
    if (event.button !== 0 || !event.isPrimary) return;
    event.preventDefault();
    const slider = event.currentTarget;
    const {left, width} = slider.getBoundingClientRect();
    const index = e => (e.clientX - left) * Number(low.max) / width;
    const middle = (low.valueAsNumber + high.valueAsNumber) / 2;
    let handle;

    slider.setPointerCapture(event.pointerId);
    slider.onpointermove = e => {
        if (e.pointerId !== event.pointerId) return;
        const value = index(e);
        handle ??= value < middle ? low : high;
        handle.valueAsNumber = Math.round(value);
        handle.dispatchEvent(new Event("input"));
    };
    slider.onlostpointercapture = () => {
        slider.onpointermove = null;
        slider.onlostpointercapture = null;
        filter();
    };
    if (low.value !== high.value || Math.abs(index(event) - middle) > 0.5) {
        slider.onpointermove(event);
    }
}

function createRange(field) {
    const root = byId(field);
    const values = [...new Set(routes.map(r => r[field]))].sort((a, b) => a - b);
    const last = values.length - 1;
    if (last < 1) {
        root.hidden = true;
        return {includes: () => true, reset() {}};
    }

    const labels = values.map(value => value.toLocaleString("ru", {useGrouping: false}));
    const low = byId(field + "From");
    const high = byId(field + "To");
    low.max = high.max = last;

    function setRange(from, to) {
        low.value = from;
        high.value = to;
        low.setAttribute("aria-valuetext", labels[from]);
        high.setAttribute("aria-valuetext", labels[to]);
        low.style.zIndex = from === last ? 2 : 1;
        paintRange(root, labels, from, to);
    }

    if (field === "year") {
        addYearButtons(values, (i, toggle) => {
            if (toggle && low.valueAsNumber === i && high.valueAsNumber === i) setRange(0, last);
            else setRange(i, i);
            filter();
        });
    }

    low.oninput = () => setRange(low.valueAsNumber, Math.max(low.valueAsNumber, high.valueAsNumber));
    high.oninput = () => setRange(Math.min(low.valueAsNumber, high.valueAsNumber), high.valueAsNumber);
    low.onchange = high.onchange = filter;
    root.querySelector(".slider").onpointerdown = event => startRangeDrag(event, low, high);

    return {
        includes: n => n >= values[low.value] && n <= values[high.value],
        reset: () => setRange(0, last)
    };
}

const multiDateYears = new Set(years.filter(year =>
    new Set(routes.filter(r => r.year === year).map(r => r.event_date)).size > 1
));
const yearRange = createRange("year");
const distanceRange = createRange("km");
for (const start of new Set(routes.map(r => r.start))) starts.add(new Option(start, start));

const dateFormat = new Intl.DateTimeFormat("ru", {day: "numeric", month: "long"});
function routeDate(r) {
    return r.day ? r.day + " " + r.year : String(r.year);
}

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
    link.title = [label, r.name, routeDate(r), distance(r)].join(", ");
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
    for (const r of items) r.check.checked = checked;
    redraw(true);
}

function makeRow(r) {
    const row = element("div", undefined, "row");
    const label = [r.name, routeDate(r), distance(r)].join(", ");
    r.check = checkBox("Показать " + label, () => redraw(true));
    const button = element("button");
    const name = element("span", r.name);
    if (r.day && multiDateYears.has(r.year)) name.append(element("small", r.day));
    button.append(name, element("b", distance(r)));
    button.title = "Приблизить — " + label;
    button.onclick = () => {
        hidePanel();
        r.check.checked = true;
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
    groups.length = 0;
    const list = byId("list");
    list.replaceChildren();
    for (const year of years) {
        const items = matches.filter(r => r.year === year);
        if (!items.length) continue;
        const section = element("section");
        const header = element("label", undefined, "year");
        const check = checkBox("Все маршруты за " + year, checked => setSelected(items, checked));
        groups.push({check, items});
        section.style.setProperty("--route", colors.get(year));
        const start = items.every(r => r.start === items[0].start) ? items[0].start : "Разные старты";
        header.append(check, element("strong", year), element("i"));
        if (!multiDateYears.has(year) && items[0].day) header.append(element("time", items[0].day));
        header.append(element("small", start));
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
    const compact = map.getSize().y < 460;
    const bottom = compact ? 28 : (mobile.matches ? 96 : 32) + detail.offsetHeight;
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
    byId("description").replaceChildren(element("h2", r.name), routeDate(r) + " · " + distance(r),
        element("p", "Старт — " + r.start), linkFor(r));
    detail.hidden = false;
    fit([r]);
}

function updateLayers() {
    linesPane.hidden = heat;
    if (heat) {
        frequencyLayer.setRoutes(visible);
        frequencyLayer.addTo(map);
        return;
    }
    frequencyLayer.remove();
    const paths = new Set(visible.map(r => r.path));
    for (const path of drawing.getLayers()) {
        if (!paths.has(path)) drawing.removeLayer(path);
    }
    for (let i = visible.length - 1; i >= 0; i--) {
        const path = visible[i].path;
        if (!drawing.hasLayer(path)) drawing.addLayer(path);
    }
}

function redraw(zoom) {
    map.closePopup();
    closeDetail();

    visible = matches.filter(r => r.check.checked);
    for (const {items, check} of groups) {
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
    updateLayers();
    const notice = byId("notice");
    notice.hidden = visible.length > 0;
    if (!visible.length) {
        notice.textContent = matches.length ? "Выберите маршруты в списке" : "По этим фильтрам маршрутов нет";
        return;
    }
    if (zoom) fit(visible);
}

function reset() {
    for (const r of routes) r.check.checked = true;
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
    if (event.key === "Escape" && !byId("help").open && !picker.open) {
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
    if (r.event_date) r.day = dateFormat.format(new Date(r.event_date + "T12:00:00"));
    r.row = makeRow(r);
    r.path = L.polyline(r.lines, {renderer, color:colors.get(r.year), weight:3.3, opacity:0.88,
        dashArray:r.kind === "bike" ? "7 5" : null, bubblingMouseEvents:false});
    r.path.on("click", () => {
        selectRoute(r);
        r.row.scrollIntoView({block:"nearest"});
    });
}
const mapBounds = L.latLngBounds([56.53,60], [57.1,61.36]);
for (const r of routes) mapBounds.extend(r.path.getBounds());
map.setMaxBounds(mapBounds.pad(0.08));
reset();
useStreets(navigator.onLine);
