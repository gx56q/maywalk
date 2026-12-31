# Развёртывание Django

Этот вариант подходит для небольшой редакции с редкими изменениями. На одном домене будут доступны карта `/routes/`, админка `/admin/` и опубликованные файлы `/routes/gpx/<имя>`. Для просмотра статической карты достаточно [GitHub Pages](https://gx56q.github.io/maywalk/).

## PythonAnywhere Free

На [бесплатном тарифе](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) доступны одно приложение, один рабочий процесс и 512 МиБ диска. Срок работы веб-приложения нужно продлевать каждый месяц на вкладке **Web**. Следите за свободным местом и храните резервную копию вне хостинга.

[SQLite доступна на бесплатном тарифе](https://help.pythonanywhere.com/pages/KindsOfDatabases/). Провайдер предупреждает об ограничениях сетевой файловой системы. Для нескольких рабочих процессов и частых одновременных записей выбирайте серверную СУБД.

### 1. Подготовить окружение

Откройте Bash-консоль хостинга. В примере используется Python 3.13. Выберите ту же версию при создании веб-приложения.

```bash
cd ~
git clone https://github.com/gx56q/maywalk.git
python3.13 -m venv ~/.venvs/maywalk
source ~/.venvs/maywalk/bin/activate
cd ~/maywalk
python -m pip install --no-cache-dir -r requirements.txt
```

В разделе **Web** создайте приложение через **Manual configuration**. Скопируйте выданное доменное имя без `https://` и пути.

### 2. Отделить данные от кода

Выполните один раз. После приглашения введите доменное имя. Команды создают закрытый каталог и случайный ключ за пределами репозитория.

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

В каждой новой Bash-консоли перед командами управления выберите окружение сервера.

```bash
cd ~/maywalk
source ~/.venvs/maywalk/bin/activate
export DJANGO_SETTINGS_MODULE=config.production
export MAYWALK_HOST="$(cat ~/maywalk-data/host)"
export MAYWALK_SECRET_KEY="$(cat ~/maywalk-data/key)"
```

[Серверные настройки](config/production.py) требуют домен и постоянный ключ. Путь базы по умолчанию — `~/maywalk-data/db.sqlite3`. На своём сервере можно задать абсолютный путь к другому постоянному каталогу через `MAYWALK_DATA_DIR`. Укажите его и в консоли, и в процессе WSGI.

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

Приложение требует HTTPS и защищённых cookie. Срок HSTS для хоста карты составляет один час. Проверка Django сообщает `security.W005` и `security.W021` — политика не распространяется на поддомены, предзагрузка HSTS отключена. Решение об этих параметрах принимает владелец домена. Другие предупреждения разберите до публикации.

### 3. Подключить WSGI и статику

На вкладке **Web** укажите виртуальное окружение `/home/LOGIN/.venvs/maywalk`. Вместо `LOGIN` подставьте имя учётной записи хостинга. В файле WSGI по ссылке из панели оставьте следующий код.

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

В **Static files** сопоставьте URL `/static/` с каталогом `/home/LOGIN/maywalk/staticfiles/`. Не открывайте доступ к каталогу базы или ко всему репозиторию. Включите **Force HTTPS** и нажмите **Reload**.

### 4. Проверить публикацию

Откройте `/routes/` и `/admin/` по HTTPS. Войдите в админку и [выдайте редактору права](EDITOR.md#выдать-доступ-редактору). Сохраните черновик, перезагрузите приложение через **Reload** и убедитесь, что запись осталась в админке и скрыта на публичной карте.

Если админка открылась без стилей, проверьте `collectstatic` и сопоставление `/static/`. При ошибке 400 сравните адрес в браузере с содержимым `~/maywalk-data/host`. Ошибки запуска доступны в **Web → Error log**.

[Развёртывание Django](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) · [Статические файлы](https://help.pythonanywhere.com/pages/DjangoStaticFiles/) · [HTTPS](https://help.pythonanywhere.com/pages/ForcingHTTPS/)

## Резервная копия и обновление

База содержит карточки маршрутов, GPX, пользователей и сессии. Перед обновлением сделайте согласованную копию через SQLite. Пример использует стандартный каталог данных.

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

Скачайте копию и храните её в закрытом месте. Для проверки восстановления используйте отдельный каталог с копией под именем `db.sqlite3`. Укажите этот каталог в `MAYWALK_DATA_DIR` у тестового экземпляра, проверьте список, вход редактора и скачивание трека. Перед заменой рабочей базы остановите запись и сохраните текущую версию.

Для обновления откройте консоль с [окружением сервера](#2-отделить-данные-от-кода), затем обновите код и базу.

```bash
git pull --ff-only
python -m pip install --no-cache-dir -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

Нажмите **Reload**. Повторный запуск миграций не загружает начальный архив заново. Изменения в файлах архива для Pages нужно перенести в существующую базу через админку или отдельную миграцию данных.

## Подключение к существующему сайту

Скопируйте пакет [routes](routes/) с архивом в проект на Django 5.2. Установите [зависимости](requirements.txt) и добавьте `"routes"` в `INSTALLED_APPS`. Понадобятся Django Admin, `django.contrib.staticfiles` и поиск шаблонов внутри приложений (`APP_DIRS = True`).

В корневом `urls.py` добавьте маршрут к существующему списку.

```python
from django.urls import include, path

urlpatterns += [
    path("routes/", include("routes.urls")),
]
```

Выполните миграции и соберите статические файлы сайта. В меню используйте `{% url 'routes:map' %}`. Сайт продолжает использовать свои настройки и WSGI.

[К проекту](README.md) · [Руководство редактора](EDITOR.md)
