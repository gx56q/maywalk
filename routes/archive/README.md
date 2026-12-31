# Источники маршрутов

В [routes.csv](routes.csv) перечислены 28 оригинальных файлов GPX. В [history.json](history.json) хранятся координаты ещё 13 маршрутов и ссылки на карты, где их опубликовали.

Дистанции взяты из программы мероприятия. Вариант «30+3» учтён как 33 км. Для [«Именинника»](https://mayprogulka.ru/distance/2023_30km/) в 2023 году место регистрации и начало пешего трека разные. В четырёх GPX того года первый трек — меридиан 60°40′. Карта пропускает его, скачиваемый файл остаётся исходным.

Даты стартов сверены с [архивом организаторов](https://mayprogulka.ru/archive/routes_archive/) и [программой 2026 года](https://mayprogulka.ru/about/distance/). В 2013 году [велостарт прошёл 18 мая](https://eanews.ru/ekaterinburg/20130326142200/mayskuyu-progulku-v-etom-godu-rastyanut-na-dva-dnya), за день до пешей прогулки.

## 2022–2026

В архиве 21 файл GPX. Дистанции перечислены на страницах [2022](https://mayprogulka.ru/archive/routes_archive/routes2022/), [2023](https://mayprogulka.ru/archive/routes_archive/routes2023/), [2024](https://mayprogulka.ru/archive/routes_archive/routes2024/), [2025](https://mayprogulka.ru/archive/routes_archive/routes2025/) и [2026](https://mayprogulka.ru/about/distance/). Цифра после дефиса соответствует порядку публикации на сайте. Все 13 GPX за 2024–2026 годы сверены с архивом организатора. В 2024 году использованы присланные варианты с изменениями у старта и финиша. В 2025 и 2026 годах файлы совпали побайтно.

## 2020–2021

Семь оригинальных GPX с прежнего сайта организаторов сохранились в Wayback Machine. Контрольные суммы сверены с индексом архива.

За [2020 год](https://mayprogulka.ru/archive/routes_archive/routes2020/) доступны [mp2020_20.gpx](https://web.archive.org/web/20201129105149id_/https://mayprogulka.ru/wp-content/uploads/2020/09/mp2020_20.gpx), [mp2020_32.gpx](https://web.archive.org/web/20201129101754id_/https://mayprogulka.ru/wp-content/uploads/2020/09/mp2020_32.gpx), [mp2020_42.gpx](https://web.archive.org/web/20201129093552id_/https://mayprogulka.ru/wp-content/uploads/2020/09/mp2020_42.gpx).

За [2021 год](https://mayprogulka.ru/archive/routes_archive/routes2021/) доступны [mp2021_17.gpx](https://web.archive.org/web/20210928072702id_/https://mayprogulka.ru/wp-content/uploads/2021/05/mp2021_17.gpx), [mp2021_23.gpx](https://web.archive.org/web/20210928080542id_/https://mayprogulka.ru/wp-content/uploads/2021/05/mp2021_23.gpx), [mp2021_37.gpx](https://web.archive.org/web/20210928074009id_/https://mayprogulka.ru/wp-content/uploads/2021/05/mp2021_37.gpx), [mp2021_50.gpx](https://web.archive.org/web/20210928064530id_/https://mayprogulka.ru/wp-content/uploads/2021/05/mp2021_50.gpx).

## 2016, 2018, 2019

Файл [history.json](history.json) содержит координаты четырёх треков, опубликованных пользователем mayprogulka на «Иди Лесом». Ссылки ведут на карты [2016, 33 км](https://idilesom.com/ekat/places/5540), [2016, 50 км](https://idilesom.com/ekat/places/5539), [2018, 50 км](https://idilesom.com/ekat/places/5538) и [2019, 50 км](https://idilesom.com/ekat/places/5537). Оригинальных GPX для скачивания в проекте нет. У «Классики» 2016 года источник указывает 44,30 км по треку при заявленных 50 км.

## 2016–2019

Ещё восемь пеших треков в `history.json` взяты с открытых карт [профиля организатора на TTrails](https://ttrails.ru/users/mayprogulka). Для каждого сохранены координаты и ссылка на публикацию. По [программе 2017 года](https://eanews.ru/ekaterinburg/20170511155700/v-ekaterinburge-razrabotali-marshruty-mayskoy-progulki) «Классика» имеет дистанцию 50 км. В заголовке [страницы трека](https://ttrails.ru/routes/mayskaya-progulka-2017-na-20-km) написано 20 км, сама запись имеет длину 49,8 км. Названия маршрутов 2018 года на 35 км и 2019 года на 36 км описывают места по пути.

## 2013

[Веломаршрут на 20 км](https://ttrails.ru/routes/mayskaya-progulka-2013-velomarshrut-na-20-km) опубликовал vitaliy_sapunov. В [карточке организатора на Wikiloc](https://ru.wikiloc.com/marshruty-pokhod/maiskaia-progulka-2013-velomarshrut-na-20-km-84331525) также указаны 114 точек и длина 17,12 км. Координаты взяты из TTrails. Трек на 45 км в комплект не входит.

## Как добавить трек в архив

1. Сохраните GPX в этом каталоге. В имени используйте латинские буквы, цифры, дефис или подчёркивание и расширение `.gpx`. Проверьте, что файл можно публиковать целиком.
2. Добавьте строку в [routes.csv](routes.csv). Укажите имя файла, год, название, заявленную дистанцию в километрах, тип (`walk` или `bike`), место старта и число служебных треков в начале файла (`skip_tracks`, обычно 0). Последнее поле `event_date` содержит дату старта в формате `ГГГГ-ММ-ДД`. Если дата неизвестна, оставьте поле пустым.
3. Если заменяете ссылку на оригинальный GPX, удалите запись этого маршрута из [history.json](history.json). Перенесите год, дату старта, тип и заявленную дистанцию в CSV.
4. Запустите тесты и [соберите карту](../../README.md#проверки-и-изменения). Проверьте старт, финиш, разрывы линии и скачивание оригинала. Обновите число треков здесь и в основном README.

Новая сборка Pages читает архив с нуля. Для существующей базы Django загрузите файл через админку в карточке маршрута или подготовьте миграцию данных.
