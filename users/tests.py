import json

from django.db import IntegrityError, transaction
from django.test import TestCase

from .forms import EditProfileForm, RegisterForm
from .models import Skill, User


class UserModelTests(TestCase):
    def test_create_user_hashes_password_and_generates_avatar(self):
        user = User.objects.create_user("anna@b.ru", "Анна", "Смирнова", "secret123")
        self.assertTrue(user.check_password("secret123"))
        self.assertTrue(user.avatar.name.startswith("avatars/"))
        self.assertTrue(user.avatar.storage.exists(user.avatar.name))
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)

    def test_email_unique(self):
        User.objects.create_user("anna@b.ru", "Анна", "Смирнова", "secret123")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("anna@b.ru", "Другая", "Юзерова", "secret123")

    def test_phone_unique(self):
        User.objects.create_user("a@b.ru", "А", "Б", "secret123", phone="+79123456789")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("c@b.ru", "В", "Г", "secret123", phone="+79123456789")

    def test_superuser_flags(self):
        user = User.objects.create_superuser("su@b.ru", "Админ", "Админов", "secret123")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_skills_related_names(self):
        user = User.objects.create_user("a@b.ru", "А", "Б", "secret123")
        skill = Skill.objects.create(name="Python")
        user.skills.add(skill)
        self.assertIn(user, skill.users.all())
        self.assertIn(skill, user.skills.all())


