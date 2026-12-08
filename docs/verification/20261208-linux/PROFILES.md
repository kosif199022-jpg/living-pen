# تحقق Linux، ٨ ديسمبر ٢٠٢٦

هذا تشغيل لأربع عينات فقط فوق main عند `03aae2b68002fb3f8308fb533258e50aab84931d`، وليس إعادة تشغيل لكل فهرس الـ١٧٣. العينات أصلية، بلا بديل Python للمحركات، وملفات الأطراف الثالثة لا تُضاف للمستودع.

| العامل | الملف الشخصي المعزول | الإثبات |
|---|---|---|
| Pencil Code | `dec8-pencilcode/turtlebits.js` من [خادم Pencil Code الرسمي](https://pencilcode.net/turtlebits.js)، SHA-256 `3f76539f4dcfbbd4c124e4e23172ccac6732728a8b1ed9954228ac2c7e13f409`. | مترجم CoffeeScript 1.8.0-c المضمّن ومحرك السلحفاة الأصلي ينتجان ٣٧ نقطة؛ فحص المسافات والزوايا مستقل، والتسامح يراعي تقريب إحداثيات المحرك. |
| CindyScript | `dec8-cindy/Cindy.js` من `package/build/js/Cindy.js` في [حزمة CindyJS 0.0.5](https://registry.npmjs.org/cindyjs/-/cindyjs-0.0.5.tgz)، Apache-2.0، SHA-256 `7f022f77a3fb702c2f00ec96339e8bd6c609d583d717be455a7795c3493f2fc4`. | المفسّر الأصلي يشغّل منحنى بيزييه، ٤٩ نقطة تقارن بمرجع De Casteljau قبل الرسم. |
| DXOpal | `dec8-dxopal/dxopal.min.js` من حزمة [DXOpal 1.6.0 الرسمية](https://rubygems.org/gems/dxopal/versions/1.6.0)، MIT، SHA-256 `512f9262dbd5e64843b668774611f76ac8d99224a7cea122cbb7929ae367195e`. استخرج `build/dxopal.min.js` من `data.tar.gz` في gem. | DXOpal ينفّذ برنامج Ruby فعليًا ويرسم ١٥٣ بكسل حبر. تُفحص شبكة ٢٢٤×١٤٤ كاملة، ثم تُرسَم ١٧ نقطة في القلم. |
| Pyxel | `pyxel-native/` عليه استخراج Wheel Linux x86-64 من [Pyxel 3.0.6](https://pypi.org/project/pyxel/3.0.6/)، SHA-256 `c15e9e4ff4bc63e3525270ca1f6236ed745c48531e3f726f36292290585cd97f`. | تصيير إطار القلم الحقيقي بخلفية ثابتة، إعادة تحقق لنتيجة قديمة لا يُحسب كعامل جديد. |

Pencil Code وDXOpal يحتاج كل منهما في مجلده إلى ملف `chromium` التنفيذي (نسخة 131.0.6778.0، SHA-256 `3b8ba7e7ed7d10820b3c721047ed31c285b7d62f239bd074665bf501903464e6`) ومجلد `playwright-core` 1.49.1. تشغيل البرنامج ثابت، والطلبات الخارجية محجوبة في صفحتي الاختبار. الملفات التعريفية اختيارية، ولا تُثبَّت تلقائيًا مع القلم.

```sh
PYTHONPATH=engine python engine/rose.py pen workforce-verify \
  --only 'Pencil Code' --only CindyScript --only DXOpal --only Pyxel \
  --extension-profiles /trusted/profiles --out /tmp/pen-dec8-proof \
  --approve-run --approve-write --require-all
```

حساب التغطية التراكمي: ٩٩ من ١٧٣ لهم إثبات، منهم ٧٥ عبر فحصي ٧ و٨ ديسمبر على Linux و٢٤ من تشغيل أقدم، و٧٠ غير مثبتة، و٤ مراجع فقط. لم يُعَد فحص نتائج اليوم السابق في هذا التشغيل.
