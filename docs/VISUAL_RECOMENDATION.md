# Ale & Runes — план визуального обновления

Цель — сделать поле похожим на ночную лесную поляну, где магия помогает читать бой. В первые секунды игрок должен увидеть направление движения врагов, угрозу таверне и доступное действие. Детали дерева, камня и металла проявляются при более внимательном рассмотрении.

## Утверждённое направление — 1B, 2B, 3B

- **1B.** Мрачная скандинавская сказка. Таверна с окнами цвета янтаря — тёплый ориентир среди холодных сосен и камней. Угроза приходит из бирюзового проёма портала.
- **2B.** Детализированная 2D-живопись. Проверять силуэт в размере клетки, сохранять общее направление света. Сколы, мох и гравировку сосредоточить на крупных формах по краям поля.
- **3B.** Зрелищная, управляемая магия. Самая яркая фаза приходится на попадание. Эффект локален, быстро затухает, оставляет читаемыми силуэт, полоску здоровья и статус. Формы различаются даже без цвета.

## Границы работ

Сохраняем Python, Pygame, логический кадр 1920×1080, вид сверху, существующие координаты сетки 19×13 и зоны нажатия. Уровни, рецепты, параметры волн и сохранения остаются прежними. В сетевом снимке появилось необязательное поле оформления покровителя. Числа для анимации ниже — отправные значения для визуальных проб. Новые эффекты получают данные из игры и не управляют исходом боя.

## 1. Свет и навигация — первый проход выполнен

- В `ui/field_renderer.py` рисуем свет после карты, под маршрутом и объектами. Бирюзовый источник накладываем на проём портала, янтарный — на крыльцо. Для карты без иллюстрации используем центры игровых клеток. На новой карте заново задать точки привязки света.
- Держим оттенок башни у земли, сохраняем контактную тень. Для рецепта используем две золотые дуги с ромбами. Слияние обозначено зелёным кольцом, осмотр — белым. При выборе рецепта остаётся пульсирующий контур.
- Следующая правка художника — развести фон, портал и таверну на отдельные слои. Сейчас нарисованные двери смещены от игровых клеток входа и финиша. Совместить рисунок с маршрутом за счёт каменной тропы и светового следа. Проверить на пустой карте и при застройке соседних клеток.
- Приёмка — при смене башни на стену отсвет исчезает. При обходе стены блики проходят по новому пути. Никакой свет не выходит на панели. При одновременной возможности слияния и рецепта видны оба знака.

## 2. Боевой интерфейс — первый проход выполнен, остались окна

- В `ui/ui.py` верхняя полоса, рука и статистика используют тёмную сталь и светлый текст. Золото выделяет доступный старт. Бирюзовая стрелка дублирует цвет выбора. Номер волны центрирован над картой. Шкалы урона сохраняют цвета школ, длинные подписи уступают место числам.
- Далее в том же стиле оформить подсказку башни, карточку рецепта и окно выбора. Порядок чтения — название и уровень, действие, изменение характеристик, цена или причина недоступности. Показывать реальные значения с действующими бонусами. Вынести общую рамку и шрифты в отдельный модуль только при повторном использовании в меню.
- Проверить 5 и 10 рун, отсутствие выбора, использованную перековку, восемь источников урона, «Сумерки Свартальфа», пустую статистику, бесконечные волны, готовность в кооперативе и смену скорости. Проверить наведение мышью после масштабирования и при чёрных полях по краям.

## 3. Пробный бой — первый проход реализован

В локальной сцене работают след и попадание Уруз, кайма инея Иса и разряд Мьёльнира между целями. Разряд использует время жизни существующей цепи в 10 игровых тактов. Для одиночной цели остаётся обычное попадание. Сетевой снимок не передаёт события попадания и цепных разрядов. До переноса на остальные школы проверить плотную волну в движении, паузу и ускорение.

Собрать один воспроизводимый бой с Уруз, Иса и Мьёльниром. Оставить одинаковые позиции башен и состав волны для сравнения. Сперва довести эти три эффекта, затем переносить решения на другие школы.

