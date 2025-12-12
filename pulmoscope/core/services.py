# core/services.py

import os
from pathlib import Path
from datetime import timedelta

from django.utils import timezone

from .models import Appointment, Patient, RiskScore, BatchRun, BatchConfig

import torch
from .nn_model import NN


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "pulmoscope_nn.pt"
DEVICE = "cpu"  # Render free tier; CPU is fine

_model_cache = None


# MLFlow Configuration

_model_cache = None  # lazy-loaded MLflow model


def get_model():
    global _model_cache
    if _model_cache is None:
        # input_features must match training
        model = NN(input_features=21, hidden_features=64, out_features=3)
        state_dict = torch.load(MODEL_PATH, map_location=DEVICE)
        model.load_state_dict(state_dict)
        model.to(DEVICE)
        model.eval()
        _model_cache = model
    return _model_cache


def patient_to_features(patient: Patient):
    """
    Convert a Patient object into a feature vector.
    """
    features = [
        patient.age,
        patient.gender,
        patient.air_pollution,
        patient.alcohol_use,
        patient.dust_allergy,
        patient.occupational_hazards,
        patient.genetic_risk,
        patient.chronic_lung_disease,
        patient.balanced_diet,
        patient.obesity,
        patient.smoking,
        patient.passive_smoker,
        patient.chest_pain,
        patient.coughing_of_blood,
        patient.fatigue,
        patient.weight_loss,
        patient.shortness_of_breath,
        patient.wheezing,
        patient.swallowing_difficulty,
        patient.clubbing_of_finger_nails,
        patient.frequent_cold,
        patient.dry_cough,
        patient.snoring,
    ]
    return features


def predict_with_model(patient: Patient):
    model = get_model()

    # Build feature tensor: shape (1, num_features)
    features = patient_to_features(patient)
    x = torch.tensor([features], dtype=torch.float32, device=DEVICE)

    with torch.inference_mode():
        logits = model(x)
        probs = torch.softmax(logits, dim=1)
        print(probs)
        # Assume 3-class model: 0=LOW, 1=MEDIUM, 2=HIGH
        pred_class = int(torch.argmax(probs, dim=1).item())
        prob = float(probs[0, pred_class].item())

    if pred_class == 0:
        band = "LOW"
    elif pred_class == 1:
        band = "MEDIUM"
    else:
        band = "HIGH"

    explanation = f"NN model (MLflow) predicted class={pred_class}, band={band}, probability={prob:.2f}."

    return prob, band, explanation


def get_active_batch_config():
    return (
        BatchConfig.objects.filter(is_active=True)
        .order_by("-created_at")
        .first()
    )


def run_batch_for_config(config: BatchConfig):
    print(config)
    """
    Runs the pre-visit batch for the given config:
    - selects appointments in the next N days
    - runs MLflow model for each patient
    - writes RiskScore rows
    - logs a BatchRun entry
    """
    batch_run = BatchRun.objects.create(config=config, status="RUNNING")

    try:
        now = timezone.now()
        end_date = now + timedelta(days=config.lookahead_days)

        appts = (
            Appointment.objects.filter(
                scheduled_for__gte=now,
                scheduled_for__lt=end_date,
                status="SCHEDULED",
            )
            .select_related("patient", "doctor")
        )

        total = appts.count()
        success = 0
        missing_data = 0
        errors = 0

        logs = []

        for appt in appts:
            patient = appt.patient
            doctor = appt.doctor

            required_fields = [patient.coughing_of_blood, patient.obesity]
            if any(v is None for v in required_fields):
                RiskScore.objects.create(
                    appointment=appt,
                    patient=patient,
                    doctor=doctor,
                    probability=0.0,
                    risk_band="LOW",
                    status="MISSING_DATA",
                )
                missing_data += 1
                logs.append(
                    f"Missing data for patient {patient.mrn} (appt {appt.id})."
                )
                continue

            try:
                prob, band, explanation = predict_with_model(patient)

                RiskScore.objects.create(
                    appointment=appt,
                    patient=patient,
                    doctor=doctor,
                    probability=prob,
                    risk_band=band,
                    status="OK",
                )

                success += 1

            except Exception as e:
                errors += 1
                err_msg = f"Error predicting for patient {patient.mrn} (appt {appt.id}): {e}"
                logs.append(err_msg)

                RiskScore.objects.create(
                    appointment=appt,
                    patient=patient,
                    doctor=doctor,
                    probability=0.0,
                    risk_band="LOW",
                    status="ERROR",
                )

        batch_run.total_appointments = total
        batch_run.success_count = success
        batch_run.missing_data_count = missing_data
        batch_run.error_count = errors
        batch_run.status = "SUCCESS" if errors == 0 else "FAILED"
        batch_run.log = "\n".join(logs)
        batch_run.finished_at = timezone.now()
        batch_run.save()

    except Exception as e:
        batch_run.status = "FAILED"
        batch_run.log = f"Batch crashed: {e}"
        batch_run.finished_at = timezone.now()
        batch_run.save()
