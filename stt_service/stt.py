from __future__ import annotations

import os
import tempfile
from typing import Any

import torch
from fastapi import UploadFile
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline

MODEL_ID = "openai/whisper-large-v3-turbo"


def create_stt_pipeline() -> Any:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if device == "cuda" else torch.float32

    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        MODEL_ID,
        torch_dtype=torch_dtype,
        low_cpu_mem_usage=True,
    ).to(device)
    processor = AutoProcessor.from_pretrained(MODEL_ID)

    return pipeline(
        "automatic-speech-recognition",
        model=model,
        tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        device=0 if device == "cuda" else -1,
    )


async def transcribe_upload(file: UploadFile, audio_pipeline: Any) -> str:
    suffix = os.path.splitext(file.filename or "")[1].lower() or ".wav"

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        result = audio_pipeline(
            tmp_path,
            generate_kwargs={"language": "english", "task": "transcribe"},
        )
    finally:
        if "tmp_path" in locals() and os.path.exists(tmp_path):
            os.remove(tmp_path)

    return result.get("text", "") if isinstance(result, dict) else ""
