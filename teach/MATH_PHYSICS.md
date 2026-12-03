# 100 كتاب رياضيات وفيزياء — قائمة اكتشاف سكريبد (مسار الرياضيات والفيزياء)

**الهدف:** 100 كتاب رياضيات وفيزياء على Scribd.
**القاعدة الدائمة:** القراءة الكاملة شرط كل درس — لا دروس جزئية؛ والكتاب غير المُكمَل يُبلَّغ UNREAD/BLOCKED.
**شكل الدرس:** قواعد + معرفة (تعريفات دقيقة، نظريات/قوانين بشروطها، اشتقاقات خطوة خطوة) + كود منفَّذ (صيغ كحسابات Python/NumPy موثّقة، محاكاة، براهين بالحساب) + تمارين. كل مثال كود يجب أن يُنفَّذ وينجح.

## القائمة (تُدمج هنا من تقارير الكشّافين)

### الكشّاف 1 — رياضيات بحتة (2026-12-02، التقرير الكامل: `scribd/MATH_SCOUT1.md`)

**الخلاصة:** 25 بحثًا عن عناوين؛ 29 كتابًا كاملًا READABLE (منها 4 موثَّقة بالفتح، و25 موثَّقة من نص الفهرس)؛ 9 قابلًا للقراءة لكنها جزئية/مرافقة/حلول؛ 18 عنوانًا غير موجود في البحث العام (يحتاج بحثًا داخليًا في Scribd — الاستعلامات في §15 من PROGRESS.md)؛ عنوان واحد لم يُبحث (Gleason).

