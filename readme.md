# TeamFinder

Платформа для поиска единомышленников и команды для pet-проектов.
Итоговый проект: бэкенд на Django к готовому фронтенду. **Вариант 2 «Навыки»** —
навыки в профиле пользователя и фильтрация участников по навыкам.

Стек: Django 5.2, PostgreSQL 16 (в Docker), Pillow (генерация аватаров),
python-decouple (настройки из `.env`).

## Запуск проекта

Нужны Python 3.11 и Docker (Docker Desktop / docker compose).

1. **Клонирование репозитория и смена папки:**

   ```bash
   git clone https://github.com/nadia-bikbaeva/team-finder-ad.git
   cd team-finder-ad
   ```

2. **Виртуальное окружение и зависимости:**

   ```bash
   python -m venv venv
   # Windows: venv\Scripts\activate, Linux/Mac: source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Настройки:** скопируйте `.env_example` в `.env` и при необходимости
   поменяйте `DJANGO_SECRET_KEY` (генерация:
   `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`).
   Порт БД — **5436** (как в `.env_example` и `docker-compose.yml`); если он занят,
   поменяйте его в обоих файлах синхронно.

   ```bash
   cp .env_example .env
   ```

4. **База данных:**

   ```bash
   docker compose up -d
   python manage.py migrate
   ```

5. **Демо-данные** (пользователи, навыки, проекты, избранное — одной командой):

   ```bash
   python manage.py seed_demo
   ```

   Команда идемпотентна: повторный запуск не создаёт дубли.
   Альтернатива — создать суперпользователя вручную:
   `python manage.py createsuperuser` (спросит email, имя, фамилию, пароль).

6. **Сервер:**

   ```bash
   python manage.py runserver
   ```

   Сайт: [http://localhost:8000](http://localhost:8000) (корень редиректит на `/projects/list/`),
   админка: [http://localhost:8000/admin/](http://localhost:8000/admin/).

## Аккаунты после `seed_demo`

| Роль | Email | Пароль |
|---|---|---|
| Администратор (1 проект) | admin@example.com | admin12345 |
| Пользователь (навыки Python, Django; 2 проекта) | maria@yandex.ru | password |
| Пользователь (навыки JavaScript, Figma; 1 проект) | ivan@yandex.ru | password |
| Пользователь (навыки Python, React; 12 проектов) | olga@yandex.ru | password |

16 проектов — достаточно, чтобы увидеть пагинацию по 12 карточек на второй странице.
У каждого демо-пользователя, включая администратора, есть хотя бы один проект.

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

## Автор

Надия Бикбаева — [GitHub](https://github.com/nadia-bikbaeva).
