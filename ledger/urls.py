from django.urls import path

from transactions import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("expenses/new/", views.edit, name="new"),
    path("expenses/<int:pk>/edit/", views.edit, name="edit"),
    path("expenses/<int:pk>/delete/", views.delete, name="delete"),
    path("import/", views.import_csv, name="import"),
    path("export/", views.export_csv, name="export"),
]