class RegisterFormTests(TestCase):
    def test_register_creates_user_with_hashed_password(self):
        response = self.client.post(
            "/users/register/",
            {
                "name": "Анна",
                "surname": "Смирнова",
                "email": "anna@b.ru",
                "password": "secret123",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="anna@b.ru")
        self.assertTrue(user.check_password("secret123"))
        self.assertTrue(user.avatar.name)

    def test_duplicate_email_invalid(self):
        User.objects.create_user("anna@b.ru", "Анна", "Смирнова", "secret123")
        form = RegisterForm(
            data={
                "name": "Другая",
                "surname": "Юзерова",
                "email": "anna@b.ru",
                "password": "secret123",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class EditProfileFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "anna@b.ru", "Анна", "Смирнова", "secret123", phone="+79123456789"
        )
        self.other = User.objects.create_user(
            "other@b.ru", "Другая", "Юзерова", "secret123", phone="+79991234567"
        )

    def form(self, **overrides):
        data = {"name": "Анна", "surname": "Смирнова"}
        data.update(overrides)
        return EditProfileForm(data=data, instance=self.user)

    def test_phone_normalized_to_plus7(self):
        form = self.form(phone="89123456789")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["phone"], "+79123456789")

    def test_bad_phone_format(self):
        for phone in ("123", "+7912345678", "891234567890", "phone"):
            self.assertIn("phone", self.form(phone=phone).errors)

    def test_phone_unique_across_formats(self):
        self.assertIn("phone", self.form(phone="89991234567").errors)

    def test_own_phone_allowed(self):
        self.assertTrue(self.form(phone="+79123456789").is_valid())

    def test_github_url_host_validation(self):
        self.assertIn("github_url", self.form(github_url="https://gitlab.com/x").errors)
        self.assertTrue(self.form(github_url="https://github.com/user").is_valid())
        self.assertTrue(self.form(github_url="").is_valid())


class UsersViewTests(TestCase):
    def setUp(self):
        self.maria = User.objects.create_user(
            "maria@b.ru", "Мария", "Иванова", "password"
        )
        self.ivan = User.objects.create_user("ivan@b.ru", "Иван", "Петров", "password")
        self.python = Skill.objects.create(name="Python")
        self.maria.skills.add(self.python)

    def test_register_get_and_post(self):
        self.assertEqual(self.client.get("/users/register/").status_code, 200)
        response = self.client.post(
            "/users/register/",
            {
                "name": "Ольга",
                "surname": "Сидорова",
                "email": "olga@b.ru",
                "password": "password",
            },
        )
        self.assertRedirects(response, "/users/login/")
        self.assertTrue(User.objects.filter(email="olga@b.ru").exists())

    def test_login_wrong_password_shows_error(self):
        response = self.client.post(
            "/users/login/", {"email": "maria@b.ru", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный имейл или пароль")

    def test_login_success_redirects_to_projects(self):
        response = self.client.post(
            "/users/login/", {"email": "maria@b.ru", "password": "password"}
        )
        self.assertRedirects(response, "/projects/list/")

    def test_logout_redirects(self):
        self.client.login(email="maria@b.ru", password="password")
        response = self.client.get("/users/logout/")
        self.assertRedirects(response, "/projects/list/")

    def test_protected_pages_redirect_anonymous(self):
        for url in ("/users/edit-profile/", "/users/change-password/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/users/login/", response.url)

    def test_user_list_filter_by_skill(self):
        response = self.client.get("/users/list/", {"skill": "Python"})
        self.assertEqual(
            [u.pk for u in response.context["page_obj"].object_list], [self.maria.pk]
        )
        self.assertEqual(response.context["active_skill"], "Python")
        self.assertIn(self.python, response.context["all_skills"])

    def test_user_list_pagination_12(self):
        for i in range(13):
            User.objects.create_user(f"u{i}@b.ru", "Имя", "Фамилия", "password")
        response = self.client.get("/users/list/")
        page = response.context["page_obj"]
        self.assertEqual(len(page.object_list), 12)
        self.assertEqual(page.paginator.num_pages, 2)
        self.assertEqual(page.object_list[0].email, "u12@b.ru")

    def test_user_detail_context(self):
        response = self.client.get(f"/users/{self.maria.pk}/")
        self.assertEqual(response.context["user"], self.maria)

    def test_edit_profile_saves(self):
        self.client.login(email="maria@b.ru", password="password")
        response = self.client.post(
            "/users/edit-profile/",
            {"name": "Мария", "surname": "Иванова", "phone": "89123456789"},
        )
        self.assertRedirects(response, f"/users/{self.maria.pk}/")
        self.maria.refresh_from_db()
        self.assertEqual(self.maria.phone, "+79123456789")

    def test_change_password_keeps_session(self):
        self.client.login(email="maria@b.ru", password="password")
        response = self.client.post(
            "/users/change-password/",
            {
                "old_password": "password",
                "new_password1": "newsecret123",
                "new_password2": "newsecret123",
            },
        )
        self.assertRedirects(response, f"/users/{self.maria.pk}/")
        self.assertEqual(self.client.get("/users/edit-profile/").status_code, 200)

    def test_skills_search_prefix_alphabetical_limit_10(self):
        Skill.objects.create(name="PyTest")
        Skill.objects.create(name="Django")
        response = self.client.get("/users/skills/", {"q": "Py"})
        self.assertEqual(
            [s["name"] for s in response.json()], ["PyTest", "Python"]
        )
        for i in range(12):
            Skill.objects.create(name=f"S{i:02d}")
        response = self.client.get("/users/skills/", {"q": "S"})
        self.assertEqual(len(response.json()), 10)

    def test_skill_add_by_name_and_by_id(self):
        self.client.login(email="maria@b.ru", password="password")
        url = f"/users/{self.maria.pk}/skills/add/"
        response = self.client.post(
            url, json.dumps({"name": "Figma"}), content_type="application/json"
        )
        data = response.json()
        self.assertTrue(data["created"])
        self.assertTrue(data["added"])
        self.assertEqual(data["id"], data["skill_id"])
        response = self.client.post(
            url, json.dumps({"skill_id": data["id"]}), content_type="application/json"
        )
        data = response.json()
        self.assertFalse(data["created"])
        self.assertFalse(data["added"])

    def test_skill_add_foreign_profile_forbidden(self):
        self.client.login(email="ivan@b.ru", password="password")
        response = self.client.post(
            f"/users/{self.maria.pk}/skills/add/",
            json.dumps({"name": "Go"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_skill_add_anonymous_redirected_to_login(self):
        response = self.client.post(
            f"/users/{self.maria.pk}/skills/add/",
            json.dumps({"name": "Go"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 302)

    def test_skill_remove(self):
        self.client.login(email="maria@b.ru", password="password")
        url = f"/users/{self.maria.pk}/skills/{self.python.pk}/remove/"
        self.assertEqual(self.client.post(url).json()["status"], "ok")
        self.assertFalse(self.maria.skills.filter(pk=self.python.pk).exists())
        self.assertTrue(Skill.objects.filter(pk=self.python.pk).exists())
        self.assertEqual(self.client.post(url).status_code, 400)

    def test_skill_remove_foreign_forbidden(self):
        self.client.login(email="ivan@b.ru", password="password")
        response = self.client.post(
            f"/users/{self.maria.pk}/skills/{self.python.pk}/remove/"
        )
        self.assertEqual(response.status_code, 403)
