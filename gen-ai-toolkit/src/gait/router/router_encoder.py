"""Backward-compatible aliases — use :mod:`gait.encoder` directly."""

from ..encoder import Encoder as RouterEncoder, EncoderLocal as RouterEncoderLocal

__all__ = ["RouterEncoder", "RouterEncoderLocal"]
