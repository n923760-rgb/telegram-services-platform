// Exercise the actual miniapp controller with a tiny DOM and owner-bound overview fixtures.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.events = {};
    this.dataset = {};
    this.attributes = {};
    this.style = {};
    this.classList = { toggle() {} };
  }
  append(...nodes) { this.children.push(...nodes); }
  appendChild(node) { this.append(node); return node; }
  prepend(node) { this.children.unshift(node); }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  removeAttribute(key) { delete this.attributes[key]; }
  addEventListener(event, handler) { this.events[event] = handler; }
  querySelectorAll(tag) {
    if (tag === "[data-service]") return all(this).filter(node => node.dataset.service);
    if (tag === "[data-group]") return all(this).filter(node => node.dataset.group);
    return all(this).filter(node => node.tag === tag);
  }
  focus() { document.activeElement = this; }
}
function all(node) { return [node, ...node.children.flatMap(all)]; }
const root = new Element("html");
const body = new Element("body");
root.appendChild(body);
const document = {
  documentElement: root,
  body,
  createElement: tag => new Element(tag),
  createElementNS: (_, tag) => new Element(tag),
  createTextNode: text => Object.assign(new Element("#text"), { textContent: text }),
  getElementById: id => all(root).find(node => node.id === id),
};
for (const id of ["screen", "notice", "tabs", "eyebrow", "heading", "subtitle", "lang"])
  root.appendChild(Object.assign(new Element(id === "lang" ? "button" : "div"), { id }));
for (const tab of ["services", "orders", "account"])
  document.getElementById("tabs").appendChild(Object.assign(new Element("button"), { dataset: { tab } }));
const order = (reference, status, name_ar, name_en) => ({
  reference, status, name_ar, name_en, status_ar: "حالة الطلب", status_en: "Order status",
  created_at: "2026-12-08T16:00:00Z", payment_mode: "test_credit", amount: "3.00",
});
const service = (slug, price, name_en, extra = {}) => ({
  slug, price, name_en, name_ar: name_en, category: "documents",
  description_en: "Document service", description_ar: "خدمة مستند",
  ...extra,
});
let overview = {
  language: "ar", payment_mode: "test_credit",
  services: [
    service("expensive", "10.00", "Document"),
    service("cheap", "2.00", "Document basic"),
    service("tie", 2, "Document alt"),
    service("paused", "1.50", "Document paused", { ai_unavailable: true }),
    service("unknown", null, "Document unknown"),
    service("blank", "", "Document blank"),
    service("by-description", 0, "Scan"),
    service("other", 3, "Document image", { category: "images" }),
  ],
  orders_window: 8, orders: [
    order("AB123456", "awaiting_payment", "مستند 1", "Document 1"),
    order("bb223456", "waiting_confirmation", "مراجعة", "Review"),
    order("cc323456", "processing", "صورة", "Image"),
    order("dd423456", "completed", "مستند 2", "Document 2"),
    order("ee523456", "failed", "ملف", "File"),
    order("ff623456", "__proto__", "غير معروف", "Unknown"),
  ],
};
const calls = [];
let status = 200, intakeOrders;
const context = {
  document, window: {
    Telegram: { WebApp: { initData: "signed", ready() {}, expand() {}, close() {} } },
    MiniAppIntake: ({ orders }) => { intakeOrders = orders; return { hide() {}, clear() {} }; },
    scrollTo() {},
  },
  fetch: async (url, options) => {
    calls.push({ url, body: options.body });
    return { ok: status === 200, status, json: async () => overview };
  },
};
for (const script of ["app/miniapp/catalog-data.js", "app/miniapp/app.js"])
  vm.runInNewContext(fs.readFileSync(script, "utf8"), context);
