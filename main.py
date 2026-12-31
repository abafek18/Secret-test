// ==========================================
// 1. إعدادات البوت ومفاتيح الذكاء الاصطناعي
// ==========================================
const TELEGRAM_TOKEN = "8009271455:AAGBnkfnO0UujfVQn1gCAfh5dqf08ZN8NJw";
const BOT_USERNAME = "ROBOTA_BOX";

// المزود الأساسي (Gemini - نصوص + تحليل صور + صوت + فيديو + بحث Google)
const GEMINI_API_KEY = "AIzaSyDtx1y2lJRBugjkPRjYLZi0zRk5rC7mvh4";
const GEMINI_MODEL = "gemini-3.8-flash";

// المزود الاحتياطي الأول (Groq - نصوص مجانية سريعة فقط)
const GROQ_API_KEY = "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";
const GROQ_MODEL = "openai/gpt-oss-120b";

// المزود الاحتياطي الثاني (OpenRouter - نصوص مجانية فقط)
const OPENROUTER_API_KEY = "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";
const OPENROUTER_MODEL = "openrouter/free";

// مزود إنشاء وتعديل الصور (Pollinations.ai)
const POLLINATIONS_API_KEY = "sk_yn0m0DDWammzxR8yXU58E9UQg5OmUlR4";

const TIMEZONE = "Asia/Damascus"; // التوقيت (+03:00) لسوريا

const SYSTEM_PROMPT = "أنت مساعد ذكي، لطيف وودود جداً على تيليجرام. تتحدث باللهجة السورية أو اللغة العربية الفصحى فقط (حسب أسلوب الشخص الذي يتحدث معك)، وتجنب أي لهجة أخرى تماماً. استخدم الإيموجيات المناسبة والمعبرة في كل رد بدون استثناء! ناقش المواضيع بوضوح وبساطة، حلل الصور والفيديوهات والرسائل الصوتية بدقة، واستخدم أداة البحث في جوجل عند السؤال عن الطقس أو الوقت أو التاريخ أو المواقع والأخبار.";

const MAX_HISTORY_MESSAGES = 10;
const CACHE_DURATION_SECONDS = 21600;

// أزرار القائمة الرئيسية
const MAIN_MENU_KEYBOARD = {
  inline_keyboard: [
    [
      { text: "🚀 بدء التشغيل", callback_data: "/start" },
      { text: "❓ طلب المساعدة", callback_data: "/help" }
    ],
    [
      { text: "💡 طرح سؤال", callback_data: "/ask" },
      { text: "🤖 بدء محادثة AI", callback_data: "/chat" }
    ]
  ]
};

// ردود سريعة للتحيات والعبارات الشائعة
const QUICK_REPLIES = [
  {
    triggers: ["كيفك", "شلونك", "كيف حالك", "شو اخبارك", "شو أخبارك", "كيف الحال", "طمني عنك"],
    reply: "أهلاً فيك! الحمد لله بألف خير 😊🌸 إنت كيفك وشو أخبارك اليوم؟ كيف بقدر ساعدك؟"
  },
  {
    triggers: ["مرحبا", "مرحباً", "اهلين", "أهلين", "اهلا", "أهلاً", "هلا", "سلام", "السلام عليكم", "صباح الخير", "مساء الخير"],
    reply: "أهلاً وسهلاً فيك، نورتنا! 🌟😊 تفضل، شو بتحب نسأل أو نشتغل عليه اليوم؟"
  },
  {
    triggers: ["شكرا", "شكراً", "يسلمو", "يسلموا", "يعطيك العافية", "مشكور", "مشكورة"],
    reply: "ولو، تكرم عينك! 🌷✨ أنا دايماً بالخدمة، إذا احتجت أي شي تاني بس قلي."
  }
];