1. Уруз — короткий след физического снаряда с затуханием за 100–150 мс, каменная крошка при попадании. При подтверждённом критическом ударе добавить расходящиеся искры. Не запускать попадание до фактического события урона.
2. Иса — редкий иней вдоль границы ауры и холодный ободок замедленного врага. При перекрытии нескольких аур ограничить суммарную яркость. Оставить свободным центр спрайта.
3. Мьёльнир — короткий ломаный разряд к фактической цели и послесвечение на 120 мс. Исключить ложные ответвления к непоражённым целям.
4. Проверить существующие события в `game/towers/projectiles.py`, `game/core/combat_helpers.py` и отрисовку в `ui/field_renderer.py`. Переиспользовать позиции попаданий. Для декоративного разброса использовать отдельный генератор случайных чисел. Не менять порядок расчёта попаданий.
5. Приёмка — по кадру различимы физическое попадание, замедление и разряд. При скорости ×2 эффекты не накапливаются, после паузы нет всплеска частиц. При отключённых эффектах совпадают урон, здоровье и итог волны.

### Остальные базовые руны — первый проход выполнен

Эйваз оставляет капли яда, Совело даёт короткую золотую вспышку. Турисаз при попадании разбрасывает осколки, при увеличении таймера оглушения у живой цели появляется кольцо. Для Альгиз двойная стрелка обозначает бонус скорострельности, который рассчитывает игра. В сетевой игре клиент видит полёт, события попадания остаются на хосте.

Для Турисаз добавлен прозрачный спрайт `assets/images/tower-thurisaz.png`. Один рисунок используется на всех уровнях. Запрос встроенному ImageGen для воспроизведения стиля:

> One isolated Thurisaz rune tower sprite for a hand-painted Nordic dark fantasy top-down 2D game. Transparent background. Match the proportions of the other towers in the game: upright symmetrical compact silhouette about 1.4 times as tall as wide, viewed slightly from above, showing the top of a round stone base. Weathered iron bands and copper studs over chunky dark basalt blocks, a bright amber glowing thorn rune ᚦ carved in the central stone, crowned with a craggy ochre crystal flanked by two curved iron thorns. Deep cool shadows, crisp silver edge highlights from upper left, strong large shapes readable at 70 pixels. Entire tower centered, narrow transparent margins. No terrain, no floor shadow, no people, no labels, no border, no UI, no pixel art.

## 4. Объём и жизнь карты — первый проход выполнен

- В `ui/atmosphere.py` дым поднимается из трубы, окна мерцают в разных фазах, в проёме портала движутся искры. По краям поля опадают листья и хвоя. На резервной карте привязанные к иллюстрации детали отключены.
- Два слоя тумана движутся с разной скоростью. В густом тумане добавляются облака в центре. Буран и гроза усиливают ветер, меняют осадки и направление дыма. Свет от грозы привязан к событию молнии. Кровавая луна окрашивает небо над лесом. Все эффекты рисуются до маршрута и боевых объектов.
- Проверка без окна, по 1800 кадров с шагом 1/60 секунды на режим, четыре башни, три врага, три снаряда. Медиана отрисовки поля 1,49–1,72 мс, 95-й процентиль 1,97–2,61 мс. Это измерение отрисовки фиксированной сцены без симуляции боя и вывода на экран.
- Дальше проверить в плотной волне. Для движения самих ветвей нужен отдельный прозрачный слой крон, пока они остаются частью фоновой иллюстрации.

## 5. Башни, существа и слияние

- Реализовано 30 вариантов для шести базовых башен. На поле уровни I–V ограничены по высоте 55, 62, 69, 76 и 83 пикселями. Точка привязки — середина нижнего края. На карточках сохраняется максимальный размер в пределах значка. Тень и интенсивность цветного света растут с уровнем. Старый атлас и отдельный рисунок Турисаз остаются резервными.
- Три прозрачных атласа по две строки и пять уровней слева направо. При замене сверить границы в `game/media/sprites_loader.py` и выполнить `D:\python\python.exe -m unittest discover -s tests -p test_tower_levels.py`.
- Запросы встроенному ImageGen — общая часть и продолжение для каждого файла.

