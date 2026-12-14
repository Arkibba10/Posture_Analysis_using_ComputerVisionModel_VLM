"""FORMA review service.

A small FastAPI service that sits between the browser UI and the GPU pipeline.
The browser never runs pose estimation or the form model; it uploads a clip and
polls a job. Session outputs are read from the pipeline's own session folders.
"""

__version__ = "0.1.0"