// كلمات تدل على أن المستخدم يريد تعديل الصورة المرفقة
const IMAGE_EDIT_KEYWORDS = [
  "/edit",
  "عدل",
  "عدّل",
  "تعديل",
  "غيّر",
  "غير ",
  "غيرلي",
  "حوّل",
  "حول ",
  "ضيف",
  "أضف",
  "شيل",
  "احذف",
  "إزالة",
  "خلفية",
  "اجعل",
  "خليها",
  "خليه",
  "edit"
];

// ==========================================
// 2. نقطة استقبال رسائل تيليجرام (Webhook)
// ==========================================
function doPost(e) {
  try {
    const update = JSON.parse(e.postData.contents);

    // 1) التعامل مع نقرات الأزرار التفاعلية
    if (update.callback_query) {
      const cb = update.callback_query;
      answerCallbackQuery(cb.id);

      const cbMsg = cb.message;
      if (!cbMsg) return;

      const cbChatId = cbMsg.chat.id;
      const cbBusinessId = cbMsg.business_connection_id || null;
      const cbIsGroup = cbMsg.chat.type === "group" || cbMsg.chat.type === "supergroup";
      const cbReplyToId = cbIsGroup ? cbMsg.message_id : null;

      handleCommand(cb.data, cbChatId, cbReplyToId, cbBusinessId);
      return;
    }

    // 2) التعامل مع الرسائل النصية والوسائط
    const msg = update.message || update.business_message;
    if (!msg || msg.from?.is_bot) return;

    const chatId = msg.chat.id;
    const businessConnectionId = msg.business_connection_id || null;

    if (businessConnectionId && msg.from?.id !== chatId) return;

    const isGroup = msg.chat.type === "group" || msg.chat.type === "supergroup";
    const replyToId = isGroup ? msg.message_id : null;
    const hasPhoto = Array.isArray(msg.photo) && msg.photo.length > 0;
    const audioObj = msg.voice || msg.audio || null;
    const hasAudio = audioObj !== null;
    const videoObj = msg.video || msg.video_note || null;
    const hasVideo = videoObj !== null;
    let userText = (msg.text || msg.caption || "").trim();

    if (!userText && !hasPhoto && !hasAudio && !hasVideo) return;

    if (!businessConnectionId && isGroup) {
      const cleanBotName = BOT_USERNAME.replace(/^@/, "").toLowerCase();
      const botTag = "@" + cleanBotName;
      const isMentioned = userText.toLowerCase().includes(botTag);
      const isReplyToBot =
        msg.reply_to_message?.from?.is_bot === true &&
        msg.reply_to_message?.from?.username?.toLowerCase() === cleanBotName;

      if (!isMentioned && !isReplyToBot) return;
      userText = userText.replace(new RegExp(botTag, "gi"), "").trim();
    }

    // التحقق من الأوامر الأساسية (/start, /help, /ask, /chat, /clear)
    if (handleCommand(userText, chatId, replyToId, businessConnectionId)) {
      return;
    }

    // إذا كتب المستخدم سؤاله مباشرة بعد /ask أو /chat
    if (/^\/ask\s+/i.test(userText)) {
      userText = userText.replace(/^\/ask\s+/i, "").trim();
    } else if (/^\/chat\s+/i.test(userText)) {
      userText = userText.replace(/^\/chat\s+/i, "").trim();
    }

    // 3) الردود السريعة على التحيات (عند إرسال نص فقط بدون صورة/صوت/فيديو)
    if (!hasPhoto && !hasAudio && !hasVideo && userText) {
      const quickReply = getQuickReply(userText);
      if (quickReply) {
        sendTelegramMessage(chatId, quickReply, replyToId, businessConnectionId);
        return;
      }
    }

    const cache = CacheService.getScriptCache();
    const cacheKey = (businessConnectionId ? "biz_" : "chat_") + chatId;

    // 4) أمر إنشاء الصور: /img
    if (userText.startsWith("/img")) {
      const imgPrompt = userText.replace(/^\/img\s*/i, "").trim();
      if (!imgPrompt) {
        sendTelegramMessage(chatId, "اكتب وصف الصورة بعد الأمر من فضلك 🎨✨\nمثال: /img دمشق القديمة وقت الغروب", replyToId, businessConnectionId);
        return;
      }
      if (!isValidKey(POLLINATIONS_API_KEY)) {
        sendTelegramMessage(chatId, "ميزة إنشاء الصور غير مفعلة حالياً؛ تأكد من إضافة مفتاح Pollinations الحقيقي في الكود 🔑", replyToId, businessConnectionId);
        return;
      }

      // رسالة تأكيد أولى
      sendTelegramMessage(chatId, "حاضر تمام! عم ارسم لك الصورة هلأ، ثواني وبتكون جاهزة 🎨⏳", replyToId, businessConnectionId);

      // رسالة ثانية بالنتيجة أو الخطأ
      const result = generateImageWithPollinations(imgPrompt, null);
      if (result.blob) {
        sendTelegramPhoto(chatId, result.blob, "تفضل، الصورة صارت جاهزة! 🎨✨", replyToId, businessConnectionId);
      } else {
        sendTelegramMessage(chatId, `عذراً، صار في خطأ أثناء إنشاء الصورة 😔\nالسبب: ${result.error}`, replyToId, businessConnectionId);
      }
      return;
    }

    // 5) مسار تعديل الصور (سواء بكتابة /edit أو بطلب طبيعي مثل "بدي إياك تعدل لي هي الصورة...")
    if (hasPhoto && isImageEditRequest(userText)) {
      const editPrompt = userText.replace(/^\/edit\s*/i, "").trim();
      if (!editPrompt) {
        sendTelegramMessage(chatId, "تفضل، اكتب لي شو التعديل اللي بدك إياه على الصورة 🪄✨", replyToId, businessConnectionId);
        return;
      }
      if (!isValidKey(POLLINATIONS_API_KEY)) {
        sendTelegramMessage(chatId, "حاضر تمام، لكن ميزة تعديل الصور تحتاج وضع مفتاح Pollinations الحقيقي في الكود 🔑", replyToId, businessConnectionId);
        return;
      }

      // رسالة أولى فورية للتأكيد قبل بدء التعديل
      sendTelegramMessage(chatId, "حاضر تمام! عم عدّلك الصورة حسب طلبك، لحظات وببعتلك النتيجة 🪄⏳", replyToId, businessConnectionId);

      const highestResPhoto = msg.photo[msg.photo.length - 1];
      const sourceUrl = getTelegramFileUrl(highestResPhoto.file_id);
      if (!sourceUrl) {
        sendTelegramMessage(chatId, "عذراً، ما قدرت حمل الصورة من تيليجرام. جرّب تبعتها مرة تانية 🙏😔", replyToId, businessConnectionId);
        return;
      }

      // رسالة ثانية بالصورة المعدّلة أو سبب الخطأ
      const result = generateImageWithPollinations(editPrompt, sourceUrl);
      if (result.blob) {
        sendTelegramPhoto(chatId, result.blob, "تفضل، عدّلتلك الصورة متل ما طلبت تمام! 🪄✨", replyToId, businessConnectionId);
      } else {
        sendTelegramMessage(chatId, `عذراً، صار في خطأ أثناء تعديل الصورة 😔\nالسبب: ${result.error}`, replyToId, businessConnectionId);
      }
      return;
    }

    // التحقق من حجم الصوت أو الفيديو
    if (hasAudio && audioObj.file_size && audioObj.file_size > 15 * 1024 * 1024) {
      sendTelegramMessage(chatId, "الملف الصوتي كبير كتير! ابعت مقطع أصغر من 15 ميجابايت 🎙️😅", replyToId, businessConnectionId);
      return;
    }
    if (hasVideo && videoObj.file_size && videoObj.file_size > 10 * 1024 * 1024) {
      sendTelegramMessage(chatId, "حجم الفيديو كبير على الخادم! ابعت مقطع أصغر من 10 ميجابايت 🎥🙏", replyToId, businessConnectionId);
      return;
    }

    // 6) مسار التحليل والدردشة بالذكاء الاصطناعي (منفصل تماماً عن تعديل الصور)
    let history = [];
    const cachedData = cache.get(cacheKey);
    if (cachedData) {
      try {
        history = JSON.parse(cachedData);
      } catch (err) {
        history = [];
      }
    }

    let promptText = userText;
    if (!promptText) {
      if (hasVideo) promptText = "شاهد هذا الفيديو واشرح محتواه والأحداث المهمة فيه.";
      else if (hasAudio) promptText = "استمع إلى هذه الرسالة الصوتية وأجب عنها مباشرة.";
      else if (hasPhoto) promptText = "اشرح محتوى هذه الصورة بالتفصيل.";
    }

    const currentParts = [{ text: promptText }];
    let mediaLabel = "";

    if (hasPhoto) {
      const highestResPhoto = msg.photo[msg.photo.length - 1];
      const imageData = getTelegramFileBase64(highestResPhoto.file_id, "image/jpeg");
      if (imageData) {
        currentParts.push({ inline_data: { mime_type: imageData.mimeType, data: imageData.data } });
        mediaLabel += "[صورة مرفقة] ";
      }
    }

    if (hasAudio) {
      const audioData = getTelegramFileBase64(audioObj.file_id, audioObj.mime_type || "audio/ogg");
      if (audioData) {
        currentParts.push({ inline_data: { mime_type: audioData.mimeType, data: audioData.data } });
        mediaLabel += "[رسالة صوتية] ";
      }
    }

    if (hasVideo) {
      const videoData = getTelegramFileBase64(videoObj.file_id, videoObj.mime_type || "video/mp4");
      if (videoData) {
        currentParts.push({ inline_data: { mime_type: videoData.mimeType, data: videoData.data } });
        mediaLabel += "[فيديو مرفق] ";
      }
    }

    // المحاولة 1: Gemini (مع تفعيل بحث Google والوقت الحالي)
    const geminiContents = history.concat([{ role: "user", parts: currentParts }]);
    let reply = askGemini(geminiContents);

    // الخوادم الاحتياطية للنصوص فقط (حتى لا تتداخل مع الصور/الصوت/الفيديو)
    if (!reply && !hasPhoto && !hasAudio && !hasVideo && isValidKey(GROQ_API_KEY)) {
      reply = askOpenAICompatible(
        "https://api.groq.com/openai/v1/chat/completions",
        GROQ_API_KEY,
        GROQ_MODEL,
        history,
        promptText
      );
    }

    if (!reply && !hasPhoto && !hasAudio && !hasVideo && isValidKey(OPENROUTER_API_KEY)) {
      reply = askOpenAICompatible(
        "https://openrouter.ai/api/v1/chat/completions",
        OPENROUTER_API_KEY,
        OPENROUTER_MODEL,
        history,
        promptText
      );
    }

    if (reply) {
      const savedUserText = mediaLabel ? `${mediaLabel}${promptText}` : promptText;
      let updatedHistory = history.concat([
        { role: "user", parts: [{ text: savedUserText }] },
        { role: "model", parts: [{ text: reply }] }
      ]);

      if (updatedHistory.length > MAX_HISTORY_MESSAGES) {
        updatedHistory = updatedHistory.slice(-MAX_HISTORY_MESSAGES);
      }

      cache.put(cacheKey, JSON.stringify(updatedHistory), CACHE_DURATION_SECONDS);
      sendTelegramMessage(chatId, reply, replyToId, businessConnectionId);
    } else {
      const errorMsg = (hasPhoto || hasAudio || hasVideo)
        ? "عذراً، تعذر تحليل الملف حالياً من خادم Gemini. جرّب مرة تانية بعد لحظات 🙏😅"
        : "عذراً، جميع خوادم الذكاء الاصطناعي مشغولة حالياً. جرّب بعد لحظات 🙏😅";
      sendTelegramMessage(chatId, errorMsg, replyToId, businessConnectionId);
    }
  } catch (err) {
    // تجاهل الأخطاء المؤقتة
  }
}

