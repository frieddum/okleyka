/* Presentation-only translations. Filter values and source decisions stay unchanged. */
(() => {
  'use strict';
  const requested = new URLSearchParams(location.search).get('lang');
  let saved; try { saved = localStorage.getItem('okleyka-language'); } catch (_) {}
  const lang = ['ru', 'en'].includes(requested) ? requested : saved === 'en' ? 'en' : 'ru';
  try { localStorage.setItem('okleyka-language', lang); } catch (_) {}
  document.documentElement.lang = lang;
  const words = {
    'Поиск напитка…':'Find a drink…', 'По совпадению':'Best match', 'Все виды':'All types',
    'Найти сеть…':'Find a retailer…', 'Найти страну…':'Find a country…', 'Нет совпадений':'No matches',
    'Все статусы':'All statuses',
    'Есть в другом разделе':'Found in another section',
    'В этом разделе нашлись только похожие названия.':'Only similar names were found in this section.',
    'Посмотреть безалкогольные напитки':'See alcohol-free drinks',
    'Искать в основном справочнике':'Search the main directory',
    'Для этого запроса есть совпадения в разделе «Безалкогольное».':'This search matches entries in the alcohol-free section.',
    'Для этого запроса есть совпадения в основном справочнике.':'This search matches entries in the main directory.',
    'Совпадения скрыты фильтром':'Hidden by the status filter',
    'По этим фильтрам совпадений нет':'No matches for these filters',
    'Уберите одно или несколько условий, чтобы расширить поиск.':'Remove one or more filters to see more results.',
    'Попробуйте ввести только бренд или часть названия. Если напитка нет в справочнике, его веганский статус неизвестен.':'Try just the brand or part of the name. A missing entry tells you nothing about a drink’s vegan status.',
    'по выбранным условиям':'matching your filters',
    'Пересказ ответа производителя':'Producer reply summary',
    'Повторить загрузку':'Try again',
    'Страницы каталога':'Catalogue pages', 'Да':'Yes',
    'Дата подтверждения источника':'Source date',
    "Публичная ссылка на исходный ответ отсутствует.":"No public link to the original response is available.",
    "Оклейка — справочник веганского статуса алкоголя":"Okleika \u2014 vegan status of alcoholic drinks",
    "Постоянная ссылка с источниками":"Permanent link with sources",
    "Все напитки с источниками":"All drinks with sources",
    "Все напитки":"All drinks",
    "Идентичность напитка":"Drink identity",
    "Ограничения":"Limitations",
    "Дата проверки записи":"Record review date",
    "Дата проверки каталога магазина":"Retail catalogue check date",
    "Источники":"Sources",
    "Пост в Telegram":"Telegram post",
    "Сайт производителя":"Producer website",
    "Снимок страницы":"Page captured",
    "Открыть скриншот":"Open screenshot",
    "нишевое веганство":"Nishevoe veganstvo",
    "Замечен в продаже":"Observed in retail",
    "Открыть в справочнике с фильтрами":"Open in the searchable catalogue",
    "Объём, мл":"Volume, ml",
    "Крепость, %":"Alcohol, %",
    "Безалкогольный аналог":"Alcohol-free alternative",
    "Справочник веганского статуса алкоголя":"Vegan status directory",

    "Безалкогольное — Оклейка":"Alcohol-free \u2014 Okleika",
    "Безалкогольные аналоги":"Alcohol-free alternatives",
    "до":"up to",
    'Пиво: цвет и стиль':'Beer: colour and style',
    'По явному указанию в названии. Одно пиво может быть одновременно светлым и пшеничным.':'Based on explicit wording in the product name. A beer can be both pale and wheat.',
    'Светлое':'Pale', 'Тёмное':'Dark', 'Пшеничное':'Wheat', 'Лагер':'Lager', 'Эль':'Ale', 'Стаут':'Stout', 'Портер':'Porter', 'Безалкогольное':'Alcohol-free',
    'Производители':'Producers', 'Производители — Оклейка':'Producers — Okleika',
    'Ответы на наши запросы: краткий пересказ и область действия. Разрешённые к публикации оригиналы — по ссылкам.':'Replies to our inquiries: summaries and scope. Links lead to originals published with permission.',
    'Ответ от':'Reply dated', 'Ответ о продукции':'Product reply',
    'Область действия:':'Scope:', 'Напитки в справочнике':'Drinks in the directory',
    'Оригинал ответа':'Original reply',
    'Viu Manent — Оклейка':'Viu Manent — Okleika',
    'Подробнее о подтверждении ↗':'Read the confirmation details ↗',
    'Связанные напитки в справочнике':'Related drinks in the directory',
    'Ценовой уровень':'Price level',
    'Без цены':'No price',
    'Архив':'Archive', 'Архив — Оклейка':'Archive — Okleika', 'К справочнику':'Back to directory',
    'Нет в наличии в проверенных сетях':'Out of stock at the checked retail chains',
    'Описание':'Description',
    'Неясно':'Unclear', 'Противоречие':'Conflicting evidence',
    'Доминиканская Республика':'Dominican Republic','Доминикана':'Dominican Republic','Люксембург':'Luxembourg','Черногория':'Montenegro','Исландия':'Iceland','Сингапур':'Singapore','Словакия':'Slovakia','Вьетнам':'Vietnam','Таиланд':'Thailand','Литва':'Lithuania','Тринидад и Тобаго':'Trinidad and Tobago','Никарагуа':'Nicaragua','Гватемала':'Guatemala','Латвия':'Latvia','Абхазия':'Abkhazia','Турция':'Turkey','Ливан':'Lebanon','Словения':'Slovenia','Бразилия':'Brazil','Сент-Люсия':'Saint Lucia','Филиппины':'Philippines','Игристое вино':'Sparkling wine','Аперитив':'Aperitif','Писко':'Pisco','Портвейн':'Port','Херес':'Sherry','Соджу':'Soju',
    'Наш Telegram':'Our Telegram',
    'Оклейка':'Okleika', 'Справочник':'Directory', 'Методика':'Methodology',
    'Чрезмерное употребление алкоголя вредит вашему здоровью.':'Excessive alcohol consumption is harmful to your health.',
    'Веганский статус напитка не означает, что он безопасен для здоровья. Справочник не призывает к употреблению алкоголя.':'A drink being vegan does not mean it is safe for your health. This directory does not encourage alcohol consumption.',
    'Пиво и сидр РФ':'Beer & cider (RU)',
    'Независимый справочник веганского статуса алкоголя':'Independent guide to vegan alcohol status',
    'Татспиртпром — Оклейка':'Tatspirtprom — Okleika',
    'Татспиртпром':'Tatspirtprom',
    'Кизлярский коньячный завод':'Kizlyar Cognac Distillery',
    'Кизлярский коньячный завод — Оклейка':'Kizlyar Cognac Distillery — Okleika',
    'Peter Jakob Kühn — Оклейка':'Peter Jakob Kühn — Okleika',
    'Gustave Lorentz — Оклейка':'Gustave Lorentz — Okleika',
    'Mahou — Оклейка':'Mahou — Okleika',
    'Estates Costa Lazaridi — Оклейка':'Estates Costa Lazaridi — Okleika',
    'Poças — Оклейка':'Poças — Okleika',
    'Башспирт':'Bashspirt', 'Башспирт — Оклейка':'Bashspirt — Okleika',
    'Ответ от 27.10.2026: подтверждённые позиции и исключения.':'Reply dated 27 October 2026: confirmed products and exceptions.',
    'Ответ от 26.10.2026: подтверждённые позиции и исключения.':'Reply dated 26 October 2026: confirmed products and exceptions.',
    'Ответ от 28.10.2026: подтверждённые позиции и исключения.':'Reply dated 28 October 2026: confirmed products and exceptions.',
    'Подробнее об ответе ↗':'Read the reply details ↗',
    'Все производители':'All producers',
    'Российское пиво и сидр':'Russian beer and cider', '«Российское пиво и сидр»':'Russian beer and cider',
    'Независимый справочник веганского статуса алкоголя в российских сетях':'Independent guide to the vegan status of drinks in Russian retail chains',
    'К результатам':'Skip to results', 'К тексту':'Skip to content', 'Разделы':'Navigation',
    'Поиск по названию, бренду или производителю':'Search by name, brand or producer',
    'Название, бренд или производитель':'Name, brand or producer', 'Очистить поиск':'Clear search',
    'Фильтры':'Filters', 'Закрыть фильтры':'Close filters', 'Сбросить':'Reset', 'Показать':'Show',
    'Порядок':'Sort', 'Сначала точные совпадения':'Best matches first', 'По названию':'By name',
    'Выбранные фильтры':'Selected filters', 'Страницы выдачи':'Result pages',
    'Веганское':'Vegan', 'Невеганское':'Not vegan', 'Статус':'Status', 'Сеть':'Retail chain',
    'Вид напитка':'Drink category', 'Вид не указан':'Category not specified', 'Тип':'Type',
    'Страна':'Country', 'Не указана':'Not specified', 'Цвет':'Colour', 'Сахар':'Sweetness', 'Урожай':'Vintage',
    'Вино':'Wine', 'Виски':'Whisky', 'Коньяк':'Cognac', 'Бренди':'Brandy', 'Ром':'Rum', 'Водка':'Vodka',
    'Текила':'Tequila', 'Джин':'Gin', 'Ликёр':'Liqueur', 'Ликер':'Liqueur', 'Ликёры':'Liqueurs',
    'Настойка':'Infused spirit', 'Пиво':'Beer', 'Сидр':'Cider', 'Вермут':'Vermouth', 'Сакэ':'Sake',
    'Абсент':'Absinthe', 'Граппа':'Grappa', 'Кальвадос':'Calvados', 'Арманьяк':'Armagnac', 'Прочее':'Other',
    'Односолодовый':'Single malt', 'Солодовый':'Malt', 'Бурбон':'Bourbon', 'Купажированный':'Blended', 'Зерновой':'Grain',
    'Марочный':'Vintage', 'Выдержанный':'Aged', '3 звезды':'3 stars', '4 звезды':'4 stars', '5 звёзд':'5 stars',
    'Тёмный':'Dark', 'Золотой':'Gold', 'Светлый':'Light', 'Перцовая':'Pepper', 'Кедровая':'Pine nut',
    'Хлебная':'Grain', 'Ягодная':'Berry', 'Фруктовая':'Fruit', 'Белое':'White', 'Красное':'Red', 'Розовое':'Rosé', 'Оранжевое':'Orange',
    'Брют':'Brut', 'Экстра брют':'Extra brut', 'Сухое':'Dry', 'Полусухое':'Semi-dry', 'Полусладкое':'Semi-sweet', 'Сладкое':'Sweet',
    'Тихое':'Still', 'Игристое':'Sparkling', 'Найти страну':'Find a country', 'Свернуть':'Show less',
    'Сбросить фильтры':'Reset filters', 'Все фильтры':'All filters', 'Все сети':'All chains', 'Сбросить всё':'Reset all',
    'Показать все статусы':'Show all statuses', 'Ничего не нашлось':'No results',
    'По этому запросу и фильтрам записей нет. В справочнике только позиции с проверенным решением, поэтому отсутствие напитка ничего не говорит о его статусе.':'No entries match this search and these filters. Only reviewed decisions are included; a missing drink tells you nothing about its vegan status.',
    'Предыдущая страница':'Previous page', 'Следующая страница':'Next page', '← К списку':'← Back to results',
    'Запись не найдена':'Entry not found', 'Запись не найдена — Оклейка':'Entry not found — Okleika',
    'Возможно, данные обновились и этой записи больше нет. Позиции каталогов без проверенного решения в справочнике не публикуются. Попробуйте найти напиток через поиск.':'The data may have changed and this entry may no longer exist. Only entries with reviewed decisions are published. Try searching for the drink.',
    'Бренд':'Brand', 'Производитель':'Producer', 'Вид':'Category', 'Объём':'Volume', 'Крепость':'ABV',
    'Почему':'Reason', 'Область действия':'Scope', 'Упаковка':'Packaging', 'Источник:':'Source:', 'Дата копирования':'Date copied',
    'То же название в этой сети':'Same name in this chain', 'Статус между этими записями не переносится.':'The status of one entry does not apply to the others.',
    'Не удалось загрузить данные':'Could not load the data', 'Не удалось загрузить данные.':'Could not load the data.',
    'Файлы справочника не загрузились. Проверьте соединение и обновите страницу.':'The directory could not be loaded. Check your connection and refresh the page.',
    'Вам уже есть 18 лет?':'Are you 18 or older?', 'Сайт содержит сведения об алкогольной продукции и предназначен только для совершеннолетних.':'This site contains information about alcoholic drinks and is for adults only.',
    'Да, мне есть 18':'Yes, I am 18 or older', 'Нет':'No', 'Сайт доступен только с 18 лет.':'You must be 18 or older to access this site.',
    'Наверх страницы':'Back to top', 'Загружаю…':'Loading…', 'Ответ пивоварни':'Producer’s response', 'Не удалось загрузить список.':'Could not load the list.',
    'Проверьте состав на этикетке.':'Check the ingredients on the label.',
    'Даже у веганских пивоварен бывают сорта с лактозой (молочные стауты, «милкшейк»-IPA), мёдом, а у крафтовых — даже с мясом, рыбой, устрицами или беконом. Ответ пивоварни касается осветления и фильтрации, а не каждого рецепта.':'Even breweries using vegan production methods may make recipes with lactose (milk stouts or milkshake IPAs), honey, meat, fish, oysters or bacon. A brewery’s response about fining and filtration does not cover every recipe.',
    'Пивоварни и сидродельни, которые ответили, что не используют животные вещества при производстве и фильтрации. Ассортимент у них меняется часто, поэтому здесь ответы целиком, а не отдельные бутылки. Исключения из ответа указаны у каждой.':'Breweries and cider makers that report using no animal-derived substances in production and filtration. Their ranges change often, so this page lists producer responses rather than individual bottles. Each entry includes the exceptions stated in the response.',
    'Здесь только позиции с сохранённым решением. Позиции каталогов без проверки не публикуются.':'Only entries with a saved, reviewed decision are published.',
    'По названию в карточке сети. Позиции без такого указания здесь не учитываются.':'Based on the retailer’s product name. Entries without this detail are not included in this filter.',
    'Цвет и сахар — по карточке сети, названию или сорту винограда. Вина без этих сведений в фильтрах не участвуют.':'Colour and sweetness come from the retail listing, name or grape variety. Wines without these details are not included in these filters.',
    'Россия':'Russia','Франция':'France','Италия':'Italy','Испания':'Spain','Германия':'Germany','Португалия':'Portugal','Чили':'Chile','Аргентина':'Argentina','ЮАР':'South Africa','Австралия':'Australia','Новая Зеландия':'New Zealand','США':'USA','Австрия':'Austria','Грузия':'Georgia','Армения':'Armenia','Великобритания':'United Kingdom','Шотландия':'Scotland','Ирландия':'Ireland','Бельгия':'Belgium','Чехия':'Czechia','Польша':'Poland','Нидерланды':'Netherlands','Япония':'Japan','Мексика':'Mexico','Канада':'Canada','Швеция':'Sweden','Финляндия':'Finland','Дания':'Denmark','Норвегия':'Norway','Греция':'Greece','Венгрия':'Hungary','Румыния':'Romania','Болгария':'Bulgaria','Молдова':'Moldova','Сербия':'Serbia','Китай':'China','Индия':'India','Куба':'Cuba','Ямайка':'Jamaica','Барбадос':'Barbados','Израиль':'Israel','Уругвай':'Uruguay',
    'запись':'entry','записи':'entries','записей':'entries',
    "«Оклейка» самостоятельно запрашивает производителей о составе напитков и материалах, используемых при производстве, осветлении и фильтрации.":"Okleika contacts producers directly about drink ingredients and materials used in production, fining and filtration.",
    "Для каждой позиции проверяем, что ответ относится именно к этому напитку: учитываем линейку, год выпуска, место производства и названные исключения. Ответ об отдельном продукте или линейке не распространяем на весь бренд.":"For each entry, we check that the response covers that particular drink, including its range, production year, production site and any stated exceptions. A response about one product or range is not applied to the entire brand.",
    "В карточке приводим дату, краткое изложение и область действия ответа. Согласованные с производителем тексты или выдержки публикуем на отдельных страницах и даём ссылки из карточек.":"Each entry includes the response date, a summary and its scope. Texts or excerpts approved by the producer are published on separate pages linked from the entries.",
    "В поле «Производитель» указываем изготовителя напитка. Если сведения получены от представителя бренда, это отдельно отмечаем в описании источника.":"The Producer field identifies the drink’s manufacturer. If information comes from a brand representative, this is stated separately in the source description.",
    "Позиции с магазинами и без":"Entries with and without retailers",
    "Сначала в справочнике показаны напитки, найденные в проверенных каталогах сетей. Подтверждённые веганские позиции без привязки к магазинам идут следом, по алфавиту, и тоже доступны через поиск. Количество позиций с магазинами и без них показываем отдельно.":"Drinks found in the retail catalogs we have checked appear first. Confirmed vegan entries without retailer links follow in alphabetical order and can also be found through search. Entries with and without retailers are counted separately.",
    "Также используем":"We also use",
    "и":"and",
    "и другие сторонние ресурсы.":"and other third-party resources.",
    'Как устроен справочник':'How the directory works', 'Статусы':'Statuses', 'Почему «оклейка»':'Why “Okleika”?', 'Источники':'Sources', 'Чего здесь нет':'What is not included', 'Покрытие по сетям':'Coverage by retail chain', 'С решением':'Reviewed', 'Из них веганских':'Of which vegan',
    'Здесь только напитки из российских сетей, по которым есть проверенное решение о веганском статусе:':'This directory includes drinks listed by Russian retail chains with a reviewed vegan-status decision:',
    'Производитель сообщает, что животные продукты не используются.':'The producer reports that no animal-derived products are used.',
    'Используются продукты животного происхождения, например желатин или рыбий клей для осветления.':'Animal-derived products are used, such as gelatin or isinglass for fining.',
    'Вино, пиво и сидр часто осветляют, то есть оклеивают. Иногда для этого берут желатин, рыбий клей, казеин или яичный белок. На этикетке это не пишут, поэтому статус выясняют у производителя.':'Okleika is Russian for fining. Wine, beer and cider are often clarified using gelatin, isinglass, casein or egg white. These processing aids may not appear on the label, so we rely on the producer’s response.',
    'Решения опираются на ответы производителей, опубликованные на Barnivore и':'Decisions rely on producer responses published on Barnivore and',
    ', и на сайты производителей. Если ответ производителя расходится с плашкой Barnivore, верен ответ производителя. Ответ об одной линейке не переносится на весь бренд: в карточке указано, на что он распространяется. Если на Barnivore нет записи о самой бутылке, она публикуется, только когда производитель ответил про всю свою продукцию.':', as well as producers’ websites. If a producer’s response differs from the Barnivore badge, the response takes priority. A statement about one range is not applied to the whole brand: each entry states its scope. If Barnivore has no entry for the bottle itself, it is included only when the producer’s response covers its entire range.',
    'В поле «Производитель» указана компания, которая ответила на запрос, а не поставщик или импортёр из карточки сети.':'The Producer field identifies the company that answered the inquiry, rather than the supplier or importer listed by the retailer.',
    'Напитков без проверенного решения и напитков, по которым нет однозначного ответа производителя: если ответ касается другого продукта, источники противоречат друг другу, компания отказывается отвечать или найден только производитель с похожим названием. Если напитка нет в справочнике, это ничего не говорит о его статусе. Точных цен и наличия в отдельных магазинах здесь нет.':'We exclude drinks without a reviewed decision or a clear producer response: responses about another product, conflicting sources, refusals to answer, and matches to a different producer with a similar name. Absence from this directory says nothing about a drink’s vegan status. Exact prices and current availability in individual shops are not listed.',
    'Бутылок, произведённых в России по лицензии зарубежного бренда, если нет ответа самого российского завода. Ответ зарубежного производителя к ним не относится. Российские вина и крепкое с ответом производителя публикуются как обычные позиции, а пивоварни собраны на отдельной странице':'Bottles made in Russia under licence from a foreign brand are excluded unless the Russian factory itself has responded. The foreign producer’s response does not apply to them. Russian wines and spirits with a producer response appear as individual entries; breweries are listed on the separate page',
    'Нашли ошибку, знаете ответ производителя или хотите добавить позицию? Напишите на':'Found an error, have a producer response, or want to suggest a drink? Email'
  };
  const content = window.CONTENT_EN || {};
  const english = s => words[s] || content[s] || s;
  function translate(s) {
    if (lang !== 'en') return s;
    const key = s.trim();
    if (/^(?:Ориентировочный )?Ценовой уровень [1-5] из 5/.test(key) || /^≈? *\$+ · /.test(key)) {
      return s.replace('Ориентировочный ', 'Estimated ').replace(/Ценовой уровень (\d) из 5/, 'Price level $1 of 5')
        .replace(' · набор', ' · gift set').replace(/ мл$/, ' ml');
    }
    if (Object.hasOwn(words, key)) return s.replace(key, () => words[key]);
    if (Object.hasOwn(content, key)) return s.replace(key, () => content[key]);
    return s.replace(/Точного совпадения нет, показаны похожие написания:/g, 'No exact match; showing similar spellings:').replace(/Похожее написание не означает, что это тот же напиток./g, 'Similar spelling does not establish that this is the same drink.').replace(/Решение пересмотрено, раньше было «(.+)»./g, (_, v) => 'Decision revised; previously “' + english(v) + '”.').replace(/Ещё ([\d\s ]+) совпадени[еяй] с другими статусами/g, '$1 more matches with other statuses').replace(/невеганское:/g, 'not vegan:').replace(/веганское:/g, 'vegan:').replace(/(январь|февраль|март|апрель|май|июнь|июль|август|сентябрь|октябрь|ноябрь|декабрь) (\d{4})/g, (_, m, y) => ({январь:'January',февраль:'February',март:'March',апрель:'April',май:'May',июнь:'June',июль:'July',август:'August',сентябрь:'September',октябрь:'October',ноябрь:'November',декабрь:'December'}[m]) + ' ' + y).replace(/^(\s*)Показать все \((\d+)\)(\s*)$/, '$1Show all ($2)$3')
      .replace(/Показать ([\d\s ]+) (запись|записи|записей)/g, 'Show $1 entries')
      .replace(/([\d\s ]+) (запись|записи|записей)/g, '$1 entries')
      .replace(/^(\d[\d\s ]*–[\d\s ]+) из /, '$1 of ')
      .replace(/^Страница (\d+)( \/ \d+)?$/, 'Page $1$2')
      .replace(/^до (\d+(?:,\d+)?)$/, (_, v) => 'up to ' + v.replace(',', '.'))
      .replace(/^(\s*—\s*)(Веганское|Невеганское)$/, (_, sep, v) => sep + english(v))
      .replace(/^урожай (\d+)$/, 'vintage $1')
      .replace(/^Тип: (.+)$/, (_, v) => 'Type: ' + (words[v[0].toUpperCase()+v.slice(1)] || v))
      .replace(/^Найти в списке «(.+)»$/, (_, v) => 'Search ' + english(v))
      .replace(/^Убрать фильтр «(.+)»$/, (_, v) => 'Remove “' + english(v) + '” filter')
      .replace(/^Убрать фильтр (.+): (.+)$/, (_, a, b) => 'Remove filter: ' + english(b))
      .replace(/^(\d[\d., ]*)\s*мл$/, '$1 ml').replace(/^(\d[\d., ]*)\s*л$/, '$1 L')
      .replace(/Оклейка — веганский статус алкоголя в российских сетях/g, 'Okleika — vegan status of drinks in Russian retail chains')
      .replace(/Методика — Оклейка/g, 'Methodology — Okleika').replace(/Российское пиво и сидр — Оклейка/g, 'Russian beer and cider — Okleika');
  }
  function apply(root = document.body) {
    if (lang !== 'en' || !root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (n.parentElement.closest('script,style,[data-original]')) continue;
      const value = translate(n.nodeValue); if (value !== n.nodeValue) n.nodeValue = value;
    }
    root.querySelectorAll('[aria-label],[placeholder],[title]').forEach(el => {
      for (const attr of ['aria-label','placeholder','title']) if (el.hasAttribute(attr)) el.setAttribute(attr, translate(el.getAttribute(attr)));
    });
    document.title = translate(document.title);
  }
  window.I18N = { lang, t: translate, en: english, apply, selector };
  function selector() {
    const group = document.createElement('div');
    group.className = 'language-picker';
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', 'Language / Язык');
    for (const [code, name] of [['ru', 'Русский'], ['en', 'English']]) {
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'language-flag';
      button.title = name; button.setAttribute('aria-label', name);
      button.setAttribute('aria-pressed', String(lang === code));
      button.lang = code; button.textContent = name;
      button.addEventListener('click', () => {
        if (lang === code) return;
        const url = new URL(location.href); url.searchParams.set('lang', code); location.assign(url);
      });
      group.appendChild(button);
    }
    return group;
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.querySelector('.nav')?.appendChild(selector());
    document.querySelectorAll('a[href="./"],a[href="nonalcoholic.html"],a[href="beer.html"],a[href="method.html"],a[href="method.html#fining"],a[href="producers.html"]').forEach(a => {
      const [path, hash] = a.getAttribute('href').split('#');
      a.setAttribute('href', path + '?lang=' + lang + (hash ? '#' + hash : ''));
    });
    document.querySelectorAll('a[data-lang-link]').forEach(a => {
      const url = new URL(a.getAttribute('href'), location.href);
      url.searchParams.set('lang', lang);
      a.setAttribute('href', url.pathname + url.search + url.hash);
    });
    apply();
    document.querySelectorAll('[data-producer-index]').forEach(list => {
      const collator = new Intl.Collator(lang, { sensitivity: 'base', numeric: true });
      list.append(...Array.from(list.children).sort((a, b) =>
        collator.compare(a.textContent.trim(), b.textContent.trim())));
    });
  });
})();
