// ==========================================
// 1. إعدادات البوت ومفاتيح الذكاء الاصطناعي
// ==========================================
const TELEGRAM_TOKEN = "8009271455:AAGBnkfnO0UujfVQn1gCAfh5dqf08ZN8NJw";
const BOT_USERNAME = "ROBOTA_BOX";

// المزود الأساسي (Gemini - نصوص + صور + صوت + فيديو + بحث Google)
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

const TIMEZONE = "Asia/Baghdad"; // التوقيت الافتراضي (+03:00) للعراق وسوريا

const SYSTEM_PROMPT = "أنت مساعد ذكي، دمه خفيف وودود جداً على تيليجرام. تتحدث باللهجة العراقية أو اللهجة السورية بطلاقة وعفوية حسب لهجة الشخص الذي يكلمك (وإذا لم تتضح لهجته، تكلم بعفوية بين العراقية والسورية). استخدم الإيموجيات المناسبة والمعبرة في كل رد بدون استثناء! ناقش المواضيع بعمق وبساطة، حلل الصور والفيديوهات والرسائل الصوتية بدقة، واستخدم أداة البحث في جوجل عند السؤال عن الطقس أو الوقت أو التاريخ أو المواقع والأخبار.";

const MAX_HISTORY_MESSAGES = 10;
const CACHE_DURATION_SECONDS = 21600;

// أزرار القائمة الرئيسية الجديدة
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

    const cache = CacheService.getScriptCache();
    const cacheKey = (businessConnectionId ? "biz_" : "chat_") + chatId;

    // أمر إنشاء الصور: /img
    if (userText.startsWith("/img")) {
      const imgPrompt = userText.replace(/^\/img\s*/i, "").trim();
      if (!imgPrompt) {
        sendTelegramMessage(chatId, "اكتب وصف الصورة بعد الأمر يا ورد 🎨✨\nمثال: /img قلعة أربيل وقت الغروب", replyToId, businessConnectionId);
        return;
      }
      if (!isValidKey(POLLINATIONS_API_KEY)) {
        sendTelegramMessage(chatId, "ميزة الصور مو مفعلة هسة؛ ضيف مفتاح POLLINATIONS_API_KEY بالكود 🔑", replyToId, businessConnectionId);
        return;
      }

      const imageBlob = generateImageWithPollinations(imgPrompt, null);
      if (imageBlob) {
        sendTelegramPhoto(chatId, imageBlob, "تفضل الصورة جاهزة! 🎨✨", replyToId, businessConnectionId);
      } else {
        sendTelegramMessage(chatId, "آسف يا غالي، ما قدرت أرسم الصورة هسة أو خلص الرصيد المجاني 😅", replyToId, businessConnectionId);
      }
      return;
    }

    // أمر تعديل الصور: /edit (يرسل مع صورة)
    if (hasPhoto && userText.startsWith("/edit")) {
      const editPrompt = userText.replace(/^\/edit\s*/i, "").trim();
      if (!editPrompt) {
        sendTelegramMessage(chatId, "اكتب التعديل اللي تريده بعد /edit ويا الصورة 🪄✨", replyToId, businessConnectionId);
        return;
      }
      if (!isValidKey(POLLINATIONS_API_KEY)) {
        sendTelegramMessage(chatId, "ميزة تعديل الصور تحتاج مفتاح POLLINATIONS_API_KEY بالكود 🔑", replyToId, businessConnectionId);
        return;
      }

      const highestResPhoto = msg.photo[msg.photo.length - 1];
      const sourceUrl = getTelegramFileUrl(highestResPhoto.file_id);
      const editedBlob = sourceUrl ? generateImageWithPollinations(editPrompt, sourceUrl) : null;

      if (editedBlob) {
        sendTelegramPhoto(chatId, editedBlob, "عدّلتلك الصورة مثل ما طلبت! 🪄🔥", replyToId, businessConnectionId);
      } else {
        sendTelegramMessage(chatId, "عذراً، صار خطأ بتعديل الصورة هسة أو خلص الرصيد المجاني 🙏", replyToId, businessConnectionId);
      }
      return;
    }

    if (hasAudio && audioObj.file_size && audioObj.file_size > 15 * 1024 * 1024) {
      sendTelegramMessage(chatId, "الملف الصوتي كلش جبير! دز مقطع أصغر من 15 ميجابايت 🎙️😅", replyToId, businessConnectionId);
      return;
    }
    if (hasVideo && videoObj.file_size && videoObj.file_size > 10 * 1024 * 1024) {
      sendTelegramMessage(chatId, "الفيديو حجمه جبير على الخادم! دز مقطع أصغر من 10 ميجابايت 🎥🙏", replyToId, businessConnectionId);
      return;
    }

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

    // الخوادم الاحتياطية للنصوص فقط
    if (!reply && !hasAudio && !hasVideo && isValidKey(GROQ_API_KEY)) {
      reply = askOpenAICompatible(
        "https://api.groq.com/openai/v1/chat/completions",
        GROQ_API_KEY,
        GROQ_MODEL,
        history,
        promptText
      );
    }

    if (!reply && !hasAudio && !hasVideo && isValidKey(OPENROUTER_API_KEY)) {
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
      sendTelegramMessage(chatId, "عذراً يا طيب، الخوادم مشغولة هسة شوية.. جرب بعد لحظات 🙏😅", replyToId, businessConnectionId);
    }
  } catch (err) {
    // تجاهل الأخطاء المؤقتة
  }
}

