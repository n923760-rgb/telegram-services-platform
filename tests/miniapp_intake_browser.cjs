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
  const followed = [];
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
      if (url.endsWith("/confirm") && status === 200)
        return { ok: true, json: async () => ({ receipt: {
          reference: "abcd1234", status_en: "Queued",
        } }) };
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
  const controller = context.window.MiniAppIntake({
    tg: { initData: "signed" }, exit() {}, orders: reference => followed.push(reference),
  });
  controller.render(root, "en");
  await controller.open("qr_codes");
  const consent = all(root).find(node => node.id === "confirm-consent");
  consent.checked = true;
  consent.events.change();
  all(root).find(node => node.id === "confirm-request").events.click();
  await settle(controller);
  assert.equal(calls.length, 2);
  const checkbox = all(root).find(node => node.id === "confirm-consent");
  if (status === 200) {
    assert.equal(checkbox, undefined);
    all(root).find(node => node.textContent === "Follow my orders").events.click();
    assert.deepEqual(followed, ["abcd1234"]);
    assert.equal(calls.length, 2);
  } else if (status === 409) {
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
async function fileScenario(kind, language, selected, expected, responseStatus = 200, multiple = true) {
  const root = new Element("main");
  const calls = [];
  const field = {
    kind, prompt: { ar: "ملف", en: "File" }, choices: [], required: false,
    multiple, received: 1, max_items: 3, max_bytes: 1024,
  };
  const draft = { ready: false, name_ar: "خدمة", name_en: "Service",
    revision: "initial", field, editing: true };
  const context = {
    window: {}, Uint8Array, crypto: require("node:crypto").webcrypto,
    document: {
      createElement: tag => new Element(tag),
      getElementById: id => all(root).find(node => node.id === id),
    },
    fetch: async (url, options) => {
      calls.push({ url, ...options });
      if (!url.endsWith("/upload")) return { ok: true, json: async () => ({ draft }) };
      if (calls.filter(call => call.url.endsWith("/upload")).length === 1 && responseStatus !== 200) {
        if (responseStatus === "offline") throw new Error("offline");
        return { ok: false, status: responseStatus };
      }
      return { ok: true, json: async () => ({ draft: {
        ...draft, revision: "next", field: { ...field, received: 2 },
      } }) };
    },
  };
  vm.runInNewContext(fs.readFileSync("app/miniapp/intake.js", "utf8"), context);
  const controller = context.window.MiniAppIntake({ tg: { initData: "signed" }, exit() {} });
  const find = predicate => all(root).find(predicate);
  const picker = () => find(node => node.id === "intake-value");
  const notice = () => find(node => node.className === "availability").textContent;
  const choose = file => { const input = picker(); input.files = [file]; input.events.change(); };
  controller.render(root, language);
  await controller.open("sample");
  assert(picker().accept.includes(kind === "audio" ? ".wav" : ".jpg"));
  assert.equal(picker().accept.includes(".pdf"), kind === "file");
  assert.equal(picker().accept.includes(".mp3"), kind !== "image");
  assert(find(node => node.textContent?.startsWith(language === "ar" ? "الصيغ المدعومة" : "Supported formats")));
  choose(selected);
  await settle(controller);
  if (!expected.mime) {
    assert.equal(calls.length, 1, "invalid picker input must not upload");
    assert.equal(notice(), expected.error);
    assert.equal(picker().disabled, false);
    return;
  }
  if (multiple) {
    assert.equal(calls.length, 1, "selection is staged before upload");
    assert.equal(picker().multiple, true);
    find(node => node.textContent === "Upload selected files").events.click();
    await settle(controller);
  } else {
    assert.equal(picker().multiple, false);
    assert(!find(node => node.textContent === "Upload selected files"));
  }
  assert.equal(calls.length, 2);
  const upload = calls[1];
  assert.equal(upload.url, "/miniapp/api/draft/upload");
  assert.equal(upload.body, selected);
  assert.equal(upload.headers["Content-Type"], expected.mime);
  assert.equal(upload.headers["X-Draft-Revision"], "initial");
  assert.match(upload.headers["X-Draft-Operation"], /^[a-f0-9]{32}$/);
  if (responseStatus === 413 || responseStatus === 415 || responseStatus === 400) {
    assert.equal(notice(), expected.error);
    assert.equal(picker().disabled, false);
    assert(!find(node => node.textContent === "Try again"));
  } else if (responseStatus !== 200) {
    assert.equal(picker().disabled, true);
    const done = find(node => node.textContent === "Done adding files");
    assert.equal(done.disabled, true);
    assert.equal(find(node => node.textContent === "Discard this edit").disabled, true);
    // Even a stale event must not replace the owner-bound pending upload.
    choose({ name: "another.png", type: "image/png", size: 1 });
    done.events.click();
    assert.equal(calls.length, 2);
    find(node => node.textContent === "Try again").events.click();
    await settle(controller);
    assert.deepEqual(calls[2], upload);
    assert.equal(picker().disabled, false);
    assert(find(node => node.textContent === "Uploaded files: 2 / 3"));
  }
}
const file = (name, type, size = 1) => ({ name, type, size });
const wrong = "This field does not support that file format. Choose a listed format.";
const large = "The file exceeds the size limit. Choose a smaller file.";
async function uploads() {
  await fileScenario("image", "en", file("single.png", "image/png"), { mime: "image/png" }, 200, false);
  for (const [kind, selected, expected] of [
    ["image", file("clip.mp4", "video/mp4"), { error: wrong }],
    ["image", file("doc.pdf", "application/pdf"), { error: wrong }],
    ["audio", file("photo.png", "image/png"), { error: wrong }],
    ["audio", file("empty.wav", "audio/wav", 0), { error: "The file is empty. Choose a file with content." }],
    ["file", file("large.pdf", "application/pdf", 1025), { error: large }],
    ["file", file("pdf", ""), { error: wrong }],
    ["file", file("x.constructor", "application/octet-stream"), { error: wrong }],
    ["file", file("video.jpg", "video/mp4"), { error: wrong }],
    ["file", file("report.PDF", "", 1024), { mime: "application/pdf" }],
    ["image", file("photo.JPG", "application/octet-stream"), { mime: "image/jpeg" }],
    ["image", file("photo", "image/png"), { mime: "image/png" }],
    ["audio", file("voice.wav", "audio/x-wav"), { mime: "audio/wav" }],
    ["audio", file("voice.ogg", "audio/ogg; codecs=opus"), { mime: "audio/ogg" }],
  ]) await fileScenario(kind, "en", selected, expected);
  await fileScenario("image", "ar", file("clip.mp4", "video/mp4"),
    { error: "صيغة الملف غير مدعومة لهذا الحقل. اختر إحدى الصيغ الموضحة." });
  for (const status of [429, 503, "offline"])
    await fileScenario("image", "en", file("photo.PNG", ""), { mime: "image/png" }, status);
  await fileScenario("file", "en", file("doc.pdf", "application/pdf"),
    { mime: "application/pdf", error: large }, 413);
  await fileScenario("file", "en", file("doc.pdf", "application/pdf"),
    { mime: "application/pdf", error: wrong }, 415);
  await fileScenario("file", "en", file("doc.pdf", "application/pdf"),
    { mime: "application/pdf", error: "Check the field value or file type and size, then try again." }, 400);
}
async function orderedBatch(mode) {
  const root = new Element("main");
  const calls = [];
  const field = { index: 0, kind: "image", choices: [], prompt: { en: "Images" },
    required: true, multiple: true, received: 1, max_items: 4, max_bytes: 1024 };
  const draft = { slug: "images_to_pdf", revision: "r1", ready: false, name_en: "Images", field };
  let received = 1, failed = false, active = 0;
  const context = {
    window: {}, Uint8Array, crypto: require("node:crypto").webcrypto,
    document: {
      createElement: tag => new Element(tag),
      getElementById: id => all(root).find(node => node.id === id),
    },
    fetch: async (url, options) => {
      if (!url.endsWith("/upload")) return { ok: true, json: async () => ({ draft }) };
      calls.push(options);
      assert.equal(++active, 1, "uploads must never overlap");
      await new Promise(resolve => setImmediate(resolve));
      active--;
      if (mode === "pause" && received === 2 && !failed) {
        failed = true;
        return { ok: false, status: 429 };
      }
      if (mode === "malformed" && !failed) {
        failed = true;
        return { ok: true, json: async () => ({}) };
      }
      received++;
      const next = { ...draft, revision: "r" + received, field: { ...field, received } };
      if (mode === "changed") next.field.index = 1;
      if (mode === "hide") controller.hide();
      return { ok: true, json: async () => ({ draft: next }) };
    },
  };
  vm.runInNewContext(fs.readFileSync("app/miniapp/intake.js", "utf8"), context);
  const controller = context.window.MiniAppIntake({ tg: { initData: "signed" }, exit() {} });
  const find = predicate => all(root).find(predicate);
  const picker = () => find(node => node.id === "intake-value");
  const click = text => find(node => node.textContent === text).events.click();
  const select = files => { const input = picker(); input.files = files; input.events.change(); };
  const names = () => all(root).filter(n => n.className === "intake-upload-name").map(n => n.textContent);
  const a = file("first.png", "image/png"), b = file("second.png", "image/png"),
    c = file("<third>.png", "image/png"), d = file("fourth.png", "image/png");
  controller.render(root, "en");
  await controller.open("images_to_pdf");
  select([a, b, c, d]);
  assert(find(n => n.textContent === "The selection exceeds the remaining file limit for this field."));
  assert.equal(names().length, 0);
  select([a, file("video.mp4", "video/mp4")]);
  assert.equal(names().length, 0, "invalid grouped selection must not partially stage");
  select([a, b, c]);
  assert.deepEqual(names(), [a.name, b.name, c.name]);
  assert.equal(picker().disabled, true);
  assert.equal(find(n => n.textContent === "Done adding files").disabled, true);
  // Move the second file before the first, then remove the third.
  all(root).filter(n => n.textContent === "Move up")[1].events.click();
  assert.deepEqual(names(), [b.name, a.name, c.name]);
  all(root).filter(n => n.textContent === "Remove")[2].events.click();
  assert.deepEqual(names(), [b.name, a.name]);
  assert.equal(picker().disabled, false);
  assert.equal(calls.length, 0);
  click("Upload selected files");
  await settle(controller);
  if (mode === "changed") {
    assert.equal(calls.length, 1);
    assert.equal(names().length, 0);
    assert(find(n => n.textContent === "The draft or service terms changed. Refresh it or continue in bot chat."));
    return;
  }
  if (mode === "hide") {
    assert.equal(calls.length, 1);
    return;
  }
  if (mode === "pause" || mode === "malformed") {
    const before = calls.length;
    assert.equal(before, mode === "pause" ? 2 : 1);
    assert.equal(picker().disabled, true);
    click("Try again");
    await settle(controller);
    assert.deepEqual(calls[before], calls[before - 1], "ambiguous retry must be exact");
  }
  const unique = calls.filter((r, i) => i === 0 ||
    r.headers["X-Draft-Operation"] !== calls[i - 1].headers["X-Draft-Operation"]);
  assert.deepEqual(unique.map(r => r.body), [b, a]);
  assert.deepEqual(unique.map(r => r.headers["X-Draft-Revision"]), ["r1", "r2"]);
  assert.equal(names().length, 0);
  assert(find(n => n.textContent === "Uploaded files: 3 / 4"));
  assert.equal(find(n => n.textContent === "Done adding files").disabled, false);
}
(async () => {
  await scenario(200);
  await scenario(409, "input_invalid");
  await scenario(409, "cv_split_source_too_long");
  await scenario(409, "stale_button");
  await scenario(409, null);
  await scenario(409, "constructor");
  await scenario(503, "input_retry");
  await scenario(429, "rate_limit");
  await openRetry();
  await uploads();
  for (const mode of ["normal", "pause", "malformed", "changed", "hide"])
    await orderedBatch(mode);
  console.log("Intake correction, upload preflight, ordered batches and exact retry: PASS");
})().catch(error => { console.error(error); process.exitCode = 1; });
