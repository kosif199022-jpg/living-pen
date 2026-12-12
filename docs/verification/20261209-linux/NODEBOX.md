# رسم من NodeBox 3.2.0 داخل القلم الحي

هذا تحقق أصلي محدود من مكتبة الرسوم `nodebox.graphics.Path` على Linux x86-64، وليس تشغيل محرر NodeBox الكامل. المصدر [NodeBox v3.2.0](https://github.com/nodebox/nodebox/tree/5c00109902fcdc57a415a6b12734ce9add3cdb98)، وترخيص المصدر راجع فيه `LICENSE.txt` (GNU GPL v2). لا تُوزع ملفات NodeBox أو مكتبات الطرف الثالث مع القلم.

جهز مجلد بناء منفصلاً وضع فيه أرشيف الإصدار وأربعة ملفات JAR من Maven Central. تحقق من البصمات قبل الفك أو التنفيذ:

| الملف | SHA-256 |
|---|---|
| [nodebox-v3.2.0.tar.gz](https://codeload.github.com/nodebox/nodebox/tar.gz/refs/tags/v3.2.0) | `4e67c63e9ea9329e423f8b5a51e97ead46a84a2768ee72a8433bc10c0f38d6ce` |
| `org.eclipse.jdt:ecj:3.41.0` | `47bda183cd94a8bdb704f5b35690224f75b7d2fb563c8b8f9bbcfab987c3029b` |
| `com.google.guava:guava:33.4.0-jre` | `b918c98a7e44dbe94ebd9fe3e40cddaadb5a93e6a78eb6008b42df237241e538` |
| `com.itextpdf:itextpdf:5.5.13.4` | `6504ed81b34d1b4913d6cf16964b131cd8b10f54fc6c18390bb6dc5f64ea5079` |
| `org.python:jython-standalone:2.7.4` | `1fba1769effcc8b19f5e10436bc8274a158ce988559f257927c24c73bb137f3c` |

مع Java 21 (البناء الذي اختُبر)، ضع ملفات JAR في `jars/` وانسخ اختبارنا الأصلي [Probe.java](../../../examples/workforce/nodebox/Probe.java) إلى مجلد البناء، ثم نفذ محليًا:

```sh
tar xf nodebox-v3.2.0.tar.gz --wildcards \
  '*/src/main/java/nodebox/graphics/*' '*/src/main/java/nodebox/util/*'
cd nodebox-3.2.0
find src/main/java/nodebox/graphics src/main/java/nodebox/util -name '*.java' |
  LC_ALL=C sort > ../sources
printf '%s\n' ../Probe.java >> ../sources
java -jar ../jars/ecj-3.41.0.jar -17 -nowarn -proc:none \
  -cp ../jars/guava-33.4.0-jre.jar:../jars/jython-standalone-2.7.4.jar:../jars/itextpdf-5.5.13.4.jar \
  -d ../classes @../sources
```

ضع الناتج `classes/` داخل `dec09-nodebox/` تحت مجلد `--extension-profiles`. حزمة التشغيل ترفض شجرة فئات غير مطابقة؛ ٩٠ فئة خرجت متطابقة عند إعادة البناء، والبصمة المقاسة `092ba90ab126c9fb268cdcb27e028ad8007be90065ea274c268b77d83c4672b0`. لا تُستخدم ملفات JAR عند تشغيل العينة، ولا يُنفذ كود يرسله المستخدم.

```sh
PYTHONPATH=engine python engine/rose.py pen workforce-verify --only NodeBox \
  --extension-profiles /trusted/profiles --out /tmp/pen-nodebox \
  --approve-run --approve-write --require-all
```

استدعت العينة الأصل ٣٣ مرة لمنحنى واحد، وراجعت النقاط بحساب De Casteljau مستقل، ثم رسمها القلم إلى PNG ‏256×256. بصمة PNG: `c77bdfed2e144ef2a5bda3963a690e285b71ce1f24329606f5ab5722e63cf10a`. [إيصال التشغيل](nodebox-receipt.json).
