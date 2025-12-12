import csv

from django.core.management.base import BaseCommand, CommandError
from core.models import Patient


class Command(BaseCommand):
    help = "Import patients from a CSV file into the Patient table."

    def add_arguments(self, parser):
        parser.add_argument(
            "csv_path",
            type=str,
            help="Path to the CSV file containing patient data.",
        )

    def handle(self, *args, **options):
        csv_path = options["csv_path"]

        try:
            with open(csv_path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)

                patients_to_create = []
                count = 0

                for row in reader:
                    # Map CSV columns -> Patient fields.
                    # Adjust these if your CSV headers differ.
                    try:
                        patient = Patient(
                            mrn=(1000 + count),
                            age=int(row["Age"]),
                            gender=int(row["Gender"]),
                            air_pollution=int(row.get("Air Pollution", 4)),
                            alcohol_use=int(row.get("Alcohol Use", 4)),
                            dust_allergy=int(row.get("Dust Allergy", 4)),
                            occupational_hazards=int(row.get("Occupational Hazards", 4)),
                            genetic_risk=int(row.get("Genetic Risk", 4)),
                            chronic_lung_disease=int(row.get("chronic Lung Disease", 4)),
                            balanced_diet=int(row.get("Balanced Diet", 4)),
                            obesity=int(row.get("Obesity", 4)),
                            smoking=int(row.get("Smoking", 4)),
                            passive_smoker=int(row.get("Passive Smoker", 4)),
                            chest_pain=int(row.get("Chest Pain", 4)),
                            coughing_of_blood=int(row.get("Coughing of Blood", 4)),
                            fatigue=int(row.get("Fatigue", 4)),
                            weight_loss=int(row.get("Weight Loss", 4)),
                            shortness_of_breath=int(row.get("Shortness of Breath", 4)),
                            wheezing=int(row.get("Wheezing", 4)),
                            swallowing_difficulty=int(row.get("Swallowing Difficulty", 4)),
                            clubbing_of_finger_nails=int(row.get("Clubbing of Finger Nails", 4)),
                            frequent_cold=int(row.get("Frequent Cold", 4)),
                            dry_cough=int(row.get("Dry Cough", 4)),
                            snoring=int(row.get("Snoring", 4)),
                            level=int(row.get("target", 0)),
                        )
                        patients_to_create.append(patient)
                        count += 1
                    except KeyError as e:
                        raise CommandError(f"Missing required column in CSV: {e}")
                    except ValueError as e:
                        raise CommandError(f"Bad value in CSV row {row}: {e}")

                # Bulk insert for speed
                Patient.objects.bulk_create(patients_to_create, ignore_conflicts=True)

        except FileNotFoundError:
            raise CommandError(f"File not found: {csv_path}")

        self.stdout.write(self.style.SUCCESS(f"Imported ~{count} patients from {csv_path}"))