> Generate a professional transparent game sprite atlas, wide landscape canvas, EXACTLY TEN separate original illustrated tower sprites arranged as a precise grid of TWO rows and FIVE columns. Each horizontal row shows 5 successive visually distinct upgrade stages of the same tower, weakest at left, strongest at right. IMPORTANT: center each individual tower at horizontal positions 10%,30%,50%,70%,90% of the image. Top row baselines 46% height, lower row baselines 96%. Evenly spaced with generous empty transparent gutters. All fully visible. No overlap, NO text, NO captions, NO frame, NO tiles, NO ground shadow, NO floor beyond each small round foundation, NO background or gradient. True alpha. For Ale & Runes, moody Nordic dark fantasy, premium detailed hand-painted 2D strategy game art, punchy silhouettes legible at 70 pixels, graphite-black outlines, cold silver highlights from top left, weathered black stone, brown wood and forged iron, selectively luminous magic, bold faceted forms. Upright frontal towers seen slightly from above for a top-down board, identical camera, cylindrical bases, compact proportions. In each row: 1 small humble rune shrine on stacked stones with simple glowing core; 2 taller wood and iron reinforced post, larger core; 3 substantial carved stone tower with two broad armored shoulders; 4 tall ornate double-spired stronghold with bronze trim and bright runic accents; 5 grand mythical tower, a monumental crown with a larger brilliant magical core, dramatic flanking wings, masterful antique gold knotwork and complex stepped base. Progressively taller and wider. Keep each sprite entirely within its own cell.

- `assets/images/levels-uruz-isa.png` — TOP ROW all five Uruz: red-orange molten fire, bull horns, forge braziers and red glowing U-shaped rune. BOTTOM ROW all five Isa: icy blue frost crystal obelisks, blue icicles and bright icy vertical rune.
- `assets/images/levels-eihwaz-sowilo.png` — TOP ROW all five Eihwaz: green poisonous magical yew trees winding around stone towers, emerald venom core, luminous green runes, gnarled twisted roots and canopy. BOTTOM ROW all five Sowilo: brilliant yellow gold sun disks, golden radial sun rays like a compass mounted on the tower and bright golden zigzag rune.
- `assets/images/levels-algiz-thurisaz.png` — TOP ROW all five Algiz: deep violet protective magic, stag antlers and glowing violet forked Y-shaped rune. BOTTOM ROW all five Thurisaz: dark iron thorned stone towers, burnt copper, ochre amber crystal between sharp iron thorns, glowing orange ᚦ rune.

### Противники — визуальный проход

- 11 существ получили по четыре фазы ходьбы. У Эгира четвёртая строка листа содержит гибель в морской пене. У остальных новых существ реакция и исчезновение сделаны кодом в `ui/enemy_fx.py`. Восемь прежних атласов сохранены. Эффекты включены по списку из 19 видов. Обе крысы остаются у отдельного исполнителя.
- При выходе Хель, дракона и Эгира световая печать затухает по мере удаления от портала. Темп атаки, скорость, здоровье, время смерти и сетевой формат не менялись.
- Проверка — `D:\python\python.exe -m unittest discover -s tests -p test_enemy_fx.py`. Для проверки совместимости два вида крыс отрисованы вместе в 16 контрольных кадрах. Хеш пикселей до и после совпал.
- Запросы встроенному ImageGen для трёх атласов. К общей части добавлялся текст для соответствующего листа.

