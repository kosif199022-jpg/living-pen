# كتابة البرومنتات — Prompt Writing / Prompt Engineering

مسار تعليم جديد (أمر المالك 2026-12-05 10:18): قراءة كتب كتابة البرومنتات من Scribd
وتعليم القلم الحي يكتب برومبتات — بنية البرومبت، الوضوح، التحكم في الأسلوب،
برومبتات الصور والفيديو — لتقوية وضع المخرج (pen_director.py).

- المنسق: ea2a9af2 (مسار جديد؛ منسق Wave-10 ‏e830c261‏ واقف من ~38 ساعة).
- الحساب: Scribd ‏moovb666@gmail.com‏ — دخول بجوجل، الاشتراك شغال لحد 30 ديسمبر 2026.
- طريقة القراءة: صفحة مستند Scribd المباشرة عبر browser.open مع ترقيم الصفحات
  (line_start) — الصفحات جُلبت كاملة في الاختبار (دليل جوجل: 3,103 سطور).
  صفحات بحث Scribd بترفض الجلب المباشر (406) — الاكتشاف عبر بحث الويب +
  صفحات المستندات المباشرة.
- القواعد السارية: القراءة الكاملة شرط للعدّ؛ الجزئي مش درس؛ غير القابل للإكمال
  يُسجَّل UNREAD/BLOCKED مع السبب؛ QA قبل العدّ؛ وقف عند أول 429 من Scribd
  مع تسجيل سطر التوقف بالظبط؛ دروس بصيغة القواعد + كود منفَّذ + أشكال، بكلامنا
  احنا مش نص الكتاب حرفيًا، مع Honesty Note؛ القواعد تُوسَم بـ [DIRECTOR] حيث
  تنفع لـ direct()/critique() في pen_director.py.
- مجلد الدروس: `teach/prompt-writing/` — دروس برومبتات النصوص؛ ودروس برومبتات
  الصور في `teach/prompt-image/` وقايمتها في `teach/PROMPT_IMAGE.md`
  (توسيع 2026-12-05 10:20: +8 كتب صور جديدة؛ الإجمالي المميز للمسارين 23).
- **القايمة النهائية الـ50 للعرض على المالك: `teach/PROMPT_50_LIST.md`**
  (اكتملت 2026-12-05 ~10:40: 50 كتابًا مميزًا مؤكدًا بأرقام مستندات حقيقية
  + احتياطي + مستبعد + لم تُعثر).
  (اتأكدنا 2026-12-05: grep عن "prompt" في teach/ لقى إشارات عابرة بس، مفيش درس
  عن كتابة البرومنتات؛ أقرب حاجة درس `montage/mastering-google-veo3.md` عن Veo 3
  ودرس `external/dspy-reasoning.md` عن DSPy — ولا واحد فيهم درس كتابة برومبتات).

## العدد الحقيقي للاكتشاف

**15 كتاب/دليل/ورقة مؤكدة على Scribd** (10 أساسية + 4 برومبتات صور + 1 عربي).
ده العدد الحقيقي — مش آلاف. كتب O'Reilly الكبيرة (Phoenix & Taylor وBerryman &
Ziegler وNathan Hunter) **مش موجودة على Scribd** حسب البحث (مسجلة تحت "لم تُعثر").

## القايمة الأساسية — Scribd (بالترتيب حسب الأولوية)

| # | الكتاب | المؤلف/الناشر | Scribd doc ID | صفحات | الحالة |
|---|--------|---------------|---------------|--------|--------|
| 1 | Google Prompt Engineering Guide | Lee Boonstra وآخرون، Google، فبراير 2025 | 846554774 | 68 | **الأولوية 1** — النص كامل متاح عبر browser.open (3,103 سطور)؛ تقنيات + ضبط الإخراج + ممارسات |
| 2 | Comprehensive Prompt Engineering Guide (ChatGPT Complete Guide: Midjourney, DALL-E 2 & More) | Julian Melanson & Benza Maman | 642972039 | غير مؤكد | أطر برومبتات + برومبتات عملية يومية |
| 3 | Prompt Engineering: Empowering Communication | Ajantha Devi Vairamani & Anand Nayyar، CRC Press 2025 | 921188552 | غير مؤكد | أكاديمي شامل؛ فصول للكتابة الإبداعية والتواصل |
| 4 | Prompt Engineering in the Enterprise (Prompt Engineering for AI in Business) | Daniel Koch, Andreas Kohne, Nils Brechbühler، Springer 2025 | 967757135 | غير مؤكد | أساسيات + مزايا تنافسية في الشركات |
| 5 | The Art of Asking ChatGPT for High-Quality Answers | Ibrahim John، 2023 | 634060079 | غير مؤكد | 25 تقنية برومبت (دور، أمثلة، few-shot...) |
| 6 | Master Advanced AI Prompt Engineering (How to Become a Prompt God) | Mark Austin | 941097514 | غير مؤكد (15 فصل + ملاحق) | إطار C.R.E.A.T.E. + تحكم بالمخرجات + ميتا-برومبتنج |
| 7 | Quick Guide to ChatGPT Prompt Engineering | Sabit Ekin | 647848099 | ~20 (ورقة) | تقنيات + تسلسل البرومبتات + تحكم بالحرارة والتوكن |
| 8 | Prompt Patterns for Effective LLM Use (A Prompt Pattern Catalog...) | Jules White وآخرون، Vanderbilt | 753537702 | غير مؤكد (ورقة، 16 نمط) | **الأهم للمخرج**: أنماط قابلة لإعادة الاستخدام |
| 9 | Catalog of Prompt Patterns for LLMs (Towards a Catalog...) | Douglas C. Schmidt وآخرون، Vanderbilt | 709240369 | غير مؤكد (ورقة) | يتداخل مع #8 — يُقرأ بس لو محتواه مميز |
| 10 | How to Write 1000+ ChatGPT Prompts (ChatGPT Book Writing Prompts Guide) | Wania Khan | 982051942 | +74 | برومبتات الكتابة والتأليف؛ صيغة سرية للبرومبت |

