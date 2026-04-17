"""
Chess Style CNN Model
=====================
PyTorch CNN that takes a board-state tensor (12 × 8 × 8) and outputs a
scalar style score representing how well a move/position matches a
target playing style (e.g., aggressive, positional, 1350-Elo amateur).

The 12 input channels correspond to:
    Channels 0-5:  White pieces  (P, N, B, R, Q, K)
    Channels 6-11: Black pieces  (p, n, b, r, q, k)
Each channel is a binary 8×8 plane (1 = piece present, 0 = empty).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader


# ─────────────────────────────────────────────
# Model Definition
# ─────────────────────────────────────────────
class ChessStyleCNN(nn.Module):
    """
    Residual CNN for board-position style scoring.

    Architecture:
        Input  →  Conv Block × 3  →  Residual Block × 2  →  Global Pool  →  FC  →  Score
    """

    def __init__(self, num_output: int = 1):
        super().__init__()

        # ── Entry convolution ──
        self.entry = nn.Sequential(
            nn.Conv2d(12, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
        )

        # ── Residual blocks ──
        self.res1 = _ResidualBlock(64, 128)
        self.res2 = _ResidualBlock(128, 256)
        self.res3 = _ResidualBlock(256, 256)

        # ── Global average pooling → fully connected ──
        self.pool = nn.AdaptiveAvgPool2d((1, 1))   # 256 × 1 × 1

        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(64, num_output),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Tensor of shape (B, 12, 8, 8)
        Returns:
            Tensor of shape (B, num_output)
        """
        x = self.entry(x)
        x = self.res1(x)
        x = self.res2(x)
        x = self.res3(x)
        x = self.pool(x)
        return self.head(x)


class _ResidualBlock(nn.Module):
    """Standard residual block with optional channel projection."""

    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_ch),
        )
        # 1×1 projection if channels differ
        self.projection = (
            nn.Sequential(nn.Conv2d(in_ch, out_ch, kernel_size=1), nn.BatchNorm2d(out_ch))
            if in_ch != out_ch else nn.Identity()
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.relu(self.conv(x) + self.projection(x), inplace=True)


# ─────────────────────────────────────────────
# Dataset
# ─────────────────────────────────────────────
class ChessDataset(Dataset):
    """
    Pairs of (board_tensor: 12×8×8 float32, style_score: float32).

    style_score interpretation:
        +1.0 → strongly matches target playing style
         0.0 → neutral
        -1.0 → strongly mismatches
    """

    def __init__(
        self,
        board_tensors: list[torch.Tensor],
        scores: list[float],
    ) -> None:
        assert len(board_tensors) == len(scores)
        self.tensors = board_tensors
        self.scores  = torch.tensor(scores, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.tensors)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.tensors[idx], self.scores[idx]


# ─────────────────────────────────────────────
# Training Loop
# ─────────────────────────────────────────────
def train_model(
    model: ChessStyleCNN,
    train_loader: DataLoader,
    val_loader: DataLoader | None = None,
    num_epochs: int = 50,
    lr: float = 1e-3,
    device: str | None = None,
) -> ChessStyleCNN:
    """
    Train the style CNN.

    Args:
        model:         ChessStyleCNN instance
        train_loader:  DataLoader for training data
        val_loader:    Optional DataLoader for validation
        num_epochs:    Number of training epochs
        lr:            Initial learning rate
        device:        "cuda", "cpu", or None (auto-detect)

    Returns:
        Trained model moved back to CPU.
    """
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    model = model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs)
    criterion = nn.HuberLoss()   # robust to outliers vs pure MSE

    best_val_loss = float("inf")
    best_state_dict = None

    for epoch in range(1, num_epochs + 1):
        # ── Train ──
        model.train()
        train_loss = 0.0
        for batch_x, batch_y in train_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            optimizer.zero_grad()
            pred = model(batch_x).squeeze(-1)
            loss = criterion(pred, batch_y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_loss += loss.item()

        scheduler.step()

        # ── Validate ──
        if val_loader is not None:
            model.eval()
            val_loss = 0.0
            with torch.no_grad():
                for batch_x, batch_y in val_loader:
                    batch_x = batch_x.to(device)
                    batch_y = batch_y.to(device)
                    pred = model(batch_x).squeeze(-1)
                    val_loss += criterion(pred, batch_y).item()
            val_loss /= len(val_loader)

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state_dict = {k: v.clone() for k, v in model.state_dict().items()}

        if epoch % 10 == 0 or epoch == 1:
            avg_train = train_loss / len(train_loader)
            msg = f"Epoch {epoch:3d}/{num_epochs}  train_loss={avg_train:.4f}"
            if val_loader:
                msg += f"  val_loss={val_loss:.4f}"
            print(msg)

    # Restore best weights
    if best_state_dict is not None:
        model.load_state_dict(best_state_dict)

    return model.cpu()