> Create an original transparent PNG game animation sprite sheet for Ale & Runes, dark Nordic fantasy. Exact SQUARE canvas, strictly FOUR equal columns by FOUR equal rows, exactly 16 separate full body sprites. Each subject centered in its own 25% by 25% cell with ample truly transparent margins on all sides; nothing overlaps any adjacent cell. Baselines at 22%,47%,72%,97%. No grids or lines, no background, no cast shadows, no lettering. Professional detailed hand-painted 2D game illustration with bold silhouette, cool silver edge highlights from upper left, high contrast, readable at 95px, realistic proportions, no pixel art. View slightly from above for a top-down strategy game, all subjects face and move LEFT in 3/4 view with chest partially visible. Each row repeats EXACT SAME original character design four times in four clearly DIFFERENT walking poses at consistent size. Column 1 forward long stride left leg forward, column 2 passing pose both feet under body with raised knee, column 3 opposite extended stride right leg forward, column 4 opposite passing pose leg lifted. Show pronounced shoulder counterrotation, body weight shift, changes in head tilt, arm swing, hair, cloth, tails and silhouette. No extra characters.

- `assets/images/enemy-walk-1.png` — Row 1: burly Nordic berserker in brown bearskin, red beard, iron bracers. Row 2: eerie green spectral revenant, tattered mossy cloak, glowing lime eyes and hands. Row 3: bulky ancient mound guardian in bronze plate, gold round shield with embossed spiral. Row 4: silver armoured Valhalla warrior with blue cape and crested iron helmet.
- `assets/images/enemy-walk-2.png` — Row 1: massive black shaggy quadruped warg, glowing red eyes with russet mane. Row 2: nimble male water spirit musician, pale hair, teal robes, carrying a small carved fiddle. Row 3: deep blue male lake demon in dark scale cloak with cyan water flowing from his hands. Row 4: low long green scaled lindworm, serpent tail, orange dorsal spikes, four short legs, no wings.
- `assets/images/enemy-walk-3.png` — Row 1: silver winged valkyrie in full plate with white feathered wings, red cloak. Row 2: Fenrir's offspring, spectral ice-blue quadruped wolf with broken glowing gold shackles. Row 3: Aegir boss, colossal sea giant king with foamy white beard, turquoise armour and coral crown, towering upright. Row 4: same sea king as row 3 in a four-frame DEATH sequence collapsing into luminous turquoise sea foam, progressively disintegrating from left to right.

### Слияние и эффекты башен
- Анимации реализованы в `ui/tower_fx.py`. Пульсация руны и навершия зависит от позиции и уровня. Шесть семейств различаются формой частиц. При установке башня вырастает от основания за 420 мс с учётом затухания. Успешное улучшение запускает печать с четырьмя метками на 800 мс, сборка рецепта — с восемью на 1100 мс. По дугам от исходных клеток движутся световые нити. Игровое действие применяется сразу.
- Сетевой клиент сравнивает последовательные снимки своего поля. При нескольких одновременных изменениях показывает появление без привязки нитей к исходным клеткам. Анимации используют реальное время, скорость игры на них не влияет. Проверки — `tests/test_tower_fx.py`.
- Приёмка — уровни различимы по контуру без цифр, у существ не прыгает тень, исчезновение исходных башен не обрывает эффект слияния.

## 6. Таверна, боссы и покровители

- Таверна реализована. Целое здание остаётся на исходной карте. При 75%, 50%, 25% и 0% здоровья под сетку ложится участок поляны с соответствующим кадром из атласа. Смена кадра мгновенная. Дым, угли, искры и свет анимируются отдельно. При лечении кадры возвращаются в обратном порядке. Проверены пороги, возврат к целому зданию и вид руин на экране поражения.

<details>
<summary>Промпты встроенного ImageGen для таверны, референс map-background.png</summary>

**tavern-damage.png**

Make a square 2 by 2 game sprite atlas on transparent background. Extract ONLY the tiny Nordic timber tavern building from bottom right of the reference painting and illustrate 4 progressive damage states of that very same tavern. No environment, no trees or landscape, no borders, text or grid lines. Four equal square cells, one tavern per cell centered horizontally, identical scale, foundations at 90 percent down each cell. Each tavern spans 88 percent cell width. Match reference closely: look down from slightly above, FRONT GABLE ON RIGHT, left side wall receding left, indigo blue dark slate shingles, ornate carved dragon heads both ends of ridge, stone chimney on LEFT, small dormer, amber diamond windows, open doorway lower right. Painterly detailed 2D game illustration in very dark midnight cool moonlight, dark brown wood and blue-black shadows, muted. Top left: slightly damaged tavern, a few missing tiles, one boarded up window and splintered wood, warm lights. Top right: same house with large ragged hole in left roof, ribs exposed, broken windows and scattered planks, light still in front attic. Bottom left: same tavern heavily damaged, broken ridge, roof caving in, orange flames emerging from roof, charred walls, door standing. Bottom right: fully collapsed cold burnt rubble, low pile of broken beams, stone foundation and few glowing embers, no roof standing. Leave empty transparency ABOVE rubble. No smoke, smoke added by game engine.

