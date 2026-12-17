from django.db import IntegrityError, transaction
from django.test import TestCase

from users.models import User

from .forms import ProjectForm
from .models import Favorite, Project


class ProjectModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@b.ru", "А", "Б", "secret123")

    def test_status_default_open_and_ordering(self):
        first = Project.objects.create(name="Первый", owner=self.user)
        second = Project.objects.create(name="Второй", owner=self.user)
        self.assertEqual(first.status, "open")
        self.assertEqual(list(Project.objects.all()), [second, first])

    def test_related_names(self):
        project = Project.objects.create(name="Проект", owner=self.user)
        project.participants.add(self.user)
        self.assertIn(project, self.user.owned_projects.all())
        self.assertIn(project, self.user.participated_projects.all())

    def test_favorite_unique_per_user_project(self):
        project = Project.objects.create(name="Проект", owner=self.user)
        Favorite.objects.create(user=self.user, project=project)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favorite.objects.create(user=self.user, project=project)


class ProjectFormTests(TestCase):
    def test_github_url_host_validation(self):
        form = ProjectForm(
            data={
                "name": "П",
                "description": "",
                "github_url": "https://gitlab.com/x",
                "status": "open",
            }
        )
        self.assertIn("github_url", form.errors)
        form = ProjectForm(
            data={
                "name": "П",
                "description": "",
                "github_url": "https://github.com/u/r",
                "status": "open",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_status_choices_russian_labels(self):
        form = ProjectForm()
        self.assertEqual(
            form.fields["status"].choices, [("open", "Открыт"), ("closed", "Закрыт")]
        )

    def test_name_required(self):
        form = ProjectForm(data={"name": "", "description": "", "github_url": "", "status": "open"})
        self.assertIn("name", form.errors)


class ProjectsViewTests(TestCase):
    def setUp(self):
        self.maria = User.objects.create_user("maria@b.ru", "Мария", "Иванова", "password")
        self.ivan = User.objects.create_user("ivan@b.ru", "Иван", "Петров", "password")
        self.project = Project.objects.create(
            name="Проект Марии", description="описание", owner=self.maria
        )
        self.project.participants.add(self.maria)

    def test_root_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/projects/list/")

    def test_list_ordering_and_pagination(self):
        for i in range(15):
            Project.objects.create(name=f"Проект {i}", owner=self.ivan)
        response = self.client.get("/projects/list/")
        page = response.context["page_obj"]
        self.assertEqual(len(page.object_list), 12)
        self.assertEqual(page.paginator.num_pages, 2)
        self.assertEqual(page.object_list[0].name, "Проект 14")
        self.assertEqual(list(response.context["projects"]), list(Project.objects.all()))
        response = self.client.get("/projects/list/", {"page": 2})
        self.assertEqual(len(response.context["page_obj"].object_list), 4)

    def test_detail_context(self):
        response = self.client.get(f"/projects/{self.project.pk}/")
        self.assertEqual(response.context["project"], self.project)

    def test_create_requires_login(self):
        response = self.client.get("/projects/create-project/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_create_sets_owner_and_participant(self):
        self.client.login(email="maria@b.ru", password="password")
        response = self.client.post(
            "/projects/create-project/",
            {"name": "Новый", "description": "", "github_url": "", "status": "open"},
        )
        project = Project.objects.get(name="Новый")
        self.assertRedirects(response, f"/projects/{project.pk}/")
        self.assertEqual(project.owner, self.maria)
        self.assertIn(self.maria, project.participants.all())

    def test_edit_owner_only(self):
        self.client.login(email="ivan@b.ru", password="password")
        self.assertEqual(
            self.client.get(f"/projects/{self.project.pk}/edit/").status_code, 403
        )
        self.client.login(email="maria@b.ru", password="password")
        response = self.client.post(
            f"/projects/{self.project.pk}/edit/",
            {"name": "Переименован", "description": "", "github_url": "", "status": "open"},
        )
        self.assertRedirects(response, f"/projects/{self.project.pk}/")
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Переименован")

    def test_complete_project(self):
        url = f"/projects/{self.project.pk}/complete/"
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.login(email="ivan@b.ru", password="password")
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.login(email="maria@b.ru", password="password")
        self.assertEqual(
            self.client.post(url).json(), {"status": "ok", "project_status": "closed"}
        )
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")
        self.assertEqual(self.client.post(url).status_code, 400)

    def test_toggle_participate(self):
        url = f"/projects/{self.project.pk}/toggle-participate/"
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.login(email="ivan@b.ru", password="password")
        self.assertEqual(
            self.client.post(url).json(), {"status": "ok", "participant": True}
        )
        self.assertIn(self.ivan, self.project.participants.all())
        self.assertEqual(
            self.client.post(url).json(), {"status": "ok", "participant": False}
        )
        self.assertNotIn(self.ivan, self.project.participants.all())

    def test_toggle_favorite_and_favorites_page(self):
        url = f"/projects/{self.project.pk}/toggle-favorite/"
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.login(email="ivan@b.ru", password="password")
        self.assertEqual(
            self.client.post(url).json(), {"status": "ok", "favorite": True}
        )
        response = self.client.get("/projects/favorites/")
        self.assertEqual(list(response.context["projects"]), [self.project])
        self.assertEqual(
            self.client.post(url).json(), {"status": "ok", "favorite": False}
        )
        self.assertFalse(Favorite.objects.filter(user=self.ivan).exists())

    def test_favorites_requires_login(self):
        response = self.client.get("/projects/favorites/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_favorite_icon_only_for_authenticated(self):
        anonymous = self.client.get("/projects/list/").content.decode()
        self.assertNotIn("data-project-id", anonymous)
        self.client.login(email="ivan@b.ru", password="password")
        authenticated = self.client.get("/projects/list/").content.decode()
        self.assertIn("data-project-id", authenticated)