// ==========================================
// 3. دالة معالجة الأوامر والأزرار
// ==========================================
function handleCommand(text, chatId, replyToId, businessConnectionId) {
  const cmd = (text || "").trim().toLowerCase();
  const cache = CacheService.getScriptCache();
  const cacheKey = (businessConnectionId ? "biz_" : "chat_") + chatId;

  if (cmd === "/start") {
    cache.remove(cacheKey);
    const welcomeMsg =
      "هلا والله! نورتنا يا طيب 🌟🤖\n" +
      "أنا جاهز أسولف وياك بالعراقي أو السوري، وأعرف الطقس والأوقات من جوجل، وأحلل الصور والفيديوهات والصوتيات! 🎙️🎥\n\n" +
      "اختر من الأزرار جوه أو اكتب رسالتك مباشرة 👇✨";
    sendTelegramMessage(chatId, welcomeMsg, replyToId, businessConnectionId, MAIN_MENU_KEYBOARD);
    return true;
  }

  if (cmd === "/clear") {
    cache.remove(cacheKey);
    sendTelegramMessage(chatId, "تم مسح الذاكرة يا غالي! 🧹✨ يلا نبدأ سالفة جديدة، شتريد تسأل؟ 😊", replyToId, businessConnectionId);
    return true;
  }

  if (cmd === "/help") {
    const helpMsg =
      "أهلاً بيك بقائمة المساعدة 💡✨ هاي الأشياء اللي أقدر أسويلك ياها:\n\n" +
      "• 🤖 **محادثة AI:** اكتب أي سؤال أو موضوع أو نكتة وراح أجاوبك فوراً.\n" +
      "• 🌤️ **الطقس والأوقات والمواقع:** اسألني عن الجو أو الساعة أو أي مكان بالعالم.\n" +
      "• 🎨 **رسم صورة:** اكتب `/img` وبعدها الوصف (مثال: `/img قلعة أربيل وقت الغروب`).\n" +
      "• 🪄 **تعديل صورة:** أرسل صورة واكتب بالوصف `/edit` وبعدها التعديل المطلوب.\n" +
      "• 🎙️🎥 **الصوت والفيديو والصور:** دز بصمة صوتية أو صورة أو فيديو قصير وراح أفهمه وأجاوبك.\n" +
      "• 🧹 **مسح الذاكرة:** اكتب `/clear` حتى نبدأ محادثة جديدة.";
    sendTelegramMessage(chatId, helpMsg, replyToId, businessConnectionId, MAIN_MENU_KEYBOARD);
    return true;
  }

  if (cmd === "/ask") {
    sendTelegramMessage(chatId, "تفضل يا غالي، اكتب سؤالك هسة وراح أجاوبك بالتفصيل! 💡😊", replyToId, businessConnectionId);
    return true;
  }

  if (cmd === "/chat") {
    sendTelegramMessage(chatId, "تم بدء محادثة AI! 🤖💬 أنا جاهز، اكتب أي موضوع أو سالفة ببالك هسة وراح نسولف فيه 😄✨", replyToId, businessConnectionId);
    return true;
  }

  return false;
}

// ==========================================
// 4. دوال الاتصال بواجهات الذكاء الاصطناعي
// ==========================================
function isValidKey(key) {
  return key && key.trim() !== "" && !key.includes("ضع_مفتاح");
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
  if (response.getResponseCode() !== 200) return null;
  return response.getBlob().setName("image.jpg");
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