**tavern-clearing.png**

Edit this exact background painting. Remove only the tavern building, barrels and chimney in the lower right, leaving a vacant flat shadowy dark blue earthen clearing where it stood. Keep its cobbled front path, trees along right edge, rocks, portal, moon, exact scale, landscape, composition, colors, dark exposure, brush texture and every other detail unchanged. No new elements.

</details>

- Появление боссов реализовано в `ui/boss_fx.py`. В одиночной игре и на хосте свет приглушается перед выходом босса из очереди. Клиент запускает эффект при росте числа живых боссов соответствующего вида в снимке. Если один босс сменил другого того же вида между снимками, клиент не различит замену. Протокол сохранён.
- Титр на 1,45 секунды уступает место следующему боссу при быстром выходе. У Хель фиолетовые огни, у Дракона угли, у Эгира волны. Без тряски камеры и остановки боя. В верхней панели здоровье суммируется по виду живых боссов, у каждой фигуры остаётся собственная шкала.
- В `ui/patron_fx.py` реализованы четыре авторских знака для меню, портала и таверны, подсветка крон и частицы вдоль краёв карты. Без покровителя оформление поля остаётся прежним. При пожаре и обрушении знак над входом исчезает.
- Один выделяет радиус башни при наведении. Золотые искры Тора сопровождают попадания снарядов с положительным уроном. Зелёный знак Локи появляется только при подтверждённом критическом попадании с уроном. Лепестки Фрейи сопровождают восстановление здоровья в конце волны. Число показывает суммарное лечение после ограничения максимальным здоровьем.
- В кооперативе и режиме двух таверн поле `patron_view` передаёт тему хоста и до 16 последних активных эффектов на поле. Клиент заменяет их при получении снимка. Снимки без этого поля отображаются без темы. Личный выбор в меню не меняется.

## 7. Меню и завершение — первый проход в Godot выполнен

После проверки интерфейса рука использует те же изображения башен по уровням, что и поле. Уровень указан справа вверху, выбор отмечен бирюзовой стрелкой. Список действий прокручивается независимо от кнопки удаления. Сценарий `Section7Preview` проверяет десять рун, длинные значения урона, сборку, ауру Альгиз, иллюстрации и состав Рагнарёка. Кадры для сравнения — `section7-hand10`, `section7-crafting`, `section7-new-art`, `section7-aura`, `section7-recipes-end`.

Атлас `assets/images/recipe-towers-rats.png` содержит Гунгнир, Сумерки Свартальфа, Око Нидхёгга, Лук Скади, Рагнарёк и по два кадра движения маленькой и большой крысы. Координаты заданы в `TowerVisual.RECIPE_REGIONS` и `EnemyVisual.RAT_FRAMES`. Бестиарий и бой используют одни и те же изображения.

Текущая реализация в Godot 4.8 находится в `scripts/ui/MainMenu.gd`, `SettingsPanel.gd`, `PauseMenu.gd` и `scripts/battle/Battle.gd`. Ссылки на Pygame ниже описывают исходный вариант. При наведении видны бонус и штраф покровителя, клик подтверждает выбор. В лавке карточки противников расположены под портретом торговца. В книге закреплённая запись отмечена ромбом. В достижениях показаны прогресс каждой цели и общее число открытых наград. Выход из списка лобби останавливает поиск по локальной сети.

