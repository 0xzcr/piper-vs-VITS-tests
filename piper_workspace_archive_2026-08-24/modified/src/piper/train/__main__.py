import logging
from pathlib import Path
import sys
import pathlib

import torch
from lightning.pytorch.callbacks import ModelCheckpoint
from lightning.pytorch.cli import LightningCLI

from .checkpoint import clean_checkpoint
from .vits.dataset import VitsDataModule
from .vits.lightning import VitsModel

_LOGGER = logging.getLogger(__package__)

torch.serialization.add_safe_globals(
    [
        (pathlib.PosixPath, "pathlib.PosixPath"),
        (pathlib.PosixPath, "pathlib._local.PosixPath"),
    ]
)

def _process_checkpoint_cleaning():
    """Clean checkpoint and convert --ckpt_path to a pretrained warm start.

    When --clean_checkpoint is specified, the checkpoint is treated as pretrained
    weights only (not a training resume), allowing cross-architecture loading
    such as single-speaker -> multi-speaker conversion.
    """
    sys.argv.remove("--clean_checkpoint")
    try:
        idx = sys.argv.index("--ckpt_path")
        ckpt_path = Path(sys.argv[idx + 1])
    except (ValueError, IndexError):
        return
    if not ckpt_path.exists():
        return

    num_speakers = 1
    try:
        ns_idx = sys.argv.index("--model.num_speakers")
        num_speakers = int(sys.argv[ns_idx + 1])
    except (ValueError, IndexError):
        pass

    # sys.argv must contain strings; clean_checkpoint may return the original
    # pathlib.Path when no rewrite is needed.
    cleaned_path = str(clean_checkpoint(ckpt_path, num_speakers))

    # Replace --ckpt_path so Lightning loads weights only instead of resuming
    # optimizer/trainer state.
    sys.argv[idx] = "--model.vocoder_warmstart_ckpt"
    sys.argv[idx + 1] = cleaned_path
    sys.argv.append("--model.warmstart_pretrained")
    sys.argv.append("true")


# Checkpoint-selection signal. The raw mel L1 ("val_mel") tracks reconstruction
# fidelity and trends down as the model improves, so it is a reasonable key for
# keeping the best checkpoints. It is NOT, however, used to stop training: mel
# L1 saturates early in VITS while the adversarial (GAN) losses keep removing
# audible artifacts, so an early-stop on val_mel fires well before the audio is
# clean. Instead we train on a fixed/open-ended schedule and let the user pick a
# final checkpoint by listening (and/or by "val_mos"). Override from the
# LightningCLI config if you want different behavior.
_MONITOR = "val_mel" #changed from val_most to val_mel (changing cuz)

_DEFAULT_CALLBACKS = [
    ModelCheckpoint(
        monitor=_MONITOR,
        mode="min",
        save_top_k=5,
        save_last=True,
        filename="epoch={epoch}-val_mel={val_mel:.4f}",
        auto_insert_metric_name=False,
    ),
]


class VitsLightningCLI(LightningCLI):
    def add_arguments_to_parser(self, parser):
        parser.link_arguments("data.batch_size", "model.batch_size")
        parser.link_arguments("data.num_symbols", "model.num_symbols")
        parser.link_arguments("model.num_speakers", "data.num_speakers")
        parser.link_arguments("model.sample_rate", "data.sample_rate")
        parser.link_arguments("model.filter_length", "data.filter_length")
        parser.link_arguments("model.hop_length", "data.hop_length")
        parser.link_arguments("model.win_length", "data.win_length")
        parser.link_arguments("model.segment_size", "data.segment_size")


def main():
    logging.basicConfig(level=logging.INFO)

    if "--clean_checkpoint" in sys.argv:
        _process_checkpoint_cleaning()

    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    torch.backends.cudnn.deterministic = False
    _cli = VitsLightningCLI(  # noqa: ignore=F841
        VitsModel,
        VitsDataModule,
        trainer_defaults={
            "max_epochs": -1,
            "callbacks": _DEFAULT_CALLBACKS,
            "log_every_n_steps": 10,
        },
    )



# -----------------------------------------------------------------------------


if __name__ == "__main__":
    main()