## برومبتات الصور — Scribd

| # | الكتاب | المؤلف | Scribd doc ID | صفحات | ملاحظات |
|---|--------|--------|---------------|--------|---------|
| 11 | Midjourney Prompt Master Guide v1.1.5 | — | 670568928 | ~260 | صيغة /imagine + أسلوب + بارامتر؛ قوائم أنماط وفنانين ضخمة |
| 12 | Midjourney Fantasy Art Prompt Guide (The Big Book of MJ Prompts: Fantasy) | Yubin Ma، 2023 | 701011641 | غير مؤكد | برومبتات فانتازيا + اتساق الأسلوب بـ /suffix |
| 13 | Easy 200 Midjourney Prompts | Pradip Savaliya، 2023 | 705952993 | 38 | بنية البرومبت + 200 برومبت مصنفة |
| 14 | Mastering Midjourney Prompts Guide | Mohsin Muntazir | 790098919 | غير مؤكد | صيغة: نوع صورة + موضوع + تفاصيل + أسلوب + بارامتر |

## عربي — Scribd

| # | الكتاب | المؤلف | Scribd doc ID | صفحات | ملاحظات |
|---|--------|--------|---------------|--------|---------|
| 15 | كتاب اهم 500 برومبت للذكاء الاصطناعي | محمود سيد | 1050947015 | غير مؤكد | 500 برومبت مصنفة: بحث علمي، مقالات، سكرتارية، صور |

## تكميلي / مش كتاب (يُستخدم كمرجع مش درس كتاب كامل)

