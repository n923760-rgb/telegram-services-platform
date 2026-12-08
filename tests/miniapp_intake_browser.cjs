// Exercise the actual intake controller with a minimal DOM and HTTP responses.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.events = {}; this.isConnected = true; }
  append(...nodes) { this.children.push(...nodes); }
  appendChild(node) { this.append(node); return node; }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute() {}
  removeAttribute() {}
  addEventListener(name, fn) { this.events[name] = fn; }
  focus() {}
}
function all(node) { return [node, ...node.children.flatMap(all)]; }
async function settle(controller) {
  for (let i = 0; i < 50 && controller.busy; i++)
    await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.busy, false);
}

async function scenario(status, detail) {
  const root = new Element("main");
  const calls = [];
  const draft = {
    ready: true, name_en: "QR codes", revision: "revision",
    review: { en: "Review" }, editable: [{ index: 0, en: "Content" }],
    confirmation: { token: "same-owner-bound-token", amount_sar: "3.00" },
  };
  const context = {
    window: {}, Uint8Array, crypto: require("node:crypto").webcrypto,
    document: {
      createElement: tag => new Element(tag),
      getElementById: id => all(root).find(node => node.id === id),
    },
    fetch: async (url, options) => {
      calls.push({ url, body: JSON.parse(options.body) });
      if (url.endsWith("/confirm"))
        return {
          ok: false, status, json: async () => {
            if (detail === null) throw new SyntaxError("non-JSON response");
            return { detail };
          },
        };
      return { ok: true, json: async () => ({ draft }) };
    },
  };
  vm.runInNewContext(fs.readFileSync("app/miniapp/intake.js", "utf8"), context);
  const controller = context.window.MiniAppIntake({ tg: { initData: "signed" }, exit() {} });
  controller.render(root, "en");
  await controller.open("qr_codes");
  const consent = all(root).find(node => node.id === "confirm-consent");
  consent.checked = true;
  consent.events.change();
  all(root).find(node => node.id === "confirm-request").events.click();
  await settle(controller);
  assert.equal(calls.length, 2);
  const checkbox = all(root).find(node => node.id === "confirm-consent");
  if (status === 409) {
    assert.equal(checkbox.checked, false);
    assert.equal(checkbox.disabled, false);
    assert(all(root).some(node => node.textContent === "Edit details"));
    assert.equal(all(root).find(node => node.id === "confirm-request").disabled, true);
    const notice = all(root).find(node => node.className === "availability").textContent;
    const expected = {
      input_invalid: "Check the field value or file type and size, then try again.",
      cv_split_source_too_long: "The source is too long for a one-page CV in two columns. Shorten the text or choose separate pages for the two languages.",
      stale_button: "The draft or service terms changed. Refresh it or continue in bot chat.",
    };
    assert.equal(notice, Object.hasOwn(expected, detail) ? expected[detail] : expected.stale_button);
  } else {
    assert.equal(checkbox.disabled, true);
    assert(!all(root).some(node => node.textContent === "Edit details"));
    all(root).find(node => node.textContent === "Try again").events.click();
    await settle(controller);
    assert.deepEqual(calls[2], calls[1]);
  }
}
async function openRetry() {
  const root = new Element("main");
  const calls = [];
  const context = {
    window: {}, Uint8Array, crypto: require("node:crypto").webcrypto,
    document: {
      createElement: tag => new Element(tag),
      getElementById: id => all(root).find(node => node.id === id),
    },
    fetch: async (url, options) => {
      calls.push({ url, body: JSON.parse(options.body) });
      if (calls.length === 1) throw new Error("offline");
      return { ok: true, json: async () => ({ draft: {
        ready: true, name_en: "QR codes", revision: "revision",
        review: { en: "Review" }, editable: [],
      } }) };
    },
  };
  vm.runInNewContext(fs.readFileSync("app/miniapp/intake.js", "utf8"), context);
  const controller = context.window.MiniAppIntake({ tg: { initData: "signed" }, exit() {} });
  controller.render(root, "en");
  await controller.open("qr_codes");
  all(root).find(node => node.textContent === "Try again").events.click();
  await settle(controller);
  assert.deepEqual(calls[1], calls[0]);
  assert(all(root).some(node => node.textContent === "Review your request"));
}
(async () => {
  await scenario(409, "input_invalid");
  await scenario(409, "cv_split_source_too_long");
  await scenario(409, "stale_button");
  await scenario(409, null);
  await scenario(409, "constructor");
  await scenario(503, "input_retry");
  await scenario(429, "rate_limit");
  await openRetry();
  console.log("Intake rejection correction and uncertain retry: PASS");
})().catch(error => { console.error(error); process.exitCode = 1; });
