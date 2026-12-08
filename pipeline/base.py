
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Base Class
# Date: December 8, 2026

from abc import ABC, abstractmethod


class PipelineStage(ABC):
    """Common interface for all processing stages."""

    def __init__(self, name, config=None):
        self._name = name
        self.__config = dict(config or {})

    @property
    def name(self):
        return self._name

    @property
    def config(self):
        return self.__config.copy()

    @abstractmethod
    def run(self, context):
        """Execute an individual processing stage."""
        raise NotImplementedError