Для проверки через Godot MCP запустить `res://tests/godot/Section7Suite.tscn` командой `run_project`. Сцена запускает `TestRunner`, затем `Section7Preview` в 1920×1080 и 1280×720 и две локальные копии игры для проверки итогов кооператива. Дочерние процессы используют `--test`. Снимки хранятся в `.godot/section7-*.png`, журналы — в `.godot/suite7-*.log`. Это автоматический ввод в тестовой сцене. Для замера времени кадра отдельно запустить `Section7Preview.tscn` с `-- --test --benchmark` без фиксированной частоты кадров.

Боевые панели используют резную рамку из девяти частей. Высоту статистики задаёт `STATS_H`. Под ней отображаются здоровье таверны и управление либо свойства выбранного объекта. Для выбора дара отрисовка и обработчик клика используют одну функцию `get_card_rect`. Порядок иллюстраций в `divine-gifts.png` задан в `ui/combat_menu.py` через `GIFTS`.

<details>
<summary>Промпт встроенного ImageGen для divine-gifts.png</summary>

Square transparent sprite atlas for a premium hand painted Nordic fantasy RPG. EXACT 4 columns by 4 rows of 16 unique standalone illustrated collectible magical blessing icons. Equal size square cells. One object centered per cell, occupying 75 percent, clean transparent spacing. Jewel saturated colors, crisp strong silhouette, ornate gilded details, cinematic rim light, tactile painterly rendering, dramatic dark shadows, perfectly readable small. No text no frames no backgrounds no circles around icons no grid lines. Strict order left to right. Row 1: fiery red aurochs head with huge golden horns, long curved ivory blowing horn with blue gems, golden sun with two white feather wings, pink heart shaped glowing healing crystal held in golden vine. Row 2: green oak tree of life, ornate round Viking shield with blue gem, glowing magical anvil with embers, single luminous ice blue eye between two black raven wings. Row 3: violet glowing ancient open grimoire, golden lightning bolt bursting from purple thundercloud, large blue ice snowflake crystal, coiled green venomous serpent. Row 4: sinister emerald green grinning theatrical mask, angelic gold and white winged Viking helmet, crimson glowing carved berserker runestone, mythical short handled thunder hammer with turquoise lightning. Strict four by four evenly spaced composition.

</details>

Итоги забега в `ui/run_results.py` показывают рассвет у таверны при победе и ночные руины при поражении. В число пройденных волн входят только завершённые. Сумма серебра берётся из результата начисления. Клиент получает тройку лидеров по урону через необязательное поле `top_sources` финального снимка. Серебро хоста клиенту не показывается.

<details>
<summary>Промпт встроенного ImageGen для run-results.png</summary>

A single nearly square game art asset sheet consisting of exactly TWO separate panoramic 16:9 landscapes STACKED VERTICALLY, dividing line at exact half image height with no border, no lettering or UI. Identical location, framing and architecture across both halves, before and after. Painterly cinematic premium Nordic dark fantasy game illustration. In each scene LEFT 42% reserved for future overlay, very dark low detail framing pine trunks and deep shadow. RIGHT side shows a large iconic timber Viking tavern with steep navy shingle roof, carved dragon head finials, stone chimney on left, timber gable facing viewer, cobblestone path leading to porch, snowy pines, northern fjord and jagged mountains behind. TOP landscape VICTORY: breathtaking warm apricot sunrise breaking through misty mountains behind intact tavern, sunbeams through forest, welcoming bright golden amber windows and festive glowing lanterns, golden flecks in air, triumphant hopeful sky. BOTTOM landscape DEFEAT: the very same tavern now collapsed into a low pile of blackened beams, stone foundation and single broken chimney, small glowing embers and curling smoke, cold blue moonlit fog, heavy wintry storm clouds, snow and ash. Somber quiet sorrow. Fine tactile brushwork, richly detailed, striking silhouettes. No people, no animals, no text, no decorations between images.

</details>

Настройки и пауза используют общую раму в `ui/menu_panels.py`. В настройках сохраняется фон исходного экрана. В списке разрешений видны шесть строк, при открытии выбранное разрешение попадает в видимую область. Escape сначала закрывает список, затем возвращает к исходному экрану.

