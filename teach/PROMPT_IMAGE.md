# برومبتات الصور — Image Prompt Writing

قسم الصور من مسار كتابة البرومنتات (توسيع المالك 2026-12-05 10:20):
كتب برومبتات توليد الصور، والتوجيه البصري للصور، وتكوين الصورة والإضاءة
والأسلوب من منظور البرومبت — إزاي توصف صورة بالكلام عشان تطلع زي ما أنت عايز.

- نفس قواعد مسار البرومنتات: اكتشاف أولًا، قراءة كاملة شرط للعدّ، QA قبل العدّ،
  وقف عند أول 429، لا تضخيم، لا تكرار.
- مجلد الدروس: `teach/prompt-image/` — دروس برومبتات الصور.
- كل درس يضيف قسم "قواعد مقترحة للمخرج" بقواعد جاهزة لسجل pen_director.py
  (direct/critique) أو لخط الأفلام والصور — التعديل على المحرك نفسه يتم عبر
  خط التطوير (اختبارات لازم تعدّي قبل الدمج).
- القايمة الأم: `teach/PROMPT_WRITING.md` (مسار كتابة البرومنتات — 15 مؤكد).
- **القايمة النهائية الـ50: `teach/PROMPT_50_LIST.md`** (اكتملت 2026-12-05 ~10:40).

## العدد الحقيقي للاكتشاف — الصور

## العدد الحقيقي للاكتشاف — الصور