| # | الكتاب | المؤلف | رابط Scribd | الحالة | ملاحظات |
|---|---|---|---|---|---|
| 1 | Elementary Number Theory, 7th ed. | David M. Burton | https://www.scribd.com/document/551884841/Elementary-Number-Theory-7th-Edition | **DONE 2026-12-02 (W7-08)** | قُرئ كاملًا (38,608 سطور: 0–7269 سابقًا + 7269–38608 في 66 نافذة، بلا 429)؛ درس `teach/math-physics/burton-elementary-number-theory.md` — 36 قاعدة / 10 تمارين، ديمو `burton_number_theory_demo.py` exit 0 (104 تحققًا)، شكل `burton_fig_pnt.png` (مبرهنة الأعداد الأولية) |
| 2 | Linear Algebra Done Right, 2nd ed. | Sheldon Axler | https://www.scribd.com/doc/315519191/Sheldon-Axler-Linear-Algebra-Done-Right-Second-Edition | **DONE 2026-12-02 (موجة 6، W6-25)** | نص نظيف — قُرئ كاملًا (19,141 سطرًا: 0–2588 سابقًا + 2588–19141 في 31 نافذة، بلا 429)؛ درس `teach/math-physics/axler-linear-algebra-done-right.md` — 30 قاعدة / 10 تمارين، ديمو exit 0 (NumPy/SciPy)، لوحتان؛ لا أخطاء في الكتاب المطبوع — طبقة نص Scribd تسقط إشارات السالب منهجيًا (موثَّق) |
| 3 | Calculus, 8th ed. | James Stewart | https://www.scribd.com/document/1061937401/Calculus-8th-Edition-by-James-Stewart-newest-edition-2026 | **DONE 2026-12-02 (W7-13) عبر البديل المعتمَد: Calculus: Early Transcendentals, 8th ed., ISBN 9781285741550** — المصدر الأصلي على Scribd (1061937401) فاسد (موثّق في `teach/math/calculus-stewart-BLOCKED.md` §W7-04)؛ وقرار المالك 2026-12-02 قبِل طبعة ET بديلًا. قُرئت طبعة ET كاملة من PDF موثّق (docero.net، 1,397 صفحة، 105,665 سطر نص مستخرج، تحقّق من متن الفصول 1–17 والملاحق A–I والفهرس)؛ درس `teach/math-physics/stewart-calculus-early-transcendentals.md` — 42 قاعدة / 10 تمارين، ديمو `stewart_calculus_et_demo.py` exit 0 (73 تحققًا)، لوحتان؛ سجل التحقق `stewart-reading-log.md` | طبعة ET تعيد ترتيب المادة (الأسية/اللوغاريتمية في الفصلين 1 و3؛ الإجابات في الملحق I) — الدرس يعلّمها كما قُرئت؛ قوائم التمارين لم تُحلّ واحدًا واحدًا (موثّق في ملاحظة الأمانة) |
| 4 | Calculus on Manifolds | Michael Spivak | https://www.scribd.com/document/399256456/M-Spivak-Calculus-on-manifolds-pdf | READABLE (موثَّق بالفتح) | 10,736 سطور، ضجيج OCR في الصيغ — تحقَّق من الصور |
| 5 | Mathematical Analysis, 2nd ed. | Tom M. Apostol | https://www.scribd.com/doc/52289490/Apostol-Tom-M-Mathematical-Analysis | READABLE (من الفهرس) | ~2,500+ سطر (مقتطف) |
| 6 | Abstract Algebra: Theory and Applications | Thomas W. Judson | https://www.scribd.com/document/290766602/abstract-algebra-theory-and-practice | **COUNTED (W10-106, QA96 CONDITIONAL PASS, FIX-1 fixed 5 defects, PROGRESS §304)** | Lesson 40/10 verified on disk (demo exit 0, 50 checks; 2 figs = math-track norm). Scribd L0–30360 complete, no 429; matrix-table garbling disclosed. |
| 7 | Elements of Number Theory | John Stillwell | https://www.scribd.com/document/269429239/Stillwell-Elements-of-Number-Theory | **BLOCKED 2026-12-03 (موجة 10، W10-107) — نص مقطوع: السطور 0–5066 تنتهي منتصف جملة في §5.5 (~ص. 84 من 262)؛ بقية 5.5 والأقسام 5.6–5.9 والفصول 6–12 والببليوغرافيا والفهرس غائبة (~178 صفحة). لا 429. لا درس — سجل القراءة math-physics/stillwell-reading-log.md؛ الكشّاف الثاني 2026-12-03: لا مصدر كامل — archive.org بلا نسخة (العنصر الوحيد dark/noview)، Scribd نسخة واحدة مقطوعة، Springer $17.99 مدفوع، Google Books معاينة 44 صفحة؛ يبقى محظورًا حتى يزوّد المالك نسخة أو يُؤذن بالشراء — تقرير math-physics/stillwell-scout-report.md** | نص نظيف لكنه مقطوع |
| 8 | Differential Geometry of Curves and Surfaces | Manfredo P. do Carmo | https://www.scribd.com/doc/264682818/Differential-Geometry-of-Curves-and-Surfaces-M-P-Do-Carmo | **BLOCKED 2026-12-02 (موجة 8، W8-08) — نسخة مبتورة: النص المقدَّم 5,048 سطرًا ينتهي منتصف جملة منتصف برهان §2-7 (ص ~111 من 503)؛ الفصول 3–5 والببليوغرافيا والفهرس غائبة (Gauss-Bonnet وHilbert لا يظهران إلا في الفهرس). لا درس — لا تُسند نفس الوثيقة مجددًا؛ البديل يحتاج تحقق نهاية الكتاب أولًا** | ضجيج OCR في الصيغ |
| 9 | Complex Analysis, 2nd ed. | Lars V. Ahlfors | https://www.scribd.com/document/424984337/Complex-Analysis-2nd-Ed-L-Alhfors | READABLE (من الفهرس) | ضجيج OCR في الصيغ |
| 10 | Algebra with Galois Theory | Emil Artin | https://www.scribd.com/document/467445440/Courant-Lecture-Notes-Emil-Artin-Algebra-with-Galois-Theory-Am | READABLE (من الفهرس) | |

_(الكتب 11–29 في التقرير الكامل `scribd/MATH_SCOUT1.md` — Apostol Vol II، Axler Measure، Stewart Precalculus، Stillwell Roads to Infinity/Concise History/Algebraic Number Theory، Allenby، Singer & Thorpe، Scharlau & Opolka، Banchoff/Chern/Pohl، Kirillov، Sternberg، وغيرها.)_

**تحذيرات نصية:** صفحتا Stewart تحملان ترويسة «eBook PDF download» سبام فوق النص الحقيقي؛ Spivak وdo Carmo وAhlfors وStewart بها ضجيج OCR في الصيغ — يجب التحقق من الصور. ضربة 429 واحدة أثناء الكشف (Apostol Vol II) لم تُعَد محاولتها؛ فاصل 45 ثانية بعدها نجح.

## الكشّافون

- MATH_SCOUT1 (رياضيات بحتة) — **اكتمل 2026-12-02**: 29 كتابًا READABLE. التالي في الطابور: دروس من الأربعة الموثَّقة بالفتح (Burton، Axler، Stewart، Spivak) بعد نجاح اختبار إيقاع الاستئناف العربي؛ ثم كشّافا الرياضيات التطبيقية والفيزياء.
