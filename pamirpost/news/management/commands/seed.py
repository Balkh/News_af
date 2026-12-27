import json
import os
from datetime import datetime, timedelta

from django.core.files import File
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


def _seed_author():
    return get_user_model().objects.filter(is_superuser=True).order_by('id').first()
from django.contrib.auth.models import User
from django.utils import timezone

from news.models import (Article, Category, Comment, Donation, GalleryPhoto,
                         Podcast, Rating, Subscriber, Tag)

CATEGORIES = [
    # NB: «افغانستان» به‌عنوان دستهٔ مستقل حذف شد — خبرهای داخلی در همین
    # بخش‌های موضوعی پوشش داده می‌شوند (تصمیم ۲۳ دسامبر ۲۰۲۶).
    ('politics', 'سیاسی', 'Politics', '#A63A50', 1,
     'تحلیل و پوشش خبری رویدادهای سیاسی داخلی و منطقه‌ای.',
     'Coverage and analysis of domestic and regional politics.'),
    ('economy', 'اقتصادی', 'Economy', '#B87A18', 2,
     'بازار، تجارت، صادرات و زندگی روزمرهٔ اقتصادی افغانستان.',
     'Markets, trade, exports and Afghanistan\'s daily economy.'),
    ('sports', 'ورزشی', 'Sports', '#177E89', 3,
     'کرکت، فوتبال، فوتسال و همهٔ رنگ‌های ورزش افغانستان.',
     'Cricket, football, futsal and every colour of Afghan sport.'),
    ('society', 'اجتماعی', 'Society', '#7C4D8F', 4,
     'فرهنگ، آموزش، سلامت و قصه‌های جامعهٔ افغانستان.',
     'Culture, education, health and stories of Afghan society.'),
    ('women', 'زنان', 'Women', '#C2385A', 5,
     'قصه‌های موفقیت، حقوق و چالش‌های زنان افغانستان.',
     'Success stories, rights and challenges of Afghan women.'),
    ('world', 'بین‌المللی', 'World', '#2E6F8E', 6,
     'مهم‌ترین رویدادهای جهان با نگاه به منافع افغانستان.',
     'The world\'s key events, through an Afghan lens.'),
]

TAGS = [
    ('saffron', 'زعفران', 'Saffron'),
    ('economy', 'اقتصاد', 'Economy'),
    ('cricket', 'کرکت', 'Cricket'),
    ('football', 'فوتبال', 'Football'),
    ('volleyball', 'والیبال', 'Volleyball'),
    ('energy', 'انرژی', 'Energy'),
    ('water', 'آب', 'Water'),
    ('technology', 'تکنولوژی', 'Technology'),
    ('railway', 'راه‌آهن', 'Railway'),
    ('tourism', 'گردشگری', 'Tourism'),
    ('culture', 'فرهنگ', 'Culture'),
    ('health', 'صحت', 'Health'),
    ('dialogue', 'صلح و گفت‌وگو', 'Dialogue'),
    ('education', 'آموزش', 'Education'),
    ('women', 'حقوق زنان', 'Women'),
    ('humanitarian', 'کمک‌های بشری', 'Humanitarian'),
]

ARTICLE_TAGS = {
    'herat-saffron-record-2026': ['saffron', 'economy'],
    'afghan-cricket-zimbabwe-series': ['cricket'],
    'kandahar-solar-plant': ['energy'],
    'kabul-water-supply-project': ['water'],
    'ai-summit-geneva': ['technology'],
    'trans-afghan-railway-talks': ['railway', 'economy'],
    'bamyan-winter-festival': ['tourism'],
    'regional-water-talks-tashkent': ['water', 'dialogue'],
    'kabul-museum-restoration': ['culture'],
    'nationwide-health-campaign': ['health'],
    'central-asia-trade-corridor': ['economy', 'railway'],
    'afghan-futsal-asia': ['football'],
    'kabul-coders-hub': ['technology', 'education'],
    'doha-connectivity-meeting': ['dialogue', 'economy'],
    'herat-women-saffron-cooperative': ['women', 'saffron', 'economy'],
    'girls-community-education-bamyan': ['women', 'education'],
    'women-volleyball-league-kabul': ['women', 'volleyball'],
    'mobile-maternal-health-clinics': ['women', 'health'],
    'kabul-islamabad-trade-water-talks': ['dialogue', 'water', 'economy'],
    'unga-afghanistan-aid-resolution': ['humanitarian', 'dialogue'],
}

