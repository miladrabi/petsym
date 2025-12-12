from django.db import models
from django.contrib.auth.models import User

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=200)
    is_active_clinician = models.BooleanField(default=True)

    def __str__(self):
        return self.full_name
    
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Patient(models.Model):
    # Optional identifier if you want to keep one
    mrn = models.CharField("Medical Record Number", max_length=50, unique=True)

    age = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    gender = models.PositiveSmallIntegerField(  # 1: male, 2: female
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(2)]
    )

    air_pollution = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    alcohol_use = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    dust_allergy = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    occupational_hazards = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    genetic_risk = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    chronic_lung_disease = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    balanced_diet = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    obesity = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    smoking = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    passive_smoker = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    chest_pain = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    coughing_of_blood = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    fatigue = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    weight_loss = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    shortness_of_breath = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    wheezing = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    swallowing_difficulty = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    clubbing_of_finger_nails = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    frequent_cold = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    dry_cough = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    snoring = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    level = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(2)]
    )

    def __str__(self):
        return self.mrn


class Appointment(models.Model):
    # patient identified via Patient.mrn
    patient = models.ForeignKey(
        Patient,
        to_field='mrn',
        db_column='patient_mrn',
        on_delete=models.CASCADE,
    )

    # doctor identified via Doctor.user
    doctor = models.ForeignKey(
        Doctor,
        to_field='user',
        db_column='doctor_user_id',
        on_delete=models.CASCADE,
    )

    scheduled_for = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='SCHEDULED',
    )

    def __str__(self):
        return f"{self.patient} with {self.doctor} at {self.scheduled_for}"

# Stores the nightly pre-visit model output for a (patient, appointment).
class RiskScore(models.Model):
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE)
    patient = models.ForeignKey(
        Patient,
        to_field='mrn',
        db_column='patient_mrn',
        on_delete=models.CASCADE,
    )
    doctor = models.ForeignKey(
        Doctor,
        to_field='user',
        db_column='doctor_user_id',
        on_delete=models.CASCADE,
    )

    probability = models.FloatField()
    RISK_BAND_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    ]
    risk_band = models.CharField(max_length=10, choices=RISK_BAND_CHOICES)

    STATUS_CHOICES = [
        ('OK', 'Prediction OK'),
        ('MISSING_DATA', 'Missing data - no prediction'),
        ('ERROR', 'Error during prediction'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OK')

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient} / {self.appointment} -> {self.risk_band}"

# Configuration for nightly pre-visit batches
class BatchConfig(models.Model):
    name = models.CharField(max_length=100, default="Default config")
    is_active = models.BooleanField(default=True)

    # What time should the job run
    run_time = models.TimeField(help_text="Preferred nightly run time (local).")
    lookahead_days = models.PositiveIntegerField(
        default=1,
        help_text="How many days ahead of today to include appointments for."
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        prefix = "[ACTIVE]" if self.is_active else "[INACTIVE]"
        return f"{prefix} {self.name}"

# One execution of a nightly batch job
class BatchRun(models.Model):
    config = models.ForeignKey(BatchConfig, on_delete=models.PROTECT, related_name="runs")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    STATUS_CHOICES = [
        ('RUNNING', 'Running'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='RUNNING')

    total_appointments = models.PositiveIntegerField(default=0)
    success_count = models.PositiveIntegerField(default=0)
    missing_data_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)

    log = models.TextField(blank=True, help_text="Any debug output or error messages.")

    def __str__(self):
        return f"BatchRun #{self.id} ({self.status})"