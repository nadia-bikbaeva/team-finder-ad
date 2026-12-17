import json
from urllib.parse import urlencode

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import EditProfileForm, LoginForm, RegisterForm
from .models import Skill, User


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("/users/login/")
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        if user is not None:
            login(request, user)
            return redirect("/projects/list/")
        form.add_error(None, "Неверный имейл или пароль")
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("/projects/list/")


def user_list(request):
    participants = User.objects.order_by("-id")
    active_skill = request.GET.get("skill") or None
    if active_skill:
        participants = participants.filter(skills__name=active_skill)
    page_obj = Paginator(participants, 12).get_page(request.GET.get("page"))
    query_prefix = urlencode({"skill": active_skill}) + "&" if active_skill else ""
    return render(
        request,
        "users/participants.html",
        {
            "participants": participants,
            "page_obj": page_obj,
            "all_skills": Skill.objects.all(),
            "active_skill": active_skill,
            "query_prefix": query_prefix,
        },
    )


def user_detail(request, pk):
    return render(
        request, "users/user-details.html", {"user": get_object_or_404(User, pk=pk)}
    )


@login_required
def edit_profile(request):
    form = EditProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect(f"/users/{request.user.id}/")
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect(f"/users/{user.id}/")
    return render(request, "users/change_password.html", {"form": form})


@require_GET
def skills_search(request):
    q = (request.GET.get("q") or "").strip()
    skills = (
        Skill.objects.filter(name__istartswith=q)
        .order_by("name")
        .values("id", "name")[:10]
    )
    return JsonResponse(list(skills), safe=False)


@require_POST
def skill_add(request, user_id):
    if not request.user.is_authenticated or request.user.id != user_id:
        return JsonResponse({"error": "Недостаточно прав."}, status=403)
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Некорректный JSON."}, status=400)
    skill_id = body.get("skill_id")
    name = (body.get("name") or "").strip()
    if skill_id is not None:
        skill = get_object_or_404(Skill, pk=skill_id)
        created = False
    elif name:
        if len(name) > 124:
            return JsonResponse({"error": "Название навыка слишком длинное."}, status=400)
        skill, created = Skill.objects.get_or_create(name=name)
    else:
        return JsonResponse({"error": "Нужен skill_id или name."}, status=400)
    if request.user.skills.filter(pk=skill.pk).exists():
        added = False
    else:
        request.user.skills.add(skill)
        added = True
    return JsonResponse(
        {
            "skill_id": skill.pk,
            "created": created,
            "added": added,
            "id": skill.pk,
            "name": skill.name,
        }
    )


@require_POST
def skill_remove(request, user_id, skill_id):
    if not request.user.is_authenticated or request.user.id != user_id:
        return JsonResponse({"error": "Недостаточно прав."}, status=403)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"error": "Навык не найден в профиле."}, status=400)
    request.user.skills.remove(skill)
    return JsonResponse({"status": "ok"})