EXTRA_ARTICLES = [
    {
        'slug': 'herat-women-saffron-cooperative',
        'category': 'women', 'featured': True,
        'author_fa': 'فرشته نوری', 'author_en': 'Fereshta Nouri',
        'published_at': '2026-12-16T08:30:00+04:30',
        'minutes': 6, 'views': 9310,
        'pattern': 'mosaic', 'cover_from': '#C2385A', 'cover_to': '#E9A0B8', 'cover_seed': 2,
        'title_fa': 'دستان زنان هرات: از گل‌چینی زعفران تا بازار جهانی',
        'excerpt_fa': ('در هرات، بیش از ۴۰۰ زن در تعاونی‌های زعفران فعالیت می‌کنند؛ از گل‌چینی و خشک‌کردن '
                       'تا بسته‌بندی صادراتی. گزارش پامیر پست از زنانی که صنعت زعفران را رنگ تازه‌ای بخشیده‌اند.'),
        'body_fa': [
            ('در ولسوالی‌های غوریان و پشتون‌زرغون هرات، فصل گل‌چینی زعفران از سپیده‌دم آغاز می‌شود. زنانی که '
             'سال‌ها فقط در خانه‌ها گل زعفران را پاک می‌کردند، امروز در تعاونی‌های زراعتی عضویت دارند، درآمد '
             'مستقل دارند و نام‌شان بر بسته‌های صادراتی این طلای سرخ ثبت شده است. به گفتهٔ مسؤولان تعاونی‌ها، '
             'در حال حاضر بیش از ۴۰۰ زن در بخش‌های مختلف این صنعت فعال‌اند.'),
            ('سمیرا، عضو یکی از این تعاونی‌ها، به پامیر پست می‌گوید که درآمدش در دو سال گذشته دو برابر شده و '
             'از این محل هزینهٔ تحصیل سه فرزندش را می‌پردازد: «سال پیش وقتی اولین بستهٔ صادراتی با نام تعاونی '
             'ما به آلمان رفت، برای همهٔ ما شبیه خواب بود. حالا می‌خواهیم برند خود‌مان را بسازیم.»'),
            ('مسؤولان زراعتی هرات می‌گویند زنان در مراحل حساس پاک‌کردن و خشک‌کردن زعفران دقت بسیار بالایی '
             'دارند و همین کیفیت، زعفران هرات را در بازارهای جهانی متمایز کرده است. بر اساس ارقام رسمی، سهم '
             'زنان از درآمد نهایی زعفران در این ولایت در سال جاری به ۳۵ درصد رسیده است.'),
            ('با این حال، چالش‌ها هم جدی است: نبود بازارچه‌های دائمی، محدودیت امکانات نگهداشت و دشواری '
             'دسترسی به قرض‌های کم‌بهره از مهم‌ترین مشکلاتی است که زنان تولیدکننده نام می‌برند. آنان از '
             'نهادهای حامی می‌خواهند برنامه‌های آموزشی مدیریت تجارت را گسترش دهند.'),
            ('کارشناسان اقتصادی معتقدند زعفران می‌تواند محرک اصلی توانمندسازی اقتصادی زنان در غرب افغانستان '
             'باشد؛ صنعتی که سرمایهٔ اولیه‌اش کم است و ارزش افزوده‌اش بلند. آنان پیشنهاد می‌کنند نمایشگاه‌های '
             'سالانهٔ زعفران با مشارکت مستقیم زنان در هرات و کابل برگزار شود.'),
        ],
        'title_en': "Herat's women: from saffron blossoms to the world market",
        'excerpt_en': ('More than 400 women work in Herat\'s saffron cooperatives — picking, drying and '
                       'packing the world\'s most prized spice. Pamir Post reports on the women giving the '
                       'saffron industry a new colour.'),
        'body_en': [
            ('In the districts of Ghoryan and Poshtun Zirghun, the saffron blossom season starts at dawn. '
             'The women who for years cleaned saffron flowers only inside their homes are today members of '
             'agricultural cooperatives, earn independent incomes, and see their names printed on export '
             'packets of red gold. Cooperative officials say more than 400 women are now active across the '
             'industry.'),
            ('Samira, a member of one cooperative, told Pamir Post her income has doubled in two years and '
             'now covers the schooling of her three children. "When the first export box carrying our '
             'cooperative\'s name went to Germany last year, it felt like a dream. Now we want to build our '
             'own brand," she said.'),
            ('Agricultural officials in Herat say women bring exceptional precision to the sensitive stages '
             'of cleaning and drying, and that this quality is what sets Herat saffron apart in world '
             'markets. Official figures show women\'s share of the province\'s final saffron revenue has '
             'reached 35 percent this year.'),
            ('Challenges remain serious, however: the lack of permanent market halls, limited storage '
             'facilities and difficult access to low-interest credit are the problems women producers name '
             'most often. They are asking supporting organisations to expand training in business '
             'management.'),
            ('Economists believe saffron can become the main engine of women\'s economic empowerment in '
             'western Afghanistan — an industry with modest start-up costs and high value added. They '
             'propose annual saffron fairs with direct women\'s participation in Herat and Kabul.'),
        ],
    },
    {
        'slug': 'girls-community-education-bamyan',
        'category': 'women',
        'author_fa': 'زهرا صادقی', 'author_en': 'Zahra Sadiqi',
        'published_at': '2026-12-15T11:15:00+04:30',
        'minutes': 4, 'views': 6820,
        'pattern': 'stars', 'cover_from': '#7C4D8F', 'cover_to': '#C2385A', 'cover_seed': 6,
        'title_fa': 'کلاس‌های سوادآموزی دختران در بامیان گسترش می‌یابد',
        'excerpt_fa': ('نهادهای آموزشی محلی می‌گویند در یک سال گذشته ۶۸ کلاس سوادآموزی برای دختران در بامیان '
                       'فعال شده و بیش از ۱۶۰۰ شاگرد در این کلاس‌ها درس می‌خوانند.'),
        'body_fa': [
            ('در روستاهای اطراف شهر بامیان، صدای خواندن مشترک شاگردان از کلاس‌های کوچک سوادآموزی به گوش '
             'می‌رسد. نهادهای آموزشی محلی می‌گویند در یک سال گذشته ۶۸ کلاس در سطح این ولایت فعال شده و '
             'بیش از ۱۶۰۰ دختر در این کلاس‌ها خواندن، نوشتن و حساب‌وکتاب پایه می‌آموزند.'),
            ('به گفتهٔ مسؤولان این برنامه، درس‌ها در خانه‌های «مسجدی» و خانگی برگزار می‌شود تا دسترسی '
             'شاگردان آسان باشد؛ هر کلاس ۲۰ تا ۲۵ شاگرد دارد و معلمین آن از دختران بومی فارغ‌التحصیل '
             'همین کلاس‌ها انتخاب شده‌اند.'),
            ('مادران یکی از شاگردان به پامیر پست گفت که حضور دخترش در کلاس، حالا الهام‌بخش مادران هم '
             'است: «بعضی مادرها بعد از چاشت با بچه‌های‌شان با هم می‌آیند. وقتی دختر یک کلمه می‌خواند، '
             'مادرش هم می‌خواهد بخواند.»'),
            ('مسؤولان آموزشی می‌گویند چالش اصلی تأمین دوام مالی کلاس‌ها و تجهیزات زمستانی است؛ آنان از '
             'موسسات کمک‌کننده خواسته‌اند برنامه را برای سه سال آینده تداوم بخشند تا نسل تازه‌ای از '
             'دختران باسواد در بامیان تربیه شود.'),
        ],
        'title_en': 'Community literacy classes for girls expand in Bamyan',
        'excerpt_en': ('Local education groups say 68 community literacy classes for girls have opened in '
                       'Bamyan over the past year, teaching more than 1,600 students.'),
        'body_en': [
            ('In villages around Bamyan city, the sound of students reading in unison drifts out of small '
             'literacy classes. Local education groups say 68 classes have opened across the province over '
             'the past year, where more than 1,600 girls are learning to read, write and do basic '
             'arithmetic.'),
            ('According to programme officials, lessons are held in home-based and mosque classrooms to '
             'keep them within easy walking distance; each class has 20 to 25 students, and the teachers '
             'are local graduates of the very same classes.'),
            ('The mother of one student told Pamir Post the classes now inspire mothers as well: "Some '
             'mothers come together with their daughters after lunch. When a daughter reads one word, her '
             'mother wants to read too."'),
            ('Education officials say the main challenge is the financial sustainability of the classes and '
             'winter equipment; they have asked donor organisations to continue the programme for the next '
             'three years so a new generation of literate girls can grow up in Bamyan.'),
        ],
    },
    {
        'slug': 'women-volleyball-league-kabul',
        'category': 'women',
        'author_fa': 'احمد وحید وحیدات', 'author_en': 'Ahmad Wahid Wahidat',
        'published_at': '2026-12-14T16:40:00+04:30',
        'minutes': 3, 'views': 5240,
        'pattern': 'sun', 'cover_from': '#A63A50', 'cover_to': '#E58BB0', 'cover_seed': 7,
        'title_fa': 'لیگ والیبال بانوان کابل فصل تازه‌ای را آغاز کرد',
        'excerpt_fa': ('دومین فصل لیگ والیبال بانوان کابل با شرکت ۸ تیم از شش ناحیهٔ شهر کابل شروع شد؛ '
                       'مسؤولان می‌گویند هدف، حرفه‌ای‌تر کردن ورزش بانوان است.'),
        'body_fa': [
            ('دومین فصل لیگ والیبال بانوان کابل عصر روز دوشنبه در سالن ورزشی غازی با شرکت هشت تیم از شش '
             'ناحیهٔ شهر کابل رسماً آغاز شد. در بازی افتتاحیه، تیم ناحیهٔ هشتم با نتیجهٔ دو بر یک تیم '
             'خیرآباد را شکست داد.'),
            ('مسؤولان فدراسیون می‌گویند در فصل جدید بازی‌ها هفته‌ای دو شب برگزار می‌شود، داوران رسمی '
             'جذب شده‌اند و برای اولین بار رقابت‌ها به‌صورت زنده در شبکه‌های اجتماعی فدراسیون نشر می‌شود.'),
            ('کاپیتان یکی از تیم‌ها بعد از بازی گفت: «وقتی سال پیش لیگ را شروع کردیم، بعضی‌ها می‌خندیدند. '
             'حالا از هر ناحیهٔ کابل دختران به ما می‌پیوندند. هدف ما بازی در سطح بین‌المللی است.»'),
            ('به گفتهٔ مسؤولان، برنامهٔ تربیهٔ مربیان بانوان و مسابقات والیبال ساحلی برای فصل بهار در دست '
             'طراحی است؛ فدراسیون از نهادهای ورزشی برای تأمین تجهیزات سالن‌ها کمک خواسته است.'),
        ],
        'title_en': "Kabul women's volleyball league opens a new season",
        'excerpt_en': ('The second season of the Kabul women\'s volleyball league has started with eight '
                       'teams from six districts, as organisers aim to make women\'s sport more '
                       'professional.'),
        'body_en': [
            ('The second season of the Kabul women\'s volleyball league officially opened on Monday evening '
             'at the Ghazi sports hall, featuring eight teams from six districts of the capital. In the '
             'opening match, District 8 beat Khairabad two sets to one.'),
            ('Federation officials say matches will be played twice a week in the new season, certified '
             'referees have been recruited, and for the first time the games are being streamed live on '
             'the federation\'s social channels.'),
            ('One team captain said after the match: "When we started the league a year ago, some people '
             'laughed. Now girls from every district of Kabul are joining us. Our goal is to play at the '
             'international level."'),
            ('Officials say a women\'s coaching programme and a beach volleyball competition are being '
             'planned for spring; the federation has asked sports organisations for help equipping the '
             'halls.'),
        ],
    },
    {
        'slug': 'mobile-maternal-health-clinics',
        'category': 'women',
        'author_fa': 'دکتور سمیع‌الله وفا', 'author_en': 'Dr. Samiullah Wafa',
        'published_at': '2026-12-13T10:05:00+04:30',
        'minutes': 5, 'views': 7150,
        'pattern': 'waves', 'cover_from': '#C2385A', 'cover_to': '#F2B36B', 'cover_seed': 9,
        'title_fa': 'کلینیک‌های سیار سلامت مادران به ولسوالی‌های دور می‌رسند',
        'excerpt_fa': ('برنامهٔ کلینیک‌های سیار، خدمات معاینهٔ مادران و واکسیناسیون را به ده‌ها ولسوالی '
                       'دورافتاده می‌برد؛ در شش ماه نخست بیش از ۲۴ هزار مادر از این خدمات استفاده کرده‌اند.'),
        'body_fa': [
            ('برنامهٔ کلینیک‌های سیار سلامت مادران که شش ماه پیش از سوی نهادهای صحی و ادارهٔ صحت عامه '
             'آغاز شده، تا امروز به ۳۲ ولسوالی دورافتاده در ۱۲ ولایت رسیده است. به گفتهٔ مسؤولان برنامه، '
             'در این مدت بیش از ۲۴ هزار مادر معاینه شده و بیش از ۵۰ هزار دوز واکسن تجویز شده است.'),
            ('هر فریق سیار از یک داکتر نسایی، دو قابله، یک مسؤول واکسیناسیون و یک نسخه‌خوان تشکیل می‌شود '
             'و هفته‌ای دو بار به مرکزات ولسوالی‌ها می‌رود. خدمات شامل معاینهٔ دورهٔ حمل، مشورهٔ تغذیه '
             'و واکسیناسیون کودکان است.'),
            ('گل‌بخت، مادر سه فرزند در ولسوالی یکاولنگ، به پامیر پست گفت که پیش از این برای معاینه باید '
             'یک روز تمام راه می‌رفت: «حالا داکتر صاحب به قریهٔ ما می‌آید. بچهٔ سوم من بدون مشکل به دنیا آمد.»'),
            ('مسؤولان صحی می‌گویند چالش اصلی جاده‌های ناهموار در زمستان و کمبود قابله‌های مسلکی در '
             'ولسوالی‌ها است؛ برنامهٔ تربیهٔ ۲۰۰ قابلهٔ محلی برای سال آینده آماده شده است.'),
        ],
        'title_en': 'Mobile maternal-health clinics reach remote districts',
        'excerpt_en': ('A network of mobile clinics is bringing maternal check-ups and vaccinations to '
                       'dozens of remote districts; more than 24,000 mothers have used the service in six '
                       'months.'),
        'body_en': [
            ('The mobile maternal-health programme, launched six months ago by health organisations and '
             'the public health directorate, has so far reached 32 remote districts across 12 provinces. '
             'Programme officials say more than 24,000 mothers have been examined and over 50,000 vaccine '
             'doses administered.'),
            ('Each mobile team consists of one obstetrician, two midwives, a vaccination officer and a '
             'pharmacist, visiting district centres twice a week. Services include antenatal check-ups, '
             'nutrition counselling and child vaccinations.'),
            ('Gulbakht, a mother of three in Yakawlang district, told Pamir Post she used to walk a full '
             'day for a check-up: "Now the doctor comes to our village. My third child was born without '
             'complications."'),
            ('Health officials say the main challenges are rough winter roads and the shortage of '
             'professional midwives; a programme to train 200 local midwives has been prepared for next '
             'year.'),
        ],
    },
    {
        'slug': 'kabul-islamabad-trade-water-talks',
        'category': 'politics',
        'author_fa': 'نجیب‌الله حقیار', 'author_en': 'Najibullah Haqyar',
        'published_at': '2026-12-15T18:20:00+04:30',
        'minutes': 4, 'views': 6390,
        'pattern': 'mountains', 'cover_from': '#A63A50', 'cover_to': '#E58863', 'cover_seed': 4,
        'title_fa': 'نشست اسلام‌آباد؛ افغانستان و همسایگان بر سر تجارت و آب گفت‌وگو کردند',
        'excerpt_fa': ('هیئت‌های نمایندگی افغانستان، پاکستان و کشورهای آسیای مرکزی در اسلام‌آباد دربارهٔ '
                       'تسهیل تجارت مرزی و مدیریت مشترک آب‌های مرزی گفت‌وگو کردند.'),
        'body_fa': [
            ('نشست دو روزهٔ هیئت‌های نمایندگی افغانستان، پاکستان و کشورهای آسیای مرکزی روز سه‌شنبه در '
             'اسلام‌آباد پایان یافت. شرکت‌کنندگان در یک اعلامیهٔ مشترک گفتند که بر سر تسهیل روادیدی تجارتی، '
             'کاهش تشریفات مرزی و ایجاد خط ویژهٔ گذار کالاها به تفاهم رسیده‌اند.'),
            ('در بخش دوم این نشست، موضوع مدیریت آب‌های مرزی و همکاری در پروژه‌های انرژی بررسی شد. '
             'کارشناسان می‌گویند همکاری آبی میان افغانستان و آسیای مرکزی می‌تواند الگویی برای کل منطقه '
             'باشد.'),
            ('یک عضو هیئت افغانستان به پامیر پست گفت که طرفین بر سر ایجاد کمیسیون مشترک تجاری توافق '
             'کرده‌اند که هر سه ماه یک‌بار گزارش پیشرفت را نشر کند؛ نشست بعدی در تاشکند برگزار می‌شود.'),
            ('تحلیل‌گران سیاسی می‌گویند پیوند تجارت و آب در این نشست‌ها نشان می‌دهد که دستور کار منطقه‌ای '
             'از مسائل امنیتی به سمت اقتصاد و انرژی تغییر می‌کند؛ تغییری که به نفع همهٔ کشورهای منطقه است.'),
        ],
        'title_en': 'Islamabad talks: Afghanistan and neighbours discuss trade and water',
        'excerpt_en': ('Delegations from Afghanistan, Pakistan and Central Asian states met in Islamabad '
                       'to discuss smoother border trade and joint management of transboundary waters.'),
        'body_en': [
            ('A two-day meeting of delegations from Afghanistan, Pakistan and Central Asian states ended '
             'in Islamabad on Tuesday. Participants said in a joint statement they had agreed on trade '
             'visa facilitation, fewer border formalities and a dedicated freight-corridor pilot.'),
            ('The second part of the meeting examined transboundary water management and cooperation on '
             'energy projects. Experts say water cooperation between Afghanistan and Central Asia could '
             'become a model for the whole region.'),
            ('A member of the Afghan delegation told Pamir Post the sides agreed to create a joint trade '
             'commission that would publish a progress report every three months; the next meeting will '
             'be held in Tashkent.'),
            ('Political analysts say linking trade and water in these talks signals a regional agenda '
             'shifting from security issues toward economics and energy — a change they describe as in '
             'everyone\'s interest.'),
        ],
    },
    {
        'slug': 'unga-afghanistan-aid-resolution',
        'category': 'world',
        'author_fa': 'مؤمنه عاطفی', 'author_en': 'Momana Atifi',
        'published_at': '2026-12-14T21:10:00+04:30',
        'minutes': 4, 'views': 5970,
        'pattern': 'waves', 'cover_from': '#2E6F8E', 'cover_to': '#8FD3E8', 'cover_seed': 5,
        'title_fa': 'مجمع عمومی سازمان ملل قطعنامهٔ کمک‌های بشری برای افغانستان را تصویب کرد',
        'excerpt_fa': ('مجمع عمومی سازمان ملل قطعنامه‌ای را برای گسترش کمک‌های انسانی، حمایت از کشاورزان و '
                       'تداوم برنامه‌های صحی در افغانستان تصویب کرد.'),
        'body_fa': [
            ('مجمع عمومی سازمان ملل متحد در نشست شبانهٔ خود قطعنامه‌ای را دربارهٔ وضعیت بشری افغانستان '
             'تصویب کرد که بر گسترش کمک‌های فوری، حمایت از کشاورزان خرد و تداوم برنامه‌های صحی و آموزشی '
             'تأکید دارد.'),
            ('بر اساس این قطعنامه، نهادهای بشری از خواست کمک‌های تازه برای پوشش زمستانی، به‌ویژه برای '
             'خانواده‌های برگشته‌وار و آسیب‌دیده از زلزله، حمایت می‌کنند. دفتر هماهنگی کمک‌های بشری می‌گوید '
             'بیش از نیمی از جمعیت افغانستان در سال جاری به کمک بشری نیاز دارند.'),
            ('در بخشی از این قطعنامه بر نقش نهادهای محلی و حمایت از کار سازمان‌های امدادی راه‌بردهای '
             'شده توسط زنان تأکید شده است؛ بندی که برای فعالان مدنی افغانستان مهم ارزیابی شد.'),
            ('ناظران می‌گویند اجرای عملی این قطعنامه به هماهنگی میان نهادهای بین‌المللی و نهادهای محلی '
             'بستگی دارد و آزمون واقعی آن، رسیدن کمک‌ها به ولسوالی‌های دور در ماه‌های سرد سال خواهد بود.'),
        ],
        'title_en': 'UN General Assembly adopts humanitarian resolution on Afghanistan',
        'excerpt_en': ('The UN General Assembly passed a resolution calling for expanded humanitarian aid, '
                       'support for small farmers and the continuation of health and education programmes '
                       'in Afghanistan.'),
        'body_en': [
            ('The UN General Assembly adopted a resolution on Afghanistan\'s humanitarian situation at an '
             'evening session, stressing expanded emergency aid, support for small farmers and the '
             'continuation of health and education programmes.'),
            ('Under the resolution, humanitarian agencies are urged to prioritise new winter funding, '
             'especially for returning and earthquake-affected families. The UN humanitarian coordination '
             'office says more than half of Afghanistan\'s population needs humanitarian assistance this '
             'year.'),
            ('Part of the resolution highlights the role of local organisations and support for aid '
             'delivery models led by women — a clause welcomed by Afghan civil-society activists.'),
            ('Observers say practical implementation will depend on coordination between international '
             'and local bodies, and that the real test will be whether aid reaches remote districts '
             'during the cold months.'),
        ],
    },
]