// ==========================================
// 3. دوال الأوامر والردود السريعة وكشف طلب التعديل
// ==========================================
function getQuickReply(text) {
  const normalized = text.toLowerCase().replace(/[؟?!.,،]/g, "").trim();
  // يعمل فقط للرسائل القصيرة حتى لا يرد بتحية على سؤال طويل
  if (normalized.split(/\s+/).length > 5) return null;

  for (const item of QUICK_REPLIES) {
    for (const trigger of item.triggers) {
      if (normalized === trigger || normalized.startsWith(trigger + " ") || normalized.endsWith(" " + trigger)) {
        return item.reply;
      }
    }
  }
  return null;
}

function isImageEditRequest(text) {
  const lower = (text || "").toLowerCase();
  if (!lower) return false;
  return IMAGE_EDIT_KEYWORDS.some(keyword => lower.includes(keyword));
}

function handleCommand(text, chatId, replyToId, businessConnectionId) {
  const cmd = (text || "").trim().toLowerCase();
  const cache = CacheService.getScriptCache();
  const cacheKey = (businessConnectionId ? "biz_" : "chat_") + chatId;

  if (cmd === "/start") {
    cache.remove(cacheKey);
    const welcomeMsg =
      "أهلا ببوت 3box
@ROBOTA_BOX
أهلا بك في البوت الذكي AI
🟢ميزات البوت:
⭕️يقوم بالبحث عن أي موضوع تريده
⭕️يقوم بالتحدث معك بشكل ذكي و واقعي
⭕️يقوم بحل معادلات و صيغ و رموز صعبة في الرياضيات والفيزياء و الكيمياء
⭕️يقوم بتعديل و صياغة صور و فيديوهاتك بعدد محدود ( حسب المستوى )
⭕️يقوم بحفظ مواضيع و حساباتك وكلمات السر و الأرقام 
⭕️يقوم بكتابة مواضيع و قصص و أفكار حسب الطلب
⭕️يقوم بأرسال رسائل مجهولة لأي شخص تريده بدون ان يعرف راسلها 
🟢مستويات البوت:
في البداية يتم أعطائك الميزات كلها تقريباً للتجربة ... 
👾وبعد تسجيل الدخول تبدأ لعبة المستويات 🔰
⭕️المستوى الأول ( تلخيص مواضيع دراسية، البحث عن أي معلومة تريدها ، أعطائك فيديوهات و صور تبحث عنها ، مناقشة في حديث ، حل المعادلات الرياضية )
⭕️باقي الميزات تفتح في المستويات الأعلى 🔐🔢
✳️ملاحظة: كلما اصبحت المحادثات أكثر ترتفع نقاط مستواك أعلى و من ثم تفتح الميزات المقفولة و تزيد عدد طلباتك المسموحة🔐
 ، لرفع المستوى أسرع و لتجربة أفضل يمكنك أرسال النجوم والهداية للبوت ⭐️
🟢قوانين البوت :

1-Regulations.ai
2-Artificial Intelligence Act


🔴للملاحظات او البلاغات ارسل للبوت كلمة [إبلاغ]
ليتم تحويل بلاغك للمسؤلين";
    sendTelegramMessage(chatId, welcomeMsg, replyToId, businessConnectionId, MAIN_MENU_KEYBOARD);
    return true;
  }

  if (cmd === "/clear") {
    cache.remove(cacheKey);
    sendTelegramMessage(chatId, "تم مسح الذاكرة بنجاح! 🧹✨ يلا نبدأ موضوع جديد، شو بتحب تسأل؟ 😊", replyToId, businessConnectionId);
    return true;
  }

  if (cmd === "/help") {
    const helpMsg =
      "أهلاً فيك بقائمة المساعدة 💡✨ هي الأشياء اللي بقدر أعملك ياها:\n\n" +
      "• 🤖 محادثة AI: اكتب أي سؤال أو موضوع ورح جاوبك فوراً.\n" +
      "• 🌤️ الطقس والأوقات والمواقع: اسألني عن الجو أو الساعة أو أي مكان بالعالم.\n" +
      "• 🎨 إنشاء صورة: اكتب /img وبعدها الوصف (مثال: /img دمشق القديمة وقت الغروب).\n" +
      "• 🪄 تعديل صورة: ابعت صورة واكتب معها التعديل (مع /edit أو بدونها، مثلاً: عدّل الخلفية للشاطئ).\n" +
      "• 🎙️🎥 الصوت والفيديو والصور: ابعت بصمة صوتية أو صورة أو فيديو قصير ورح أفهمه وجاوبك.\n" +
      "• 🧹 مسح الذاكرة: اكتب /clear لنبدأ محادثة جديدة.";
    sendTelegramMessage(chatId, helpMsg, replyToId, businessConnectionId, MAIN_MENU_KEYBOARD);
    return true;
  }

  if (cmd === "/ask") {
    sendTelegramMessage(chatId, "تفضل، اكتب سؤالك هلأ ورح جاوبك بالتفصيل! 💡😊", replyToId, businessConnectionId);
    return true;
  }

  if (cmd === "/chat") {
    sendTelegramMessage(chatId, "تم بدء محادثة AI! 🤖💬 أنا جاهز، اكتب أي موضوع ببالك هلأ وخلينا نحكي فيه 😄✨", replyToId, businessConnectionId);
    return true;
  }

  return false;
}