<details>
<summary>Промпт встроенного ImageGen для menu-frame.png</summary>

Single isolated square fantasy video game UI panel, front facing orthographic, transparent background outside. One empty square wooden menu plaque, fills the canvas almost to edges, dark rich carved walnut timber frame with narrow aged bronze bevels and small elegant Nordic dragon knotwork carved corners, subtle turquoise diamond gemstone inset centered in top and bottom trim. Interior entire central 82% is EMPTY extremely dark muted blue-black stained wooden planks with delicate subtle natural grain suitable for overlaid game text later, no objects or markings. Frame is slim, restrained, crisp and symmetrical. Sophisticated painterly realistic RPG inventory art with warm firelight on the bevels, golden edge highlights, deep shadows, visible craftsmanship, tactile. No text, letters, buttons, handles, dividers, logo, or symbols inside. No perspective. No scene.

</details>

Бестиарий оформлен как раскрытая книга. Слева расположен указатель, справа — выбранная запись. Наведение показывает запись, клик закрепляет её при прокрутке. Escape снимает выбор, повторное нажатие возвращает в меню. В конструкторе волн на правой странице показывается состав волны.

<details>
<summary>Промпт встроенного ImageGen для bestiary-book.png</summary>

Full screen 16:9 horizontal video game interface background, a perfectly top down orthographic view of ONE enormous open illuminated Nordic bestiary lying on a midnight dark oak tavern table. Book fills almost entire canvas width and height, symmetrical, straight edges exactly parallel with screen, narrow margins. Binding seam exactly at center x=50%. BOTH pages completely EMPTY light honey cream slightly mottled parchment, luminous even color, perfectly flat and readable over entire interior, NO text NO symbols or art in writing space. Delicate fine ink faded interlaced Scandinavian serpent and raven ornaments confined strictly to very outer 4% margins of each page, small elegant corner flourishes. Layered paper edges. Exquisite tactile oxblood leather binding with antiqued gold bronze metal corners, slim burgundy bookmark hanging out of bottom center, a few hints of candlelit table and tiny gold dust around outer edges only. Cinematic detailed hand-painted dark Nordic fantasy RPG art. No objects across pages, no lettering whatsoever, no panels, no hands.

</details>

Лавка реализована в `ui/workshop.py`. Семь постоянных улучшений слева, открытие двух противников справа. Подтверждение на карточке появляется после успешной покупки. Сумма недостающего серебра вычисляется из действующей цены.

<details>
<summary>Промпты встроенного ImageGen для лавки</summary>

**shop-hall.png**

Cinematic 16:9 widescreen full-bleed illustration for a premium hand painted Nordic fantasy RPG shop. Asymmetric composition. LEFT 53 percent is low detail very dark cool shadowy oak shelving in soft focus, reserved for later UI. RIGHT HALF features a charismatic kindly weathered elderly Norse artisan merchant with thick braided silver beard, friendly knowing smile, heavy wool mantle and copper trimmed teal leather apron, looking toward viewer, leaning on a carved oak counter. His face is at x 75% y 28%, his hands presenting a luminous cyan rune stone over a map at y 51%. Amber candle lantern on counter to his right. Behind him a firelit workshop with brass tools, stacked tomes, jars, intricate wooden dragon carvings, blue moonlight from diamond leaded window. Lower quarter is shadowed carved timber front of counter. Very detailed painterly illustrative textures, dark Nordic fairy tale, dramatic pools of amber and icy teal light, strong silhouette. No letters, no text, no interface, no borders, no animals.

**shop-icons.png**