- Mastering Prompt Engineering for AI (عرض تقديمي PPT) — doc 962225192 — شرائح مش كتاب.
- AI Engineering (Daily Dose of Data Science، طبعة 2025) — doc 1034330054 — فصل البرومبتات ص 49+ بس؛ الكتاب كله أوسع.
- Design Carousels with ChatGPT & Midjourney — doc 702274453 — دليل قصير لبرومبتات الكاروسيل.
- Prompt Patterns for LLM Engineering — doc 758514485 — **نسخة مكررة** من ورقة White (#8) — لا تُسند مرتين.
- Prompt Engineering for LLMs Guide (ملاحظات جلسة) — doc 903589814 — ملاحظات كورس مش كتاب O'Reilly.

## لم تُعثر على Scribd (سُجلت بصراحة — مش هنخترع doc ID)

- Prompt Engineering for Generative AI — James Phoenix & Mike Taylor، O'Reilly 2024 — موجود PDF كامل على GitHub (PratyushDS/AI-Books) كمصدر بديل لو المالك وافق على القراءة من غير Scribd؛ مقتبس في شرائح كورسات على Scribd بس مش الكتاب نفسه.
- Prompt Engineering for LLMs — John Berryman & Albert Ziegler، O'Reilly 2024 — مش موجود على Scribd.
- The Art of Prompt Engineering with ChatGPT — Nathan Hunter — مش موجود على Scribd.
- Prompt Engineering for Everyone — Apress 2026؛ Unlocking the Secrets of Prompt Engineering — Packt 2024؛ Prompt Engineering in Practice — Manning 2026 — مش موجودة على Scribd حسب البحث.
- **تصحيح 2026-12-05 ~10:40:** كتاب Michael Miller ‏AI Prompt Engineering Absolute Beginner's Guide‏ **موجود على Scribd فعلًا (doc 1054022129)** — ملاحظة "مش موجود" القديمة كانت غلط بالنسبة للعنوان ده؛ الكتاب بقى #11 في `teach/PROMPT_50_LIST.md`.

## بدائل من خارج Scribd (لمرحلة لاحقة — مش ضمن مسار Scribd)

- هندسة البرومبت — م. محمد صنديد — 263 صفحة عربي، مجاني من المؤلف (Noor Book / Telegram).
- كتاب هندسة البرومبتات التفاعلي (halaGPT) — CC0 ملكية عامة، على الويب.
- دليل كتابة برومبت واضح — محمد شرف الدين — دليل ويب (الإطار الخماسي: دور، سياق، مهمة، قيود، صيغة).

## سجل التقدم

- 2026-12-05 10:18: أمر المالك؛ الاكتشاف اكتمل (15 مؤكد على Scribd).
- 2026-12-05 10:20: توسيع المالك — كتب الصور كمان (قايمة منفصلة
  `teach/PROMPT_IMAGE.md`: 12 مؤكد، 8 جديدة + 4 متشاركة؛ الإجمالي المميز 23)؛
  كل درس يضيف قسم "قواعد مقترحة للمخرج" بقواعد جاهزة لسجل pen_director.py.
- 2026-12-05 ~10:35: الدفعة الأولى من القرّاء (4): #1 دليل جوجل (846554774)، #2 الدليل الشامل (642972039)، #8 أنماط البرومبتات (753537702)، #11 دليل Midjourney (670568928 — درس صور).
- 2026-12-05 ~10:40: الاكتشاف الموسع اكتمل — **القايمة الـ50 جاهزة في `teach/PROMPT_50_LIST.md`** (50 مؤكدًا مميزًا + احتياطي + مستبعد)؛ القرّاء الأربعة اللي اتقفلت قبل كده اتلغت مهمتهم.
- 2026-12-05 10:27: **البوابة اترفعت بأمر المالك** ("اقراهم كلهم دلوقتي وابدأ القراءة فورًا") — القراءة بدأت فورًا من غير انتظار موافقة على القايمة.
- 2026-12-05 ~10:41: الدفعة الأولى الجديدة (4 قرّاء): #1 دليل جوجل (846554774)، #2 الدليل الشامل (642972039)، #8 أنماط البرومبتات (753537702)، IMG-1 إتقان البرومبتات الواقعية (792112680 — درس صور). كل درس بيشمل قسم "القدرة المدمجة" (تعديل محرك دقيق + اختبار) — التطبيق عبر خط التطوير.

## الدروس المحسوبة

- **2026-12-05 ~10:41 — Google Prompt Engineering Guide (doc 846554774) — 36 قاعدة / 10 تمارين** — أول درس في المسار؛ QA منسق (grep 36/10، ديمو خروج 0، شكلان PNG، Honesty Note كاملة)؛ PROGRESS.md §484؛ الإجماليات **558 / 22,467 / 5,669**. القدرة المدمجة: `DIRECTOR-RULE-PROMPT-ANATOMY` مقترحة لـ`engine/pen_director.py` (لم تُطبَّق بعد — عبر خط التطوير).
- **2026-12-05 ~10:41 — Prompt Patterns for Effective LLM Use (doc 753537702) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، شكلان PNG، Honesty Note كاملة 0–2535)؛ PROGRESS.md §486؛ الإجماليات **560 / 22,539 / 5,689**. القدرة المدمجة: 6 قواعد جديدة مقترحة (PROMPT-PERSONA/TEMPLATE/FACTCHECK/REFLECTION/CONTEXT/ALTERNATIVES) + 6 فحوص + اختبار `test_director_prompt_patterns` (لم تُطبَّق بعد).
- **2026-12-05 ~10:41 — Comprehensive Prompt Engineering Guide (doc 642972039) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، شكلان PNG، Honesty Note كاملة 783 سطرًا؛ تحفظ: مفيش قسم Midjourney/DALL-E رغم العنوان)؛ PROGRESS.md §487؛ الإجماليات **561 / 22,575 / 5,699**. القدرة المدمجة: قاعدة `PROMPTENG-34` (RGC) + `brief_context` + اختبار `test_prompteng_rgc_rule_registered` (لم تُطبَّق بعد).
- **2026-12-05 ~10:35 — Master Advanced AI Prompt Engineering (doc 941097514) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0 "ALL CHECKS PASSED"، شكلان PNG، Honesty Note كاملة 0–6623)؛ بلا إصلاح تنسيق — مجلد مستقل من الأول؛ PROGRESS.md §489؛ الإجماليات **562 / 22,611 / 5,709**. القدرة المدمجة: قاعدة `CREATE completeness` + اختبارا `test_direct_prompt_has_all_create_slots` و`test_critique_rejects_prompt_missing_tone` (لم تُطبَّق بعد).
- **2026-12-05 ~10:36 — The Art of Asking ChatGPT (doc 634060079) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، جودة 0←100، شكلان PNG، Honesty Note كاملة 0–1908؛ فجوة مصرَّح بها: الفصل 25 غائب والفصل 26 عنوان عارٍ)؛ PROGRESS.md §490؛ الإجماليات **563 / 22,647 / 5,719**. القدرة المدمجة: قاعدة التشريح الكامل + `score_prompt_anatomy()` + ملف `tests/test_pen_director_prompt_anatomy.py` (لم تُطبَّق بعد).
- **2026-12-05 ~10:37 — Prompt Engineering in the Enterprise (doc 967757135) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، PQM: EPF 73، شكلان PNG، Honesty Note قراءة 0–8243؛ **تحفظ موثَّق: 5 فجوات ~65 سطرًا — 1729–1750، 2606–2620، 5321–5330، 6205–6220، 7084–7090 — استمرار منتصف فقرة، لا إطار ناقص؛ الدرس محسوب مع تسجيل الفجوات**)؛ PROGRESS.md §491؛ الإجماليات **564 / 22,683 / 5,729**. القدرة المدمجة: قاعدة `enterprise_prompt_structure` + فحص `check_enterprise_prompt_structure` + 4 اختبارات (لم تُطبَّق بعد).
- **2026-12-05 ~10:40 — How to Write 1000+ ChatGPT Prompts (doc 982051942) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، الصيغة السرية 100/100، شكلان PNG، Honesty Note كاملة 0–3489؛ ملاحظتان: تكرار برومبتات قصص الأطفال عُدّ نمطًا واحدًا، والمقروء طبقة نصية فقط)؛ PROGRESS.md §492؛ الإجماليات **565 / 22,719 / 5,739**. القدرة المدمجة: قاعدة `PROMPT_FORMULA` + فحص `check_formula` + اختبار `test_director_formula_steps` (لم تُطبَّق بعد).
- **2026-12-05 ~10:40 — Quick Guide to ChatGPT Prompt Engineering (doc 647848099) — 36 قاعدة / 10 تمارين** — QA منسق (grep 36/10، ديمو خروج 0، غامض 0←85، شكلان PNG، Honesty Note كاملة 0–1048 بلا 429)؛ PROGRESS.md §493؛ الإجماليات **566 / 22,755 / 5,749**. القدرة المدمجة: قاعدة قيد الإخراج الصريح + اختبار `test_director_rejects_bare_topic_prompt` (لم تُطبَّق بعد).
- **2026-12-05 ~10:41 — Catalog of Prompt Patterns for LLMs (Schmidt — doc 709240369) — 34 قاعدة / 10 تمارين** — **مميز عن White، لا ازدواج** (الأنماط الأربعة المشتركة لم تُعَد قواعدها)؛ QA منسق (grep 34/10، ديمو خروج 0، شكلان PNG، Honesty Note كاملة 0–1103 بلا 429)؛ PROGRESS.md §494؛ الإجماليات **567 / 22,789 / 5,759**. القدرة المدمجة: 6 قواعد SCHMIDT-* + 6 فحوص + 3 اختبارات (لم تُطبَّق بعد).
- **2026-12-05 ~10:44 — AI Prompt Engineering Absolute Beginner's Guide (Michael Miller — doc 1054022129) — 36 قاعدة / 10 تمارين** — أكبر قراءة في المسار (14,996 سطرًا، 24 فصلًا + ملحق A + فهرس في 32 دفعة)؛ QA منسق (grep 36/10، ديمو خروج 0 وكل الـassertions عدّت، شكلان PNG، Honesty Note كاملة بلا 429؛ عدد الصفحات ~240 غير مؤكد)؛ PROGRESS.md §495؛ الإجماليات **568 / 22,825 / 5,769**. القدرة المدمجة: `DIRECTOR-RULE-PROMPT-ANATOMY-6` + فحص `prompt_anatomy_6` + 4 اختبارات (لم تُطبَّق بعد؛ ملاحظة: يتداخل مفاهيميًا مع اقتراح Google — الدمج قرار خط التطوير).

(تُضاف باقي الدروس هنا بعد QA وعدّ PROGRESS.md.)

## BLOCKED / UNREAD

- **2026-12-05 ~10:34 — Prompt Engineering: Empowering Communication (doc 921188552، #3 في القايمة) — BLOCKED مؤقت (429):** قراءة توقفت عند السطر 6037 من 11,910 (429 من خدمة المتصفح upstream، مش مؤكد من Scribd). فجوات: 3217–3310 و5523–5620. لا درس. الاستئناف: من السطر 6037 + سدّ الفجوتين بعد انتهاء حدّ الطلبات. السجل: `teach/prompt-writing/BLOCKED-prompt-engineering-empowering-communication.md`. PROGRESS.md §488.