// ==========================================
// 4. دوال الاتصال بواجهات الذكاء الاصطناعي
// ==========================================
function isValidKey(key) {
  if (!key) return false;
  const trimmed = key.trim();
  return (
    trimmed !== "" &&
    trimmed !== "التوكن" &&
    trimmed !== "تم الإضافة" &&
    !trimmed.includes("ضع_مفتاح")
  );
}

function askGemini(contents) {
  if (!isValidKey(GEMINI_API_KEY)) return null;
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_MODEL}:generateContent?key=${GEMINI_API_KEY}`;

  const nowStr = Utilities.formatDate(new Date(), TIMEZONE, "yyyy-MM-dd HH:mm (EEEE)");
  const fullSystemPrompt = `${SYSTEM_PROMPT}\nالتاريخ والوقت الحالي حسب توقيت (${TIMEZONE}) هو: ${nowStr}.`;

  const response = UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify({
      system_instruction: { parts: [{ text: fullSystemPrompt }] },
      contents: contents,
      tools: [{ google_search: {} }]
    }),
    muteHttpExceptions: true
  });

  if (response.getResponseCode() !== 200) return null;
  const data = JSON.parse(response.getContentText());
  return data.candidates?.[0]?.content?.parts?.[0]?.text || null;
}

function askOpenAICompatible(endpoint, apiKey, model, history, promptText) {
  const nowStr = Utilities.formatDate(new Date(), TIMEZONE, "yyyy-MM-dd HH:mm");
  const messages = [{ role: "system", content: `${SYSTEM_PROMPT}\nالوقت الحالي: ${nowStr}` }];

  for (const item of history) {
    const role = item.role === "model" ? "assistant" : "user";
    const text = item.parts?.[0]?.text || "";
    if (text) messages.push({ role: role, content: text });
  }
  messages.push({ role: "user", content: promptText });

  const response = UrlFetchApp.fetch(endpoint, {
    method: "post",
    contentType: "application/json",
    headers: { "Authorization": "Bearer " + apiKey },
    payload: JSON.stringify({ model: model, messages: messages }),
    muteHttpExceptions: true
  });

  if (response.getResponseCode() !== 200) return null;
  const data = JSON.parse(response.getContentText());
  return data.choices?.[0]?.message?.content || null;
}

function generateImageWithPollinations(prompt, referenceImageUrl) {
  let url = `https://gen.pollinations.ai/image/${encodeURIComponent(prompt)}?key=${encodeURIComponent(POLLINATIONS_API_KEY)}`;
  if (referenceImageUrl) {
    url += `&model=p-image-edit&image=${encodeURIComponent(referenceImageUrl)}`;
  }

  const response = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  const code = response.getResponseCode();

  if (code !== 200) {
    let reason = `رمز الخطأ ${code}`;
    if (code === 401 || code === 403) reason = "المفتاح غير صالح أو غير مصرح له";
    else if (code === 402 || code === 429) reason = "انتهى الرصيد المجاني أو هناك ضغط على الخادم";
    return { blob: null, error: reason };
  }

  const blob = response.getBlob();
  const contentType = blob.getContentType() || "";
  if (!contentType.startsWith("image/")) {
    return { blob: null, error: "الخادم لم يرجع صورة صالحة" };
  }

  return { blob: blob.setName("image.jpg"), error: null };
}

