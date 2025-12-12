import os
from datetime import datetime
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

import streamlit as st

# --- Django setup ---
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pulmoscope.settings")

import django  # noqa: E402

django.setup()

from django.contrib.auth import authenticate  # noqa: E402
from django.contrib.auth.models import User  # noqa: E402
from django.utils import timezone  # noqa: E402

from core.models import Doctor, Patient, Appointment, RiskScore  # noqa: E402


# ---------- PAGE CONFIG & BASIC STYLE ----------

st.set_page_config(
    page_title="LungGuard – Doctor Portal",
)

# a little CSS to tighten things up
st.markdown(
    """
    <style>
    .reportview-container {
        background: #0f172a;
    }
    .main {
        background-color: #0f172a;
        color: #e5e7eb;
    }
    .stMetric {
        background-color: #111827 !important;
        border-radius: 0.75rem;
        padding: 0.75rem;
    }
    .appointment-card {
        background-color: #111827;
        border-radius: 0.75rem;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        border: 1px solid #1f2937;
    }
    .risk-tag-high {
        color: #fecaca;
        background-color: #7f1d1d;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .risk-tag-medium {
        color: #fef3c7;
        background-color: #78350f;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .risk-tag-low {
        color: #dcfce7;
        background-color: #14532d;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .risk-tag-missing {
        color: #fef3c7;
        background-color: #4b5563;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- HELPERS ----------

def get_doctor_for_user(user: User) -> Doctor | None:
    try:
        return Doctor.objects.get(user=user)
    except Doctor.DoesNotExist:
        return None


def get_latest_risk_for_appointment(appt: Appointment) -> RiskScore | None:
    return (
        RiskScore.objects.filter(appointment=appt)
        .order_by("-created_at")
        .first()
    )


def format_risk_tag(risk: RiskScore | None) -> str:
    if risk is None:
        return '<span class="risk-tag-missing">No prediction</span>'

    band = risk.risk_band.upper()
    if risk.status != "OK":
        return f'<span class="risk-tag-missing">{risk.status}</span>'

    if band == "HIGH":
        cls = "risk-tag-high"
    elif band == "MEDIUM":
        cls = "risk-tag-medium"
    else:
        cls = "risk-tag-low"

    return f'<span class="{cls}">{band} ({risk.probability:.2f})</span>'


def gender_label(value: int) -> str:
    if value == 1:
        return "Male"
    if value == 2:
        return "Female"
    return f"{value}"


def friendly_datetime(dt) -> str:
    if timezone.is_aware(dt):
        dt = timezone.localtime(dt)
    return dt.strftime("%Y-%m-%d %H:%M")


# ---------- LOGIN LOGIC ----------

def login_view():
    st.markdown("<h1 style='color:#e5e7eb;'>Pulmoscope Doctor Portal</h1>", unsafe_allow_html=True)
    st.write("Please sign in with your clinic credentials.")

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.doctor_id = None

    # If already logged in, don't show form at all
    if st.session_state.logged_in:
        return

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        user = authenticate(username=username, password=password)
        if user is None:
            st.error("Invalid username or password.")
            return

        doctor = get_doctor_for_user(user)
        if doctor is None or not doctor.is_active_clinician:
            st.error("No active doctor profile associated with this account.")
            return

        # Save login state
        st.session_state.logged_in = True
        st.session_state.user_id = user.id
        st.session_state.doctor_id = doctor.id

        # Trigger a fresh rerun so only the dashboard shows
        st.rerun()


def appointment_to_pdf_bytes(appointment: Appointment, patient: Patient, risk: RiskScore | None) -> bytes:
    """
    Create a simple PDF report for a single appointment + patient + risk result.
    Returns PDF bytes ready for download.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []

    styles = getSampleStyleSheet()
    title = Paragraph(f"PulmoScope Appointment Report – MRN {patient.mrn}", styles["Title"])
    elements.append(title)
    elements.append(Spacer(1, 12))

    # Appointment info
    appt_time = friendly_datetime(appointment.scheduled_for)
    elements.append(Paragraph(f"<b>Appointment Time:</b> {appt_time}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Status:</b> {appointment.status}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Patient table (demographics + features)
    data = [
        ["Field", "Value"],
        ["MRN", patient.mrn],
        ["Age", str(patient.age)],
        ["Gender", gender_label(patient.gender)],
        ["Air pollution", str(patient.air_pollution)],
        ["Alcohol use", str(patient.alcohol_use)],
        ["Dust allergy", str(patient.dust_allergy)],
        ["Occupational hazards", str(patient.occupational_hazards)],
        ["Genetic risk", str(patient.genetic_risk)],
        ["Chronic lung disease", str(patient.chronic_lung_disease)],
        ["Balanced diet", str(patient.balanced_diet)],
        ["Obesity", str(patient.obesity)],
        ["Smoking", str(patient.smoking)],
        ["Passive smoker", str(patient.passive_smoker)],
        ["Chest pain", str(patient.chest_pain)],
        ["Coughing of blood", str(patient.coughing_of_blood)],
        ["Fatigue", str(patient.fatigue)],
        ["Weight loss", str(patient.weight_loss)],
        ["Shortness of breath", str(patient.shortness_of_breath)],
        ["Wheezing", str(patient.wheezing)],
        ["Swallowing difficulty", str(patient.swallowing_difficulty)],
        ["Clubbing of finger nails", str(patient.clubbing_of_finger_nails)],
    ]

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 12))

    # Risk section
    elements.append(Paragraph("<b>Model Prediction</b>", styles["Heading2"]))
    if risk is None:
        elements.append(Paragraph("No prediction available for this appointment.", styles["Normal"]))
    else:
        elements.append(Paragraph(f"Risk band: <b>{risk.risk_band}</b>", styles["Normal"]))
        elements.append(Paragraph(f"Probability: <b>{risk.probability:.3f}</b>", styles["Normal"]))
        elements.append(Paragraph(f"Status: {risk.status}", styles["Normal"]))
        elements.append(Paragraph(f"Generated at: {friendly_datetime(risk.created_at)}", styles["Normal"]))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes




# ---------- DASHBOARD VIEW ----------

def dashboard_view():
    user = User.objects.get(id=st.session_state.user_id)
    doctor = Doctor.objects.get(id=st.session_state.doctor_id)

    # Sidebar
    with st.sidebar:
        st.markdown("### 👤 Logged in as")
        st.write(f"**{doctor.full_name}**")
        st.write(f"Username: `{user.username}`")
        if st.button("Log out"):
            for key in ["logged_in", "user_id", "doctor_id"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.experimental_rerun()

    st.markdown("<h2 style='color:#e5e7eb;'>Upcoming appointments</h2>", unsafe_allow_html=True)

    now = timezone.now()
    appointments = (
        Appointment.objects
        .filter(doctor=doctor, scheduled_for__gte=now)
        .select_related("patient")
        .order_by("scheduled_for")
    )

    total = appointments.count()
    high_risk = 0
    with_risk = 0

    # Precompute risk summary
    risk_map = {}
    for appt in appointments:
        r = get_latest_risk_for_appointment(appt)
        risk_map[appt.id] = r
        if r is not None and r.status == "OK":
            with_risk += 1
            if r.risk_band == "HIGH":
                high_risk += 1

    # Summary metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Total upcoming", total)
    col2.metric("With predictions", with_risk)
    col3.metric("High risk", high_risk)

    st.markdown("---")

    if total == 0:
        st.info("You have no upcoming appointments.")
        return

    # Appointment list
    for appt in appointments:
        patient = appt.patient
        risk = risk_map[appt.id]

        risk_tag_html = format_risk_tag(risk)

        # Card header
        st.markdown(
            f"""
            <div class="appointment-card">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <div style="font-weight:600;font-size:0.95rem;color:#e5e7eb;">
                    Patient MRN: {patient.mrn}
                  </div>
                  <div style="font-size:0.85rem;color:#9ca3af;">
                    Appointment: {friendly_datetime(appt.scheduled_for)} &nbsp;·&nbsp; Status: {appt.status}
                  </div>
                </div>
                <div>{risk_tag_html}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Expander for details
        with st.expander("View details", expanded=False):
            c1, c2 = st.columns(2)

            # Patient basics
            with c1:
                st.markdown("**Demographics & exposures**")
                st.write(f"- Age: **{patient.age}**")
                st.write(f"- Gender: **{gender_label(patient.gender)}**")
                st.write(f"- Air pollution: **{patient.air_pollution}**")
                st.write(f"- Alcohol use: **{patient.alcohol_use}**")
                st.write(f"- Dust allergy: **{patient.dust_allergy}**")
                st.write(f"- Occupational hazards: **{patient.occupational_hazards}**")
                st.write(f"- Genetic risk: **{patient.genetic_risk}**")
                st.write(f"- Chronic lung disease: **{patient.chronic_lung_disease}**")
                st.write(f"- Balanced diet: **{patient.balanced_diet}**")
                st.write(f"- Obesity: **{patient.obesity}**")
                st.write(f"- Smoking: **{patient.smoking}**")
                st.write(f"- Passive smoker: **{patient.passive_smoker}**")

            # Symptoms + prediction
            with c2:
                st.markdown("**Symptoms & model output**")
                st.write(f"- Chest pain: **{patient.chest_pain}**")
                st.write(f"- Coughing of blood: **{patient.coughing_of_blood}**")
                st.write(f"- Fatigue: **{patient.fatigue}**")
                st.write(f"- Weight loss: **{patient.weight_loss}**")
                st.write(f"- Shortness of breath: **{patient.shortness_of_breath}**")
                st.write(f"- Wheezing: **{patient.wheezing}**")
                st.write(f"- Swallowing difficulty: **{patient.swallowing_difficulty}**")
                st.write(f"- Clubbing of finger nails: **{patient.clubbing_of_finger_nails}**")

                st.markdown("---")
                st.markdown("**Model prediction**")
                if risk is None:
                    st.warning("No prediction found for this appointment yet.")
                else:
                    st.write(f"- Risk band: **{risk.risk_band}**")
                    st.write(f"- Probability: **{risk.probability:.3f}**")
                    st.write(f"- Status: `{risk.status}`")
                    st.write(f"- Generated at: {friendly_datetime(risk.created_at)}")
            
                st.markdown("---")
                # PDF export for this appointment
                pdf_bytes = appointment_to_pdf_bytes(appt, patient, risk)
                file_name = f"appointment_{patient.mrn}_{appt.id}.pdf"

                st.download_button(
                    label="Download PDF report for this appointment",
                    data=pdf_bytes,
                    file_name=file_name,
                    mime="application/pdf",
                )


# ---------- MAIN ----------

def main():
    if "logged_in" not in st.session_state or not st.session_state.logged_in:
        login_view()
    else:
        dashboard_view()


if __name__ == "__main__":
    main()
