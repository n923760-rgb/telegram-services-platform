"use strict";

(function () {
  const tg = window.Telegram && window.Telegram.WebApp;
  const screen = document.getElementById("screen");
  const notice = document.getElementById("notice");
  const tabs = document.getElementById("tabs");
  let data = null;
  let lang = "ar";
  let tab = "services";
  let orderFilter = "all";
  let orderQuery = "";
  let category = null;
  let mainSection = "services";
  let workflow = null;
  let workflowChoiceKey = null;
  let query = "";
  let availableOnly = false;
  let catalogSort = "default";
  let selectedService = null;
  let noticeKey = "loading";
  let loading = false;
  let overviewGeneration = 0;
  let catalogScroll = 0;
  let intakeActive = false;
  let reviewActive = false;
  let reviewSource = null;
  let pagesActive = false;
  const pagesUI = window.MiniAppPublications
    ? window.MiniAppPublications({
        tg,
        back: function () {
          pagesActive = false;
          pagesUI.clear();
          render();
        },
        denied: function () {
          clearPrivate();
          noticeKey = "failure";
          render();
        },
      })
    : null;
  const reviewUI = window.MiniAppResultReview
    ? window.MiniAppResultReview({
        tg,
        back,
        chat: openBotChat,
        orders: openOrdersAndRefresh,
        denied: function () {
          clearPrivate();
          noticeKey = "failure";
          render();
        },
      })
    : null;
  const intakeUI = window.MiniAppIntake
    ? window.MiniAppIntake({
        tg,
        exit: function () {
          intakeActive = false;
          render();
          focus("service-start");
        },
        orders: openOrdersAndRefresh,
      })
    : null;

  // Group registered categories for browsing; no hard-coded service membership.
  const groups = [
    { key: "files", categories: ["documents", "pdf"], icon: "files" },
    { key: "writing", categories: ["text"], icon: "writing" },
    { key: "images", categories: ["images"], icon: "images" },
    { key: "work", categories: ["professional", "data"], icon: "work" },
    { key: "other", categories: ["other"], icon: "services" },
  ];
  const paths = {
    files: [
      "M8 3h7l4 4v13H8z",
      "M15 3v5h4",
      "M5 7H3v14h12",
      "M11 12h5M11 16h5",
    ],
    writing: ["m15 4 5 5-10 10-6 1 1-6z", "m12 7 5 5", "M4 4h5M4 8h3"],
    images: ["M4 3h16v18H4z", "m4 16 5-5 4 4 3-3 4 4", "M15 7h1"],
    work: ["M3 7h18v14H3z", "M8 7V3h8v4", "M3 12c5 3 13 3 18 0", "M10 13h4"],
    cv: ["M4 5h16v14H4z", "M10 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0", "M7 16c.7-1.4 1.8-2 3-2s2.3.6 3 2", "M16 9h2M16 12h2M16 15h1"],
    minutes: ["M7 3h10a1 1 0 0 1 1 1v17l-6-3-6 3V4a1 1 0 0 1 1-1z", "M9 7h7M9 11h7M9 15h4"],
    data: ["M4 4h16v16H4z", "M4 10h16M4 15h16M10 4v16"],
    qr: ["M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4z", "M14 14h2v2h-2zM18 14h2v6h-2zM14 18h2v2h-2z"],
    products: ["M4 7l8-4 8 4v10l-8 4-8-4z", "M4 7l8 4 8-4", "M12 11v10"],
    pptx: ["M4 4h16v12H4z", "M8 20h8M12 16v4", "M8 8h8M8 11h5"],
    services: ["M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"],
    orders: ["M6 3h12v18l-3-2-3 2-3-2-3 2z", "M9 8h6M9 12h6"],
    account: ["M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0", "M4 21v-2a8 8 0 0 1 16 0v2"],
    search: ["M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0", "m15 15 6 6"],
    arrow: ["m9 5 7 7-7 7"],
    chat: ["M3 3h18v14H9l-6 4z", "M7 8h10M7 12h6"],
    refresh: ["M20 7a9 9 0 1 0 1 8", "M20 2v6h-6"],
    close: ["m6 6 12 12M6 18 18 6"],
  };
  const words = {
    ar: {
      eyebrow: "خدمات رقمية",
      brandTag: "مساحة عمل بالذكاء الاصطناعي",
      heading: "ماذا تريد أن تنجز؟",
      subtitle: "اختر الخدمة المناسبة، وابدأ بخطوة بسيطة.",
      services: "الخدمات",
      orders: "طلباتي",
      account: "حسابي",
      all: "جميع الخدمات",
      files: "مستندات وPDF",
      writing: "كتابة وترجمة",
      images: "صور ومسح ضوئي",
      work: "أعمال وبيانات",
      other: "خدمات أخرى",
      filesHint: "إنشاء المستندات وتحويل الملفات",
      writingHint: "تحرير النصوص وتلخيصها وترجمتها",
      imagesHint: "استخراج النص وتحسين وضوح الصور",
      workHint: "سيرة ذاتية واجتماعات وجداول",
      otherHint: "المزيد من الخدمات",
      browse: "اختر قسمًا لتبدأ",
      browseOutcomes: "اختر ما تريد إنجازه",
      digitalServices: "الخدمات الرقمية",
      digitalProducts: "المنتجات الرقمية",
      eyebrowProducts: "متجر المنتجات الرقمية",
      productsHeading: "منتجات رقمية جاهزة",
      productsSubtitle: "ستظهر المنتجات الجديدة هنا مباشرة بعد إضافتها.",
      noProducts: "لا توجد منتجات رقمية بعد",
      noProductsHint: "سيتم إضافة المنتجات هنا قريبًا.",
      backWorkflows: "العودة إلى النتائج",
      serviceCount: "خدمات",
      serviceCountOne: "خدمة واحدة",
      search: "ابحث عن خدمة…",
      searchWithin: "ابحث في هذا القسم…",
      clearSearch: "مسح البحث",
      searchResults: "نتائج البحث",
      noResults: "لم نجد خدمة مطابقة",
      trySearch: "جرّب كلمة أخرى، أو ابحث في جميع الأقسام.",
      searchAll: "البحث في جميع الخدمات",
      availableOnly: "المتاحة الآن فقط",
      catalogSort: "ترتيب الخدمات",
      sortDefault: "الترتيب الافتراضي",
      sortPriceAsc: "الأقل سعرًا",
      sortPriceDesc: "الأعلى سعرًا",
      noAvailable: "لا توجد خدمات متاحة ضمن هذه النتائج",
      showAll: "عرض الخدمات المتوقفة أيضًا",
      noServices: "لا توجد خدمات متاحة حاليًا",
      history: "آخر طلباتك",
      latestOrder: "آخر طلب",
      noOrders: "لم تبدأ طلبك الأول بعد",
      firstOrder: "اختر خدمة تناسبك، وستجد حالة طلبك هنا.",
      explore: "استكشف الخدمات",
      refresh: "تحديث الطلبات",
      allOrders: "الكل",
      activeOrders: "الجارية",
      closedOrders: "المنتهية",
      filterOrders: "تصفية الطلبات المعروضة",
      actionOrders: "تحتاج إجراءً",
      searchOrders: "ابحث برقم الطلب أو اسم الخدمة…",
      clearOrderSearch: "مسح بحث الطلبات",
      matchingOrders: "النتائج: {n}",
      noOrderMatch: "لا توجد طلبات مطابقة ضمن الطلبات المحمّلة",
      tryOrderSearch: "جرّب رقمًا أو اسمًا آخر، أو حدّث الطلبات.",
      searchAllOrders: "البحث في كل الطلبات المحمّلة",
      noFilteredOrders: "لا توجد طلبات ضمن هذا التصنيف",
      shownOrders: "أعداد التصنيفات تخص الطلبات المحمّلة قبل البحث.",
      orderWindow: "نعرض أحدث {n} طلبات جارية وأحدث {n} طلبات أخرى.",
      orderAmount: "مبلغ الطلب",
      openChat: "فتح محادثة البوت",
      reviewInBot: "راجع النتيجة في البوت",
      showReview: "عرض المراجعة",
      payInBot: "استكمل الدفع في البوت",
      resultInBot: "افتح المحادثة للنتيجة",
      orderQueued: "طلبك في الانتظار. لا تحتاج إلى إرساله مجددًا.",
      orderProcessing: "جارٍ تنفيذ طلبك. نرسل النتيجة في محادثة البوت.",
      orderDelivering: "جارٍ إرسال النتيجة إلى محادثة البوت.",
      orderReview: "بانتظار مراجعتك للنتيجة في البوت قبل المتابعة.",
      orderPayment: "بانتظار إكمال الدفع في البوت لبدء التنفيذ.",
      orderCompleted: "اكتمل الطلب. راجع النتيجة والملفات في محادثة البوت.",
      orderFailed: "تعذر إكمال الطلب. راجع محادثة البوت للتفاصيل والمساعدة.",
      orderCancelled: "أُلغي هذا الطلب. راجع محادثة البوت للتفاصيل.",
      orderRefunded: "سُجل رد مبلغ الطلب. راجع محادثة البوت للتفاصيل.",
      orderUnknown: "الحالة غير متاحة. حدّث الطلبات أو راجع محادثة البوت.",
      available: "الرصيد المتاح",
      reserved: "قيد الحجز",
      trial: "رصيدك التجريبي",
      trialHint: "هذا رصيد للتجربة، وتُراجع تكلفة كل طلب قبل تأكيده.",
      stars: "الدفع بنجوم تيليجرام",
      starsHint: "يظهر مبلغ النجوم وشروط الدفع عند مراجعة الطلب في البوت.",
      priceStars: "نجمة",
      sar: "ر.س",
      trialLabel: "رصيد تجريبي",
      price: "سعر الخدمة",
      paused: "غير متاحة مؤقتًا",
      directAvailable: "الخيارات المباشرة متاحة",
      pausedHint: "هذه الخدمة متوقفة مؤقتًا. يمكنك العودة واختيار خدمة أخرى.",
      directHint:
        "يمكنك استخدام الخيارات المباشرة. خيارات التحسين متوقفة مؤقتًا.",
      back: "العودة للخدمات",
      backGroups: "الأقسام",
      backWorkflows: "العودة إلى النتائج",
      how: "كيف يكتمل طلبك؟",
      beforeStart: "قبل أن تبدأ",
      possibleInputs: "قد تحتاج إلى ما يلي، حسب الخيارات التي تختارها:",
      inputText: "نص أو بيانات",
      inputOptions: "اختيار الخيارات",
      inputImage: "صور",
      inputFile: "ملفات",
      inputAudio: "ملفات صوتية",
      inputLimit: "حتى {n} لكل حقل",
      step1: "أرسل المحتوى",
      step1Hint: "استكمل البيانات أو ارفع الملف في البوت.",
      step2: "راجع وأكّد",
      step2Hint: "راجع الخيارات والسعر قبل بدء التنفيذ.",
      step3: "استلم النتيجة",
      step3Hint: "نرسل النتيجة والملفات في محادثة البوت.",
      accountSubtitle: "تابع رصيدك التجريبي، وافتح المحادثة لإرسال المحتوى واستلام الملفات.",
      startRequest: "متابعة الطلب في البوت",
      startInside: "ابدأ الطلب",
      insideHint: "أدخل بياناتك وارفع ملفاتك هنا، ثم أكّد الطلب في البوت.",
      step1AppHint: "استكمل البيانات أو ارفع الملف داخل التطبيق.",
      insideConfirmHint:
        "أدخل بياناتك وارفع ملفاتك، ثم راجع السعر وأكّد الطلب هنا.",
      step2AppHint: "راجع البيانات والسعر ثم أكّد حجز الرصيد التجريبي.",
      handoff: "ستنتقل إلى محادثة البوت لاستكمال هذا الطلب.",
      fallback: "افتح الخدمات في محادثة البوت واختر هذه الخدمة للمتابعة.",
      close: "العودة إلى البوت",
      noCharge: "لا يبدأ التنفيذ أو حجز الرصيد بمجرد فتح الخدمة.",
      botRole: "المحادثة تكمل تجربتك",
      botRoleHint:
        "في البوت تستكمل بيانات الطلب، وتستلم النتائج والملفات، وتتواصل مع الدعم.",
      needHelp: "تحتاج مساعدة؟",
      helpHint: "ارجع إلى محادثة البوت واضغط «الدعم».",
      loading: "جارٍ تحميل الخدمات…",
      refreshing: "جارٍ تحديث البيانات…",
      failure:
        "تعذر تحديث البيانات. حاول مجددًا، أو أعد فتح التطبيق من تيليجرام.",
      outside: "افتح التطبيق من زر القائمة داخل بوت تيليجرام للمتابعة.",
      retry: "إعادة المحاولة",
      navigation: "التنقل",
      language: "تغيير اللغة إلى الإنجليزية",
      reference: "رقم الطلب",
    },
    en: {
      eyebrow: "Your digital services",
      brandTag: "AI workspace for documents",
      heading: "What would you like to do?",
      subtitle: "Choose a service. Start with one simple step.",
      services: "Services",
      orders: "My orders",
      account: "Account",
      all: "All services",
      files: "Documents & PDF",
      writing: "Writing & translation",
      images: "Images & scanning",
      work: "Work & data",
      other: "More services",
      filesHint: "Create documents and convert files",
      writingHint: "Edit, summarize and translate text",
      imagesHint: "Extract text and improve image clarity",
      workHint: "CVs, meetings and spreadsheets",
      otherHint: "Explore more services",
      browse: "Choose a category",
      browseOutcomes: "Choose what to accomplish",
      serviceCount: "services",
      serviceCountOne: "1 service",
      search: "Search for a service…",
      searchWithin: "Search this category…",
      clearSearch: "Clear search",
      searchResults: "Search results",
      noResults: "No matching services",
      trySearch: "Try another word, or search every category.",
      searchAll: "Search all services",
      availableOnly: "Available now only",
      catalogSort: "Sort services",
      sortDefault: "Default order",
      sortPriceAsc: "Price: low to high",
      sortPriceDesc: "Price: high to low",
      noAvailable: "No available services in these results",
      showAll: "Include temporarily paused services",
      noServices: "No services are currently available",
      history: "Recent orders",
      latestOrder: "Latest order",
      noOrders: "Your first order starts here",
      firstOrder: "Choose a service and follow its progress here.",
      explore: "Explore services",
      refresh: "Refresh orders",
      allOrders: "All",
      activeOrders: "In progress",
      closedOrders: "Finished",
      filterOrders: "Filter displayed orders",
      actionOrders: "Action needed",
      searchOrders: "Search by reference or service…",
      clearOrderSearch: "Clear order search",
      matchingOrders: "Results: {n}",
      noOrderMatch: "No matching orders among the loaded orders",
      tryOrderSearch: "Try another reference or service name, or refresh orders.",
      searchAllOrders: "Search all loaded orders",
      noFilteredOrders: "No orders in this view",
      shownOrders: "Filter counts cover loaded orders before search.",
      orderWindow:
        "Showing up to {n} latest active and {n} other recent orders.",
      orderAmount: "Order amount",
      openChat: "Open bot chat",
      reviewInBot: "Review result in bot",
      showReview: "View result review",
      payInBot: "Continue payment in bot",
      resultInBot: "Open chat for result",
      orderQueued:
        "Your request is queued. You do not need to submit it again.",
      orderProcessing:
        "Your request is being processed. Results arrive in bot chat.",
      orderDelivering: "Your result is being sent to bot chat.",
      orderReview: "Review the result in bot chat before processing continues.",
      orderPayment: "Complete payment in bot chat before processing starts.",
      orderCompleted:
        "Request complete. Find the result and files in bot chat.",
      orderFailed:
        "The request could not finish. Check bot chat for details and help.",
      orderCancelled: "This request was cancelled. Check bot chat for details.",
      orderRefunded: "A refund was recorded. Check bot chat for details.",
      orderUnknown: "Status unavailable. Refresh orders or check bot chat.",
      available: "Available credit",
      reserved: "Reserved",
      trial: "Your test credit",
      trialHint:
        "This credit is for testing. Review the cost before confirming each order.",
      stars: "Pay with Telegram Stars",
      starsHint:
        "Review the Stars amount and payment terms in bot chat before paying.",
      priceStars: "Stars",
      sar: "SAR",
      trialLabel: "Test credit",
      price: "Service price",
      paused: "Temporarily unavailable",
      directAvailable: "Direct options available",
      pausedHint:
        "This service is temporarily paused. Go back to choose another service.",
      directHint:
        "Direct options are available. Improvement options are temporarily paused.",
      back: "Back to services",
      backGroups: "Categories",
      backWorkflows: "Back to outcomes",
      how: "How your order works",
      beforeStart: "Before you start",
      possibleInputs: "Depending on your choices, you may need:",
      inputText: "Text or details",
      inputOptions: "Service options",
      inputImage: "Images",
      inputFile: "Files",
      inputAudio: "Audio files",
      inputLimit: "Up to {n} per field",
      step1: "Send your content",
      step1Hint: "Enter the details or upload your file in bot chat.",
      step2: "Review and confirm",
      step2Hint: "Check the options and price before processing starts.",
      step3: "Receive your result",
      step3Hint: "Your result and files arrive in bot chat.",
      accountSubtitle: "Check your trial balance, and open the chat to send content and receive files.",
      startRequest: "Continue order in bot",
      startInside: "Start request",
      insideHint:
        "Enter your details and upload files here, then confirm in bot chat.",
      step1AppHint: "Enter the details or upload your file in the app.",
      insideConfirmHint:
        "Enter your details and upload files, then review the price and confirm here.",
      step2AppHint:
        "Review the details and price, then confirm the test-credit reservation.",
      handoff: "Continue this request in the bot conversation.",
      fallback:
        "Open Services in bot chat and select this service to continue.",
      close: "Return to bot",
      noCharge:
        "Opening a service does not start processing or reserve credit.",
      botRole: "The conversation completes your experience",
      botRoleHint:
        "Use bot chat to complete order details, receive results and files, and contact support.",
      needHelp: "Need a hand?",
      helpHint: "Return to bot chat and choose Support.",
      loading: "Loading your services…",
      refreshing: "Refreshing your data…",
      failure:
        "Could not refresh data. Try again, or reopen the app from Telegram.",
      outside:
        "Open the app from the menu button inside the Telegram bot to continue.",
      retry: "Try again",
      navigation: "Navigation",
      language: "Switch language to Arabic",
      reference: "Order ref.",
    },
  };

  function t(key) {
    return words[lang][key];
  }
  function countLabel(count) {
    return count === 1 ? t("serviceCountOne") : count + " " + t("serviceCount");
  }
  function element(tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value !== undefined) node.textContent = value;
    return node;
  }
  function icon(name, className) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    for (const entry of Object.entries({
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      "stroke-width": "1.7",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      "aria-hidden": "true",
      focusable: "false",
      class: "icon" + (className ? " " + className : ""),
    })) {
      node.setAttribute(entry[0], entry[1]);
    }
    for (const path of paths[name] || paths.services) {
      const line = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "path",
      );
      line.setAttribute("d", path);
      node.appendChild(line);
    }
    return node;
  }
  function button(label, className, action) {
    const node = element("button", className, label);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  }
  function heading(title, id) {
    const node = element("h2", "section-title", title);
    if (id) {
      node.id = id;
      node.tabIndex = -1;
    }
    return node;
  }
  function groupFor(service) {
    return (
      groups.find(function (group) {
        return group.categories.includes(service.category);
      }) || groups[4]
    );
  }
  function normalize(value) {
    return String(value || "")
      .normalize("NFKD")
      .toLowerCase()
      .replace(/[\p{Mark}\u0640]/gu, "")
      .replace(/ى/g, "ي")
      .replace(/[٠-٩۰-۹]/g, (digit) => String(digit.charCodeAt(0) & 15))
      .replace(/[^\p{Letter}\p{Number}]+/gu, " ")
      .trim();
  }
  function catalogPrice(service) {
    const value = service.price;
    if (typeof value !== "number" && (typeof value !== "string" || !value.trim()))
      return null;
    const amount = Number(value);
    return Number.isFinite(amount) && amount >= 0 ? amount : null;
  }
  const workflowStyles = {
    professional_document: ["files", "files"],
    business_documents: ["files", "work"],
    cv: ["cv", "work"],
    meeting_minutes: ["minutes", "work"],
    data_to_excel: ["data", "files"],
    text_studio: ["writing", "writing"],
    file_tools: ["files", "files"],
    business_card: ["qr", "other"],
    product_presentations: ["pptx", "work"],
    product_cards: ["qr", "other"],
    product_bundles: ["files", "files"],
  };
  const choiceStyles = {
    word: ["files", "files"],
    pdf: ["files", "files"],
    pptx: ["services", "other"],
    word_pdf: ["files", "files"],
    quotation: ["data", "files"],
    proposal: ["writing", "work"],
    invoice: ["data", "work"],
    cv_pdf: ["files", "files"],
    cv_text: ["writing", "writing"],
    cv_new: ["cv", "work"],
    minutes: ["minutes", "work"],
    csv: ["data", "files"],
    pdf_tables: ["data", "files"],
    edit: ["writing", "writing"],
    summary: ["writing", "writing"],
    translate: ["writing", "writing"],
    pdf_tools: ["files", "files"],
    pdf_to_word: ["files", "files"],
    images_to_pdf: ["files", "files"],
    ocr: ["images", "images"],
    enhance: ["images", "images"],
    card: ["qr", "other"],
    qr: ["qr", "other"],
    product_pptx: ["pptx", "work"],
    product_card: ["qr", "other"],
    product_bundle: ["files", "files"],
    product_qr: ["qr", "other"],
  };
  function availableWorkflows() {
    return Array.isArray(data && data.workflows)
      ? data.workflows.filter(
          (item) => item && item.slug && Array.isArray(item.choices) && item.choices.length,
        )
      : [];
  }
  function activeWorkflow() {
    return workflow
      ? availableWorkflows().find((item) => item.slug === workflow) || null
      : null;
  }
  function workflowStyle(item) {
    return workflowStyles[item.slug] || ["services", "services"];
  }
  function workflowCard(item) {
    const style = workflowStyle(item);
    const card = button("", "category-card tone-" + style[1], function () {
      openWorkflow(item);
    });
    card.dataset.workflow = item.slug;
    card.dataset.section = item.section || "services";
    card.append(
      icon(style[0], "category-icon"),
      element("h3", "", item["name_" + lang]),
      element("p", "sub", item["description_" + lang]),
      element("span", "category-count", countLabel(item.choices.length)),
    );
    return card;
  }
  function openWorkflow(item) {
    const choices = item.choices.filter(
      (choice) => choice.service && data.services.some((s) => s.slug === choice.service.slug),
    );
    if (choices.length === 1) {
      catalogScroll = window.scrollY;
      selectedService = choices[0].service;
      workflowChoiceKey = choices[0].key;
      render();
      window.scrollTo(0, 0);
      focus("service-back");
      return;
    }
    workflow = item.slug;
    workflowChoiceKey = null;
    render();
    focus("section-title");
  }
  function currentWorkflowChoice() {
    const current = activeWorkflow();
    if (!current) return null;
    const matching = current.choices.filter(
      (choice) => choice.service && selectedService && choice.service.slug === selectedService.slug,
    );
    if (workflowChoiceKey) {
      const chosen = matching.find((choice) => choice.key === workflowChoiceKey);
      if (chosen) return chosen;
    }
    return matching.length === 1 ? matching[0] : null;
  }
  function matchingServices() {
    const current = activeWorkflow();
    const allowed = current
      ? new Set(current.choices.map((choice) => choice.service.slug))
      : null;
    const sectionSlugs =
      mainSection === "products" && !current && !category
        ? new Set(
            availableWorkflows()
              .filter((item) => item.section === "products")
              .flatMap((item) => item.choices.map((choice) => choice.service.slug)),
          )
        : null;
    const eligible = data.services.filter(
      (service) =>
        (!allowed || allowed.has(service.slug)) &&
        (!sectionSlugs || sectionSlugs.has(service.slug)) &&
        (!category || category === "all" || groupFor(service).key === category) &&
        (!availableOnly || !service.ai_unavailable),
    );
    const term = normalize(query);
    const tokens = term.split(" ");
    const selected = !term ? eligible : eligible
      .map((service) => {
        const titles = [service.name_ar, service.name_en].map(normalize);
        const title = titles.join(" ");
        const searchable = title + " " + normalize([
          service.description_ar,
          service.description_en,
          words.ar[groupFor(service).key],
          words.en[groupFor(service).key],
        ].join(" "));
        if (!tokens.every((token) => searchable.includes(token))) return { service, rank: 0 };
        const rank = titles.includes(term) ? 3 : tokens.every((token) => title.includes(token)) ? 2 : 1;
        return { service, rank };
      })
      .filter(({ rank }) => rank > 0)
      .sort((a, b) => b.rank - a.rank)
      .map(({ service }) => service);
    if (catalogSort === "default") return selected;
    const direction = catalogSort === "price-asc" ? 1 : -1;
    // Stable ties retain the existing catalog/search relevance order. Unknown prices go last.
    return selected.slice().sort((a, b) => {
      const left = catalogPrice(a);
      const right = catalogPrice(b);
      if (left === null) return right === null ? 0 : 1;
      if (right === null) return -1;
      return direction * (left - right);
    });
  }
  function focus(id) {
    const node = document.getElementById(id);
    if (node) node.focus();
  }
  function syncBack() {
    if (!tg || !tg.BackButton) return;
    if (
      reviewActive ||
      pagesActive ||
      (tab === "services" && (selectedService || category || query || workflow))
    )
      tg.BackButton.show();
    else tg.BackButton.hide();
  }
  function selectSection(value) {
    if (value !== "services" && value !== "products") return;
    if (mainSection === value && tab === "services") return;
    mainSection = value;
    if (tab !== "services") {
      chooseTab("services");
    } else {
      selectedService = null;
      workflow = null;
      workflowChoiceKey = null;
      category = null;
      query = "";
      availableOnly = false;
      catalogSort = "default";
      render();
      window.scrollTo(0, 0);
    }
    focus("section-" + value);
  }
  function updateChrome() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    const productsSection = tab === "services" && mainSection === "products";
    document.getElementById("eyebrow").textContent = t(
      productsSection ? "eyebrowProducts" : "eyebrow",
    );
    const brandTag = document.getElementById("brand-tag");
    if (brandTag) brandTag.textContent = t("brandTag");
    document.getElementById("heading").textContent = t(
      tab === "services"
        ? productsSection
          ? "productsHeading"
          : "heading"
        : tab,
    );
    document.getElementById("subtitle").textContent = t(
      tab === "services"
        ? productsSection
          ? "productsSubtitle"
          : "subtitle"
        : tab === "orders"
          ? "step3Hint"
          : "accountSubtitle",
    );
    document.body.classList.toggle(
      "detail-view",
      tab === "services" && Boolean(selectedService),
    );
    const sectionsNav = document.getElementById("sections");
    if (sectionsNav) {
      sectionsNav.hidden =
        tab !== "services" ||
        Boolean(selectedService) ||
        intakeActive ||
        reviewActive ||
        pagesActive;
      sectionsNav.setAttribute("aria-label", t("digitalServices") + " / " + t("digitalProducts"));
      sectionsNav.replaceChildren(
        ...["services", "products"].map(function (key) {
          const tabButton = button(
            "",
            "section-tab",
            function () {
              selectSection(key);
            },
          );
          tabButton.id = "section-" + key;
          tabButton.dataset.section = key;
          tabButton.setAttribute("aria-pressed", String(mainSection === key));
          tabButton.append(
            icon(key === "services" ? "services" : "products"),
            element("span", "", t(key === "services" ? "digitalServices" : "digitalProducts")),
          );
          return tabButton;
        }),
      );
    }
    document.getElementById("heading").hidden = Boolean(selectedService);
    document.getElementById("subtitle").hidden = Boolean(selectedService);
    document.getElementById("lang").textContent = lang === "ar" ? "EN" : "عربي";
    document.getElementById("lang").setAttribute("aria-label", t("language"));
    tabs.setAttribute("aria-label", t("navigation"));
    notice.hidden = !noticeKey;
    notice.textContent = noticeKey ? t(noticeKey) : "";
    notice.classList.toggle("error", noticeKey === "failure");
    for (const item of tabs.querySelectorAll("button")) {
      item.replaceChildren(
        icon(item.dataset.tab),
        element("span", "", t(item.dataset.tab)),
      );
      item.classList.toggle("active", item.dataset.tab === tab);
      if (item.dataset.tab === tab) item.setAttribute("aria-current", "page");
      else item.removeAttribute("aria-current");
    }
    syncBack();
  }
  function chooseTab(value) {
    pagesActive = false;
    if (pagesUI) pagesUI.clear();
    reviewActive = false;
    if (reviewUI) reviewUI.clear();
    intakeActive = false;
    tab = value;
    selectedService = null;
    workflow = null;
    workflowChoiceKey = null;
    render();
    window.scrollTo(0, 0);
    focus("section-title");
  }
  function openOrdersAndRefresh(reference) {
    orderFilter = "all";
    orderQuery = typeof reference === "string" ? reference.slice(0, 120) : "";
    chooseTab("orders");
    boot();
  }
  function closeToBot() {
    if (tg && typeof tg.close === "function") tg.close();
  }
  function workflowHome() {
    const previous = workflow;
    workflow = null;
    workflowChoiceKey = null;
    category = null;
    query = "";
    availableOnly = false;
    catalogSort = "default";
    render();
    const item = Array.from(screen.querySelectorAll("[data-workflow]")).find(
      function (node) {
        return node.dataset.workflow === previous;
      },
    );
    if (item) item.focus();
    else focus("service-search");
  }
  function groupHome() {
    const previous = category;
    category = null;
    workflow = null;
    workflowChoiceKey = null;
    query = "";
    availableOnly = false;
    catalogSort = "default";
    render();
    const item = Array.from(screen.querySelectorAll("[data-group]")).find(
      function (node) {
        return node.dataset.group === previous;
      },
    );
    if (item) item.focus();
    else focus("service-search");
  }
  function back() {
    if (pagesActive && pagesUI) {
      pagesUI.goBack();
      return;
    }
    if (reviewActive) {
      reviewActive = false;
      if (reviewUI) reviewUI.clear();
      render();
      focus(reviewSource);
      return;
    }
    if (intakeActive) {
      intakeActive = false;
      render();
      focus("service-start");
      return;
    }
    if (!selectedService) {
      if (workflow) workflowHome();
      else groupHome();
      return;
    }
    const slug = selectedService.slug;
    const choiceKey = workflowChoiceKey;
    selectedService = null;
    workflowChoiceKey = null;
    render();
    const choiceItem = choiceKey
      ? Array.from(screen.querySelectorAll("[data-choice]")).find(
          function (node) {
            return node.dataset.choice === choiceKey;
          },
        )
      : null;
    const item =
      choiceItem ||
      Array.from(screen.querySelectorAll("[data-service]")).find(
        function (node) {
          return node.dataset.service === slug;
        },
      );
    if (item) item.focus();
    window.scrollTo(0, catalogScroll);
  }
  function price(service) {
    const node = element("div", "price");
    node.append(
      element("strong", "", String(service.price)),
      element(
        "span",
        "",
        t(data.payment_mode === "stars" ? "priceStars" : "sar"),
      ),
    );
    if (data.payment_mode !== "stars")
      node.appendChild(element("span", "credit-label", t("trialLabel")));
    return node;
  }
  function workflowChoiceLabel(service) {
    const current = activeWorkflow();
    if (!current) return null;
    const matching = current.choices.filter(
      (choice) => choice.service && choice.service.slug === service.slug,
    );
    return matching.length === 1 ? matching[0]["label_" + lang] : null;
  }
  function serviceCard(service, choice) {
    const group = groupFor(service);
    const card = button("", "service-card", function () {
      catalogScroll = window.scrollY;
      selectedService = service;
      workflowChoiceKey = choice ? choice.key : null;
      render();
      window.scrollTo(0, 0);
      focus("service-back");
    });
    card.dataset.service = service.slug;
    if (choice) card.dataset.choice = choice.key;
    const style = (choice && choiceStyles[choice.key]) || [group.icon, group.key];
    card.appendChild(icon(style[0], "service-icon tone-" + style[1]));
    const copy = element("div", "service-copy");
    copy.append(
      element(
        "h3",
        "",
        choice
          ? choice["label_" + lang]
          : workflowChoiceLabel(service) || service["name_" + lang],
      ),
      element(
        "p",
        "sub service-description",
        (choice && choice["description_" + lang]) || service["description_" + lang],
      ),
      price(service),
    );
    if (service.ai_unavailable || service.ai_options_unavailable)
      copy.appendChild(
        element(
          "span",
          "pill" + (service.ai_unavailable ? " paused" : ""),
          t(service.ai_unavailable ? "paused" : "directAvailable"),
        ),
      );
    card.append(copy, icon("arrow", "forward"));
    return card;
  }
  function renderWorkflowChoices(content, status, current) {
    const term = normalize(query);
    const tokens = term ? term.split(" ") : [];
    const choices = current.choices.filter(function (choice) {
      const service = choice.service;
      if (
        !service ||
        !data.services.some((item) => item.slug === service.slug) ||
        (availableOnly && service.ai_unavailable)
      )
        return false;
      if (!tokens.length) return true;
      const searchable = normalize(
        [
          choice["label_" + lang],
          choice["description_" + lang],
          service["name_" + lang],
          service["description_" + lang],
          service.name_ar,
          service.name_en,
        ].join(" "),
      );
      return tokens.every((token) => searchable.includes(token));
    });
    status.textContent = "";
    const top = element("div", "section-head");
    top.append(
      heading(query ? t("searchResults") : current["name_" + lang], "section-title"),
      element("span", "count", countLabel(choices.length)),
    );
    content.appendChild(top);
    const filters = element("div", "catalog-filters");
    const available = button(t("availableOnly"), "catalog-filter", function () {
      availableOnly = !availableOnly;
      renderCatalog(content, status);
      focus("catalog-available");
    });
    available.id = "catalog-available";
    available.setAttribute("aria-pressed", String(availableOnly));
    filters.appendChild(available);
    content.appendChild(filters);
    const list = element("div", "service-list");
    for (const choice of choices) list.appendChild(serviceCard(choice.service, choice));
    content.appendChild(list);
    if (!choices.length) {
      const empty = element("div", "card empty");
      empty.append(
        icon("search"),
        element("h3", "", t(query ? "noResults" : "noServices")),
        element("p", "sub", t(query ? "trySearch" : "showAll")),
      );
      content.appendChild(empty);
    }
  }
  function renderCatalog(content, status) {
    content.replaceChildren();
    syncBack();
    if (!category && !query && !workflow) {
      status.textContent = "";
      const outcomes = availableWorkflows();
      if (outcomes.length) {
        if (mainSection === "products") {
          const products = outcomes.filter(function (item) {
            return item.section === "products";
          });
          const ptop = element("div", "section-head products-head");
          ptop.append(heading(t("digitalProducts"), "section-title"));
          content.appendChild(ptop);
          if (products.length) {
            const pgrid = element("div", "category-grid products-grid");
            for (const item of products) pgrid.appendChild(workflowCard(item));
            content.appendChild(pgrid);
          } else {
            const empty = element("div", "card empty products-empty");
            empty.append(
              icon("products"),
              element("h3", "", t("noProducts")),
              element("p", "sub", t("noProductsHint")),
            );
            content.appendChild(empty);
          }
        } else {
          const services = outcomes.filter(function (item) {
            return (item.section || "services") !== "products";
          });
          const top = element("div", "section-head");
          top.append(
            heading(t("digitalServices"), "section-title"),
            button(t("all"), "text-button", function () {
              category = "all";
              render();
              focus("section-title");
            }),
          );
          content.appendChild(top);
          const grid = element("div", "category-grid");
          for (const item of services) grid.appendChild(workflowCard(item));
          content.appendChild(grid);
        }
      } else {
        const top = element("div", "section-head");
        top.append(
          heading(t("browse"), "section-title"),
          button(t("all"), "text-button", function () {
            category = "all";
            render();
            focus("section-title");
          }),
        );
        content.appendChild(top);
        const grid = element("div", "category-grid");
        for (const group of groups) {
          const count = data.services.filter(function (service) {
            return groupFor(service).key === group.key;
          }).length;
          if (!count) continue;
          const card = button("", "category-card tone-" + group.key, function () {
            category = group.key;
            render();
            focus("section-title");
          });
          card.dataset.group = group.key;
          card.append(
            icon(group.icon, "category-icon"),
            element("h3", "", t(group.key)),
            element("p", "sub", t(group.key + "Hint")),
            element("span", "category-count", countLabel(count)),
          );
          grid.appendChild(card);
        }
        content.appendChild(grid);
      }
      if (!data.services.length)
        content.appendChild(element("p", "empty", t("noServices")));
      if (data.orders.length) {
        const order = data.orders[0];
        const recent = button("", "recent-order", function () {
          orderFilter = "all";
          orderQuery = String(order.reference || "").slice(0, 120);
          chooseTab("orders");
        });
        const copy = element("div", "");
        copy.append(
          element("span", "mini-label", t("latestOrder")),
          element("h3", "", order["name_" + lang]),
          element("span", "sub", order["status_" + lang]),
        );
        recent.append(icon("orders"), copy, icon("arrow", "forward"));
        content.appendChild(recent);
      }
      return;
    }
    const currentOutcome = activeWorkflow();
    if (currentOutcome) {
      renderWorkflowChoices(content, status, currentOutcome);
      return;
    }
    const selected = matchingServices();
    status.textContent = countLabel(selected.length);
    const currentWorkflow = activeWorkflow();
    const top = element("div", "section-head");
    top.append(
      heading(
        query
          ? t("searchResults")
          : currentWorkflow
            ? currentWorkflow["name_" + lang]
            : category
              ? t(category)
              : t("all"),
        "section-title",
      ),
      element("span", "count", countLabel(selected.length)),
    );
    content.appendChild(top);
    const filters = element("div", "catalog-filters");
    const available = button(t("availableOnly"), "catalog-filter", function () {
      availableOnly = !availableOnly;
      renderCatalog(content, status);
      focus("catalog-available");
    });
    available.id = "catalog-available";
    available.setAttribute("aria-pressed", String(availableOnly));
    filters.appendChild(available);
    const sort = element("label", "catalog-sort");
    sort.htmlFor = "catalog-sort";
    sort.appendChild(element("span", "", t("catalogSort")));
    const select = element("select", "");
    select.id = "catalog-sort";
    const sortOptions = [
      ["default", "sortDefault"],
      ["price-asc", "sortPriceAsc"],
      ["price-desc", "sortPriceDesc"],
    ];
    for (const [value, label] of sortOptions) {
      const option = element("option", "", t(label));
      option.value = value;
      select.appendChild(option);
    }
    select.value = catalogSort;
    select.addEventListener("change", function () {
      catalogSort = sortOptions.some(([value]) => value === select.value)
        ? select.value
        : "default";
      renderCatalog(content, status);
      focus("catalog-sort");
    });
    sort.appendChild(select);
    filters.appendChild(sort);
    content.appendChild(filters);
    const list = element("div", "service-list");
    for (const service of selected) list.appendChild(serviceCard(service));
    content.appendChild(list);
    if (!selected.length) {
      const empty = element("div", "card empty");
      empty.append(
        icon("search"),
        element("h3", "", t(availableOnly ? "noAvailable" : "noResults")),
        element("p", "sub", t("trySearch")),
      );
      if (availableOnly)
        empty.appendChild(
          button(t("showAll"), "secondary", function () {
            availableOnly = false;
            renderCatalog(content, status);
            focus("catalog-available");
          }),
        );
      if (category && category !== "all")
        empty.appendChild(
          button(t("searchAll"), "secondary", function () {
            category = "all";
            render();
            focus("service-search");
          }),
        );
      content.appendChild(empty);
    }
  }
  function renderServices() {
    if (category || workflow) {
      const backToOutcomes =
        Boolean(workflow) ||
        (Boolean(category) && availableWorkflows().length > 0);
      const control = button(
        t(backToOutcomes ? "backWorkflows" : "backGroups"),
        "back-button",
        backToOutcomes ? workflowHome : groupHome,
      );
      control.prepend(icon("arrow", "back-arrow"));
      screen.appendChild(control);
    }
    const search = element("div", "search-box");
    const input = element("input", "");
    input.id = "service-search";
    input.type = "search";
    input.maxLength = 120;
    input.value = query;
    input.placeholder = t(
      (workflow || (category && category !== "all")) ? "searchWithin" : "search",
    );
    input.setAttribute("aria-label", input.placeholder);
    input.autocomplete = "off";
    const content = element("div", "catalog-content");
    const status = element("p", "visually-hidden");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    status.setAttribute("aria-atomic", "true");
    const clear = button("", "icon-button clear-search", function () {
      query = "";
      input.value = "";
      clear.hidden = true;
      if (!category) {
        availableOnly = false;
        catalogSort = "default";
      }
      renderCatalog(content, status);
      input.focus();
    });
    clear.appendChild(icon("close"));
    clear.setAttribute("aria-label", t("clearSearch"));
    clear.hidden = !query;
    input.addEventListener("input", function () {
      query = input.value.slice(0, 120);
      clear.hidden = !query;
      if (!category && !query) {
        availableOnly = false;
        catalogSort = "default";
      }
      renderCatalog(content, status);
    });
    search.append(icon("search"), input, clear);
    const emptyProducts =
      mainSection === "products" &&
      !availableWorkflows().some(function (item) {
        return item.section === "products";
      });
    if (emptyProducts) screen.append(status, content);
    else screen.append(search, status, content);
    renderCatalog(content, status);
  }
  function renderServiceDetail() {
    const group = groupFor(selectedService);
    const canIntake = Boolean(data.intake_enabled && intakeUI);
    const canConfirmInside = canIntake && data.confirmation_enabled &&
      data.payment_mode === "test_credit";
    const control = button(t("back"), "back-button", back);
    control.id = "service-back";
    control.prepend(icon("arrow", "back-arrow"));
    const chosen = currentWorkflowChoice();
    const detail = element("section", "card detail-card");
    detail.append(
      icon(group.icon, "detail-icon tone-" + group.key),
      element("span", "mini-label", chosen ? chosen["label_" + lang] : t(group.key)),
      heading(selectedService["name_" + lang], "section-title"),
      element(
        "p",
        "detail-description",
        selectedService["description_" + lang],
      ),
    );
    const cost = element("div", "detail-price");
    cost.append(
      element("span", "mini-label", t("price")),
      price(selectedService),
    );
    detail.appendChild(cost);
    if (
      selectedService.ai_unavailable ||
      selectedService.ai_options_unavailable
    )
      detail.appendChild(
        element(
          "p",
          "availability" + (selectedService.ai_unavailable ? " paused" : ""),
          t(selectedService.ai_unavailable ? "pausedHint" : "directHint"),
        ),
      );
    const steps = element("section", "card steps");
    steps.appendChild(heading(t("how")));
    const list = element("ol", "steps-list");
    for (let index = 1; index <= 3; index++) {
      const item = element("li", "");
      const copy = element("div", "");
      copy.append(
        element("h3", "", t("step" + index)),
        element(
          "p",
          "sub",
          t(
            index === 1 && canIntake
              ? "step1AppHint"
              : index === 2 && canConfirmInside
                ? "step2AppHint"
                : "step" + index + "Hint",
          ),
        ),
      );
      item.append(element("span", "step-number", index), copy);
      list.appendChild(item);
    }
    steps.appendChild(list);
    const action = element("div", "order-action");
    const url = selectedService.request_url;
    const valid =
      typeof url === "string" &&
      /^https:\/\/t\.me\/[A-Za-z][A-Za-z0-9_]{1,28}bot\?start=request_[a-z][a-z0-9_]{0,39}$/i.test(
        url,
      );
    if (selectedService.ai_unavailable) {
      const unavailable = button(t("paused"), "primary", function () {});
      unavailable.disabled = true;
      action.appendChild(unavailable);
    } else if (canIntake) {
      const start = button(t("startInside"), "primary", function () {
        intakeActive = true;
        render();
        const currentWorkflow = activeWorkflow();
        const currentChoice = currentWorkflow ? currentWorkflowChoice() : null;
        intakeUI.open(
          selectedService.slug,
          currentWorkflow && currentChoice
            ? { workflow: currentWorkflow.slug, choice: currentChoice.key }
            : null,
        );
      });
      start.id = "service-start";
      start.prepend(icon("chat"));
      action.append(
        start,
        element(
          "p",
          "action-hint",
          t(canConfirmInside ? "insideConfirmHint" : "insideHint"),
        ),
      );
    } else if (valid && tg && typeof tg.openTelegramLink === "function") {
      const request = button(t("startRequest"), "primary", function () {
        tg.openTelegramLink(url);
      });
      request.id = "service-request";
      request.prepend(icon("chat"));
      action.append(request, element("p", "action-hint", t("handoff")));
    } else
      action.append(
        button(t("close"), "primary", closeToBot),
        element("p", "action-hint", t("fallback")),
      );
    action.appendChild(element("p", "fine-print", t("noCharge")));
    detail.appendChild(action);
    screen.append(control, detail);
    const inputLabels = {
      text: ["inputText", "writing"],
      options: ["inputOptions", "services"],
      image: ["inputImage", "images"],
      file: ["inputFile", "files"],
      audio: ["inputAudio", "chat"],
    };
    const inputTypes = Array.isArray(selectedService.input_types)
      ? selectedService.input_types.filter(item => item && Object.hasOwn(inputLabels, item.kind))
      : [];
    if (inputTypes.length) {
      const preparation = element("section", "card service-preparation");
      preparation.append(
        heading(t("beforeStart")),
        element("p", "sub", t("possibleInputs")),
      );
      const inputs = element("ul", "service-input-list");
      for (const item of inputTypes) {
        const [label, symbol] = inputLabels[item.kind];
        const row = element("li", "service-input-item");
        const copy = element("div", "service-input-copy");
        copy.appendChild(element("span", "service-input-title", t(label)));
        if (["image", "file", "audio"].includes(item.kind) &&
            Number.isInteger(item.max_items) && item.max_items > 1 && item.max_items <= 5)
          copy.appendChild(element("span", "sub", t("inputLimit").replace("{n}", item.max_items)));
        row.append(icon(symbol), copy);
        inputs.appendChild(row);
      }
      preparation.appendChild(inputs);
      screen.appendChild(preparation);
    }
    screen.appendChild(steps);
  }
  const orderStates = {
    awaiting_payment: ["active", "orderPayment", "payInBot"],
    waiting_confirmation: ["active", "orderReview", "reviewInBot"],
    queued: ["active", "orderQueued"],
    processing: ["active", "orderProcessing"],
    delivering: ["active", "orderDelivering"],
    completed: ["closed", "orderCompleted", "resultInBot"],
    failed: ["closed", "orderFailed"],
    cancelled: ["closed", "orderCancelled"],
    refunded: ["closed", "orderRefunded"],
  };
  function orderState(order) {
    return Object.hasOwn(orderStates, order.status)
      ? orderStates[order.status]
      : ["unknown", "orderUnknown"];
  }
  function matchesOrderFilter(order, filter) {
    if (filter === "all") return true;
    if (filter === "action")
      return ["awaiting_payment", "waiting_confirmation"].includes(order.status);
    return orderState(order)[0] === filter;
  }
  function matchingOrders() {
    const term = normalize(orderQuery);
    return data.orders.filter(order => {
      if (!matchesOrderFilter(order, orderFilter)) return false;
      if (!term) return true;
      const searchable = [order.reference, order.name_ar, order.name_en].map(normalize);
      const tokens = term.split(" ");
      if (searchable.some(field => tokens.every(token => field.includes(token)))) return true;
      // A mixed search may include a reference fragment, but a lone number
      // in a service name (e.g. "Document 2") must not match a reference digit.
      const referenceTokens = tokens.filter(token =>
        /^[a-z0-9]{4,}$/.test(token) && /[a-z]/.test(token) &&
        /[0-9]/.test(token) && searchable[0].includes(token),
      );
      const nameTokens = tokens.filter(token => !referenceTokens.includes(token));
      return referenceTokens.length > 0 && nameTokens.length > 0 &&
        searchable.slice(1).some(field => nameTokens.every(token => field.includes(token)));
    });
  }
  function openBotChat() {
    try {
      if (
        tg &&
        typeof tg.openTelegramLink === "function" &&
        data &&
        typeof data.bot_url === "string" &&
        /^https:\/\/t\.me\/[A-Za-z][A-Za-z0-9_]{1,28}bot$/i.test(data.bot_url)
      )
        tg.openTelegramLink(data.bot_url);
    } catch {
      // Returning to the launching chat still works if link opening is unsupported.
    } finally {
      // Modern Telegram clients keep the Mini App open after openTelegramLink.
      closeToBot();
    }
  }
  function orderCard(order) {
    const state = orderState(order);
    const card = element("article", "card order-card");
    card.dataset.orderGroup = state[0];
    const top = element("div", "order-card-top");
    top.append(
      icon("orders", "order-icon"),
      element("h3", "", order["name_" + lang]),
    );
    card.appendChild(top);
    const meta = element("div", "order-meta");
    const reference = element("span", "", t("reference") + " ");
    reference.appendChild(element("bdi", "order-reference", order.reference));
    meta.appendChild(reference);
    const date = new Date(order.created_at);
    if (order.created_at && !Number.isNaN(date.getTime()))
      meta.appendChild(
        element(
          "time",
          "",
          new Intl.DateTimeFormat(
            lang === "ar" ? "ar-SA-u-ca-gregory" : "en-GB",
            { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Riyadh" },
          ).format(date),
        ),
      );
    card.append(
      meta,
      element("span", "pill order-status", order["status_" + lang]),
      element("p", "order-next", t(state[1])),
    );
    if (
      order.amount !== null &&
      order.amount !== undefined &&
      ["test_credit", "stars"].includes(order.payment_mode)
    ) {
      const amount = element("p", "order-amount");
      amount.append(
        element("span", "", t("orderAmount") + ": "),
        element("bdi", "", String(order.amount)),
        document.createTextNode(
          " " +
            t(order.payment_mode === "stars" ? "priceStars" : "sar") +
            (order.payment_mode === "test_credit"
              ? " · " + t("trialLabel")
              : ""),
        ),
      );
      card.appendChild(amount);
    }
    if (
      reviewUI &&
      order.status === "waiting_confirmation" &&
      typeof order.review_id === "string" &&
      /^[a-f0-9-]{36}$/i.test(order.review_id)
    ) {
      const show = button(t("showReview"), "primary order-chat", function () {
        reviewSource = show.id;
        reviewActive = true;
        reviewUI.open(order.review_id);
        render();
        focus("result-review-title");
        window.scrollTo(0, 0);
      });
      show.id = "review-order-" + order.review_id;
      card.appendChild(show);
    } else if (state[2])
      card.appendChild(
        button(t(state[2]), "secondary order-chat", openBotChat),
      );
    return card;
  }
  function renderOrders() {
    const top = element("div", "section-head");
    top.appendChild(heading(t("history"), "section-title"));
    const refresh = button("", "icon-button", boot);
    refresh.id = "refresh-orders";
    refresh.setAttribute("aria-label", t("refresh"));
    refresh.disabled = loading;
    refresh.appendChild(icon("refresh"));
    top.appendChild(refresh);
    screen.appendChild(top);
    if (data.orders.length) {
      const filters = element("div", "order-filters");
      filters.setAttribute("role", "group");
      filters.setAttribute("aria-label", t("filterOrders"));
      for (const [key, label] of [
        ["all", "allOrders"],
        ["action", "actionOrders"],
        ["active", "activeOrders"],
        ["closed", "closedOrders"],
      ]) {
        const count = data.orders.filter(
          (order) => matchesOrderFilter(order, key),
        ).length;
        const filter = button(
          t(label) + " · " + count,
          "order-filter",
          function () {
            orderFilter = key;
            render();
            focus("order-filter-" + key);
          },
        );
        filter.id = "order-filter-" + key;
        filter.setAttribute("aria-pressed", String(orderFilter === key));
        filters.appendChild(filter);
      }
      screen.append(filters, element("p", "mini-label", t("shownOrders")));
      if (Number.isInteger(data.orders_window) && data.orders_window > 0)
        screen.appendChild(
          element(
            "p",
            "sub order-window",
            t("orderWindow").replaceAll("{n}", data.orders_window),
          ),
        );
    }
    if (!data.orders.length) {
      const empty = element("div", "card empty");
      empty.append(
        icon("orders", "empty-icon"),
        element("h3", "", t("noOrders")),
        element("p", "sub", t("firstOrder")),
        button(t("explore"), "primary", function () {
          chooseTab("services");
        }),
      );
      screen.appendChild(empty);
    } else {
      const search = element("div", "search-box order-search");
      const input = element("input", "");
      input.id = "order-search";
      input.type = "search";
      input.maxLength = 120;
      input.autocomplete = "off";
      input.value = orderQuery;
      input.placeholder = t("searchOrders");
      input.setAttribute("aria-label", t("searchOrders"));
      const list = element("div", "order-list");
      const status = element("p", "sub order-results-count");
      status.setAttribute("role", "status");
      status.setAttribute("aria-live", "polite");
      status.setAttribute("aria-atomic", "true");
      const clear = button("", "icon-button clear-search", () => {
        orderQuery = "";
        input.value = "";
        clear.hidden = true;
        drawResults();
        input.focus();
      });
      clear.id = "order-search-clear";
      clear.appendChild(icon("close"));
      clear.setAttribute("aria-label", t("clearOrderSearch"));
      clear.hidden = !orderQuery;
      function drawResults() {
        const filtered = matchingOrders();
        status.textContent = t("matchingOrders").replace("{n}", filtered.length);
        list.replaceChildren();
        for (const order of filtered) list.appendChild(orderCard(order));
        if (filtered.length) return;
        if (!normalize(orderQuery)) {
          list.appendChild(element("p", "card empty", t("noFilteredOrders")));
          return;
        }
        const empty = element("div", "card empty");
        empty.append(
          icon("search"),
          element("h3", "", t("noOrderMatch")),
          element("p", "sub", t("tryOrderSearch")),
        );
        if (orderFilter !== "all")
          empty.appendChild(button(t("searchAllOrders"), "secondary", () => {
            orderFilter = "all";
            render();
            focus("order-search");
          }));
        list.appendChild(empty);
      }
      input.addEventListener("input", () => {
        orderQuery = input.value.slice(0, 120);
        clear.hidden = !orderQuery;
        drawResults();
      });
      search.append(icon("search"), input, clear);
      screen.append(search, status, list);
      drawResults();
      screen.appendChild(
        button(t("openChat"), "text-button orders-chat", openBotChat),
      );
    }
  }
  function renderAccount() {
    if (pagesActive && pagesUI) {
      pagesUI.render(screen, lang);
      return;
    }
    if (data.publications_enabled && pagesUI) {
      screen.appendChild(
        button(lang === "ar" ? "صفحاتي" : "My pages", "secondary", () => {
          pagesActive = true;
          render();
          pagesUI.open();
        }),
      );
    }
    const credit = element("section", "card account-credit");
    credit.appendChild(
      heading(
        t(data.payment_mode === "stars" ? "stars" : "trial"),
        "section-title",
      ),
    );
    if (data.credit) {
      const values = element("div", "balance-grid");
      for (const item of [
        ["available", "available_sar"],
        ["reserved", "reserved_sar"],
      ]) {
        const value = element("div", "");
        value.append(
          element("span", "mini-label", t(item[0])),
          element("strong", "balance-value", data.credit[item[1]]),
          element("span", "mini-label", t("sar")),
        );
        values.appendChild(value);
      }
      credit.appendChild(values);
    }
    credit.appendChild(
      element(
        "p",
        "sub",
        t(data.payment_mode === "stars" ? "starsHint" : "trialHint"),
      ),
    );
    const help = element("section", "card help-card");
    help.append(
      icon("chat", "help-icon"),
      heading(t("botRole")),
      element("p", "sub", t("botRoleHint")),
      element("h3", "", t("needHelp")),
      element("p", "sub", t("helpHint")),
      button(t("close"), "secondary", closeToBot),
    );
    screen.append(credit, help);
  }
  function render() {
    if (!intakeActive && intakeUI) intakeUI.hide();
    updateChrome();
    screen.replaceChildren();
    if (!data) {
      if (loading) {
        const skeleton = element("div", "category-grid skeleton");
        skeleton.setAttribute("aria-hidden", "true");
        for (let index = 0; index < 4; index++)
          skeleton.appendChild(element("div", "category-card", ""));
        screen.appendChild(skeleton);
      }
      if (noticeKey === "failure")
        screen.appendChild(button(t("retry"), "secondary", boot));
      return;
    }
    if (tab === "services") {
      if (selectedService && intakeActive && intakeUI)
        intakeUI.render(screen, lang);
      else if (selectedService) renderServiceDetail();
      else renderServices();
    }
    if (tab === "orders") {
      if (reviewActive && reviewUI) reviewUI.render(screen, lang);
      else renderOrders();
    }
    if (tab === "account") renderAccount();
  }
  for (const item of tabs.querySelectorAll("button"))
    item.addEventListener("click", function () {
      chooseTab(item.dataset.tab);
    });
  document.getElementById("lang").addEventListener("click", function () {
    lang = lang === "ar" ? "en" : "ar";
    render();
  });
  if (tg && tg.BackButton) {
    tg.BackButton.hide();
    tg.BackButton.onClick(back);
  }
  function theme() {
    if (tg && (tg.colorScheme === "dark" || tg.colorScheme === "light"))
      document.documentElement.style.colorScheme = tg.colorScheme;
  }
  if (tg && typeof tg.onEvent === "function") tg.onEvent("themeChanged", theme);
  theme();
  function clearPrivate() {
    pagesActive = false;
    if (pagesUI) pagesUI.clear();
    overviewGeneration++;
    loading = false;
    data = null;
    orderFilter = "all";
    orderQuery = "";
    category = null;
    workflow = null;
    workflowChoiceKey = null;
    query = "";
    availableOnly = false;
    catalogSort = "default";
    catalogScroll = 0;
    selectedService = null;
    intakeActive = false;
    reviewActive = false;
    if (intakeUI) intakeUI.clear();
    if (reviewUI) reviewUI.clear();
  }
  async function boot() {
    if (loading) return;
    if (!tg || !tg.initData) {
      noticeKey = "outside";
      render();
      return;
    }
    loading = true;
    const generation = ++overviewGeneration;
    noticeKey = data ? "refreshing" : "loading";
    render();
    try {
      const response = await fetch("/miniapp/api/overview", {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ init_data: tg.initData }),
      });
      if (generation !== overviewGeneration) return;
      if (!response.ok) {
        if (response.status === 401 || response.status === 403) {
          clearPrivate();
          noticeKey = "failure";
          render();
          return;
        }
        throw new Error("overview unavailable");
      }
      const updated = await response.json();
      if (generation !== overviewGeneration) return;
      if (!data) lang = updated.language === "en" ? "en" : "ar";
      data = updated;
      if (selectedService)
        selectedService =
          data.services.find(function (service) {
            return service.slug === selectedService.slug;
          }) || null;
      noticeKey = null;
    } catch (_) {
      if (generation === overviewGeneration) noticeKey = "failure";
    } finally {
      if (generation === overviewGeneration) {
        loading = false;
        render();
      }
    }
  }
  if (tg) {
    tg.ready();
    tg.expand();
  }
  render();
  boot();
})();