COMMENTS = [
    ('herat-saffron-record-2026', 'نادر احمدی', '', 'خبر خیلی خوبی بود. امیدوارم برند ملی زعفران هرات هرچه زودتر جهانی شود.'),
    ('herat-saffron-record-2026', 'سمیرا ج.', '', 'زعفران هرات واقعاً بی‌رقیب است؛ از دوستم در کانادا شنیدم با قیمت خوب فروش می‌رود.'),
    ('afghan-cricket-zimbabwe-series', 'Hamid Karimi', '', 'What a series! The middle-order partnership was the turning point. Well played, boys.'),
    ('afghan-cricket-zimbabwe-series', 'وحید', '', 'مبارک باد! امیدوارم سری بعدی در کابل برگزار شود.'),
    ('herat-women-saffron-cooperative', 'فرشته نوری', '', 'به‌عنوان یک زن هرات‌وار، این خبر برایم افتخارآمیز بود. دست‌مریزاد به خواهرانمان.'),
    ('herat-women-saffron-cooperative', 'Zahra M.', '', 'This is the kind of story that should be on every front page. More power to these women!'),
    ('girls-community-education-bamyan', 'محمد رضا', '', 'دختران باید درس بخوانند؛ این کلاس‌ها باید در همهٔ ولسوالی‌ها گسترش یابد.'),
    ('kabul-coders-hub', 'Omid S.', '', 'Great initiative. Remote work is a real opportunity for Afghan youth.'),
    ('bamyan-winter-festival', 'لیلا', '', 'جشنوارهٔ بامیان امسال شگفت‌انگیز بود؛ حتماً سال بعد هم می‌روم.'),
    ('mobile-maternal-health-clinics', 'دکتور سمیع', '', 'کلینیک‌های سیار برای ولسوالی‌های دور واقعاً حیاتی است؛ تداوم این برنامه مهم است.'),
]