const byId = document.getElementById;
const cards = () => all(root).filter(node => node.className === "card order-card");
const refs = () => cards().map(card => all(card).find(node => node.className === "order-reference").textContent);
const normalizedDate = card => all(card).find(node => node.tag === "time").textContent.replace(/[٠-٩]/g, digit => String(digit.charCodeAt(0) - 0x660));
const input = value => { const node = byId("order-search"); node.value = value; node.focus(); node.events.input(); };
const click = id => byId(id).events.click();
const settle = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  await settle();
  const recent = all(root).find(node => node.className === "recent-order");
  recent.events.click();
  assert.equal(byId("order-search").value, "AB123456");
  assert.deepEqual(refs(), ["AB123456"]);
  click("order-search-clear");
  assert.deepEqual(refs(), overview.orders.map(item => item.reference));
  assert.equal(document.activeElement, byId("order-search"));
  assert.equal(byId("order-filter-action").textContent, "تحتاج إجراءً · 2");
  click("order-filter-action");
  assert.deepEqual(refs(), ["AB123456", "bb223456"]);
  input("مُسْتَنَد ab١٢٣٤٥٦");
  assert.deepEqual(refs(), ["AB123456"]);
  input("مستند bb223456");
  assert.deepEqual(refs(), [], "tokens must belong to the same order");
  input("DOCUMENT ab123456");
  assert.deepEqual(refs(), ["AB123456"]);
  assert(normalizedDate(cards()[0]).includes("2026"));
  input("مُسْتَنَد ١");
  assert.deepEqual(refs(), ["AB123456"]);
  assert.equal(document.activeElement, byId("order-search"));
  input("DOCUMENT 2");
  assert.deepEqual(refs(), []);
  assert(all(root).some(node => node.textContent === "لا توجد طلبات مطابقة ضمن الطلبات المحمّلة"));
  all(root).find(node => node.textContent === "البحث في كل الطلبات المحمّلة").events.click();
  assert.deepEqual(refs(), ["dd423456"]);
  assert.equal(byId("order-filter-all").attributes["aria-pressed"], "true");
  click("lang");
  assert.equal(byId("order-search").value, "DOCUMENT 2");
  assert.deepEqual(refs(), ["dd423456"]);
  input("ab123456");
  assert.deepEqual(refs(), ["AB123456"]);
  assert.equal(calls.length, 1, "local search and filtering must not call server");
  overview = { ...overview, orders: overview.orders.map(item =>
    item.reference === "AB123456" ? { ...item, status: "completed" } : item),
  };
  click("refresh-orders");
  await settle();
  assert.equal(byId("order-search").value, "ab123456");
  assert.deepEqual(refs(), ["AB123456"]);
  assert.equal(byId("order-filter-action").textContent, "Action needed · 1");
  intakeOrders("cc323456");
  await settle();
  assert.equal(byId("order-search").value, "cc323456");
  assert.deepEqual(refs(), ["cc323456"]);
  click("order-filter-closed");
  input("private query");
  status = 401;
  click("refresh-orders");
  await settle();
  assert.equal(cards().length, 0);
  assert.equal(byId("order-search"), undefined);
  status = 200;
  all(root).find(node => node.textContent === "Try again").events.click();
  await settle();
  assert.equal(byId("order-search").value, "");
  assert.equal(byId("order-filter-all").attributes["aria-pressed"], "true");
  assert.deepEqual(refs(), overview.orders.map(item => item.reference));
  assert(calls.every(call => call.url === "/miniapp/api/overview" &&
    call.body === '{"init_data":"signed"}'));
  console.log("Order search, action filter, reference handoff, refresh and private-state clearing: PASS");
  const tabButton = name => all(root).find(node => node.dataset.tab === name);
  const group = name => all(root).find(node => node.dataset.group === name);
  const slugs = () => all(root).filter(node => node.dataset.service).map(node => node.dataset.service);
  const sort = value => {
    const select = byId("catalog-sort");
    select.value = value;
    select.events.change();
    assert.equal(document.activeElement, byId("catalog-sort"));
  };
  const beforeSort = calls.length;
  tabButton("services").events.click();
  group("files").events.click();
  const baseline = ["expensive", "cheap", "tie", "paused", "unknown", "blank", "by-description"];
  assert.deepEqual(slugs(), baseline);
  assert.equal(byId("catalog-sort").value, "default");
  sort("price-asc");
  assert.deepEqual(slugs(), ["by-description", "paused", "cheap", "tie", "expensive", "unknown", "blank"]);
  sort("price-desc");
  assert.deepEqual(slugs(), ["expensive", "cheap", "tie", "paused", "by-description", "unknown", "blank"]);
  click("catalog-available");
  assert.deepEqual(slugs(), ["expensive", "cheap", "tie", "by-description", "unknown", "blank"]);
  click("lang");
  assert.equal(byId("catalog-sort").value, "price-desc");
  assert(all(root).some(node => node.textContent === "Sort services"));
  const search = byId("service-search");
  search.value = "document";
  search.events.input();
  sort("price-asc");
  assert.deepEqual(slugs(), ["by-description", "cheap", "tie", "expensive", "unknown", "blank"]);
  all(root).find(node => node.dataset.service === "cheap").events.click();
  click("service-back");
  assert.equal(byId("catalog-sort").value, "price-asc");
  assert.equal(document.activeElement.dataset.service, "cheap");
  sort("invalid");
  assert.equal(byId("catalog-sort").value, "default");
  assert.deepEqual(slugs(), ["expensive", "cheap", "tie", "unknown", "blank", "by-description"]);
  sort("price-desc");
  all(root).find(node => node.className === "back-button").events.click();
  group("files").events.click();
  assert.equal(byId("catalog-sort").value, "default");
  assert.deepEqual(slugs(), baseline);
  assert.equal(calls.length, beforeSort);
  sort("price-asc");
  tabButton("orders").events.click();
  overview = { ...overview, payment_mode: "stars", services: overview.services.map(item => ({
    ...item, price: item.price === null || item.price === "" ? item.price : Number(item.price) * 10,
  })) };
  click("refresh-orders");
  await settle();
  tabButton("services").events.click();
  assert.equal(byId("catalog-sort").value, "price-asc");
  assert.deepEqual(slugs(), ["by-description", "paused", "cheap", "tie", "expensive", "unknown", "blank"]);
  tabButton("orders").events.click();
  status = 401;
  click("refresh-orders");
  await settle();
  status = 200;
  all(root).find(node => node.textContent === "Try again").events.click();
  await settle();
  tabButton("services").events.click();
  group("files").events.click();
  assert.equal(byId("catalog-sort").value, "default");
  assert.deepEqual(slugs(), baseline);
  console.log("Catalog price sorting, search, filters, stable ties, unknown prices, focus and privacy: PASS");
})().catch(error => { console.error(error); process.exitCode = 1; });
