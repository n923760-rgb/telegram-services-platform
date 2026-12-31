"use strict";

window.MiniAppIntake = function ({ tg, exit, orders }) {
  let container,
    lang = "ar",
    draft = null,
    busy = false,
    error = "";
  let entered = "",
    retry = null;
  let receipt = null,
    agreed = false,
    confirmAttempted = false;
  let queued = [],
    batchRunning = false;
  const labels = {
    ar: {
      back: "العودة للخدمة",
      title: "بيانات طلبك",
      loading: "جارٍ حفظ مسودتك…",
      saved:
        "مسودة محفوظة لمدة ساعة من آخر تعديل. لم يبدأ التنفيذ ولم يُحجز رصيد.",
      next: "حفظ ومتابعة",
      skip: "تخطي هذا الحقل",
      upload: "اختر ملفًا",
      selectFiles: "اختر الملفات",
      selectedFiles: "ملفات بانتظار الرفع",
      uploadFiles: "رفع الملفات المحددة",
      orderHint: "رتّب الملفات قبل الرفع. لم تُحفظ هذه الملفات بعد، وستُفقد التحديدات عند المغادرة أو تحديث المسودة.",
      tooMany: "عدد الملفات المحددة يتجاوز العدد المتبقي لهذا الحقل.",
      up: "للأعلى",
      down: "للأسفل",
      remove: "إزالة",
      refreshFiles: "تحديث المسودة وإلغاء تحديد الملفات غير المرفوعة",
      received: "ملفات مرفوعة",
      done: "اكتفيت بهذه الملفات",
      ready: "راجع بيانات طلبك",
      handoff: "المراجعة والتأكيد في البوت",
      edit: "تعديل البيانات",
      abort: "التراجع عن التعديل",
      retry: "إعادة المحاولة",
      refresh: "تحديث المسودة",
      bot: "العودة للبوت",
      fallback: "ارجع للمحادثة وأرسل /resume لاستكمال المسودة.",
      failure: "تعذر حفظ التعديل. يمكنك إعادة المحاولة بنفس العملية.",
      invalid: "راجع قيمة الحقل أو نوع الملف وحجمه، ثم حاول مجددًا.",
      splitCvTooLong:
        "المحتوى أطول من الحد المسموح للسيرة بعمودين في صفحة واحدة. اختصر النص أو اختر النسخة الثنائية بصفحات منفصلة.",
      expired: "أعد فتح التطبيق من قائمة البوت للمتابعة.",
      denied:
        "تعذر الوصول للحساب. افتح محادثة البوت وأرسل /start، أو تواصل مع الدعم.",
      conflict: "تغيّرت المسودة أو شروط الخدمة. حدّثها، أو استكملها في البوت.",
      discardDraft: "إلغاء المسودة الحالية والبدء من جديد",
      rate: "طلبات كثيرة خلال وقت قصير. انتظر دقيقة ثم أعد المحاولة.",
      choose: "اختر إجابة واحدة",
      limit: "الحد الأقصى للملف",
      formats: "الصيغ المدعومة",
      bytes: "بايت",
      emptyFile: "الملف فارغ. اختر ملفًا يحتوي على بيانات.",
      largeFile: "حجم الملف يتجاوز الحد المسموح. اختر ملفًا أصغر.",
      wrongFile: "صيغة الملف غير مدعومة لهذا الحقل. اختر إحدى الصيغ الموضحة.",
      unavailable: "غير متاح مؤقتًا",
      reviewHint:
        "راجع بياناتك هنا، ثم انتقل للبوت لمراجعة السعر والتأكيد النهائي.",
      confirmHint:
        "راجع البيانات والسعر. عند التأكيد يُحجز المبلغ من رصيدك التجريبي ويبدأ الطلب.",
      agree: "راجعت البيانات والسعر وأوافق على حجز الرصيد التجريبي",
      confirm: "تأكيد الطلب وحجز الرصيد التجريبي",
      amount: "المبلغ من الرصيد التجريبي",
      submitted: "تم تسجيل طلبك",
      reference: "رقم الطلب",
      delivery: "تُرسل النتائج والملفات عبر محادثة البوت.",
      orders: "متابعة طلباتي",
      funds: "رصيدك التجريبي غير كافٍ لهذا الطلب.",
      paused: "الخدمة غير متاحة مؤقتًا. لم يبدأ طلب جديد.",
      concurrent: "لديك طلبات قيد التنفيذ. انتظر اكتمالها قبل طلب جديد.",
      checking:
        "تحقق من نتيجة التأكيد في طلباتي، أو أعد المحاولة لاستعادة الطلب نفسه.",
    },
    en: {
      back: "Back to service",
      title: "Your request details",
      loading: "Saving your draft…",
      saved:
        "Saved for one hour after the last edit. Processing and credit reservation have not started.",
      next: "Save and continue",
      skip: "Skip this field",
      upload: "Choose a file",
      selectFiles: "Choose files",
      selectedFiles: "Files waiting to upload",
      uploadFiles: "Upload selected files",
      orderHint: "Arrange files before uploading. These files are not saved yet; leaving or refreshing the draft discards unsent selections.",
      tooMany: "The selection exceeds the remaining file limit for this field.",
      up: "Move up",
      down: "Move down",
      remove: "Remove",
      refreshFiles: "Refresh draft and discard unsent selections",
      received: "Uploaded files",
      done: "Done adding files",
      ready: "Review your request",
      handoff: "Review and confirm in bot",
      edit: "Edit details",
      abort: "Discard this edit",
      retry: "Try again",
      refresh: "Refresh draft",
      bot: "Return to bot",
      fallback: "Return to chat and send /resume to continue the draft.",
      failure: "Could not save the change. You can retry the same operation.",
      invalid: "Check the field value or file type and size, then try again.",
      splitCvTooLong:
        "The source is too long for a one-page CV in two columns. Shorten the text or choose separate pages for the two languages.",
      expired: "Reopen the app from the bot menu to continue.",
      denied:
        "Cannot access this account. Open bot chat and send /start, or contact support.",
      conflict:
        "The draft or service terms changed. Refresh it or continue in bot chat.",
      discardDraft: "Discard the current draft and start over",
      rate: "Too many requests. Wait a minute before trying again.",
      choose: "Choose one answer",
      limit: "Maximum file size",
      formats: "Supported formats",
      bytes: "bytes",
      emptyFile: "The file is empty. Choose a file with content.",
      largeFile: "The file exceeds the size limit. Choose a smaller file.",
      wrongFile: "This field does not support that file format. Choose a listed format.",
      unavailable: "Temporarily unavailable",
      reviewHint:
        "Review your details here, then check the price and confirm in bot chat.",
      confirmHint:
        "Review the details and price. Confirmation reserves this amount from your test credit and starts the request.",
      agree:
        "I reviewed the details and price and agree to reserve test credit",
      confirm: "Confirm and reserve test credit",
      amount: "Amount from test credit",
      submitted: "Your request is registered",
      reference: "Order reference",
      delivery: "Results and files are delivered through bot chat.",
      orders: "Follow my orders",
      funds: "Your test credit is insufficient for this request.",
      paused:
        "This service is temporarily unavailable. No new request has started.",
      concurrent:
        "You have requests in progress. Wait for them to finish before starting another.",
      checking: "Check My orders, or retry to recover the same request.",
    },
  };
  const t = (key) => labels[lang][key];
  // Browser metadata is advisory; the server still validates the received bytes.
  const extensions = {
    jpg: "image/jpeg",
    jpeg: "image/jpeg",
    png: "image/png",
    webp: "image/webp",
    mp3: "audio/mpeg",
    wav: "audio/wav",
    ogg: "audio/ogg",
    pdf: "application/pdf",
  };
  const aliases = {
    "audio/x-wav": "audio/wav",
    "audio/wave": "audio/wav",
    "audio/mp3": "audio/mpeg",
    "application/ogg": "audio/ogg",
  };
  function allowedExtensions(kind) {
    return Object.keys(extensions).filter(
      (ext) => kind === "file" || extensions[ext].startsWith(kind + "/"),
    );
  }
  function uploadMime(file, allowed) {
    let mime = (file.type || "").split(";")[0].trim().toLowerCase();
    if (Object.hasOwn(aliases, mime)) mime = aliases[mime];
    if (!mime || mime === "application/octet-stream") {
      const ext = /\.([^.]+)$/.exec(file.name)?.[1].toLowerCase();
      mime = Object.hasOwn(extensions, ext) ? extensions[ext] : "";
    }
    return allowed.some((ext) => extensions[ext] === mime) ? mime : null;
  }
  function discardSelections() {
    queued = [];
    // Keep only the exact uncertain operation, not the rest of its batch.
    if (retry?.batch) retry.batch = null;
  }
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function button(text, cls, action) {
    const node = el("button", cls, text);
    node.type = "button";
    node.disabled = busy || batchRunning;
    node.addEventListener("click", action);
    return node;
  }
  function draw() {
    if (!container || !container.isConnected) return;
    container.replaceChildren();
    container.setAttribute("aria-busy", String(busy || batchRunning));
    container.appendChild(button(t("back"), "back-button", exit));
    const card = el("section", "card intake-card");
    const title = el(
      "h2",
      "section-title",
      t(receipt ? "submitted" : draft && draft.ready ? "ready" : "title"),
    );
    title.id = "intake-title";
    title.tabIndex = -1;
    card.appendChild(title);
    if (draft) card.appendChild(el("p", "mini-label", draft["name_" + lang]));
    const status = el(
      "p",
      "availability",
      busy || batchRunning ? t("loading") : error ? t(error) : "",
    );
    status.hidden = !busy && !batchRunning && !error;
    status.setAttribute("role", "status");
    card.appendChild(status);
    if (receipt) {
      card.append(
        el("p", "mini-label", t("reference")),
        el("bdi", "receipt-reference", receipt.reference),
        el("p", "pill", receipt["status_" + lang]),
        el("p", "sub", t("delivery")),
      );
      if (orders)
        card.appendChild(button(t("orders"), "primary", () => orders(receipt.reference)));
    }
    if (draft && !draft.ready && draft.field) {
      const field = draft.field;
      const pendingUpload = Boolean(retry?.file) || batchRunning;
      const prompt = el(
        field.choices.length ? "p" : "label",
        "intake-prompt",
        field.prompt[lang],
      );
      prompt.htmlFor = "intake-value";
      card.appendChild(prompt);
      if (field.choices.length) {
        const choices = el("div", "intake-choices");
        choices.setAttribute("role", "group");
        choices.setAttribute("aria-label", t("choose"));
        for (const choice of field.choices) {
          const option = button(
            choice[lang] + (choice.blocked ? " · " + t("unavailable") : ""),
            "secondary",
            () => mutate("answer", { value: choice.value }),
          );
          option.disabled = busy || choice.blocked;
          choices.appendChild(option);
        }
        card.appendChild(choices);
      } else if (field.kind === "text") {
        const input = el(
          field.single_line ? "input" : "textarea",
          "intake-value",
        );
        input.id = "intake-value";
        input.maxLength = field.max_length;
        input.dir = "auto";
        if (field.single_line) input.type = "text";
        else input.rows = 7;
        input.value = entered;
        input.disabled = busy;
        const count = el(
          "p",
          "sub intake-count",
          entered.length + " / " + field.max_length,
        );
        count.dir = "ltr";
        const next = button(t("next"), "primary", () =>
          mutate("answer", { value: entered }),
        );
        next.disabled = busy || !entered.trim();
        input.addEventListener("input", () => {
          entered = input.value;
          retry = null;
          next.disabled = busy || !entered.trim();
          count.textContent = entered.length + " / " + field.max_length;
        });
        card.append(input, count, next);
      } else {
        const input = el("input", "intake-file");
        input.id = "intake-value";
        input.type = "file";
        const allowed = allowedExtensions(field.kind);
        input.accept = [
          ...new Set(allowed.map((ext) => extensions[ext])),
          ...allowed.map((ext) => "." + ext),
        ].join(",");
        // Do not replace a potentially applied upload with a new operation.
        input.multiple = field.multiple;
        input.disabled = busy || pendingUpload ||
          (field.multiple && queued.length + field.received >= field.max_items);
        input.setAttribute("aria-label", t(field.multiple ? "selectFiles" : "upload"));
        input.addEventListener("change", () => {
          if (busy || batchRunning || retry?.file || draft?.field !== field) return;
          if (!input.files.length) return;
          if (input.files.length > (field.multiple
            ? field.max_items - field.received - queued.length
            : 1)) {
            error = "tooMany";
            draw();
            return;
          }
          const selection = [];
          for (const file of input.files) {
            const mime = uploadMime(file, allowed);
            error = !file.size
              ? "emptyFile"
              : file.size > field.max_bytes
                ? "largeFile"
                : !mime
                  ? "wrongFile"
                  : "";
            if (error) {
              draw();
              return;
            }
            selection.push({ file, mime });
          }
          if (field.multiple) {
            queued.push(...selection);
            draw();
          } else {
            const { file, mime } = selection[0];
            mutate("answer", {}, file, mime);
          }
        });
        card.append(
          input,
          el("p", "sub", t("formats") + ": " + allowed.join(", ").toUpperCase()),
          el(
            "p",
            "sub",
            t("limit") + ": " +
              (field.max_bytes % 1048576 === 0
                ? field.max_bytes / 1048576 + " MiB"
                : field.max_bytes % 1024 === 0
                  ? field.max_bytes / 1024 + " KiB"
                  : field.max_bytes + " " + t("bytes")),
          ),
        );
        if (field.multiple) {
          card.appendChild(
            el(
              "p",
              "sub",
              t("received") + ": " + field.received + " / " + field.max_items,
            ),
          );
          if (queued.length) {
            card.append(
              el("p", "sub", t("selectedFiles") + ": " + queued.length),
              el("p", "sub", t("orderHint")),
            );
            const list = el("ol", "intake-upload-list");
            for (const [index, item] of queued.entries()) {
              const row = el("li", "intake-upload-item");
              const name = el("bdi", "intake-upload-name", item.file.name);
              row.appendChild(name);
              const actions = el("div", "intake-upload-actions");
              for (const [key, offset] of [["up", -1], ["down", 1], ["remove", 0]]) {
                const action = button(t(key), "secondary", () => {
                  if (busy || batchRunning || retry?.file || queued[index] !== item) return;
                  if (offset === 0) queued.splice(index, 1);
                  else if (index + offset >= 0 && index + offset < queued.length)
                    [queued[index], queued[index + offset]] = [queued[index + offset], queued[index]];
                  else return;
                  error = "";
                  draw();
                  const prefix = "upload-" + (index + offset) + "-";
                  const target = document.getElementById(prefix + key);
                  const alternate = document.getElementById(prefix + (offset < 0 ? "down" : "up"));
                  (target && !target.disabled ? target :
                    alternate && !alternate.disabled ? alternate :
                      document.getElementById("intake-value"))?.focus();
                });
                action.id = "upload-" + index + "-" + key;
                action.setAttribute("aria-label", t(key) + ": " + item.file.name);
                action.disabled = pendingUpload || busy ||
                  (offset !== 0 && (index + offset < 0 || index + offset >= queued.length));
                actions.appendChild(action);
              }
              row.appendChild(actions);
              list.appendChild(row);
            }
            const upload = button(t("uploadFiles"), "primary", runBatch);
            upload.disabled = busy || pendingUpload;
            card.append(list, upload);
          }
          if (field.received) {
            const done = button(t("done"), "primary", () => mutate("done"));
            done.disabled = busy || pendingUpload || queued.length > 0;
            card.appendChild(done);
          }
        }
      }
      if (!field.required && !field.received && !field.skip_blocked) {
        const skip = button(field.skip[lang] || t("skip"), "text-button", () =>
          mutate("skip"),
        );
        skip.disabled = busy || pendingUpload || queued.length > 0;
        card.appendChild(skip);
      }
      if (draft.editing) {
        const abort = button(t("abort"), "text-button", () => mutate("abort"));
        abort.disabled = busy || pendingUpload || queued.length > 0;
        card.appendChild(abort);
      }
    }
    if (draft && draft.ready) {
      card.append(
        el("p", "sub", t(draft.confirmation ? "confirmHint" : "reviewHint")),
        el("p", "intake-review", draft.review[lang]),
      );
      const url = draft.request_url;
      if (draft.confirmation) {
        card.appendChild(
          el(
            "p",
            "confirmation-amount",
            t("amount") +
              ": " +
              draft.confirmation.amount_sar +
              (lang === "ar" ? " ر.س" : " SAR"),
          ),
        );
        const label = el("label", "confirmation-consent");
        const check = el("input", "");
        check.type = "checkbox";
        check.id = "confirm-consent";
        check.checked = agreed;
        check.disabled = busy || confirmAttempted;
        const confirm = button(t("confirm"), "primary", () => {
          if (!agreed || busy || confirmAttempted) return;
          confirmAttempted = true;
          retry = {
            payload: {
              action: "confirm",
              token: draft.confirmation.token,
              accepted: true,
            },
          };
          send(retry);
        });
        confirm.id = "confirm-request";
        confirm.disabled = busy || !agreed || confirmAttempted;
        check.addEventListener("change", () => {
          agreed = check.checked;
          confirm.disabled = busy || !agreed || confirmAttempted;
        });
        label.append(check, el("span", "", t("agree")));
        card.append(label, confirm);
      } else if (
        typeof url === "string" &&
        /^https:\/\/t\.me\/[A-Za-z][A-Za-z0-9_]{1,28}bot\?start=request_[a-z][a-z0-9_]{0,39}$/i.test(
          url,
        ) &&
        tg &&
        typeof tg.openTelegramLink === "function"
      )
        card.appendChild(
          button(t("handoff"), "primary", () => tg.openTelegramLink(url)),
        );
      else
        card.append(
          button(t("bot"), "primary", () => tg && tg.close()),
          el("p", "sub", t("fallback")),
        );
      const edit = el("details", "intake-edit");
      edit.appendChild(el("summary", "", t("edit")));
      for (const field of draft.editable)
        edit.appendChild(
          button(field[lang], "secondary", () =>
            mutate("edit", { index: field.index }),
          ),
        );
      if (!confirmAttempted) card.appendChild(edit);
    }
    if (draft && !receipt && !confirmAttempted && !busy && !batchRunning)
      card.appendChild(
        button(t("discardDraft"), "text-button", discardDraft),
      );
    if (error) {
      if (retry)
        card.appendChild(button(t("retry"), "secondary", () =>
          retry?.batch === queued ? runBatch() : retry && send(retry),
        ));
      if (retry?.payload.action !== "confirm")
        card.appendChild(
          button(t(queued.length ? "refreshFiles" : "refresh"), "text-button", () => {
            discardSelections();
            return send({ payload: { action: "view" } });
          }),
        );
      card.append(
        button(t("bot"), "text-button", () => tg && tg.close()),
        el("p", "sub", t("fallback")),
      );
    }
    if (draft && !receipt)
      card.appendChild(
        el("p", "fine-print", t(confirmAttempted ? "checking" : "saved")),
      );
    container.appendChild(card);
  }
  async function discardDraft() {
    if (busy || batchRunning) return;
    busy = true;
    error = "";
    draw();
    try {
      const response = await fetch("/miniapp/api/draft", {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ init_data: tg.initData, action: "discard" }),
      });
      if (!response.ok) {
        error = response.status === 429 ? "rate" : "failure";
        busy = false;
        draw();
        return;
      }
      draft = null;
      receipt = null;
      agreed = false;
      confirmAttempted = false;
      entered = "";
      retry = null;
      discardSelections();
      busy = false;
      exit();
      return;
    } catch {
      error = "failure";
    }
    busy = false;
    draw();
  }
  async function send(operation) {
    if (busy) return;
    busy = true;
    error = "";
    draw();
    try {
      const payload = { init_data: tg.initData, ...operation.payload };
      const file = operation.file;
      const confirming = payload.action === "confirm";
      if (confirming) delete payload.action;
      const response = await fetch(
        confirming
          ? "/miniapp/api/confirm"
          : file
            ? "/miniapp/api/draft/upload"
            : "/miniapp/api/draft",
        {
          method: "POST",
          credentials: "same-origin",
          cache: "no-store",
          headers: file
            ? {
                "Content-Type": operation.mime,
                "X-Telegram-Init-Data": tg.initData,
                "X-Draft-Revision": payload.revision,
                "X-Draft-Operation": payload.operation,
              }
            : { "Content-Type": "application/json" },
          body: file || JSON.stringify(payload),
        },
      );
      if (!response.ok) {
        if ([401, 403].includes(response.status)) {
          draft = null;
          receipt = null;
          agreed = false;
          entered = "";
          retry = null;
          discardSelections();
        }
        if (file && response.status === 409) discardSelections();
        error =
          response.status === 429
            ? "rate"
            : response.status === 401
              ? "expired"
              : response.status === 403
                ? "denied"
                : response.status === 409
                  ? "conflict"
                  : [400, 413, 415].includes(response.status)
                    ? file && response.status === 413
                      ? "largeFile"
                      : file && response.status === 415
                        ? "wrongFile"
                        : "invalid"
                    : "failure";
        if (response.status < 500 && response.status !== 429) retry = null;
        if (confirming && response.status === 409) {
          // A definitive rejection permits correction; uncertain failures retain
          // the original confirmation operation for receipt recovery.
          confirmAttempted = false;
          agreed = false;
          const detail = (await response.json().catch(() => null))?.detail;
          const rejection = {
            input_invalid: "invalid",
            cv_split_source_too_long: "splitCvTooLong",
            insufficient: "funds",
            concurrent_limit: "concurrent",
            provider_config: "paused",
            service_ai_unavailable: "paused",
            cost_cap: "paused",
            user_cost_cap: "paused",
          };
          if (typeof detail === "string" && Object.hasOwn(rejection, detail))
            error = rejection[detail];
        }
        return;
      }
      const result = await response.json();
      if (file && (!result.draft?.revision || result.draft.revision === payload.revision))
        throw new Error("Invalid upload response");
      if (result.receipt) {
        receipt = result.receipt;
        draft = null;
        entered = "";
        agreed = false;
        retry = null;
        return;
      }
      if (result.draft?.confirmation?.token !== draft?.confirmation?.token)
        agreed = false;
      if (!result.draft || !draft || result.draft.revision !== draft.revision)
        entered = "";
      draft = result.draft;
      confirmAttempted = false;
      retry = null;
      return true;
    } catch (_) {
      error = "failure";
    } finally {
      busy = false;
      draw();
      if (container && container.isConnected)
        document.getElementById("intake-title")?.focus();
    }
  }
  function makeOperation(action, extra = {}, file = null, mime = null) {
    return {
      payload: {
        action,
        revision: draft.revision,
        operation: Array.from(
          crypto.getRandomValues(new Uint8Array(16)),
          (byte) => byte.toString(16).padStart(2, "0"),
        ).join(""),
        ...extra,
      },
      file,
      mime,
    };
  }
  function mutate(action, extra = {}, file = null, mime = null) {
    if (busy || batchRunning || !draft || retry?.file || queued.length) return;
    retry = makeOperation(action, extra, file, mime);
    return send(retry);
  }
  async function runBatch() {
    if (busy || batchRunning || !draft?.field?.multiple || !queued.length) return;
    if (retry?.file && retry.batch !== queued) return;
    const batch = queued;
    const index = draft.field.index;
    const slug = draft.slug;
    batchRunning = true;
    try {
      while (batch === queued && batch.length && container?.isConnected) {
        const { file, mime } = batch[0];
        const received = draft.field.received;
        const max = draft.field.max_items;
        retry = retry?.batch === batch ? retry : {
          ...makeOperation("answer", {}, file, mime), batch,
        };
        if (!await send(retry)) break;
        if (batch !== queued) break;
        batch.shift();
        // Only continue on an acknowledged increment of this exact field.
        // At the limit the server may advance to the next field automatically.
        if (batch.length && (
          draft?.ready || draft?.slug !== slug || draft?.field?.index !== index ||
          !draft?.field?.multiple || draft.field.received !== received + 1 ||
          draft.field.max_items !== max || draft.field.received + batch.length > max
        )) {
          discardSelections();
          error = "conflict";
          break;
        }
      }
    } finally {
      batchRunning = false;
      draw();
    }
  }
  return {
    render(target, language) {
      container = target;
      lang = language;
      draw();
    },
    hide() {
      discardSelections();
      if (container) container.removeAttribute("aria-busy");
      container = null;
    },
    clear() {
      discardSelections();
      confirmAttempted = false;
      draft = null;
      receipt = null;
      agreed = false;
      entered = "";
      retry = null;
      if (container) container.removeAttribute("aria-busy");
      container = null;
    },
    open(slug, selection) {
      if (busy || batchRunning) return;
      discardSelections();
      confirmAttempted = false;
      draft = null;
      receipt = null;
      agreed = false;
      entered = "";
      const payload = { action: "open", slug };
      if (selection && selection.workflow && selection.choice) {
        payload.workflow = selection.workflow;
        payload.choice = selection.choice;
      }
      retry = { payload };
      return send(retry);
    },
    get busy() {
      return busy || batchRunning;
    },
  };
};
