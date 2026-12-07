// #143: only the zone under the mouse shows an outline and a name box.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../static/zones/js/map.js"), "utf8");
const settle = () => new Promise(resolve => setImmediate(resolve));

const FEATURES = [1, 2, 3].map(id => ({
  properties: { zone_id: id, name: `Zone ${id}`, borough: "Queens", trip_count: id * 10 },
}));

// A fake zone layer whose handlers run in the order they were added, like
// Leaflet's. bindTooltip() adds Leaflet's own handlers: mouseover and click
// open the name box, mouseout closes it, and opening fires "tooltipopen".
function fakeZone(feature, document) {
  const handlers = {};
  const element = {}; // the zone's SVG path
  const zone = {
    feature,
    tooltipOpen: false,
    getElement: () => element,
    // Leaflet opens a zone's name box when its path gets keyboard focus.
    focus() {
      document.activeElement = element;
      zone.openTooltip();
    },
    on(events) {
      for (const [name, fn] of Object.entries(events)) (handlers[name] ||= []).push(fn);
      return zone;
    },
    fire(name) {
      for (const fn of handlers[name] || []) fn({ target: zone });
    },
    bindTooltip() {
      return zone.on({
        mouseover: () => zone.openTooltip(),
        click: () => zone.openTooltip(),
        mouseout: () => zone.closeTooltip(),
      });
    },
    openTooltip() {
      zone.tooltipOpen = true;
      zone.fire("tooltipopen");
    },
    closeTooltip() {
      zone.tooltipOpen = false;
    },
    enter: () => zone.fire("mouseover"),
    leave: () => zone.fire("mouseout"),
  };
  return zone;
}

async function setup() {
  const outlines = []; // hover outlines currently on the map
  const zones = [];
  const mapEvents = {};
  const map = {
    setView() { return this; },
    fitBounds() {},
    createPane() { return { style: {} }; },
    on(name, fn) { mapEvents[name] = fn; return this; },
  };
  const L = {
    map: () => map,
    tileLayer: () => ({ addTo() {} }),
    control: () => ({ addTo() {} }),
    DomUtil: { create: () => ({}) },
    geoJSON(data, options) {
      if (options.pane === "hoverPane") {
        const outline = {
          feature: data,
          addTo() { outlines.push(outline); return outline; },
          remove() { outlines.splice(outlines.indexOf(outline), 1); },
        };
        return outline;
      }
      const layer = { addTo: () => layer, getBounds: () => null };
      for (const feature of data.features) {
        const zone = fakeZone(feature, document);
        zones.push(zone);
        options.onEachFeature(feature, zone);
      }
      return layer;
    },
  };
  const document = { activeElement: null, getElementById: () => ({}), dispatchEvent() {} };
  const fetch = async () => ({ ok: true, json: async () => ({ day: 3, hour: 2, features: FEATURES }) });
  class CustomEvent {
    constructor(type, init) { this.type = type; this.detail = init.detail; }
  }
  vm.runInNewContext(source, { L, document, fetch, CustomEvent });
  await settle();
  return { zones, outlines, mapEvents };
}

const openNames = zones => zones.filter(zone => zone.tooltipOpen).map(zone => zone.feature.properties.name);

test("hovering a zone shows only that zone's outline and name box", async () => {
  const { zones, outlines } = await setup();
  zones[0].enter();
  assert.equal(outlines.length, 1);
  assert.equal(outlines[0].feature, zones[0].feature);
  assert.deepEqual(openNames(zones), ["Zone 1"]);
});

test("leaving a zone removes its outline and name box", async () => {
  const { zones, outlines } = await setup();
  zones[0].enter();
  zones[0].leave();
  assert.equal(outlines.length, 0);
  assert.deepEqual(openNames(zones), []);
});

test("a missed mouseout does not leave the old zone stuck", async () => {
  const { zones, outlines } = await setup();
  zones[0].enter();
  zones[1].enter(); // the browser never sent zone 1's mouseout
  zones[2].enter();
  assert.equal(outlines.length, 1);
  assert.equal(outlines[0].feature, zones[2].feature);
  assert.deepEqual(openNames(zones), ["Zone 3"]);
});

test("a name box Leaflet opens late for another zone is closed", async () => {
  // e.g. when a map drag that crossed zone 1 ends while the mouse is over zone 2
  const { zones } = await setup();
  zones[1].enter();
  zones[0].openTooltip();
  assert.deepEqual(openNames(zones), ["Zone 2"]);
});

test("a late name box is closed when no zone is hovered", async () => {
  const { zones } = await setup();
  zones[0].openTooltip();
  assert.deepEqual(openNames(zones), []);
});

test("clicking the hovered zone keeps its name box", async () => {
  const { zones } = await setup();
  zones[0].enter();
  zones[0].fire("click");
  assert.deepEqual(openNames(zones), ["Zone 1"]);
});

test("leaving the map clears the hover", async () => {
  const { zones, outlines, mapEvents } = await setup();
  zones[0].enter();
  mapEvents.mouseout();
  assert.equal(outlines.length, 0);
  assert.deepEqual(openNames(zones), []);
});

test("a late mouseout from an old zone does not clear the current one", async () => {
  const { zones, outlines } = await setup();
  zones[0].enter();
  zones[1].enter();
  zones[0].leave();
  assert.equal(outlines.length, 1);
  assert.equal(outlines[0].feature, zones[1].feature);
  assert.deepEqual(openNames(zones), ["Zone 2"]);
});

// #130: keyboard users see a zone's name box while it has focus.
test("a zone with keyboard focus keeps its name box", async () => {
  const { zones } = await setup();
  zones[1].focus();
  assert.deepEqual(openNames(zones), ["Zone 2"]);
});
