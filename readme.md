# TeamFinder

Платформа для поиска единомышленников и команды для pet-проектов.
Итоговый проект: бэкенд на Django к готовому фронтенду. **Вариант 2 «Навыки»** —
навыки в профиле пользователя и фильтрация участников по навыкам.

Стек: Django 5.2, PostgreSQL 16 (в Docker), Pillow (генерация аватаров),
python-decouple (настройки из `.env`).

## Запуск проекта

Нужны Python 3.11 и Docker (Docker Desktop / docker compose).

1. **Виртуальное окружение и зависимости:**

   ```bash
   python -m venv venv
   # Windows: venv\Scripts\activate, Linux/Mac: source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Настройки:** скопируйте `.env_example` в `.env` и при необходимости
   поменяйте `DJANGO_SECRET_KEY` (генерация:
   `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`).
   `TASK_VERSION=2` уже задан — используются шаблоны `templates_var2`.
   Порт БД — **5436** (как в `.env_example` и `docker-compose.yml`); если он занят,
   поменяйте его в обоих файлах синхронно.

   ```bash
   cp .env_example .env
   ```

3. **База данных:**

   ```bash
   docker compose up -d
   python manage.py migrate
   ```

4. **Демо-данные** (пользователи, навыки, проекты, избранное — одной командой):

   ```bash
   python manage.py seed_demo
   ```

   Команда идемпотентна: повторный запуск не создаёт дубли.
   Альтернатива — создать суперпользователя вручную:
   `python manage.py createsuperuser` (спросит email, имя, фамилию, пароль).

5. **Сервер:**

   ```bash
   python manage.py runserver
   ```

   Сайт: http://localhost:8000 (корень редиректит на `/projects/list/`),
   админка: http://localhost:8000/admin/.

## Аккаунты после `seed_demo`

| Роль | Email | Пароль |
|---|---|---|
| Администратор | admin@example.com | admin12345 |
| Пользователь (навыки Python, Django; 2 проекта) | maria@yandex.ru | password |
| Пользователь (навыки JavaScript, Figma; 1 проект) | ivan@yandex.ru | password |
| Пользователь (навыки Python, React; 12 проектов) | olga@yandex.ru | password |

15 проектов — достаточно, чтобы увидеть пагинацию по 12 карточек на второй странице.

## Автотесты

```bash
python manage.py test
```

45 тестов: модели (аватары, связи, уникальность), формы (телефон, GitHub-ссылки,
регистрация), вьюхи и JSON-эндпоинты (навыки, участие, избранное, завершение
проекта), матрица прав и пагинация.

## Основные адреса

- `/projects/list/` — главная: проекты от новых к старым, пагинация 12;
- `/projects/<id>/` — страница проекта: участники, «Участвовать», «Завершить проект» (автор), избранное;
- `/projects/create-project/`, `/projects/<id>/edit/` — создание/редактирование проекта;
- `/projects/favorites/` — избранное пользователя;
- `/users/list/` — участники: фильтр `?skill=<название>`, пагинация 12;
- `/users/<id>/` — профиль: контакты, навыки (владелец управляет без перезагрузки страницы), проекты;
- `/users/register/`, `/users/login/`, `/users/logout/`, `/users/edit-profile/`, `/users/change-password/`;
- JSON API: `GET /users/skills/?q=`, `POST /users/<id>/skills/add/`,
  `POST /users/<id>/skills/<skill_id>/remove/`, `POST /projects/<id>/complete/`,
  `POST /projects/<id>/toggle-participate/`, `POST /projects/<id>/toggle-favorite/`.

## Заметки для ревьюера

Изменения относительно стартового набора и ТЗ:

1. **Шаблоны `templates_var2` доработаны** (ТЗ разрешает менять файлы):
   - `includes/project-card.html` — добавлена иконка «Добавить в избранное»
     для авторизованных (в заготовке её не было, хотя CSS и JS готовы);
   - `projects/project-details.html` — добавлена та же иконка и подключён
     `includes/project-fav-toggle.js`;
   - `includes/header.html` — в боковое меню добавлена ссылка «Избранное».
   Папки `templates_var1` и `templates_var3` удалены как не относящиеся к варианту 2.
2. **Телефон** в модели `User` допускает `NULL` до заполнения профиля: форма
   регистрации по ТЗ содержит только имя, фамилию, email и пароль, а уникальность
   телефона не позволила бы хранить одинаковые пустые строки. В форме
   редактирования профиля телефон валидируется (`8XXXXXXXXXX` / `+7XXXXXXXXXX`,
   нормализация к `+7`, уникальность в обоих форматах).
3. **Сортировка `/users/list/`** — по id (в порядке добавления), как требует
   раздел «Рекомендации по реализации» для варианта 2; базовое описание ТЗ
   говорит «от новых к старым» — следую более конкретной рекомендации.
4. **Права администратора** над любыми проектами и аккаунтами реализованы через
   Django-админку (`/admin/`): смена пароля любого пользователя, блокировка
   (`is_active`), создание/удаление аккаунтов, редактирование/удаление любых
   проектов. Фронтовые кнопки «Редактировать»/«Завершить проект» видны только
   владельцу — как в шаблонах заготовки.
5. **Ответ `POST /users/<id>/skills/add/`** содержит и ключи ТЗ
   (`skill_id`, `created`, `added`), и ключи, которые ожидает `static/js/skills.js`
   (`id`, `name`) — чтобы фронтенд работал без правок.
6. **Порт БД 5436**: в `.env_example` он изначально отличался от маппинга в
   `docker-compose.yml` (`5432:5432`); маппинг приведён к `5436:5432`.
7. Аватар при создании пользователя генерируется Pillow: первая буква имени
   на случайном пастельном фоне (шрифт из `static/fonts`).
8. Добавлена команда `python manage.py seed_demo` для быстрого развёртывания
   демо-данных (см. выше).

Опциональные пункты ТЗ (Dockerfile для Django и GitHub Actions) не выполнялись.
