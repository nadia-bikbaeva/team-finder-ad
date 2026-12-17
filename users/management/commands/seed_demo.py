from django.core.management.base import BaseCommand

from projects.models import Favorite, Project
from users.models import Skill, User

DEMO_USERS = [
    ("admin@example.com", "Admin", "Adminov", "admin12345", True, None),
    ("maria@yandex.ru", "Мария", "Иванова", "password", False, "+79123456789"),
    ("ivan@yandex.ru", "Иван", "Петров", "password", False, "+79223456789"),
    ("olga@yandex.ru", "Ольга", "Сидорова", "password", False, "+79333456789"),
]

SKILLS = [
    "Python",
    "Django",
    "JavaScript",
    "Figma",
    "PostgreSQL",
    "Docker",
    "React",
    "Go",
]


class Command(BaseCommand):
    help = "Создаёт демо-пользователей, навыки и проекты для проверки проекта"

    def handle(self, *args, **options):
        users = {}
        for email, name, surname, password, is_super, phone in DEMO_USERS:
            user = User.objects.filter(email=email).first()
            if user is None:
                if is_super:
                    user = User.objects.create_superuser(email, name, surname, password)
                else:
                    user = User.objects.create_user(
                        email, name, surname, password, phone=phone
                    )
            users[email] = user

        skills = {name: Skill.objects.get_or_create(name=name)[0] for name in SKILLS}
        users["maria@yandex.ru"].skills.add(skills["Python"], skills["Django"])
        users["ivan@yandex.ru"].skills.add(skills["JavaScript"], skills["Figma"])
        users["olga@yandex.ru"].skills.add(skills["Python"], skills["React"])

        maria = users["maria@yandex.ru"]
        ivan = users["ivan@yandex.ru"]
        olga = users["olga@yandex.ru"]

        projects = [
            (maria, "TeamFinder", "Платформа для поиска команды для pet-проектов."),
            (maria, "Чат-бот расписания", "Бот, который присылает расписание занятий."),
            (ivan, "Дизайн-система", "Набор компонентов и гайдлайны для интерфейсов."),
        ]
        projects += [
            (olga, f"Учебный проект {i}", f"Описание учебного проекта номер {i}.")
            for i in range(1, 13)
        ]
        projects.append(
            (
                users["admin@example.com"],
                "Проект платформы",
                "Служебный проект команды платформы.",
            )
        )
        created = []
        for owner, name, description in projects:
            project, _ = Project.objects.get_or_create(
                name=name,
                owner=owner,
                defaults={
                    "description": description,
                    "github_url": "https://github.com/nadia-bikbaeva/team-finder-ad",
                },
            )
            project.participants.add(owner)
            created.append(project)

        teamfinder = created[0]
        teamfinder.participants.add(ivan)
        Favorite.objects.get_or_create(user=ivan, project=teamfinder)

        self.stdout.write(
            self.style.SUCCESS(
                f"Демо-данные готовы: {len(users)} пользователей, "
                f"{len(skills)} навыков, {len(created)} проектов."
            )
        )
