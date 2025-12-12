from mlflow.tracking import MlflowClient

client = MlflowClient()
registered_model_name = "pulmoscope_nn"
version_to_promote = 1

client.transition_model_version_stage(
    name=registered_model_name,
    version=version_to_promote,
    stage="Production",
    archive_existing_versions=True,
)