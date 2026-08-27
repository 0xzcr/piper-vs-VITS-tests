"""Checkpoint utilities for Piper training."""

import inspect
import logging
import tempfile

import torch

_LOGGER = logging.getLogger(__name__)


def clean_checkpoint(checkpoint_path, target_num_speakers):
    """Remove stale hyperparameters and prepare a checkpoint for warm-starting."""
    from .vits.lightning import VitsModel

    checkpoint = torch.load(checkpoint_path, weights_only=False, map_location="cpu")
    hparams = checkpoint.get("hyper_parameters")
    if hparams is None:
        return checkpoint_path

    valid_params = set(inspect.signature(VitsModel.__init__).parameters)
    invalid_params = set(hparams) - valid_params
    for param in invalid_params:
        _LOGGER.info("Removing invalid parameter '%s' from checkpoint", param)
        del hparams[param]

    updated = bool(invalid_params)

    if target_num_speakers > 1:
        checkpoint_num_speakers = hparams.get("num_speakers", 1)
        has_speaker_embedding = any(
            key.startswith("model_g.emb_g.")
            for key in checkpoint.get("state_dict", {})
        )
        if checkpoint_num_speakers == 1 and not has_speaker_embedding:
            keep = {"state_dict", "hyper_parameters", "pytorch-lightning_version"}
            for key in list(checkpoint):
                if key not in keep:
                    del checkpoint[key]
            updated = True

    if not updated:
        return checkpoint_path

    with tempfile.NamedTemporaryFile(suffix=".ckpt", delete=False) as output:
        torch.save(checkpoint, output.name)
        return output.name
