import unittest
from unittest.mock import Mock

from services.llm_service import LocalLLMService


class ReportContextTests(unittest.TestCase):
    def setUp(self):
        self.service = LocalLLMService.__new__(LocalLLMService)
        self.service.context_size = 32768
        self.model = self.service.llm = Mock()
        self.service._load_model = Mock()
        self.service.formatter = Mock()
        self.service.formatter.return_value.prompt = "formatted lesson"
        self.service.formatter.return_value.added_special = True

    def check_size(self, tokens):
        self.model.tokenize.return_value = range(tokens)
        self.service._ensure_context([], 4096)

    def test_exact_fit_keeps_original_model(self):
        self.check_size(32768 - 4096)
        self.model.tokenize.assert_called_once_with(
            b"formatted lesson", add_bos=False, special=True
        )
        self.model.close.assert_not_called()
        self.service._load_model.assert_not_called()

    def test_report_reservation_triggers_expansion(self):
        self.check_size(32768 - 4096 + 1)
        self.model.close.assert_called_once()
        self.service._load_model.assert_called_once_with(65536)

    def test_exact_fit_at_maximum(self):
        self.check_size(65536 - 4096)
        self.service._load_model.assert_called_once_with(65536)

    def test_overflow_fails_before_reloading(self):
        with self.assertRaisesRegex(ValueError, "65,536"):
            self.check_size(65536 - 4096 + 1)
        self.service._load_model.assert_not_called()
