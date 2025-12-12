import torch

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