# إعادة إثبات مسارات الرسم الثلاثة، ٩ ديسمبر ٢٠٢٦

أعيد تطبيق تعديلات [طلب الدمج السابق #18](https://github.com/kosif199022-jpg/living-pen/pull/18) على main عند `62c3439b7fe57ff7bf13c9490a3e880033eaf004` دون نقل ملفات مخرجات قديمة. صورة كل عامل تطابقت مع بصمتها في تشغيل ٨ ديسمبر. هذه إعادة تحقق لثلاثة مسارات، لا ثلاث إضافات فوق العدد التراكمي السابق.

- [إصدارات ومصادر ملفات الاختبار](https://github.com/kosif199022-jpg/living-pen/blob/b9a18d0aeeae56f5c5384c25863d4781c316a51f/docs/verification/20261208-linux/PROFILES.md).
- في ملف DXOpal، المسار الدقيق لـ Playwright هو `dec8-dxopal/node_modules/playwright-core`. أما Pencil Code فيستخدم `dec8-pencilcode/playwright-core` كما في إثبات المصدر. بصمة Chromium يجب أن تطابق الأصل المثبت.
- تحقق فعلي: مفسر CindyScript الأصلي أعطى ٤٩ نقطة، وهندسة السلحفاة من Pencil Code أعطت ٣٧ نقطة، واختبار قماش DXOpal قارن ٣٢٬٢٥٦ بكسل أصليًا. كل مسار سلّم نقاطًا رسمها القلم إلى PNG.
- اختبارات `test_living_pen_workforce*.py`: ١٢٥ مكتشفًا، ٩٦ اجتازت و٢٩ تخطّاها الاختبار لمتطلبات اختيارية، بلا فشل.

```sh
PYTHONPATH=engine python engine/rose.py pen workforce-verify \
  --only 'Pencil Code' --only CindyScript --only DXOpal \
  --extension-profiles /trusted/profiles --out /tmp/pen-current-proof \
  --approve-run --approve-write --require-all
```

[بصمات الأدلة لهذا التشغيل](dec8-base-refresh.json). بقية القائمة لم تُعَد في هذا التشغيل؛ ٩٩ لهم إثبات تراكمي بضم التحققات السابقة، و٧٠ لم تتأهل، و٤ مراجع غير تنفيذية.