DONATIONS = [
    ('احمد جمشیدی', '', 1000, 'برای آزادی خبر و گزارش منصفانه', False),
    ('', '', 2500, 'خبر درست، حق همهٔ ماست.', True),
    ('فاطمه رضایی', '', 500, '', False),
    ('', '', 5000, 'برای بخش اخبار زنان و قصه‌های‌شان.', True),
    ('Zalmai Khan', '', 1000, 'Keep doing real journalism.', False),
    ('Mirwais صادقی', '', 250, '', False),
    ('', '', 1500, 'از استرالیا با محبت به افغانستان.', True),
    ('نرگس حبیبی', '', 750, 'برای خبرنامهٔ صبحگاهی.', False),
    ('Sarah Miller', '', 3000, 'Bilingual reporting matters.', False),
    ('', '', 500, '', True),
]

SUBSCRIBERS = [
    ('ahmad.jamshidi@example.com', 'fa'),
    ('samira.k@example.com', 'fa'),
    ('hamid.karimi@example.com', 'en'),
    ('zahra.m@example.com', 'fa'),
    ('omid.s@example.com', 'en'),
    ('layla.h@example.com', 'fa'),
    ('sarah.m@example.com', 'en'),
    ('wahid.a@example.com', 'fa'),
]


class Command(BaseCommand):
    help = 'Seed the Pamir Post database with bilingual demo content'

    def handle(self, *args, **options):
        # Categories
        cats = {}
        for slug, fa, en, color, order, bfa, ben in CATEGORIES:
            c, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={'name_fa': fa, 'name_en': en, 'color': color,
                          'order': order, 'blurb_fa': bfa, 'blurb_en': ben},
            )
            cats[slug] = c

        # Tags
        tags = {}
        for slug, fa, en in TAGS:
            t, _ = Tag.objects.update_or_create(slug=slug, defaults={'name_fa': fa, 'name_en': en})
            tags[slug] = t

        # Articles from JSON
        data_path = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'articles.json')
        with open(data_path, encoding='utf-8') as f:
            raw = json.load(f)

        FEATURED = {'herat-saffron-record-2026', 'afghan-cricket-zimbabwe-series',
                    'kandahar-solar-plant', 'ai-summit-geneva', 'herat-women-saffron-cooperative'}
        BREAKING = {'afghan-cricket-zimbabwe-series'}

        count_new = 0
        for item in raw:
            art = Article.objects.filter(slug=item['slug']).first()
            if art is None:
                art = Article(slug=item['slug'], published_at=timezone.now())
                art.status = 'published'
                art.author = _seed_author()
                count_new += 1
            art.category = cats[item['category']]
            art.title_fa = item['fa']['title']
            art.title_en = item['en']['title']
            art.excerpt_fa = item['fa']['excerpt']
            art.excerpt_en = item['en']['excerpt']
            art.body_fa = '\n\n'.join(item['fa']['body'])
            art.body_en = '\n\n'.join(item['en']['body'])
            art.author_fa = item['author']['fa']
            art.author_en = item['author']['en']
            art.pattern = item['cover']['pattern']
            art.cover_from = item['cover']['from']
            art.cover_to = item['cover']['to']
            art.cover_seed = item['cover'].get('seed', 1)
            art.published_at = datetime.fromisoformat(item['publishedAt'])
            art.minutes = item.get('minutes', 4)
            art.views = item.get('views', 0)
            art.featured = item['slug'] in FEATURED
            art.breaking = item['slug'] in BREAKING
            art.save()
            art.tags.set([tags[s] for s in ARTICLE_TAGS.get(item['slug'], [])])

        # Extra articles (women + politics + world)
        for item in EXTRA_ARTICLES:
            art = Article.objects.filter(slug=item['slug']).first()
            if art is None:
                art = Article(slug=item['slug'], published_at=timezone.now())
                art.status = 'published'
                art.author = _seed_author()
                count_new += 1
            art.category = cats[item['category']]
            art.title_fa = item['title_fa']
            art.title_en = item['title_en']
            art.excerpt_fa = item['excerpt_fa']
            art.excerpt_en = item['excerpt_en']
            art.body_fa = '\n\n'.join(item['body_fa'])
            art.body_en = '\n\n'.join(item['body_en'])
            art.author_fa = item['author_fa']
            art.author_en = item['author_en']
            art.pattern = item['pattern']
            art.cover_from = item['cover_from']
            art.cover_to = item['cover_to']
            art.cover_seed = item['cover_seed']
            art.published_at = datetime.fromisoformat(item['published_at'])
            art.minutes = item.get('minutes', 4)
            art.views = item.get('views', 0)
            art.featured = item.get('featured', False)
            art.breaking = item.get('breaking', False)
            art.save()
            art.tags.set([tags[s] for s in ARTICLE_TAGS.get(item['slug'], [])])

        self.stdout.write(f'articles created: {count_new} (total {Article.objects.count()})')

        # Comments
        if Comment.objects.count() == 0:
            for slug, name, email, body in COMMENTS:
                a = Article.objects.get(slug=slug)
                Comment.objects.create(article=a, name=name, email=email, body=body)
            self.stdout.write(f'comments: {Comment.objects.count()}')

        # Ratings (deterministic)
        if Rating.objects.count() == 0:
            star_sets = {
                0: [5, 4, 5, 4], 1: [4, 4, 5], 2: [5, 5, 4, 4], 3: [4, 3, 5],
            }
            for i, a in enumerate(Article.objects.order_by('slug')):
                for j, s in enumerate(star_sets[i % 4]):
                    Rating.objects.create(article=a, stars=s, session_key=f'seed-{i}-{j}')
            self.stdout.write(f'ratings: {Rating.objects.count()}')

        # Donations
        if Donation.objects.count() == 0:
            for name, email, amount, message, anon in DONATIONS:
                Donation.objects.create(name=name, email=email, amount=amount,
                                        message=message, anonymous=anon)
            self.stdout.write(f'donations: {Donation.objects.count()}')

        # Subscribers
        if Subscriber.objects.count() == 0:
            for email, lang in SUBSCRIBERS:
                Subscriber.objects.create(email=email, lang=lang)
            self.stdout.write(f'subscribers: {Subscriber.objects.count()}')

        # Podcast — قسمت‌های «صدای پامیر»
        STATIC_DIR = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'static')
        PODCASTS = [
            {'slug': 'voice-of-pamir-ep-01', 'number': 1, 'audio': 'ep-01.mp3', 'duration': 1,
             'title_fa': 'صدای پامیر ۱ — هفته‌ای در یک نگاه', 'title_en': 'Voice of Pamir #1 — The week at a glance',
             'excerpt_fa': 'در اولین قسمت پادکست پامیر پست، با مهم‌ترین رویدادهای هفته آشنا می‌شویم؛ از اقتصاد تا ورزش و اجتماعی. دکمهٔ پخش را بزنید!',
             'excerpt_en': "In Pamir Post's first episode we go through the week's top stories, from economy to sports and society. Hit play!",
             'host_fa': 'تحریریهٔ پامیر پست', 'host_en': 'Pamir Post newsroom'},
            {'slug': 'voice-of-pamir-ep-02', 'number': 2, 'audio': 'ep-02.mp3', 'duration': 1,
             'title_fa': 'زعفران و لاجورد؛ دو گنج افغانستان', 'title_en': 'Saffron and lapis — two Afghan treasures',
             'excerpt_fa': 'از مزارع زعفران هرات تا معادن لاجورد بدخشان؛ داستان دو گنجی که سال‌هاست نام افغانستان را در جهان بلند کرده‌اند.',
             'excerpt_en': "From Herat saffron fields to Badakhshan lapis mines — the story of two treasures that carry Afghanistan's name to the world.",
             'host_fa': 'تحریریهٔ پامیر پست', 'host_en': 'Pamir Post newsroom'},
            {'slug': 'voice-of-pamir-ep-03', 'number': 3, 'audio': 'ep-03-en.mp3', 'duration': 1,
             'title_fa': 'صدای پامیر ۳ — به زبان انگلیسی', 'title_en': 'Voice of Pamir #3 — in English',
             'excerpt_fa': 'این قسمت برای شنوندگان انگلیسی‌زبان ضبط شده است؛ برای تمرین شنیداری هم عالی است!',
             'excerpt_en': 'This episode was recorded for our English-speaking listeners — also great listening practice!',
             'host_fa': 'Pamir Post newsroom', 'host_en': 'Pamir Post newsroom'},
        ]
        for item in PODCASTS:
            ep, _ = Podcast.objects.update_or_create(
                slug=item['slug'],
                defaults={'number': item['number'], 'title_fa': item['title_fa'], 'title_en': item['title_en'],
                          'excerpt_fa': item['excerpt_fa'], 'excerpt_en': item['excerpt_en'],
                          'host_fa': item['host_fa'], 'host_en': item['host_en'],
                          'duration': item['duration'],
                          'published_at': timezone.now() - timedelta(days=item['number'])},
            )
            if not ep.audio:
                src = os.path.join(STATIC_DIR, 'podcast', item['audio'])
                if os.path.exists(src):
                    with open(src, 'rb') as fh:
                        ep.audio.save(item['audio'], File(fh), save=True)
        self.stdout.write(f'podcast episodes: {Podcast.objects.count()}')

        # Gallery — تصویرهای مفهومی
        PHOTOS = [
            {'file': 'saffron-herat.jpg', 'order': 1,
             'title_fa': 'زعفران‌زارهای هرات', 'title_en': 'Saffron fields of Herat',
             'caption_fa': 'تصویر مفهومی: گل‌های زعفران در طلوع خورشید؛ طلای معطر هرات.',
             'caption_en': 'Concept image: saffron crocus flowers at sunrise — the golden spice of Herat.'},
            {'file': 'lapis-badakhshan.jpg', 'order': 2,
             'title_fa': 'لاجورد بدخشان', 'title_en': 'Lapis of Badakhshan',
             'caption_fa': 'تصویر مفهومی: سنگ لاجورد در بازار؛ آبیِ هزاران ساله.',
             'caption_en': 'Concept image: lapis lazuli stones at a market stall — a blue that is millennia old.'},
            {'file': 'band-e-amir.jpg', 'order': 3,
             'title_fa': 'دریاچه‌های بند امیر بامیان', 'title_en': 'Band-e-Amir lakes, Bamiyan',
             'caption_fa': 'تصویر مفهومی: آب‌های فیروزه‌ای در آغوش کوه‌های خشک.',
             'caption_en': 'Concept image: turquoise lakes nestled in arid cliffs.'},
            {'file': 'kabul-city.jpg', 'order': 4,
             'title_fa': 'کابل در غروب', 'title_en': 'Kabul at golden hour',
             'caption_fa': 'تصویر مفهومی: شهر در آغوش هندوکش، در نور طلایی غروب.',
             'caption_en': 'Concept image: the city in the arms of the Hindu Kush at golden hour.'},
            {'file': 'cricket-match.jpg', 'order': 5,
             'title_fa': 'کرکت؛ عشق ملی', 'title_en': 'Cricket, the national passion',
             'caption_fa': 'تصویر مفهومی: لحظهٔ جشن در میدان کرکت.',
             'caption_en': 'Concept image: a celebratory moment on the cricket pitch.'},
            {'file': 'carpet-bazaar.jpg', 'order': 6,
             'title_fa': 'بازار فرش کابل', 'title_en': 'Carpet bazaar of Kabul',
             'caption_fa': 'تصویر مفهومی: دست‌هنر بافندگان افغان در بازار.',
             "caption_en": "Concept image: Afghan weavers' craftsmanship at the bazaar."},
        ]
        for item in PHOTOS:
            photo = GalleryPhoto.objects.filter(title_en=item['title_en']).first()
            if photo is None:
                photo = GalleryPhoto(
                    title_fa=item['title_fa'], title_en=item['title_en'],
                    caption_fa=item['caption_fa'], caption_en=item['caption_en'],
                    order=item['order'],
                    published_at=timezone.now() - timedelta(days=item['order']),
                )
                src = os.path.join(STATIC_DIR, 'img', 'gallery', item['file'])
                with open(src, 'rb') as fh:
                    photo.image.save(item['file'], File(fh), save=True)
            else:
                photo.title_fa = item['title_fa']
                photo.caption_fa = item['caption_fa']
                photo.caption_en = item['caption_en']
                photo.order = item['order']
                photo.save()
        self.stdout.write(f'gallery photos: {GalleryPhoto.objects.count()}')

        # بازسازی فایل‌های رسانه‌ای: بعد از بازیابی DB با loaddata، رکوردها هستند
        # ولی فایل‌های داخل media/ روی دیسک نیستند (loaddata فایل کپی نمی‌کند)؛
        # اگر نسخهٔ نمونه در static/ موجود باشد، بازگردانده می‌شود.
        import shutil
        from pathlib import Path as _Path
        from django.conf import settings as _settings
        _base = _Path(_settings.BASE_DIR)
        for obj in Podcast.objects.all():
            rel = str(obj.audio.name or '')
            dest, src = _base / 'media' / rel, _base / 'static' / rel
            if rel and not dest.exists() and src.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, dest)
                self.stdout.write(f'media file restored: {rel}')
        for obj in GalleryPhoto.objects.all():
            rel = str(obj.image.name or '')
            dest = _base / 'media' / rel
            src = _base / 'static' / 'img' / rel
            if rel and not dest.exists() and src.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, dest)
                self.stdout.write(f'media file restored: {rel}')

        # Superuser — گذرواژه هرگز در کد نوشته نمی‌شود (مخزن عمومی است!).
        # ترتیب خواندن: DJANGO_SUPERUSER_PASSWORD ← فایل .admin_pw (خارج از گیت) ← تصادفی.
        if not User.objects.filter(username='admin').exists():
            from django.conf import settings as dj_settings
            pw = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')
            source = 'DJANGO_SUPERUSER_PASSWORD'
            if not pw:
                try:
                    pw = (dj_settings.BASE_DIR / '.admin_pw').read_text().strip()
                    source = '.admin_pw'
                except OSError:
                    pw = ''
            if not pw:
                import secrets as _secrets
                pw = _secrets.token_urlsafe(16)
                source = 'random'
            User.objects.create_superuser('admin', 'admin@pamirpost.af', pw)
            msg = f'superuser created: admin (password source: {source})'
            if source == 'random':
                msg += f' — password: {pw}  (فقط همین‌جا چاپ شد؛ ذخیره کنید)'
            self.stdout.write(msg)

        self.stdout.write(self.style.SUCCESS('Seed complete.'))
