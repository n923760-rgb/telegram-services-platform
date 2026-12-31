/* Optional developer browser check. Uses Playwright and synthetic overview data only. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const workflowSnapshot = JSON.parse(
  execFileSync(
    "uv",
    [
      "run",
      "python",
      "-c",
      `
import json
from app.core.models import Service
from app.core.settings import config
from app.miniapp.api import visible_services
from app.services.registry import registry
from app.wallet.ledger import halalas
from app.workflows import group_workflows
cfg = config()
cfg.miniapp_bot_username = "ExampleBot"
cfg.admin_ids = []
rows = [Service(slug=p.slug, name_ar=p.name_ar, name_en=p.name_en,
    description_ar=p.description_ar, price_halala=halalas(p.price_sar))
    for p in registry.types.values() if registry.can_request(p.slug)]
services = visible_services(rows, user_id=4242, stars=False, ai_available=True)
print(json.dumps({"language": "ar", "payment_mode": "test_credit", "categories": [],
    "services": services, "workflows": group_workflows(services),
    "orders": [{"reference": "demo0001", "name_ar": "مستند تجريبي", "name_en": "Demo document",
    "status": "completed", "payment_mode": "test_credit", "amount": "3.00",
    "status_ar": "مكتمل", "status_en": "Completed", "created_at": "2026-10-22T10:00:00Z"}],
    "bot_url": "https://t.me/ExampleBot", "orders_window": 8,
    "credit": {"available_sar": "12.00", "reserved_sar": "0.00"}}))
`,
    ],
    {
      cwd: root,
      encoding: "utf8",
      env: {
        ...process.env,
        APP_ENV: "test",
        AI_ENABLED: "false",
        BOT_TOKEN: "123456:TEST_TOKEN_ONLY",
        DATABASE_URL: "postgresql+asyncpg://test:test@127.0.0.1/services_test",
      },
    },
  ),
);
// Legacy category-mode regression uses the same fixture without workflow groups.
const snapshot = structuredClone(workflowSnapshot);
delete snapshot.workflows;
workflowSnapshot.intake_enabled = true;

async function main() {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.MINIAPP_CHROMIUM_PATH
      ? { executablePath: process.env.MINIAPP_CHROMIUM_PATH }
      : {}),
    args: process.env.MINIAPP_CHROMIUM_ARGS
      ? JSON.parse(process.env.MINIAPP_CHROMIUM_ARGS)
      : ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 390, height: 844 },
      colorScheme: "light",
    });
    const page = await context.newPage();
    const errors = [];
    const requests = [];
    const uploads = [];
    const intakeDraft = {
      slug: "images_to_pdf", ready: false, revision: "synthetic-revision", name_ar: "الصور", name_en: "Images",
      field: {
        index: 0, kind: "image", choices: [], prompt: { ar: "اختر صورة", en: "Choose an image" },
        required: true, multiple: true, received: 1, max_items: 4, max_bytes: 1024,
      },
    };
    let mode = "ok";
    let releaseFetch;
    page.on("pageerror", (error) => errors.push(error.message));
    await page.addInitScript(() => {
      window.uiTest = { links: [], closed: 0, events: [], backVisible: false };
      window.Telegram = {
        WebApp: {
          initData: "synthetic-init-data",
          colorScheme: "light",
          ready() {},
          expand() {},
          close() {
            window.uiTest.events.push("close");
            window.uiTest.closed++;
          },
          openTelegramLink(url) {
            window.uiTest.events.push("open");
            if (window.uiTest.throwLink) throw new Error("Unsupported link");
            window.uiTest.links.push(url);
          },
          onEvent() {},
          BackButton: {
            show() {
              window.uiTest.backVisible = true;
            },
            hide() {
              window.uiTest.backVisible = false;
            },
            onClick(fn) {
              window.uiTest.back = fn;
            },
          },
        },
      };
    });
    await page.route("**/*", async (route) => {
      const url = new URL(route.request().url());
      const pathname = url.pathname;
      if (url.origin === "https://miniapp.test" && pathname === "/miniapp/api/overview") {
        requests.push({
          method: route.request().method(),
          body: route.request().postDataJSON(),
        });
        if (mode === "slow")
          await new Promise((resolve) => {
            releaseFetch = resolve;
          });
        if (["500", "401", "403"].includes(mode))
          return route.fulfill({
            status: Number(mode),
            contentType: "application/json",
            body: "{}",
          });
        const data = structuredClone(snapshot);
        if (mode === "intake-upload" || mode === "credit-intake") data.intake_enabled = true;
        if (mode === "credit-intake") data.confirmation_enabled = true;
        if (mode.startsWith("tracking")) {
          data.orders = [
            "queued",
            "awaiting_payment",
            "waiting_confirmation",
            "processing",
            "delivering",
            "completed",
            "failed",
            "cancelled",
            "refunded",
            "__proto__",
          ].map((status, i) => ({
            reference: "track" + String(i + 1).padStart(3, "0"),
            name_ar: "طلب تجريبي " + (i + 1),
            name_en: "Demo request " + (i + 1),
            status:
              mode === "tracking-updated" && i === 2 ? "completed" : status,
            status_ar: "حالة تجريبية",
            status_en: "Sample status",
            payment_mode: i === 1 ? "stars" : "test_credit",
            amount: i === 1 ? 9 : "3.75",
            created_at: "2026-10-22T22:15:00Z",
          }));
          if (mode === "tracking-unsafe")
            data.bot_url = "https://evil.example/ExampleBot";
          if (mode === "tracking-finished")
            data.orders = data.orders.filter((o) => o.status === "completed");
        }
        if (mode === "empty") {
          data.services = [];
          data.orders = [];
        }
        if (mode === "stars" || mode === "stars-intake") {
          data.payment_mode = "stars";
          data.credit = null;
          if (mode === "stars-intake") {
            data.intake_enabled = true;
            data.confirmation_enabled = true;
          }
          data.services.forEach((s) => {
            s.price = 8;
          });
        }
        if (mode === "paused")
          data.services.forEach((s) => {
            s.ai_unavailable = true;
            s.request_url = null;
          });
        if (mode === "mixed-availability")
          data.services.forEach((s, index) => {
            s.ai_unavailable = index % 2 === 0;
            s.ai_options_unavailable = index % 2 !== 0;
            if (s.ai_unavailable) s.request_url = null;
          });
        if (mode === "direct")
          data.services.forEach((s) => {
            s.ai_options_unavailable = true;
          });
        if (mode === "unknown") data.services[0].category = "future-category";
        if (mode === "unsafe") {
          data.services[0].name_ar =
            '<img src=x onerror="window.uiUnsafe=true">';
          data.services[0].request_url =
            "https://evil.example/ExampleBot?start=request_csv_review";
          data.services[0].description_ar =
            "<script>window.uiUnsafe=true</script>";
        }
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(data),
        });
      }
      if (mode === "intake-upload" && url.origin === "https://miniapp.test") {
        if (pathname === "/miniapp/api/draft") {
          assert.equal(route.request().postDataJSON().action, "open");
          return route.fulfill({ json: { draft: intakeDraft } });
        }
        if (pathname === "/miniapp/api/draft/upload") {
          uploads.push({
            headers: route.request().headers(),
            body: route.request().postDataBuffer(),
          });
          if (uploads.length === 1) return route.fulfill({ status: 429, json: {} });
          return route.fulfill({ json: { draft: {
            ...intakeDraft, revision: "revision-" + uploads.length,
            field: { ...intakeDraft.field, received: uploads.length },
          } } });
        }
      }
      if (
        url.origin === "https://miniapp.test" &&
        [
          "/miniapp",
          "/miniapp/app.js",
          "/miniapp/catalog-data.js",
          "/miniapp/intake.js",
          "/miniapp/result-review.js",
          "/miniapp/publications.js",
          "/miniapp/styles.css",
          "/miniapp/styles-base.css",
          "/miniapp/styles-screens.css",
          "/miniapp/styles-modules.css",
        ].includes(pathname)
      ) {
        assert.equal(route.request().method(), "GET");
        const file =
          pathname === "/miniapp" ? "index.html" : pathname.split("/").pop();
        return route.fulfill({
          contentType: file.endsWith(".js")
            ? "application/javascript"
            : file.endsWith(".css")
              ? "text/css"
              : "text/html",
          body: fs.readFileSync(path.join(root, "app/miniapp", file)),
        });
      }
      assert.equal(
        url.href,
        "https://telegram.org/js/telegram-web-app.js",
        "unexpected browser request",
      );
      return route.fulfill({ body: "" });
    });
    async function load() {
      await page.goto("https://miniapp.test/miniapp");
      await page.locator("#notice").waitFor({ state: "hidden" });
    }
    async function noOverflow() {
      assert.equal(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        true,
      );
    }
    async function allServices() {
      await page
        .getByRole("button", { name: "جميع الخدمات", exact: true })
        .click();
    }

    if (process.env.MINIAPP_TEST_ORDERS === "1") {
      mode = "tracking";
      await load();
      await page.locator('[data-tab="orders"]').click();
      assert.equal(await page.locator(".order-card").count(), 10);
      assert.equal(
        await page.locator("#order-filter-active").innerText(),
        "الجارية · 5",
      );
      assert.equal(
        await page.locator("#order-filter-closed").innerText(),
        "المنتهية · 4",
      );
      const beforeFilter = requests.length;
      assert.equal(await page.locator("#order-filter-action").innerText(), "تحتاج إجراءً · 2");
      await page.locator("#order-filter-action").click();
      assert.equal(await page.locator(".order-card").count(), 2);
      const orderSearch = page.locator("#order-search");
      await orderSearch.fill("TRACK002");
      assert.equal(await page.locator(".order-card").count(), 1);
      assert.equal(await page.locator(".order-reference").innerText(), "track002");
      await orderSearch.fill("طلب تجريبي ٣");
      assert.equal(await page.locator(".order-reference").innerText(), "track003");
      assert.equal(await orderSearch.evaluate(el => el === document.activeElement), true);
      await orderSearch.fill("track006");
      await page.getByText("لا توجد طلبات مطابقة ضمن الطلبات المحمّلة", { exact: true }).waitFor();
      await page.getByRole("button", { name: "البحث في كل الطلبات المحمّلة", exact: true }).click();
      assert.equal(await page.locator(".order-reference").innerText(), "track006");
      await page.locator("#lang").click();
      assert.equal(await orderSearch.inputValue(), "track006");
      assert.equal(await page.locator(".order-reference").innerText(), "track006");
      await page.getByRole("button", { name: "Clear order search", exact: true }).click();
      assert.equal(await page.locator(".order-card").count(), 10);
      assert.equal(await orderSearch.evaluate(el => el === document.activeElement), true);
      await page.locator("#lang").click();
      assert.equal(requests.length, beforeFilter);
      await page.locator("#order-filter-active").click();
      assert.equal(await page.locator(".order-card").count(), 5);
      assert.equal(
        await page
          .locator("#order-filter-active")
          .evaluate((el) => el === document.activeElement),
        true,
      );
      await page.locator("#lang").click();
      assert.equal(
        await page.locator("#order-filter-active").getAttribute("aria-pressed"),
        "true",
      );
      const payment = page
        .locator(".order-card")
        .filter({ hasText: "track002" });
      assert.match(
        await payment.locator(".order-amount").innerText(),
        /9 Stars/,
      );
      assert.doesNotMatch(
        await payment.locator(".order-amount").innerText(),
        /SAR|Test credit/,
      );
      assert.match(
        await page
          .locator(".order-card")
          .filter({ hasText: "track001" })
          .locator(".order-amount")
          .innerText(),
        /3.75 SAR · Test credit/,
      );
      await page
        .getByRole("button", { name: "Review result in bot", exact: true })
        .click();
      assert.deepEqual(await page.evaluate(() => window.uiTest.links), [
        "https://t.me/ExampleBot",
      ]);
      assert.equal(await page.evaluate(() => window.uiTest.closed), 1);
      assert.deepEqual(await page.evaluate(() => window.uiTest.events), [
        "open", "close",
      ]);
      await page.evaluate(() => {
        window.uiTest.throwLink = true;
        window.uiTest.events = [];
      });
      await page
        .getByRole("button", { name: "Review result in bot", exact: true })
        .click();
      assert.equal(await page.evaluate(() => window.uiTest.closed), 2);
      assert.deepEqual(await page.evaluate(() => window.uiTest.events), [
        "open", "close",
      ]);
      await page.evaluate(() => {
        delete window.Telegram.WebApp.openTelegramLink;
        window.uiTest.events = [];
      });
      await page
        .getByRole("button", { name: "Review result in bot", exact: true })
        .click();
      assert.equal(await page.evaluate(() => window.uiTest.closed), 3);
      assert.deepEqual(await page.evaluate(() => window.uiTest.events), ["close"]);
      assert.equal(
        requests.length,
        beforeFilter,
        "filter, language and chat actions must not mutate or refresh",
      );
      mode = "tracking-updated";
      await page.locator("#refresh-orders").click();
      await page.waitForFunction(
        () =>
          document.getElementById("order-filter-active").textContent ===
          "In progress · 4",
      );
      assert.equal(await page.locator(".order-card").count(), 4);
      assert.equal(
        await page.locator("#order-filter-active").getAttribute("aria-pressed"),
        "true",
      );
      await page.locator("#order-filter-closed").click();
      assert.equal(await page.locator(".order-card").count(), 5);
      assert.match(
        await page
          .locator(".order-card")
          .filter({ hasText: "track007" })
          .locator(".order-next")
          .innerText(),
        /could not finish/,
      );
      await page.locator("#order-filter-all").click();
      assert.match(
        await page
          .locator(".order-card")
          .filter({ hasText: "track010" })
          .locator(".order-next")
          .innerText(),
        /Status unavailable/,
      );
      assert.equal(
        await page
          .locator(".order-card")
          .filter({ hasText: "track010" })
          .locator("button")
          .count(),
        0,
      );
      for (const scheme of ["light", "dark"]) {
        await page.emulateMedia({ colorScheme: scheme });
        for (const language of ["en", "ar"]) {
          if ((await page.locator("html").getAttribute("lang")) !== language)
            await page.locator("#lang").click();
          if (process.env.MINIAPP_AXE === "1") {
            const AxeBuilder = require("@axe-core/playwright").default;
            const result = await new AxeBuilder({ page })
              .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
              .analyze();
            assert.deepEqual(
              result.violations.map((v) => ({
                id: v.id,
                targets: v.nodes.map((n) => n.target),
              })),
              [],
            );
          }
          for (const width of [320, 390, 768]) {
            await page.setViewportSize({ width, height: 844 });
            await noOverflow();
            if (width === 390 && process.env.MINIAPP_SCREENSHOT_DIR) {
              fs.mkdirSync(process.env.MINIAPP_SCREENSHOT_DIR, {
                recursive: true,
              });
              await page.screenshot({
                path: path.join(
                  process.env.MINIAPP_SCREENSHOT_DIR,
                  `orders-${language}-${scheme}.png`,
                ),
                fullPage: true,
              });
            }
          }
        }
      }
      mode = "tracking-finished";
      await load();
      await page.locator('[data-tab="orders"]').click();
      await page.locator("#order-filter-active").click();
      assert.equal(await page.locator(".order-card").count(), 0);
      await page
        .getByText("لا توجد طلبات ضمن هذا التصنيف", { exact: true })
        .waitFor();
      mode = "tracking-unsafe";
      await load();
      await page.locator('[data-tab="orders"]').click();
      await page
        .getByRole("button", { name: "راجع النتيجة في البوت", exact: true })
        .click();
      assert.equal(await page.evaluate(() => window.uiTest.closed), 1);
      assert.deepEqual(await page.evaluate(() => window.uiTest.links), []);
      mode = "500";
      await page.locator("#refresh-orders").click();
      await page.locator("#notice.error").waitFor();
      assert.equal(await page.locator(".order-card").count(), 10);
      await page.locator("#order-search").fill("private query");
      await page.locator("#order-filter-action").click();
      mode = "401";
      await page.locator("#refresh-orders").click();
      await page.waitForFunction(
        () => !document.getElementById("order-search"),
      );
      assert.equal(await page.locator(".order-card").count(), 0);
      assert.equal(await page.locator(".order-filter").count(), 0);
      mode = "tracking";
      await page.locator("#screen button").click();
      await page.locator("#order-search").waitFor();
      assert.equal(await page.locator("#order-search").inputValue(), "");
      assert.equal(await page.locator("#order-filter-all").getAttribute("aria-pressed"), "true");
      assert.equal(await page.locator(".order-card").count(), 10);
      assert.deepEqual(errors, []);
      assert.ok(
        requests.every(
          (r) =>
            r.method === "POST" &&
            JSON.stringify(r.body) === '{"init_data":"synthetic-init-data"}',
        ),
      );
      console.log(
        "PASS: synthetic order search/action/state filters, focus/language, historical payment, review/result chat-only actions, refreshed transitions, empty/unknown states, unsafe-link fallback, privacy, AR/EN accessibility and light/dark 320/390/768px layouts.",
      );
      return;
    }
    await load();
    assert.equal(await page.locator("[data-group]").count(), 4);
    assert.equal(await page.locator("[data-service]").count(), 0);
    assert.equal(await page.locator("#tabs button").count(), 3);
    assert.equal(await page.evaluate(() => window.uiTest.backVisible), false);
    const serviceCount = snapshot.services.length;
    await allServices();
    assert.equal(await page.locator("[data-service]").count(), serviceCount);
    assert.equal(requests.length, 1, "browsing should not refetch or mutate");
    await page.evaluate(() => window.uiTest.back());
    assert.equal(await page.locator("[data-group]").count(), 4);
    await page.locator('[data-group="files"]').click();
    assert.equal(
      await page.locator("[data-service]").count(),
      snapshot.services.filter((s) => ["documents", "pdf"].includes(s.category))
        .length,
    );
    await page.locator('[data-service="text_to_word_pdf"]').click();
    assert.equal(
      await page
        .locator("#service-back")
        .evaluate((el) => el === document.activeElement),
      true,
    );
    await page.locator("#lang").click();
    assert.equal(await page.locator("html").getAttribute("dir"), "ltr");
    await page
      .getByRole("heading", {
        name: snapshot.services.find((s) => s.slug === "text_to_word_pdf")
          .name_en,
        exact: true,
      })
      .waitFor();
    const word = snapshot.services.find(s => s.slug === "text_to_word_pdf");
    assert.notEqual(word.description_en, word.description_ar);
    assert.equal(await page.locator(".detail-description").innerText(), word.description_en);
    await page.getByRole("heading", { name: "Before you start", exact: true }).waitFor();
    assert.equal(await page.locator(".service-input-item").count(), word.input_types.length);
    await page.getByText("Text or details", { exact: true }).waitFor();
    await noOverflow();
    await page.locator("#service-request").click();
    assert.deepEqual(await page.evaluate(() => window.uiTest.links), [
      "https://t.me/ExampleBot?start=request_text_to_word_pdf",
    ]);
    assert.equal(await page.evaluate(() => window.uiTest.closed), 0);
    await page.evaluate(() => window.uiTest.back());
    assert.equal(
      await page
        .locator('[data-service="text_to_word_pdf"]')
        .evaluate((el) => el === document.activeElement),
      true,
    );
    await page.getByRole("button", { name: "Categories", exact: true }).click();
    assert.equal(
      await page
        .locator('[data-group="files"]')
        .evaluate((el) => el === document.activeElement),
      true,
    );
    await page.locator("#lang").click();
    await page.locator("#service-search").pressSequentially("انشاء");
    assert.equal(
      await page
        .locator("#service-search")
        .evaluate((el) => el === document.activeElement),
      true,
      "typing must keep the keyboard focused",
    );
    assert.ok(
      (await page.locator("[data-service]").count()) > 0,
      "Arabic alef/diacritic normalization",
    );
    await page.locator('[data-service="text_to_pdf"]').click();
    await page.locator("#service-back").click();
    assert.equal(await page.locator("#service-search").inputValue(), "انشاء");
    await page.getByRole("button", { name: "مسح البحث", exact: true }).click();
    await page.locator('[data-group="writing"]').click();
    await page.locator("#service-search").fill("csv");
    await page
      .getByRole("heading", { name: "لم نجد خدمة مطابقة", exact: true })
      .waitFor();
    await page
      .getByRole("button", { name: "البحث في جميع الخدمات", exact: true })
      .click();
    assert.equal(await page.locator("[data-service]").count(), 1);
    await page.locator('[data-service="csv_review"]').waitFor();
    assert.equal(requests.length, 1);
    await page.locator('[data-tab="orders"]').click();
    await page
      .locator(".order-reference")
      .getByText("demo0001", { exact: true })
      .waitFor();
    await page.locator("#lang").click();
    const beforeRefresh = requests.length;
    mode = "slow";
    await page.evaluate(() => {
      document.getElementById("refresh-orders").click();
      document.getElementById("refresh-orders").click();
    });
    await page.waitForFunction(
      () => document.getElementById("refresh-orders").disabled,
    );
    while (!releaseFetch)
      await new Promise((resolve) => setTimeout(resolve, 10));
    assert.equal(requests.length, beforeRefresh + 1);
    mode = "ok";
    releaseFetch();
    await page.locator("#refresh-orders").waitFor();
    await page.waitForFunction(
      () => !document.getElementById("refresh-orders").disabled,
    );
    assert.equal(
      await page.locator("html").getAttribute("lang"),
      "en",
      "refresh preserves chosen language",
    );
    mode = "500";
    await page.locator("#refresh-orders").click();
    await page.locator("#notice.error").waitFor();
    assert.equal(
      await page.locator(".order-reference").innerText(),
      "demo0001",
    );
    mode = "403";
    await page.locator("#refresh-orders").click();
    await page.waitForFunction(
      () => document.querySelectorAll(".order-reference").length === 0,
    );
    assert.equal(await page.locator("#screen").innerText(), "Try again");
    mode = "ok";
    await page.getByRole("button", { name: "Try again", exact: true }).click();
    await page.locator("#refresh-orders").waitFor();

    mode = "mixed-availability";
    await load();
    await allServices();
    const beforeAvailability = requests.length;
    const slugs = () => page.locator("[data-service]").evaluateAll(
      nodes => nodes.map(node => node.dataset.service),
    );
    const ordered = (services, direction) => services.slice()
      .sort((a, b) => direction * (Number(a.price) - Number(b.price)))
      .map(service => service.slug);
    assert.equal(await page.locator("#catalog-sort").inputValue(), "default");
    await page.getByLabel("ترتيب الخدمات").selectOption("price-asc");
    assert.deepEqual(await slugs(), ordered(snapshot.services, 1));
    assert.equal(await page.locator("#catalog-sort").evaluate(el => el === document.activeElement), true);
    await page.locator("#catalog-sort").selectOption("price-desc");
    assert.deepEqual(await slugs(), ordered(snapshot.services, -1));
    await page.setViewportSize({ width: 320, height: 844 });
    await noOverflow();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator("#catalog-available").click();
    assert.equal(
      await page.locator("#catalog-available").getAttribute("aria-pressed"),
      "true",
    );
    assert.equal(
      await page.locator("[data-service]").count(),
      Math.floor(serviceCount / 2),
    );
    assert.deepEqual(await slugs(), ordered(snapshot.services.filter((_, index) => index % 2 !== 0), -1));
    assert.equal(
      await page.locator("#catalog-available").evaluate((el) => el === document.activeElement),
      true,
    );
    assert.equal(
      await page.locator(".catalog-content .pill.paused").count(),
      0,
    );
    assert.equal(
      await page.locator(".catalog-content .pill").count(),
      Math.floor(serviceCount / 2),
    );
    await page.locator("#lang").click();
    assert.equal(
      await page.locator("#catalog-available").getAttribute("aria-pressed"),
      "true",
    );
    await page.locator("#catalog-available").click();
    assert.equal(await page.locator("[data-service]").count(), serviceCount);
    assert.equal(await page.getByLabel("Sort services").inputValue(), "price-desc");
    assert.deepEqual(await slugs(), ordered(snapshot.services, -1));
    await page.locator("#catalog-sort").selectOption("default");
    assert.deepEqual(await slugs(), snapshot.services.map(service => service.slug));
    assert.equal(requests.length, beforeAvailability);
    await page.locator("#service-search").fill("مستندات");
    const bilingualCount = await page.locator("[data-service]").count();
    assert.ok(bilingualCount > 0);
    await page.locator("#lang").click();
    assert.equal(await page.locator("[data-service]").count(), bilingualCount);
    await page.locator("#service-search").fill("unmatched private search");
    await page.locator('[data-tab="orders"]').click();
    mode = "401";
    await page.locator("#refresh-orders").click();
    await page.locator("#notice.error").waitFor();
    mode = "ok";
    await page.locator("#screen button").click();
    await page.locator("#notice").waitFor({ state: "hidden" });
    await page.locator('[data-tab="services"]').click();
    assert.equal(await page.locator("#service-search").inputValue(), "");
    assert.equal(await page.locator("[data-group]").count(), 4);

    mode = "direct";
    await load();
    await allServices();
    await page.locator('[data-service="text_to_word_pdf"]').click();
    await page
      .getByText(
        "يمكنك استخدام الخيارات المباشرة. خيارات التحسين متوقفة مؤقتًا.",
        { exact: true },
      )
      .waitFor();
    assert.equal(await page.locator("#service-request").isEnabled(), true);
    mode = "paused";
    await load();
    await allServices();
    await page.locator('[data-service="text_summary"]').click();
    assert.equal(await page.locator("#service-request").count(), 0);
    assert.equal(
      await page
        .getByRole("button", { name: "غير متاحة مؤقتًا", exact: true })
        .isDisabled(),
      true,
    );
    mode = "unknown";
    await load();
    assert.equal(await page.locator('[data-group="other"]').count(), 1);
    mode = "unsafe";
    await load();
    await allServices();
    const unsafeSlug = snapshot.services[0].slug;
    await page.locator(`[data-service="${unsafeSlug}"]`).click();
    assert.equal(await page.locator("#screen img, #screen script").count(), 0);
    assert.equal(await page.evaluate(() => window.uiUnsafe), undefined);
    assert.equal(await page.locator("#service-request").count(), 0);
    mode = "empty";
    await load();
    assert.equal(await page.locator("[data-group]").count(), 0);
    await page.locator('[data-tab="orders"]').click();
    await page
      .getByRole("button", { name: "استكشف الخدمات", exact: true })
      .click();
    mode = "stars";
    await load();
    await allServices();
    await page.locator('[data-service="text_summary"]').click();
    assert.equal(
      await page.locator(".detail-price .price").innerText(),
      "8\nنجمة",
    );
    await page.locator('[data-tab="account"]').click();
    assert.equal(await page.locator(".balance-value").count(), 0);
    await page
      .getByRole("heading", { name: "الدفع بنجوم تيليجرام", exact: true })
      .waitFor();

    mode = "stars-intake";
    await load();
    await allServices();
    await page.locator('[data-service="images_to_pdf"]').click();
    await page.getByText("قبل أن تبدأ", { exact: true }).waitFor();
    await page.getByText("حتى 5 لكل حقل", { exact: true }).waitFor();
    assert.equal(await page.locator("#service-start").isEnabled(), true);
    assert.match(await page.locator(".action-hint").innerText(), /أكّد الطلب في البوت/);
    await page.locator("#lang").click();
    await page.getByText("Up to 5 per field", { exact: true }).waitFor();
    assert.doesNotMatch(await page.locator(".steps-list").innerText(), /test credit/i);
    assert.match(await page.locator(".action-hint").innerText(), /confirm in bot chat/i);
    await noOverflow();

    mode = "credit-intake";
    await load();
    await allServices();
    await page.locator('[data-service="images_to_pdf"]').click();
    await page.locator("#lang").click();
    assert.match(await page.locator(".action-hint").innerText(), /confirm here/i);
    assert.match(await page.locator(".steps-list").innerText(), /test-credit reservation/i);
    await noOverflow();

    mode = "ok";
    for (const colorScheme of ["light", "dark"]) {
      await page.emulateMedia({ colorScheme });
      for (const width of [320, 390, 768]) {
        await page.setViewportSize({ width, height: 844 });
        await load();
        await noOverflow();
        if (width === 390 && process.env.MINIAPP_SCREENSHOT_DIR) {
          fs.mkdirSync(process.env.MINIAPP_SCREENSHOT_DIR, { recursive: true });
          await page.screenshot({
            path: path.join(
              process.env.MINIAPP_SCREENSHOT_DIR,
              `miniapp-home-${colorScheme}.png`,
            ),
            fullPage: true,
          });
        }
        await page.locator('[data-group="files"]').click();
        await noOverflow();
        await page.locator('[data-service="text_to_word_pdf"]').click();
        await noOverflow();
        if (width === 390 && process.env.MINIAPP_SCREENSHOT_DIR)
          await page.screenshot({
            path: path.join(
              process.env.MINIAPP_SCREENSHOT_DIR,
              `miniapp-detail-${colorScheme}.png`,
            ),
            fullPage: true,
          });
        await page.locator("#lang").click();
        await noOverflow();
        await page.locator('[data-tab="account"]').click();
        await noOverflow();
      }
    }
    mode = "intake-upload";
    await page.setViewportSize({ width: 320, height: 844 });
    await load();
    await allServices();
    await page.locator('[data-service="images_to_pdf"]').click();
    await page.locator("#service-start").click();
    const picker = page.locator("#intake-value");
    await picker.waitFor();
    await page.getByText("الصيغ المدعومة: JPG, JPEG, PNG, WEBP", { exact: true }).waitFor();
    assert.match(await picker.getAttribute("accept"), /\.png/);
    await picker.setInputFiles({ name: "movie.mp4", mimeType: "video/mp4", buffer: Buffer.from("invalid") });
    await page.getByText("صيغة الملف غير مدعومة لهذا الحقل. اختر إحدى الصيغ الموضحة.", { exact: true }).waitFor();
    assert.equal(uploads.length, 0);
    await noOverflow();
    await page.locator("#lang").click();
    await picker.setInputFiles({ name: "empty.png", mimeType: "image/png", buffer: Buffer.alloc(0) });
    await page.getByText("The file is empty. Choose a file with content.", { exact: true }).waitFor();
    await picker.setInputFiles({ name: "large.png", mimeType: "image/png", buffer: Buffer.alloc(1025) });
    await page.getByText("The file exceeds the size limit. Choose a smaller file.", { exact: true }).waitFor();
    assert.equal(uploads.length, 0);
    // The routed server is synthetic; backend byte validation has its own tests.
    await picker.setInputFiles([
      { name: "sample.PNG", mimeType: "application/octet-stream", buffer: Buffer.from("sample") },
      { name: "second.png", mimeType: "image/png", buffer: Buffer.from("second") },
    ]);
    await page.getByText("Files waiting to upload: 2", { exact: true }).waitFor();
    assert.equal(uploads.length, 0);
    await page.getByRole("button", { name: "Move up: second.png" }).click();
    assert.deepEqual(await page.locator(".intake-upload-name").allTextContents(), ["second.png", "sample.PNG"]);
    await page.locator("#lang").click();
    await page.getByText("ملفات بانتظار الرفع: 2", { exact: true }).waitFor();
    await noOverflow();
    await page.locator("#lang").click();
    await page.getByRole("button", { name: "Upload selected files", exact: true }).click();
    await page.getByText("Too many requests. Wait a minute before trying again.", { exact: true }).waitFor();
    assert.equal(await picker.isDisabled(), true);
    assert.equal(await page.getByRole("button", { name: "Done adding files" }).isDisabled(), true);
    assert.equal(await page.getByRole("button", { name: "Remove: second.png" }).isDisabled(), true);
    await page.getByRole("button", { name: "Try again", exact: true }).click();
    await page.getByText("Uploaded files: 3 / 4", { exact: true }).waitFor();
    assert.equal(await picker.isEnabled(), true);
    assert.equal(await page.locator(".intake-upload-name").count(), 0);
    assert.equal(uploads.length, 3);
    assert.equal(uploads[0].headers["content-type"], "image/png");
    assert.equal(uploads[0].headers["x-draft-revision"], "synthetic-revision");
    assert.match(uploads[0].headers["x-draft-operation"], /^[a-f0-9]{32}$/);
    assert.equal(uploads[1].headers["x-draft-operation"], uploads[0].headers["x-draft-operation"]);
    assert.deepEqual(uploads[0].body, Buffer.from("second"));
    assert.deepEqual(uploads[1].body, uploads[0].body);
    assert.deepEqual(uploads[2].body, Buffer.from("sample"));
    assert.equal(uploads[2].headers["x-draft-revision"], "revision-2");
    assert.equal(uploads[2].headers["content-type"], "image/png");
    assert.notEqual(uploads[2].headers["x-draft-operation"], uploads[0].headers["x-draft-operation"]);
    await noOverflow();
    console.log("PASS: real Chromium intake preflight, ordered batch staging, AR/EN, safe retry and mobile layout.");
    await page.addInitScript(() => {
      delete window.Telegram;
    });
    const beforeOutside = requests.length;
    await page.goto("https://miniapp.test/miniapp");
    await page
      .getByText("افتح التطبيق من زر القائمة داخل بوت تيليجرام للمتابعة.", {
        exact: true,
      })
      .waitFor();
    await page.locator("#lang").click();
    await page
      .getByText(
        "Open the app from the menu button inside the Telegram bot to continue.",
        { exact: true },
      )
      .waitFor();
    assert.equal(requests.length, beforeOutside);
    assert.ok(
      requests.every(
        (r) =>
          r.method === "POST" &&
          JSON.stringify(r.body) === '{"init_data":"synthetic-init-data"}',
      ),
    );
    assert.deepEqual(errors, []);
    console.log(
      "PASS: browser catalog groups/search, focus/back/language, exact bot handoff, availability, refresh privacy/failure recovery, Stars/empty/unknown/untrusted data, AR/EN light/dark at 320/390/768px. Synthetic Telegram/API only.",
    );

    const workflowContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      colorScheme: "light",
    });
    const workflowPage = await workflowContext.newPage();
    const workflowErrors = [];
    let workflowDraftRequest = null;
    workflowPage.on("pageerror", (error) => workflowErrors.push(error.message));
    await workflowPage.addInitScript(() => {
      window.Telegram = {
        WebApp: {
          initData: "synthetic-init-data",
          colorScheme: "light",
          ready() {},
          expand() {},
          close() {},
          openTelegramLink() {},
          onEvent() {},
          BackButton: { show() {}, hide() {}, onClick() {} },
        },
      };
    });
    await workflowPage.route("**/*", async (route) => {
      const url = new URL(route.request().url());
      if (
        url.origin === "https://miniapp.test" &&
        url.pathname === "/miniapp/api/overview"
      ) {
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(workflowSnapshot),
        });
      }
      if (
        url.origin === "https://miniapp.test" &&
        url.pathname === "/miniapp/api/draft"
      ) {
        const payload = route.request().postDataJSON();
        if (payload.action === "open") workflowDraftRequest = payload;
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            draft: {
              slug: "text_to_office",
              name_ar: "إنشاء ملف Word أو Excel",
              name_en: "Create a Word or Excel file",
              ready: false,
              revision: "workflow-revision",
              request_url: "https://t.me/ExampleBot?start=request_text_to_office",
              field: {
                index: 1,
                kind: "text",
                choices: [],
                prompt: { ar: "اكتب المحتوى", en: "Write content" },
                required: true,
                multiple: false,
                received: 0,
                max_items: 1,
                max_bytes: 1024,
                max_length: 12000,
                single_line: false,
                skip: { ar: "تخطي", en: "Skip" },
              },
            },
          }),
        });
      }
      if (
        url.origin === "https://miniapp.test" &&
        [
          "/miniapp",
          "/miniapp/app.js",
          "/miniapp/catalog-data.js",
          "/miniapp/intake.js",
          "/miniapp/result-review.js",
          "/miniapp/publications.js",
          "/miniapp/styles.css",
          "/miniapp/styles-base.css",
          "/miniapp/styles-screens.css",
          "/miniapp/styles-modules.css",
        ].includes(url.pathname)
      ) {
        const file = url.pathname === "/miniapp" ? "index.html" : url.pathname.split("/").pop();
        return route.fulfill({
          contentType: file.endsWith(".js")
            ? "application/javascript"
            : file.endsWith(".css")
              ? "text/css"
              : "text/html",
          body: fs.readFileSync(path.join(root, "app/miniapp", file)),
        });
      }
      return route.fulfill({ body: "" });
    });
    await workflowPage.goto("https://miniapp.test/miniapp");
    await workflowPage.locator("#notice").waitFor({ state: "hidden" });
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    assert.equal(await workflowPage.locator("[data-group]").count(), 0);
    assert.equal(
      await workflowPage.locator(".section-title").first().textContent(),
      "الخدمات الرقمية",
    );
    await workflowPage.locator("#section-products").click();
    assert.equal(
      await workflowPage.locator("#heading").textContent(),
      "منتجات رقمية جاهزة",
    );
    assert.equal(await workflowPage.locator(".products-empty h3").textContent(), "لا توجد منتجات رقمية بعد");
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 0);
    assert.equal(await workflowPage.locator("#service-search").count(), 0);
    await workflowPage.locator("#section-services").click();
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    assert.equal(await workflowPage.locator("#heading").textContent(), "ماذا تريد أن تنجز؟");
    await workflowPage.locator('[data-workflow="cv"]').click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    assert.deepEqual(
      await workflowPage.locator("[data-choice]").evaluateAll((nodes) =>
        nodes.map((node) => node.dataset.choice),
      ),
      ["cv_pdf", "cv_text", "cv_new"],
    );
    assert.equal(
      await workflowPage.locator('[data-choice="cv_pdf"] .service-description').textContent(),
      "ارفع السيرة الحالية وسنرتّبها وننسّقها في ملف قابل للتعديل.",
    );
    await workflowPage.locator("#service-search").fill("سيرة");
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    await workflowPage.locator("#service-search").fill("");
    await workflowPage.locator('[data-choice="cv_text"]').click();
    await workflowPage.locator("#service-back").waitFor();
    assert.match(
      await workflowPage.locator(".detail-card .section-title").textContent(),
      /سيرة/,
    );
    assert.equal(
      await workflowPage.locator(".detail-card .mini-label").first().textContent(),
      "تعديل سيرة (نص)",
    );
    await workflowPage.locator("#service-back").click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    assert.equal(
      await workflowPage.evaluate(() => document.activeElement.dataset.choice),
      "cv_text",
    );
    await workflowPage
      .getByRole("button", { name: "العودة إلى النتائج", exact: true })
      .click();
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    await workflowPage.locator('[data-workflow="business_documents"]').click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    assert.deepEqual(
      await workflowPage.locator("[data-choice]").evaluateAll((nodes) =>
        nodes.map((node) => node.dataset.choice),
      ),
      ["quotation", "proposal", "invoice"],
    );
    await workflowPage
      .getByRole("button", { name: "العودة إلى النتائج", exact: true })
      .click();
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    await workflowPage.locator('[data-workflow="professional_document"]').click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 4);
    assert.equal(
      await workflowPage.locator(".section-title").textContent(),
      "مستند احترافي",
    );
    assert.equal(
      await workflowPage.locator('[data-service="text_to_office"] h3').textContent(),
      "Word (.docx)",
    );
    await workflowPage.getByRole("button", { name: "العودة إلى النتائج", exact: true }).click();
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    await workflowPage.locator('[data-workflow="text_studio"]').click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    await workflowPage.locator('[data-service="text_editing"]').click();
    await workflowPage.locator("#service-back").waitFor();
    await workflowPage.locator("#service-back").click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 3);
    await workflowPage.locator("#lang").click();
    assert.equal(
      await workflowPage.locator(".section-title").textContent(),
      "Text studio",
    );
    assert.equal(
      await workflowPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      true,
    );
    await workflowPage.reload();
    await workflowPage.locator("#notice").waitFor({ state: "hidden" });
    await workflowPage
      .getByRole("button", { name: "جميع الخدمات", exact: true })
      .click();
    assert.equal(await workflowPage.locator("[data-service]").count(), 19);
    await workflowPage
      .getByRole("button", { name: "العودة إلى النتائج", exact: true })
      .click();
    assert.equal(await workflowPage.locator("[data-workflow]").count(), 8);
    await workflowPage.locator('[data-workflow="professional_document"]').click();
    await workflowPage.locator('[data-service="text_to_office"]').click();
    await workflowPage.locator("#service-start").click();
    await workflowPage.getByText("اكتب المحتوى", { exact: true }).waitFor();
    assert.deepEqual(
      {
        action: workflowDraftRequest.action,
        slug: workflowDraftRequest.slug,
        workflow: workflowDraftRequest.workflow,
        choice: workflowDraftRequest.choice,
      },
      {
        action: "open",
        slug: "text_to_office",
        workflow: "professional_document",
        choice: "word",
      },
    );
    assert.deepEqual(workflowErrors, []);
    await workflowContext.close();
    console.log(
      "PASS: workflow outcome grid (8 service categories / 19 services, empty products section), direct and multi-choice navigation, back paths, English switch and mobile width. Synthetic Telegram/API only.",
    );
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
