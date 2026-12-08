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
  querySelectorAll(tag) { return all(this).filter(node => node.tag === tag); }
  focus() { document.activeElement = this; }
}
function all(node) { return [node, ...node.children.flatMap(all)]; }
const root = new Element("html");
const document = {
  documentElement: root,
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
let overview = {
  language: "ar", services: [], payment_mode: "test_credit",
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
vm.runInNewContext(fs.readFileSync("app/miniapp/app.js", "utf8"), context);
const byId = document.getElementById;
const cards = () => all(root).filter(node => node.className === "card order-card");
const refs = () => cards().map(card => all(card).find(node => node.className === "order-reference").textContent);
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
})().catch(error => { console.error(error); process.exitCode = 1; });
