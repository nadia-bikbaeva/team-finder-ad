from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.pagination import paginate

from .forms import ProjectForm
from .models import Favorite, Project


def _favorite_ids(request):
    if request.user.is_authenticated:
        return set(request.user.favorites.values_list("project_id", flat=True))
    return set()


def project_list(request):
    projects = Project.objects.select_related("owner").prefetch_related("participants")
    page_obj = paginate(projects, request)
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "page_obj": page_obj,
            "query_prefix": "",
            "favorite_ids": _favorite_ids(request),
        },
    )


def project_detail(request, project_id):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"),
        pk=project_id,
    )
    return render(
        request,
        "projects/project-details.html",
        {
            "project": project,
            "is_favorite": request.user.is_authenticated
            and Favorite.objects.filter(user=request.user, project=project).exists(),
        },
    )


@login_required
def project_create(request):
    form = ProjectForm(request.POST or None)
    if not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": False}
        )
    project = form.save(commit=False)
    project.owner = request.user
    project.save()
    project.participants.add(request.user)
    return redirect("projects:detail", project_id=project.pk)


@login_required
def project_edit(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST or None, instance=project)
    if not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": True}
        )
    form.save()
    return redirect("projects:detail", project_id=project.pk)


@login_required
def favorite_projects(request):
    projects = (
        Project.objects.filter(favorites__user=request.user)
        .select_related("owner")
        .prefetch_related("participants")
    )
    return render(
        request,
        "projects/favorite_projects.html",
        {
            "projects": projects,
            "favorite_ids": set(projects.values_list("id", flat=True)),
        },
    )


@login_required
@require_POST
def complete_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return JsonResponse(
            {"error": "Недостаточно прав."}, status=HTTPStatus.FORBIDDEN
        )
    if project.status != Project.Status.OPEN:
        return JsonResponse(
            {"error": "Проект уже закрыт."}, status=HTTPStatus.BAD_REQUEST
        )
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})


@login_required
@require_POST
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    participant = project.participants.filter(pk=request.user.pk).exists()
    if participant:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not participant})


@login_required
@require_POST
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    favorites = Favorite.objects.filter(user=request.user, project=project)
    is_favorite = favorites.exists()
    if is_favorite:
        favorites.delete()
    else:
        Favorite.objects.create(user=request.user, project=project)
    return JsonResponse({"status": "ok", "favorite": not is_favorite})
