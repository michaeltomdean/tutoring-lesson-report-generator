
import os
import sys

import config


class LocalLLMService:

    def __init__(
        self,
        model_path=config.LLM_MODEL_PATH,
        context_size=config.LLM_CONTEXT_SIZE,
    ):
        model_path = config.resolve_path(model_path)

        if not model_path.is_file():
            raise FileNotFoundError(
                f"LLM model not found: {model_path}"
            )

        if sys.platform == "darwin" and config.LLM_GPU_LAYERS == 0:
            os.environ.setdefault("GGML_METAL_DEVICES", "0")

        from llama_cpp import Llama

        self.llm = Llama(
            model_path=str(model_path),
            n_ctx=context_size,
            n_threads=config.LLM_THREADS,
            n_gpu_layers=config.LLM_GPU_LAYERS,
            verbose=config.LLM_VERBOSE,
        )

    def generate(
        self,
        instruction,
        transcript,
        max_tokens=config.LLM_MAX_TOKENS,
    ):
        response = self.llm.create_chat_completion(
            messages=[
                {
                    "role": "system",
                    "content": config.LLM_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": (
                        f"Report instructions:\n{instruction}\n\n"
                        f"Lesson transcript:\n{transcript}\n\n"
                        "Generate only the requested report."
                    ),
                },
            ],
            temperature=config.LLM_TEMPERATURE,
            max_tokens=max_tokens,
        )

        return response["choices"][0]["message"]["content"] or ""

    def close(self):
        close = getattr(self.llm, "close", None)

        if callable(close):
            close()
