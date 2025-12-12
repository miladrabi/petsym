import torch
import mlflow
import pandas as pd
from mlflow.tracking import MlflowClient
import mlflow.pytorch
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

EPOCHS = 500

df = pd.read_csv('data/preprocessed/preproc_data.csv')
X = df.iloc[:, 0:-1]
y = df.iloc[:, -1]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, shuffle=True, stratify=None)

device = 'cuda' if torch.cuda.is_available() else 'cpu'

class NN(torch.nn.Module):
    def __init__(self, input_features=2, hidden_features=64, out_features=4):
        super().__init__()
        self.linear_layer = torch.nn.Sequential(
            torch.nn.Linear(in_features=input_features, out_features=hidden_features),
            torch.nn.ReLU(),
            torch.nn.Linear(in_features=hidden_features, out_features=hidden_features),
            torch.nn.ReLU(),
            torch.nn.Linear(in_features=hidden_features, out_features=hidden_features),
            torch.nn.ReLU(),
            torch.nn.Linear(in_features=hidden_features, out_features=out_features),
        )
    def forward(self,x):
        return self.linear_layer(x)

def acc(y_true, y_pred):
    y_true = y_true.cpu().detach().numpy()
    y_pred = y_pred.cpu().detach().numpy()
    return accuracy_score(y_true, y_pred) 

# Data preparation
X_train = torch.tensor(X_train.to_numpy(), dtype=torch.float32, device=device)
y_train = torch.tensor(y_train.to_numpy(), dtype=torch.long,   device=device)

X_test  = torch.tensor(X_test.to_numpy(),  dtype=torch.float32, device=device)
y_test  = torch.tensor(y_test.to_numpy(),  dtype=torch.long,    device=device)

# Set experiment
mlflow.set_experiment("experiment_pulmoscope_nn")

with mlflow.start_run() as run:
    # Create model
    model = NN(input_features=X_train.shape[1], hidden_features=64, out_features=3).to(device)
    optimizer = torch.optim.Adam(params=model.parameters(), lr=0.01)
    loss_fn = torch.nn.CrossEntropyLoss()

    # Log hyperparams
    mlflow.log_param("input_features", X_train.shape[1])
    mlflow.log_param("hidden_features", 64)
    mlflow.log_param("out_features", 3)
    mlflow.log_param("epochs", EPOCHS)
    mlflow.log_param("optimizer", "Adam")
    mlflow.log_param("lr", 0.01)

    # ---------- TRAIN LOOP ----------
    for e in range(EPOCHS):
        model.train()
        y_logit = model(X_train)
        loss = loss_fn(y_logit, y_train)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        # Log training loss every 10 epochs
        if e % 10 == 0:
            y_prob = torch.softmax(y_logit, dim=1)
            y_pred = torch.argmax(y_prob, dim=1)
            train_acc = acc(y_train, y_pred)

            mlflow.log_metric("train_loss", float(loss.item()), step=e)
            mlflow.log_metric("train_acc", float(train_acc), step=e)

        # Eval every 10 epochs
        if e % 10 == 0:
            model.eval()
            with torch.inference_mode():
                y_logit_test = model(X_test)
                test_loss = loss_fn(y_logit_test, y_test)
                y_prob_test = torch.softmax(y_logit_test, dim=1)
                y_pred_test = torch.argmax(y_prob_test, dim=1)
                test_acc = acc(y_test, y_pred_test)

                mlflow.log_metric("test_loss", float(test_loss.item()), step=e)
                mlflow.log_metric("test_acc", float(test_acc), step=e)

            print(f"epoch {e}, train loss: {loss.item():.4f}, test loss: {test_loss:.4f}, test acc: {test_acc:.4f}")

    # ---------- FINAL EVAL ----------
    model.eval()
    with torch.inference_mode():
        y_logit_test = model(X_test)
        final_test_loss = loss_fn(y_logit_test, y_test).item()
        y_pred_test = torch.argmax(torch.softmax(y_logit_test, dim=1), dim=1)
        final_test_acc = acc(y_test, y_pred_test)

    mlflow.log_metric("final_test_loss", float(final_test_loss))
    mlflow.log_metric("final_test_acc", float(final_test_acc))

    # ---------- LOG MODEL ARTIFACT ----------
    mlflow.pytorch.log_model(
        pytorch_model=model,
        artifact_path="model"
    )

    # Tag this run as a "development" candidate
    mlflow.set_tag("stage", "development")

    run_id = run.info.run_id
    print("Finished MLflow run:", run_id)

    # Register the model
    client = MlflowClient()

    # Name of the registered model in MLflow
    registered_model_name = "pulmoscope_nn"

    try:
        client.create_registered_model(registered_model_name)
    except Exception:
        # If it already exists, this will throw; ignore for simple usage
        pass

    model_source = f"runs:/{run_id}/model"

    model_version = client.create_model_version(
        name=registered_model_name,
        source=model_source,
        run_id=run_id,
    )

    print("Created model version:", model_version.version)

    # Optionally set a description or tags
    client.set_model_version_tag(
        name=registered_model_name,
        version=model_version.version,
        key="stage",
        value="development",
    )