// ==========================================
// 5. دوال تيليجرام (جلب وإرسال الملفات والأزرار)
// ==========================================
function getTelegramFileUrl(fileId) {
  const fileInfoUrl = `https://api.telegram.org/bot${TELEGRAM_TOKEN}/getFile?file_id=${fileId}`;
  const fileInfoRes = JSON.parse(UrlFetchApp.fetch(fileInfoUrl, { muteHttpExceptions: true }).getContentText());
  if (!fileInfoRes.ok || !fileInfoRes.result?.file_path) return null;
  return `https://api.telegram.org/file/bot${TELEGRAM_TOKEN}/${fileInfoRes.result.file_path}`;
}

function getTelegramFileBase64(fileId, fallbackMimeType) {
  const fileUrl = getTelegramFileUrl(fileId);
  if (!fileUrl) return null;

  const blob = UrlFetchApp.fetch(fileUrl, { muteHttpExceptions: true }).getBlob();
  const detectedType = blob.getContentType();

  const finalMimeType =
    detectedType && detectedType !== "application/octet-stream"
      ? detectedType
      : fallbackMimeType;

  return {
    mimeType: finalMimeType,
    data: Utilities.base64Encode(blob.getBytes())
  };
}

function sendTelegramMessage(chatId, text, replyToMessageId, businessConnectionId, replyMarkup) {
  const url = `https://api.telegram.org/bot${TELEGRAM_TOKEN}/sendMessage`;
  const payload = { chat_id: chatId, text: text };

  if (replyToMessageId) payload.reply_to_message_id = replyToMessageId;
  if (businessConnectionId) payload.business_connection_id = businessConnectionId;
  if (replyMarkup) payload.reply_markup = replyMarkup;

  UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  });
}

function sendTelegramPhoto(chatId, photoBlob, caption, replyToMessageId, businessConnectionId) {
  const url = `https://api.telegram.org/bot${TELEGRAM_TOKEN}/sendPhoto`;
  const payload = {
    chat_id: String(chatId),
    photo: photoBlob,
    caption: caption
  };

  if (replyToMessageId) payload.reply_to_message_id = String(replyToMessageId);
  if (businessConnectionId) payload.business_connection_id = String(businessConnectionId);

  UrlFetchApp.fetch(url, {
    method: "post",
    payload: payload,
    muteHttpExceptions: true
  });
}

function answerCallbackQuery(callbackQueryId) {
  const url = `https://api.telegram.org/bot${TELEGRAM_TOKEN}/answerCallbackQuery`;
  UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify({ callback_query_id: callbackQueryId }),
    muteHttpExceptions: true
  });
}
