# Развёртывание Django

Для работы редактора нужны [Django с базой данных](#pythonanywhere-free) или [действующий сайт на Django](#подключение-к-существующему-сайту). Для просмотра достаточно [GitHub Pages](https://gx56q.github.io/maywalk/).

## PythonAnywhere Free

[Бесплатный тариф](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) даёт один рабочий процесс и 512 МиБ диска. Раз в месяц продлевайте работу приложения на вкладке **Web**. [SQLite](https://help.pythonanywhere.com/pages/KindsOfDatabases/) подойдёт для редких правок. При частых одновременных записях нужна серверная база.

### 1. Установите приложение

В Bash-консоли хостинга выполните команды из домашнего каталога.

```bash
cd ~
git clone https://github.com/gx56q/maywalk.git
python3.13 -m venv ~/.venvs/maywalk
source ~/.venvs/maywalk/bin/activate
cd ~/maywalk
python -m pip install --no-cache-dir -r requirements.txt
```

В **Web → Add a new web app** выберите **Manual configuration** и Python 3.13. Скопируйте домен приложения без `https://` и пути.

### 2. Сохраните настройки вне репозитория

Выполните один раз. Введите домен по запросу. Не передавайте ключ Django другим пользователям.

```bash
umask 077
mkdir -p ~/maywalk-data
read -r -p "Домен карты: " host
printf '%s' "$host" > ~/maywalk-data/host
python - <<'PY'
from pathlib import Path
import secrets

with (Path.home() / "maywalk-data/key").open("x") as key:
    key.write(secrets.token_urlsafe(64))
PY
```

### 3. Подключите базу

Выполните этот блок сейчас и в каждой новой консоли перед работой с сервером.

```bash
cd ~/maywalk
source ~/.venvs/maywalk/bin/activate
export DJANGO_SETTINGS_MODULE=config.production
export MAYWALK_HOST="$(cat ~/maywalk-data/host)"
export MAYWALK_SECRET_KEY="$(cat ~/maywalk-data/key)"
```

[Серверные настройки](config/production.py) используют `~/maywalk-data/db.sqlite3`. Без `config.production` команда `manage.py` откроет локальную базу проекта.

При первом запуске подготовьте таблицы, статику и учётную запись администратора.

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

Предупреждения `security.W005` и `security.W021` относятся к поддоменам и предзагрузке HSTS. Политика HTTPS действует только на хосте карты. Остальные предупреждения проверьте до публикации.

### 4. Настройте веб-сервер

На вкладке **Web** замените `LOGIN` на логин хостинга.

| Поле | Значение |
| --- | --- |
| Virtualenv | `/home/LOGIN/.venvs/maywalk` |
| Static files · URL | `/static/` |
| Static files · Directory | `/home/LOGIN/maywalk/staticfiles/` |
| Force HTTPS | Включено |

Откройте файл WSGI по ссылке в **Web** и замените его содержимое.

```python
import os
import sys
from pathlib import Path

home = Path.home()
data = home / "maywalk-data"
sys.path.insert(0, str(home / "maywalk"))
os.environ["MAYWALK_HOST"] = (data / "host").read_text().strip()
os.environ["MAYWALK_SECRET_KEY"] = (data / "key").read_text().strip()

from config.wsgi import application
```

Нажмите **Reload**. Проверьте по HTTPS карту `/routes/` и вход в `/admin/`. Сохраните черновик, снова нажмите **Reload** и убедитесь, что запись осталась в админке и скрыта на карте. [Выдайте доступ редактору](EDITOR.md#выдать-доступ-редактору).

<details>
<summary>Если сайт не открывается или в админке нет стилей</summary>

- Ошибка 400 — сравните домен с содержимым `~/maywalk-data/host`.
- Ошибка запуска — откройте **Web → Error log**, проверьте путь к окружению и версию Python.
- Нет стилей — проверьте `collectstatic` и путь для `/static/`. Открывайте доступ только к `staticfiles/`.

[Инструкция хостинга](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) · [Статика](https://help.pythonanywhere.com/pages/DjangoStaticFiles/) · [HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/)

</details>

## Обновление

[Подключите серверное окружение](#3-подключите-базу) и сделайте резервную копию. База содержит GPX, карточки маршрутов, пользователей и сессии.

<details>
<summary>Как сохранить и проверить копию SQLite</summary>

```bash
umask 077
python - <<'PY'
from datetime import datetime
from pathlib import Path
import sqlite3

data = Path.home() / "maywalk-data"
backup = data / datetime.now().strftime("backup-%Y%m%d-%H%M%S.sqlite3")
with sqlite3.connect((data / "db.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
    with sqlite3.connect(backup) as copy:
        db.backup(copy)
        assert copy.execute("PRAGMA integrity_check").fetchone() == ("ok",)
print(backup)
PY
```

Скачайте копию и храните её в закрытом месте вне хостинга. Проверьте восстановление на отдельном экземпляре. Поместите копию в отдельный каталог под именем `db.sqlite3`, задайте его абсолютный путь в `MAYWALK_DATA_DIR` для консоли и WSGI. Проверьте вход и скачивание GPX. Перед заменой рабочей базы остановите запись и сохраните текущую версию.

</details>

```bash
git pull --ff-only
python -m pip install --no-cache-dir -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

Нажмите **Reload**. Начальный архив загружается один раз. Новые треки из репозитория добавляйте в действующую базу через админку или миграцию данных.

## Подключение к существующему сайту

1. Скопируйте [routes/](routes/) вместе с архивом в проект на Django 5.2. Установите [зависимости](requirements.txt).
2. Добавьте `"routes"` в `INSTALLED_APPS`. Проверьте, что включены Django Admin, `django.contrib.staticfiles` и `APP_DIRS = True`.
3. В корневом `urls.py` добавьте приложение к существующим маршрутам.

```python
from django.urls import include, path

urlpatterns += [
    path("routes/", include("routes.urls")),
]
```

Выполните миграции и соберите статику сайта. Для ссылки в меню используйте `{% url 'routes:map' %}`. Сохраните настройки и WSGI основного сайта.

[К проекту](README.md) · [Руководство редактора](EDITOR.md)
