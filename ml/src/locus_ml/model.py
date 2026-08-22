"""Torch modules for the release-gated multimodal model.

The module defines architecture only. Production inference must load a checkpoint and
calibration bundle whose release manifest has passed validation; it must never use a
randomly initialized instance to make a clinical-support prediction.
"""
from dataclasses import dataclass
import torch
from torch import Tensor, nn


class EGNNLayer(nn.Module):
    def __init__(self, hidden_dim: int) -> None:
        super().__init__()
        self.edge_mlp = nn.Sequential(nn.Linear(hidden_dim * 2 + 1, hidden_dim), nn.SiLU(), nn.Linear(hidden_dim, hidden_dim), nn.SiLU())
        self.node_mlp = nn.Sequential(nn.Linear(hidden_dim * 2, hidden_dim), nn.SiLU(), nn.Linear(hidden_dim, hidden_dim))
        self.coord_mlp = nn.Sequential(nn.Linear(hidden_dim, hidden_dim), nn.SiLU(), nn.Linear(hidden_dim, 1, bias=False))

    def forward(self, features: Tensor, coordinates: Tensor, edge_index: Tensor) -> tuple[Tensor, Tensor]:
        source, target = edge_index
        displacement = coordinates[source] - coordinates[target]
        squared_distance = (displacement ** 2).sum(dim=-1, keepdim=True)
        messages = self.edge_mlp(torch.cat([features[source], features[target], squared_distance], dim=-1))
        coordinate_updates = displacement * self.coord_mlp(messages)
        aggregated_messages = torch.zeros_like(features).index_add(0, target, messages)
        aggregated_coordinates = torch.zeros_like(coordinates).index_add(0, target, coordinate_updates)
        updated_features = features + self.node_mlp(torch.cat([features, aggregated_messages], dim=-1))
        return updated_features, coordinates + aggregated_coordinates


class StructuralEncoder(nn.Module):
    def __init__(self, node_feature_dim: int, hidden_dim: int, layers: int = 3) -> None:
        super().__init__()
        self.embed = nn.Linear(node_feature_dim, hidden_dim)
        self.layers = nn.ModuleList(EGNNLayer(hidden_dim) for _ in range(layers))
        self.pool = nn.Sequential(nn.Linear(hidden_dim * 2, hidden_dim), nn.SiLU(), nn.LayerNorm(hidden_dim))

    def forward(self, node_features: Tensor, coordinates: Tensor, edge_index: Tensor, mutated_node_index: Tensor) -> Tensor:
        hidden = self.embed(node_features)
        for layer in self.layers:
            hidden, coordinates = layer(hidden, coordinates, edge_index)
        global_context = hidden.mean(dim=0, keepdim=True).expand(mutated_node_index.shape[0], -1)
        mutation_context = hidden[mutated_node_index]
        return self.pool(torch.cat([mutation_context, global_context], dim=-1))


class ConservationEncoder(nn.Module):
    def __init__(self, vocabulary_size: int, hidden_dim: int, heads: int = 4, layers: int = 3) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocabulary_size, hidden_dim, padding_idx=0)
        layer = nn.TransformerEncoderLayer(d_model=hidden_dim, nhead=heads, dim_feedforward=hidden_dim * 4, batch_first=True, activation="gelu", norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, num_layers=layers)
        self.project = nn.Sequential(nn.Linear(hidden_dim, hidden_dim), nn.GELU(), nn.LayerNorm(hidden_dim))

    def forward(self, tokens: Tensor, padding_mask: Tensor, variant_position: Tensor) -> Tensor:
        encoded = self.encoder(self.embedding(tokens), src_key_padding_mask=padding_mask)
        batch = torch.arange(tokens.shape[0], device=tokens.device)
        return self.project(encoded[batch, variant_position])


class PhenotypeEncoder(nn.Module):
    """Combines ontology-aware likelihood statistics supplied by the feature pipeline."""
    def __init__(self, input_dim: int, hidden_dim: int) -> None:
        super().__init__()
        self.network = nn.Sequential(nn.Linear(input_dim, hidden_dim), nn.SiLU(), nn.LayerNorm(hidden_dim), nn.Linear(hidden_dim, hidden_dim))

    def forward(self, likelihood_features: Tensor) -> Tensor:
        return self.network(likelihood_features)


@dataclass(frozen=True)
class ModelOutput:
    pathogenicity_logit: Tensor
    ddg_mean: Tensor
    ddg_log_variance: Tensor
    moa_logits: Tensor
    epistemic_log_variance: Tensor


class MultimodalVariantModel(nn.Module):
    def __init__(self, structural_node_dim: int, phenotype_dim: int, hidden_dim: int = 128, moa_classes: int = 4) -> None:
        super().__init__()
        self.structure = StructuralEncoder(structural_node_dim, hidden_dim)
        self.conservation = ConservationEncoder(vocabulary_size=24, hidden_dim=hidden_dim)
        self.phenotype = PhenotypeEncoder(phenotype_dim, hidden_dim)
        self.sequence_fallback = nn.Sequential(nn.Linear(2, hidden_dim), nn.SiLU(), nn.LayerNorm(hidden_dim))
        self.modality_gate = nn.Sequential(nn.Linear(hidden_dim * 4 + 3, hidden_dim), nn.SiLU(), nn.Linear(hidden_dim, hidden_dim), nn.Sigmoid())
        self.fusion = nn.Sequential(nn.Linear(hidden_dim * 4, hidden_dim * 2), nn.SiLU(), nn.Dropout(0.15), nn.LayerNorm(hidden_dim * 2))
        self.pathogenicity_head = nn.Linear(hidden_dim * 2, 1)
        self.ddg_head = nn.Linear(hidden_dim * 2, 2)
        self.moa_head = nn.Linear(hidden_dim * 2, moa_classes)
        self.epistemic_head = nn.Linear(hidden_dim * 2, 1)

    def forward(self, *, structural: Tensor, conservation: Tensor, phenotype: Tensor, sequence_features: Tensor, modality_mask: Tensor) -> ModelOutput:
        """Fuse release-precomputed encoders with a binary availability mask.

        `modality_mask` has three columns for structure, conservation, phenotype. It prevents
        absent modalities from being interpreted as biological zeros; sequence fallback is
        always present and the availability vector is passed into the fusion gate.
        """
        sequence = self.sequence_fallback(sequence_features)
        stacked = torch.cat([structural, conservation, phenotype, sequence], dim=-1)
        gated = stacked * self.modality_gate(torch.cat([stacked, modality_mask], dim=-1)).repeat(1, 4)
        shared = self.fusion(gated)
        ddg = self.ddg_head(shared)
        return ModelOutput(pathogenicity_logit=self.pathogenicity_head(shared).squeeze(-1), ddg_mean=ddg[:, 0], ddg_log_variance=ddg[:, 1], moa_logits=self.moa_head(shared), epistemic_log_variance=self.epistemic_head(shared).squeeze(-1))