Square transparent game icon sprite atlas. EXACT 3 by 3 grid of nine isolated standalone illustrated inventory icons, one per equal square cell, centered, uniform size each filling 80 percent of cell with transparent gaps. No frames, no tiles, no text, no labels. High-end hand painted Nordic midnight fantasy tavern RPG, vivid distinct colors, chunky readable silhouettes with gold rim light, richly modeled, clean edges, beautiful craftsmanship. Strict order. Top row left: miniature cozy Viking tavern building with glowing amber windows. Top middle: round silver and teal ornate Viking shield with glowing green healing plus at center. Top right: fiery roaring spectral red bear head. Middle left: open magic book with violet rune rising from pages. Middle center: short stone masonry wall made of chunky granite blocks with moss. Middle right: miniature tall Nordic blue crystal rune watchtower. Bottom left: leather glove holding three luminous cyan rune stones. Bottom center: single round bright silver coin seen straight on with embossed raven. Bottom right: brown leather purse spilling silver coins. All nine separate, no overlap, no grid lines.

</details>

Главное меню реализовано в `ui/tavern_menu.py`. Выбор покровителя доступен напрямую, наведение показывает условия. Левая стрелка сложности возвращает предыдущий режим. Переход при входе и выходе занимает 240 мс. Лобби сохраняет отдельный фон.

<details>
<summary>Промпты встроенного ImageGen для главного меню</summary>

**menu-hall.png**

Wide 16:9 edge-to-edge premium hand-painted fantasy game main menu background illustration, no text, no UI. Interior of a cozy Norse tavern at midnight. Asymmetrical composition: left 38 percent in deep cool navy shadow, quiet timber wall for future menu overlay. On right at 76 percent across a glorious large stone hearth with burning logs golden fire, carved dragon knotwork mantel, round shield above, little candles. Tall diamond leaded window near center with luminous turquoise moonlight, snowy pine forest beyond. Massive carved oak beams, hanging herbs, atmospheric dust. Wooden table across lower right foreground with ornate tankard of foamy ale, scattered luminous cyan rune stones on a parchment map, crisp detail and lovely brass glints. Moody dark Nordic folk tale, extraordinary tactile painterly brushwork, dramatic cool shadows balanced by rich amber firelight, cinematic depth. No people, no animals, no typography, no borders.

**menu-art.png**

Square transparent PNG UI asset sheet for a premium hand painted Nordic dark fantasy tavern game. Exactly three separate isolated assets arranged vertically with transparent gaps. TOP HALF: large wide perfectly legible ornate custom game wordmark reading exactly "ALE & RUNES" with ALE above RUNES and a small ampersand in between, sculpted warm ivory gold metallic beveled Nordic serif capitals, carved gold knotwork dragon filigree accents, tiny turquoise glowing gemstone, strong dark outline. Fill top half only. LOWER HALF: two separate long horizontal EMPTY menu buttons equal size, each very wide 8:1 shape extending almost edge to edge, straight on. First centered at 63 percent image height, antique burnished golden brass rim with honey amber stained oak wood inset, second centered at 86 percent height, dark forged steel and bronze rim with midnight navy stitched leather inset. Both with elegant chamfered ends, restrained nordic knot ornaments at ends and ample empty middle area. Absolutely no text on buttons. No background, no drop shadows outside assets.

</details>

Обновить изображения для страницы игры только после согласования игрового кадра.

## Как принимать каждый этап

1. Сохранить одинаковые кадры до и после в 1920×1080 и проверить уменьшение до 1280×720. Отдельно посмотреть 10–15 секунд движения при обычной и ускоренной игре.
2. На одном компьютере сравнить пустое поле, типичную волну и плотную застройку с несколькими аурами. После прогрева записать медиану и 95-й процентиль времени кадра за 30 секунд. Цель для 60 кадров/с — 16,7 мс на весь кадр. Если исходная сцена уже медленнее, отдельно измерить стоимость новых слоёв. Сначала сокращать декоративные частицы и площадь прозрачных поверхностей.
3. Запустить `D:\python\python.exe -m unittest discover -s tests`. До текущего прохода три проверки уже падали — две из-за отсутствующего звука attack_skadi_bow.wav и одна при удалении одной из двух башен. Отследить эти проблемы отдельно.
4. В отчёте различать снимок тестовой сцены, интерактивную проверку и измерение производительности. Следующий набор ассетов заказывать после оценки пробной сцены в движении.
