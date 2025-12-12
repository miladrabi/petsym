from django.contrib import admin
from .models import (
    Doctor,
    Patient,
    Appointment,
    RiskScore,
    BatchConfig,
    BatchRun,
)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "is_active_clinician")
    list_filter = ("is_active_clinician",)
    search_fields = ("full_name", "user__username", "user__email")


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = (
        "mrn",
        "age",
        "gender",
        "smoking",
        "chronic_lung_disease",
    )
    search_fields = ("mrn",)
    list_filter = (
        "gender",
        "smoking",
        "chronic_lung_disease",
    )


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "scheduled_for", "status")
    list_filter = ("status",)
    search_fields = (
        "patient__mrn",
        "doctor__full_name",
        "doctor__user__username",
    )
    date_hierarchy = "scheduled_for"
    ordering = ("-scheduled_for",)


@admin.register(RiskScore)
class RiskScoreAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "doctor",
        "appointment",
        "risk_band",
        "probability",
        "status",
        "created_at",
    )
    list_filter = ("risk_band", "status")
    search_fields = (
        "patient__mrn",
        "doctor__full_name",
        "doctor__user__username",
    )
    readonly_fields = ("created_at",)


@admin.register(BatchConfig)
class BatchConfigAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_active",
        "run_time",
        "lookahead_days",
        "created_at",
    )
    list_filter = ("is_active",)
    search_fields = ("name",)
    readonly_fields = ("created_at",)


@admin.register(BatchRun)
class BatchRunAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "config",
        "status",
        "started_at",
        "finished_at",
        "total_appointments",
        "success_count",
        "missing_data_count",
        "error_count",
    )
    list_filter = ("status", "config")
    date_hierarchy = "started_at"
    readonly_fields = (
        "started_at",
        "finished_at",
        "total_appointments",
        "success_count",
        "missing_data_count",
        "error_count",
        "log",
    )
