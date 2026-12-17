from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProjectForm
from .models import Favorite, Project


def _favorite_ids(request):
    if request.user.is_authenticated:
        return set(request.user.favorites.values_list("project_id", flat=True))
    return set()


def project_list(request):
    projects = Project.objects.select_related("owner").prefetch_related("participants")
    page_obj = Paginator(projects, 12).get_page(request.GET.get("page"))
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


def project_detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"), pk=pk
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
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect(f"/projects/{project.id}/")
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": False}
    )


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return HttpResponseForbidden("Редактировать проект может только его автор.")
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect(f"/projects/{project.id}/")
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": True}
    )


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


@require_POST
def complete_project(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not request.user.is_authenticated or project.owner_id != request.user.id:
        return JsonResponse({"error": "Недостаточно прав."}, status=403)
    if project.status != Project.Status.OPEN:
        return JsonResponse({"error": "Проект уже закрыт."}, status=400)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
def toggle_participate(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется авторизация."}, status=403)
    project = get_object_or_404(Project, pk=pk)
    if project.participants.filter(pk=request.user.pk).exists():
        project.participants.remove(request.user)
        participant = False
    else:
        project.participants.add(request.user)
        participant = True
    return JsonResponse({"status": "ok", "participant": participant})


@require_POST
def toggle_favorite(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется авторизация."}, status=403)
    project = get_object_or_404(Project, pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, project=project)
    if not created:
        favorite.delete()
    return JsonResponse({"status": "ok", "favorite": created})
