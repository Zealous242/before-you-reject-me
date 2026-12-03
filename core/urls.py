from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("r/<slug:slug>/", views.candidate_link, name="candidate_link"),
    path("concerns/", views.concerns, name="concerns"),
    path("concerns/<slug:slug>/", views.concern_detail, name="concern_detail"),
    path("fair-recruitment/", views.fair_recruitment, name="fair_recruitment"),
    path("next-steps/", views.next_steps, name="next_steps"),
    path("final-reflection/", views.final_reflection, name="final_reflection"),
    # Candidate tools
    path("create-link/", views.create_link, name="create_link"),
    path("create-link/<slug:slug>/", views.link_created, name="link_created"),
]