**12 كتاب/دليل مؤكد على Scribd في قسم الصور**: 4 منهم متشاركة مع قايمة
البرومنتات (#11–14 في PROMPT_WRITING.md: أدلة Midjourney) + **8 جديدة هنا**.
إجمالي المسارين معًا: **23 عنصرًا مميزًا مؤكدًا على Scribd**
(15 برومبتات + 8 صور إضافية).

## كتب الصور — Scribd (بالترتيب حسب الأولوية)

| # | الكتاب | المؤلف/الناشر | Scribd doc ID | صفحات | ملاحظات |
|---|--------|---------------|---------------|--------|---------|
| IMG-1 | Mastering Photorealistic Prompts | — (Stable Diffusion) | 792112680 | ~179 | **الأولوية 1 للصور**: بنية البرومبت + موضوع + وضعيات + تأطير + إضاءة (ص 51) + زوايا كاميرا (73) + عدسات + أفلام + 133 كلمة مفتاحية للواقعية |
| IMG-2 | DALL-E 3 Full Playbook | Tianyu Xu، مارس 2024 | 718531420 | غير مؤكد | زاوية/لقطة + أسلوب + وقت اليوم + فيلم + عصر + ماركة كاميرا؛ حركات فنية؛ وسائط فنية؛ سرد بصري |
| IMG-3 | DALL-E 3 Prompt Writing Guide | — | 701697938 | غير مؤكد | تصنيف البرومبت: اسم/صفة/علاقة/فعل/أسلوب/اتجاه/حيوية/جودة |
| IMG-4 | Stable Diffusion Prompting Guide | — | 797177531 | غير مؤكد | تشريح البرومبت الجيد: موضوع/وسيط/أسلوب/دقة/تفاصيل؛ برومبتات سلبية |
| IMG-5 | Stable Diffusion Prompt Generator Guide (Stable Diffusion + GPT-4) | — | 654701863 | غير مؤكد | قالب مولّد برومبتات: موضوع + نوع صورة + أساليب + إلهامات + كاميرا + لقطة + رندر |
| IMG-6 | Mastering AI Image Prompts Guide (How to Write Better AI Image Prompts، LetsEnhance 2024) | — | 805445987 | غير مؤكد | موضوع/بيئة/إضاءة/ألوان/مزاج/تكوين؛ أوزان التوكن؛ طول البرومبت؛ Midjourney وSD وDALL-E وFlux |
| IMG-7 | ChatGPT Prompting Guide for Illustrations | Diya Bajaj | 704509609 | غير مؤكد (دليل قصير) | Adobe Firefly: زاوية كاميرا، إضاءة، مزاج، عناصر، شخصيات، بيئة، لغة جسد — ابدأ قصير وكبّر تدريجيًا |
| IMG-8 | 2023 Midjourney Abstract Prompts | Tatiana Tsiguleva | 732324432 | غير مؤكد (مجموعة) | مجموعة برومبتات تجريدية — مرجع بالأمثلة مش كتاب تعليمي؛ أولوية منخفضة |

## متشاركة مع قايمة البرومنتات (تُقرأ مرة واحدة بس — لا ازدواج)

| # | الكتاب | Scribd doc ID | صفحات |
|---|--------|---------------|--------|
| #11 | Midjourney Prompt Master Guide v1.1.5 | 670568928 | ~260 — صيغة /imagine + أسلوب + بارامتر؛ إضاءة (ص 27)؛ عدسات؛ أنماط فنانين |
| #12 | Midjourney Fantasy Art Prompt Guide | 701011641 | غير مؤكد |
| #13 | Easy 200 Midjourney Prompts | 705952993 | 38 |
| #14 | Mastering Midjourney Prompts Guide | 790098919 | غير مؤكد — صيغة: نوع صورة + موضوع + تفاصيل + أسلوب + بارامتر |

## تكميلي / عينة بس (مش كتاب كامل — لا يُسند كدرس كتاب)

- 101 NanoBanana Pro HotTips Sample — doc 988940886 — **عينة 35 صفحة بس** من كتاب Nano Banana Pro (بنية برومبت من 6 عناصر + إعادة تنسيق + شخصيات). العينة لا تُحتسب درس كتاب.
- AI Art Cookbook: Prompts for Creativity — doc 669636234 — **مقدمة 17 صفحة بس** من كتاب الـ1,500 برومبت. المقدمة لا تُحتسب درس كتاب.
- خيوط لم تُتحقق بعد (ظهرت في "You might also like" من غير doc ID): Midjourney AI Image Creation Guide؛ Master Midjourney AI Art in 3 Steps؛ AI Double Exposure Image Prompts — **لم تُعثر على Scribd** (بحث 2026-12-05 ~10:40). Julie Pallant — Creating Images Using AI (Midjourney 2025) — **مش على Scribd** (ناشر/Perlego بس). Generative AI Prompts for Image Creation — **اتحقق: موجودة فعلًا (#33 في القايمة الـ50، doc 723880218)**.

## كتب صور إضافية مؤكدة (من الاكتشاف الموسع — في القايمة الـ50)

| الكتاب | Scribd doc ID | صفحات | ملاحظات |
|--------|---------------|--------|---------|
| Mastering Midjourney Prompt Crafting | 846898410 | غير مؤكد | تفكيك البرومبت (موضوع/وسيط/بيئة/إضاءة/لون/مزاج/تكوين) |
| Midjourney v6 SREF Codes Collection (Tsiguleva) | 806973708 | 158 | مئات أكواد --sref بأمثلة مصورة |
| Faces of Midjourney SREF Pack 01 | 1042211502 | غير مؤكد | 20 كود SREF لبورتريه تحريري + شرح SREF/--sw |
| Midjourney Style Reference Feature Guide (Carly AI) | 724309207 | غير مؤكد | شرح ميزة --sref والصياغة |
| Generative AI Prompts for Image Creation (uNIQORNIO) | 723880218 | غير مؤكد | صيغة من تحليل 730+ برومبت |
| Midjourney V5 Parameter Guide | 704090037 | +46 | بارامترات Midjourney |
| Leonardo AI Prompt Engineering Guide | 752012299 | 75 | هندسة برومبتات Leonardo |
| Prompt Generator for Leonardo AI | 729630363 | غير مؤكد | مولّد برومبتات Leonardo |
| Leonardo AI Prompt Examples Guide | 692687504 | 16 | دليل أمثلة قصير — أولوية منخفضة |
| Knight & Dragon Guide (برومبتات فيديو) | 1093895125 | غير مؤكد | مباشر لخط الأفلام |
| 5-Step Checklist: UGC Ads | 1060835129 | غير مؤكد (قصير) | برومبتات إعلانات واقعية |
| MASTER PROMPT TEMPLATE — Faceless Fitness Video | 997515016 | غير مؤكد | قالب برومبت فيديو بلا وجه |

## سجل التقدم — الصور

- 2026-12-05 ~10:30: الاكتشاف اكتمل (12 مؤكد، 8 جديدة + 4 متشاركة).
- 2026-12-05 ~10:35: الدفعة الأولى تشمل قارئ صور واحد: #11 دليل Midjourney (670568928).
- 2026-12-05 ~10:40: الاكتشاف الموسع اكتمل — **القايمة الـ50 جاهزة في `teach/PROMPT_50_LIST.md`**؛ الخيوط غير المتحققة اتحسمت (فوق).
- 2026-12-05 10:27: **البوابة اترفعت بأمر المالك** — القراءة بدأت فورًا.
- 2026-12-05 ~10:41: قارئ الصور الأول: IMG-1 إتقان البرومبتات الواقعية (792112680، ~179 ص).

## الدروس المحسوبة — الصور

- **2026-12-05 ~10:41 — Mastering Photorealistic Prompts (doc 792112680) — 36 قاعدة / 10 تمارين** — أول درس صور في المسار؛ QA منسق (grep 36/10، ديمو خروج 0، شكلان PNG، Honesty Note كاملة)؛ PROGRESS.md §485؛ الإجماليات **559 / 22,503 / 5,679**. القدرة المدمجة: `photoreal_prompt_slots` مقترحة لـ`engine/pen_director.py` (لم تُطبَّق بعد — عبر خط التطوير). ملاحظة تنسيق: demo.py والشكلان في مجلد الدرس `mastering-photorealistic-prompts/` — ده النمط المعتمد لدروس الصور الجاية.

- **2026-12-05 ~11:04 — Midjourney Fantasy Art Prompt Guide (Yubin Ma — doc 701011641) — 36 قاعدة / 10 تمارين** — QA منسق: grep 36/10، ديمو خروج 0 وكل الفحوصات الـ15 مرّت ("0 failures; ALL CHECKS PASSED")، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–1317 بلا 429 (ص 2–94؛ الصور المثال لم تُقرأ بصريًا؛ النص متداخل ومكرر). القدرة المدمجة المقترحة: قاعدة `fantasy_prompt_world` + اختبار `test_fantasy_prompt_world_complete_and_consistent` (8 تحققات) — لم تُطبَّق بعد. PROGRESS.md §508؛ الإجماليات الجديدة **580 / 23,255 / 5,889**.

- **2026-12-05 ~11:06 — Easy 200 Midjourney Prompts (Pradip Savaliya — doc 705952993) — 36 قاعدة / 10 تمارين** — QA منسق: grep 36/10، ديمو خروج 0 وكل الفحوصات مرّت ("0 failure(s). Built 5 example prompts, 12 categories, 200 prompts counted")، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–1226 بلا 429 (ص 1–38؛ الصور المصاحبة لم تُقرأ بصريًا؛ رمزا QR في ص 4 و38 لم يُقرأا). تحفظ منهجي موثَّق: مجموعة برومبتات والدرس يستخلص القواعد العامة؛ عدد 200 من فهرس الكتاب (20×8 + 10×4). القدرة المدمجة المقترحة: قاعدة `midjourney_four_slot_structure` + اختبار `test_midjourney_four_slot_structure` (6 تحققات) — لم تُطبَّق بعد. PROGRESS.md §509؛ الإجماليات الجديدة **581 / 23,291 / 5,899**.

- **2026-12-05 ~11:06 — Mastering Midjourney Prompts Guide (Mohsin Muntazir — doc 790098919) — 36 قاعدة / 10 تمارين** — QA منسق: grep 36/10، ديمو خروج 0 ("All checks passed: 3 prompts built, 10 bad parameter values rejected, formula round-trip verified, 2 figures written")، شكلان PNG صالحان (أُعيد توليدهما بواسطة الديمو)، Honesty Note قراءة كاملة 0–294 بلا 429. تحفظات موثَّقة: دليل موجز قصير بطبيعته؛ عدد صفحات الكتاب الأصلي غير مؤكد؛ رابط "Source: [Link]" لم يُتبَّع. القدرة المدمجة المقترحة: قاعدة `midjourney_prompt_formula` + اختبار `test_midjourney_prompt_formula_complete_and_ranged` (7 تحققات) — لم تُطبَّق بعد. PROGRESS.md §510؛ الإجماليات الجديدة **582 / 23,327 / 5,909**.

- **2026-12-05 ~11:07 — Midjourney Prompt Master Guide v1.1.5 (Daniel Farjoun — doc 670568928) — 36 قاعدة / 10 تمارين** — QA منسق: grep 36/10، ديمو خروج 0 ("All checks passed: 3 prompts built, parameter validation + permutation count verified, 2 figures written")، شكلان PNG صالحان (أُعيد توليدهما بواسطة الديمو)، Honesty Note قراءة كاملة 0–4305 بلا 429. تحفظات موثَّقة: الصور المثال لم تُقرأ بصريًا؛ الكتاب من عصر Midjourney v4 (فبراير–أبريل 2023) وحدود الإصدارات فيه قديمة ويجب التحقق منها ضد الإصدار الحالي. القدرة المدمجة المقترحة: قاعدة `midjourney_three_parts` + اختبار `test_midjourney_three_parts_complete_and_version_valid` (7 تحققات) — لم تُطبَّق بعد. PROGRESS.md §511؛ الإجماليات الجديدة **583 / 23,363 / 5,919**.

- **2026-12-05 ~11:13 — Midjourney V5 Parameter Guide (DIGITAL ALLURE — doc 704090037) — 36 قاعدة / 10 تمارين** — QA بنفسي: grep 36/10، ديمو أُعيد تشغيله بنفسي خروج 0 (24/24 فحصًا "ALL CHECKS PASSED")، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–5061 في 10 دفعات بلا 429. تحفظات موثَّقة: عدد الصفحات غير مؤكد (Scribd +46، الترقيم الداخلي يصل ص 72)؛ تناقض افتراضي `--iw` (0.5 في §1 مقابل 1.0 في §6)؛ رموز بارامترات مشوّهة بـOCR في §11 لم تُنسخ حرفيًا؛ أعداد جداول §12 تقريبية؛ صور الأمثلة لم تُعرض بصريًا؛ الكتاب من عصر v5 (2023). القدرة المدمجة المقترحة: قاعدة `mj_v5_params` + اختبار `test_mj_v5_params_complete_and_in_range` (6 تحققات) — لم تُطبَّق بعد. PROGRESS.md §512؛ الإجماليات الجديدة **584 / 23,399 / 5,929**.

- **2026-12-05 ~11:13 — 2023 Midjourney Abstract Prompts (Tatiana Tsiguleva — doc 732324432) — 36 قاعدة / 10 تمارين** — QA بنفسي: grep 36/10، ديمو أُعيد تشغيله بنفسي خروج 0 ("All checks passed: 3 prompts built...")، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–76 بلا 429. تحفظات موثَّقة: مجموعة قصيرة بلا فصول (8 أمثلة مرقّمة 2–9)؛ الصور المثال لم تُقرأ بصريًا؛ المثال 1 صورة غلاف بلا نص؛ عدد الصفحات غير مؤكد؛ رمزا `--style` منقولان كما ظهرا بلا تحقق بتوليد فعلي؛ أخطاء إملائية في الكتاب صُحّحت في القواعد. القدرة المدمجة المقترحة: قاعدة `abstract_prompt_slots` + اختبار `test_abstract_prompt_slots_complete_and_consistent` (6 تحققات) — لم تُطبَّق بعد. PROGRESS.md §513؛ الإجماليات الجديدة **585 / 23,435 / 5,939**.

- **2026-12-05 ~11:13 — Midjourney v6 SREF Codes Collection (Tatiana Tsiguleva — doc 806973708، 158 صفحة) — 36 قاعدة / 10 تمارين** — QA بنفسي: grep 36/10، ديمو أُعيد تشغيله بنفسي خروج 0 ("ALL CHECKS PASSED"، 8 مجموعات تأكيد)، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–1817 في 4 دفعات بلا 429. تحفظات موثَّقة: كتالوج بلا فصول نثرية؛ قائمة الأكواد الكاملة (~140) لم تُنسخ قصدًا — 3 أكواد فقط كأمثلة؛ الصور المثال لم تُقرأ بصريًا؛ نص بعض الصفحات متقطع ولم يُستخدم كأساس لقاعدة؛ عدد الأكواد تقدير (الفهرس يسرد 70). القدرة المدمجة المقترحة: قاعدة `sref_style_lock` + اختبار `test_director_sref_style_lock_complete` (7 تحققات) — لم تُطبَّق بعد. PROGRESS.md §514؛ الإجماليات الجديدة **586 / 23,471 / 5,949**.

- **2026-12-05 ~11:13 — Mastering Midjourney Prompt Crafting (doc 846898410) — 36 قاعدة / 10 تمارين** — QA بنفسي: grep 36/10، ديمو أُعيد تشغيله بنفسي خروج 0 ("All checks passed: 3 prompts built...")، شكلان PNG صالحان، Honesty Note قراءة كاملة 0–477 في دفعتين بلا 429. تحفظات موثَّقة: لا اسم مؤلف ولا عدد صفحات مؤكد؛ مثال المشهد السينمائي مقطوع منتصف الجملة في نص Scribd نفسه — لم تُبنَ عليه أي قاعدة؛ الصور المثال لم تُفحص بصريًا؛ خلط أولي في البحث مع كتاب آخر (Shamaeva/Apress) لم يُستخدم منه شيء. القدرة المدمجة المقترحة: قاعدة `midjourney_craft_11` + اختبار `test_midjourney_craft_11_complete_and_guarded` (6 تحققات) — لم تُطبَّق بعد؛ تداخل موثَّق مع Google وMiller والتوحيد قرار خط التطوير. PROGRESS.md §515؛ الإجماليات الجديدة **587 / 23,507 / 5,959**.

(تُضاف باقي الدروس هنا بعد QA وعدّ PROGRESS.md.)

## BLOCKED / UNREAD — الصور

(تُضاف هنا مع السبب — ولا كتاب محظور لحد دلوقتي.)
