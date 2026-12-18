# بوت Telegram مع DeepSeek المعدّل

هذا المستودع خاص ويتضمن أوزان DeepSeek-R1-Distill-Qwen-1.5B المعدّلة باستخدام OBLITERATUS وطريقة advanced، وكود بوت وخادم استدلال منفصل. تم اختبار تحميل النموذج المستعاد من GitHub وتوليد نص قصير. لا يعني ذلك اختبار البوت مع Telegram أو تشغيله على استضافة فعلية.

## الفكرة والمتطلبات

BotifyHost لتشغيل bot.py، وخادم آخر لتشغيل inference/server.py والأوزان. يلزم خادم inference يعمل باستمرار وله موارد مناسبة، ومساحة على الأقل 3.6 GB للأوزان إضافة للتبعيات والمساحة المؤقتة. تعمل الأوزان بنحو 3.6 GB بالصيغة المخزنة، والذاكرة الفعلية أعلى بسبب نموذج التشغيل والسياق. لا يوجد رقم دقيق مؤكد لذا يلزم قياسه على الخادم، وGPU يسرّع التوليد. قد يعمل CPU ببطء وبذاكرة أعلى. Colab المجاني مؤقت وليس استضافة دائمة. لا يوجد خادم inference مرفق أو مدفوع تلقائياً.

تقول صفحة خطط BotifyHost إن رفع الملف من مدير الملفات محدود بـ200 MB، ولم تحدد أرقام RAM أو GPU لخططها العادية. لذلك لا تفترض أن النموذج الكبير يعمل هناك محلياً. الخادم المنفصل هو المسار المقترح، وتحقق من الموارد والأسعار قبل استئجاره.

## 1. خادم النموذج

على خادمك، استنسخ المستودع باستخدام Git LFS وتسجيل الدخول المناسب للمستودع الخاص. تنزيل GitHub العادي كـZIP لا يضمن جلب بيانات LFS. عمليات التحميل تستهلك حصة Git LFS.

```
git lfs install
git clone https://github.com/abomahermuse115793-star/deepseek-telegram-bot.git
cd deepseek-telegram-bot
git lfs pull
python3 -m venv .venv
. .venv/bin/activate
pip install -r inference/requirements.txt
```

تحقق أن ملفي safetensors بحجم يقارب 1.98 و1.58 مليار بايت، لا مؤشرات LFS الصغيرة. عيّن INFERENCE_API_KEY لقيمة سرية قوية مولدة بأداة آمنة، ولا تكتبها بالمستودع. شغّل:

```
export INFERENCE_API_KEY='YOUR_PRIVATE_KEY'
python -m uvicorn inference.server:app --host 127.0.0.1 --port 8000
```

هذه الخدمة تربط localhost فقط ولا تفعّل TLS بنفسها. للوصول من BotifyHost يلزم نطاق يشير للخادم و reverse proxy مع HTTPS وشهادة صالحة، مثلاً Caddy أو nginx، وإعداد firewall. وجّه /v1/chat/completions إلى 127.0.0.1:8000 واحفظ المفتاح سرياً. لا تعرّض المنفذ مباشرة بلا TLS. شغّل الخادم ومدير العمليات المناسبين لخادمك بعد إعداد شهادة HTTPS؛ التشغيل أعلاه للاختبار وليس خدمة مستمرة بعد قطع الاتصال. endpoint /health لا يتطلب مفتاحاً ولا يكشف إلا جاهزية النموذج.

## 2. البوت على BotifyHost

أنشئ البوت عبر BotFather واحتفظ بالتوكن بسرية. ارفع فقط bot.py و requirements.txt و .env.example من المستودع، ولا ترفع ملفات الأوزان إلى BotifyHost. ثبّت المتطلبات عبر مدير الاستضافة أو تلقائياً ثم اضبط متغيرات البيئة السرية (أو ملف .env خاص على الخادم بأذونات مقيدة إن لم تتوفر متغيرات):

- TELEGRAM_BOT_TOKEN: توكن BotFather.
- INFERENCE_URL: رابط HTTPS لخادمك من النوع https://YOUR_DOMAIN/v1/chat/completions.
- INFERENCE_API_KEY: نفس المفتاح الذي ضبطته لخادم النموذج.
- ALLOWED_USER_IDS: أرقام Telegram المصرح لها، مفصولة بفواصل.

لمعرفة رقمك، يمكنك تعيين ALLOWED_USER_IDS=1 مؤقتاً ثم تشغيل البوت وإرسال /id في محادثة خاصة؛ الرقم في الرد هو رقمك. أوقف البوت، بدّل القيمة لرقمك وأعد التشغيل. /start و/id و/reset متاحة بالمحادثات الخاصة؛ توليد الردود مقصور على الأرقام المصرح بها. لا ترسل أسرارك لأي محادثة ولا تضع .env في GitHub. أمر التشغيل:

```
python bot.py
```

أرسل رسالة خاصة للبوت وجرب /reset. الذاكرة مؤقتة في RAM وتمسح عند إعادة التشغيل، والرسائل ترسل إلى خادم inference، فلا تستخدمه على خادم غير موثوق. هذه الملفات لا تثبت أن BotifyHost أو خادمك يدعم الإعداد أو أن البوت متصل؛ اختبر الاتصال والسجلات بعد النشر.

## الاختبارات

```
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## المصدر والترخيص

المصدر: https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
DeepSeek يذكر MIT للأوزان، المستمدة من Qwen2.5-Math-1.5B برخصة Apache 2.0. النصوص المرفقة LICENSE-DeepSeek.txt وLICENSE-Qwen.txt. ملفات الأوزان معدلة، انظر abliteration_metadata.json للإعدادات.
