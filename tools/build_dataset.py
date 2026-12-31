"""Builds the dev and test ticket sets. Format per line: ticket ;; category ;; priority (h/m/l).

Labelling rule: high = money wrongly taken, service unusable, account compromised or goods
damaged. low = information-only question. medium = everything else.
"""
import json
from pathlib import Path

DATA = {
"en": """
My card shows two charges for one order ;; billing ;; h
You took money from me after I cancelled ;; billing ;; h
Please send a VAT receipt for October ;; billing ;; m
I would like my money back for the blender ;; billing ;; m
Which payment methods do you accept? ;; billing ;; l
Is VAT included in your prices? ;; billing ;; l
Nothing loads, the whole site is unavailable for our team ;; technical ;; h
Checkout fails every time so we cannot sell anything ;; technical ;; h
The search box returns old results ;; technical ;; m
Dark mode makes some text hard to read ;; technical ;; m
Does the app work on Android 9? ;; technical ;; l
Do you have an API for exporting reports? ;; technical ;; l
My parcel came with the screen shattered ;; shipping ;; h
The box was soaked and the contents are ruined ;; shipping ;; h
The courier has not shown up yet ;; shipping ;; m
I need to change the delivery address ;; shipping ;; m
Do you deliver to Aswan? ;; shipping ;; l
How much is next day shipping? ;; shipping ;; l
Someone changed my password and it was not me ;; account ;; h
I see logins from a country I have never visited ;; account ;; h
Please delete my profile ;; account ;; m
Move us to the bigger subscription ;; account ;; m
Can two people share one login? ;; account ;; l
What is included in the Pro plan? ;; account ;; l
Are you hiring at the moment? ;; general ;; l
Where is your head office? ;; general ;; l
Your agent was rude to me on the phone ;; general ;; m
I want to suggest a partnership ;; general ;; m
What time does your shop close? ;; general ;; l
Thank you, the team was very helpful ;; general ;; l
""",
"ar-eg": """
اتخصم مني الفلوس مرتين على نفس الاوردر ;; billing ;; h
لغيت الاشتراك ولسه بتسحبوا من الفيزا ;; billing ;; h
ابعتولي فاتورة الشهر اللي فات ;; billing ;; m
عايز ارجع فلوسي ;; billing ;; m
ينفع ادفع كاش عند الاستلام؟ ;; billing ;; l
هو السعر شامل الضريبة؟ ;; billing ;; l
السيستم واقع ومحدش عندنا عارف يشتغل ;; technical ;; h
الدفع بيفشل كل مرة ومش عارفين نبيع ;; technical ;; h
التطبيق بيقفل لوحده كل شوية ;; technical ;; m
الصور مش بتظهر في صفحة المنتج ;; technical ;; m
التطبيق بيشتغل على الايفون القديم؟ ;; technical ;; l
هو في نسخة للكمبيوتر؟ ;; technical ;; l
الشاشة وصلت مكسورة ;; shipping ;; h
الكرتونة جاية مفتوحة والحاجة متبهدلة ;; shipping ;; h
الاوردر لسه موصلش بقاله اسبوع ;; shipping ;; m
عايز اغير عنوان التوصيل ;; shipping ;; m
بتوصلوا اسكندرية؟ ;; shipping ;; l
الشحن بياخد كام يوم؟ ;; shipping ;; l
حد دخل على حسابي وغير الايميل ;; account ;; h
في حد بيطلب اوردرات من حسابي وانا معرفوش ;; account ;; h
امسحوا الاكونت بتاعي ;; account ;; m
عايز اغير رقم الموبايل المسجل ;; account ;; m
ينفع اعمل حسابين بنفس الرقم؟ ;; account ;; l
الباقة الغالية فيها ايه زيادة؟ ;; account ;; l
انتوا فاتحين يوم الجمعة؟ ;; general ;; l
الفرع بتاعكم فين؟ ;; general ;; l
الموظف كلمني بطريقة وحشة ;; general ;; m
عندي اقتراح للتعاون معاكم ;; general ;; m
محتاجين موظفين؟ ;; general ;; l
شكرا جدا على الخدمة ;; general ;; l
""",
"ar-gulf": """
انسحب من بطاقتي المبلغ مرتين ;; billing ;; h
ألغيت الخدمة وللحين تخصمون مني ;; billing ;; h
أبغى فاتورة ضريبية للطلب ;; billing ;; m
أبي ترجعون لي فلوسي ;; billing ;; m
تقبلون آبل باي؟ ;; billing ;; l
السعر يشمل الضريبة ولا لا؟ ;; billing ;; l
الموقع طايح وما نقدر نشتغل أبد ;; technical ;; h
صفحة الدفع ما تشتغل ووقف البيع عندنا ;; technical ;; h
التطبيق يعلق كل ما أفتح الإعدادات ;; technical ;; m
الإشعارات ما توصلني ;; technical ;; m
التطبيق يشتغل على الآيباد؟ ;; technical ;; l
فيه نسخة عربية من لوحة التحكم؟ ;; technical ;; l
الجهاز وصلني مكسور ;; shipping ;; h
الكرتون مبلول والأغراض خربانة ;; shipping ;; h
وين طلبي؟ تأخر واجد ;; shipping ;; m
أبغى أغير موقع التوصيل ;; shipping ;; m
توصلون لأبها؟ ;; shipping ;; l
كم رسوم التوصيل لدبي؟ ;; shipping ;; l
حسابي مخترق وأحد غير الرقم السري ;; account ;; h
فيه دخول على حسابي من برا وأنا ما سافرت ;; account ;; h
أبي أقفل حسابي ;; account ;; m
أبغى أرقي الاشتراك ;; account ;; m
أقدر أضيف مستخدم ثاني؟ ;; account ;; l
وش الفرق بين الباقات؟ ;; account ;; l
دوامكم متى يبدأ؟ ;; general ;; l
وين مكانكم بالرياض؟ ;; general ;; l
الموظف ما كان متعاون أبد ;; general ;; m
عندنا عرض شراكة لكم ;; general ;; m
فيه وظائف عندكم؟ ;; general ;; l
يعطيكم العافية على الخدمة ;; general ;; l
""",
"franco": """
et5asam meny el flous marteen ;; billing ;; h
cancelt el eshterak w lessa bte5smo meny ;; billing ;; h
momken el fatoura beta3t el shahr da? ;; billing ;; m
3ayez arga3 flousy ;; billing ;; m
ينفع visa wala cash bas? ;; billing ;; l
el se3r shamel el dareeba? ;; billing ;; l
el site wa2e3 w mesh 3arfeen neshta8al 5ales ;; technical ;; h
el payment bayez w mafeesh wala order by3ady ;; technical ;; h
el app by2fel lewa7do ;; technical ;; m
el sowar mesh btezhar 3andy ;; technical ;; m
el app byshta8al 3ala huawei? ;; technical ;; l
fe web version wala app bas? ;; technical ;; l
el shasha weslet maksoura ;; shipping ;; h
el 7aga weslet bayza w el karton maftou7 ;; shipping ;; h
el order et2a5ar awy, feen? ;; shipping ;; m
3ayez a8ayar el 3enwan ;; shipping ;; m
btwaslo mansoura? ;; shipping ;; l
el sha7n bkam? ;; shipping ;; l
7ad sara2 el account bta3y ;; account ;; h
fe 7ad 8ayar el password w ana mesh 3aref ad5ol ;; account ;; h
ems7o el account law sama7to ;; account ;; m
3ayez a8ayar el email ;; account ;; m
ynfa3 a3mel account tany? ;; account ;; l
eh el far2 ben el ba2at? ;; account ;; l
bteftahoo el sa3a kam? ;; general ;; l
el far3 feen bezabt? ;; general ;; l
el customer service kan we7esh awy ;; general ;; m
3andy fekra le partnership ;; general ;; m
fe sho8l 3andoko? ;; general ;; l
shokran gedan 3ala el mosa3da ;; general ;; l
""",
"ar-msa": """
تم خصم قيمة الطلب مرتين من حسابي ;; billing ;; h
ما زلتم تخصمون الرسوم رغم إلغاء الاشتراك ;; billing ;; h
أرجو إرسال فاتورة الشهر الماضي ;; billing ;; m
أرغب في استرداد المبلغ المدفوع ;; billing ;; m
ما هي وسائل الدفع المتاحة؟ ;; billing ;; l
هل الأسعار شاملة الضريبة؟ ;; billing ;; l
المنصة متوقفة تماماً ولا يمكن لموظفينا العمل ;; technical ;; h
بوابة الدفع معطلة وتوقفت المبيعات ;; technical ;; h
يتوقف التطبيق عند فتح التقارير ;; technical ;; m
لا تصلني رسائل التحقق أحياناً ;; technical ;; m
هل يدعم النظام تصدير البيانات؟ ;; technical ;; l
ما هي المتصفحات المدعومة؟ ;; technical ;; l
وصل المنتج مكسوراً ;; shipping ;; h
وصلت الشحنة تالفة بسبب الماء ;; shipping ;; h
لم تصل الشحنة في موعدها ;; shipping ;; m
أريد تعديل عنوان الاستلام ;; shipping ;; m
هل تشحنون خارج مصر؟ ;; shipping ;; l
كم تستغرق عملية التوصيل؟ ;; shipping ;; l
تم اختراق حسابي وتغيير كلمة المرور ;; account ;; h
هناك طلبات على حسابي لم أقم بها ;; account ;; h
أرجو حذف حسابي نهائياً ;; account ;; m
أريد ترقية باقة الشركة ;; account ;; m
هل يمكن إضافة أكثر من مستخدم؟ ;; account ;; l
ما مزايا الباقة المتقدمة؟ ;; account ;; l
ما هي ساعات العمل الرسمية؟ ;; general ;; l
أين يقع مقر الشركة؟ ;; general ;; l
لدي شكوى على أسلوب أحد الموظفين ;; general ;; m
نود عرض فرصة تعاون ;; general ;; m
هل توجد فرص تدريب؟ ;; general ;; l
شكراً لكم على سرعة الاستجابة ;; general ;; l
""",
}
PRIORITY = {"h": "high", "m": "medium", "l": "low"}
out = Path(__file__).resolve().parent.parent / "datasets"
splits = {"dev": [], "test": []}
for lang, block in DATA.items():
    for i, line in enumerate(block.strip().splitlines()):
        text, category, priority = (p.strip() for p in line.split(";;"))
        splits["test" if i % 3 == 2 else "dev"].append(
            {"id": f"{lang}-{i + 1:02d}", "input": text,
             "expected": {"category": category, "priority": PRIORITY[priority]}})
for name, cases in splits.items():
    body = ",\n".join("  " + json.dumps(c, ensure_ascii=False) for c in cases)
    (out / f"arabic_support_{name}.json").write_text(f"[\n{body}\n]\n", encoding="utf-8")
    print(name, len(cases))
