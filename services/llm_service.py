
import logging
import os
import sys
from functools import partial

import config
from services.hardware import metal_available
from services.report_format import format_default_report

logger = logging.getLogger(__name__)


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

        gpu_layers = config.LLM_GPU_LAYERS
        if sys.platform == "darwin" and (gpu_layers == 0 or not metal_available()):
            os.environ.setdefault("GGML_METAL_DEVICES", "0")
            gpu_layers = 0

        from llama_cpp import Llama, llama_supports_gpu_offload

        if gpu_layers and not llama_supports_gpu_offload():
            gpu_layers = 0

        options = {
            "model_path": str(model_path),
            "n_ctx": context_size,
            "n_threads": config.LLM_THREADS,
            "verbose": config.LLM_VERBOSE,
        }
        try:
            self.llm = Llama(**options, n_gpu_layers=gpu_layers, offload_kqv=bool(gpu_layers))
        except (RuntimeError, ValueError) as error:
            if not gpu_layers:
                raise
            logger.warning("Report model GPU setup failed. Retrying on CPU: %s", error)
            self.llm = Llama(**options, n_gpu_layers=0, offload_kqv=False)
            gpu_layers = 0

        self.device = ("Metal" if sys.platform == "darwin" else "GPU") if gpu_layers else "CPU"
        self._disable_thinking()

    def _disable_thinking(self):
        template = self.llm.metadata.get("tokenizer.chat_template", "")
        if "enable_thinking" not in template:
            return

        from llama_cpp.llama_chat_format import (
            Jinja2ChatFormatter,
            chat_formatter_to_chat_completion_handler,
        )

        eos_id = self.llm.token_eos()
        bos_id = self.llm.token_bos()
        formatter = Jinja2ChatFormatter(
            template=template,
            eos_token=self.llm.detokenize([eos_id], special=True).decode() if eos_id >= 0 else "",
            bos_token=self.llm.detokenize([bos_id], special=True).decode() if bos_id >= 0 else "",
            stop_token_ids=[eos_id] if eos_id >= 0 else [],
        )
        self.llm.chat_handler = chat_formatter_to_chat_completion_handler(
            partial(formatter, enable_thinking=False)
        )

    def generate(
        self,
        instruction,
        transcript,
        max_tokens=config.LLM_MAX_TOKENS,
        chunk_callback=None,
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
            stream=True,
        )
        chunks = []
        for event in response:
            if text := event["choices"][0]["delta"].get("content"):
                chunks.append(text)
                if chunk_callback:
                    chunk_callback(len(chunks))

        report = "".join(chunks).strip()
        if not report:
            raise RuntimeError("The language model returned an empty report.")
        if instruction.partition("\n\nLesson participants:\n")[0] == config.DEFAULT_REPORT_INSTRUCTION:
            return format_default_report(report)
        return report

    def close(self):
        close = getattr(self.llm, "close", None)

        if callable(close):
            close()
