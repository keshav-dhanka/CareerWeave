import unittest
from unittest.mock import patch, MagicMock
from backend.generator import weave_from_prompt, generate_roadmap, ModelSession
from backend.models_config import MODELS
from backend.schemas import CareerContext

CONTEXT_JSON = '{"target_name": "Keshav", "target_degree": "B.Tech", "target_role": "AI Engineer", "current_skills": "Python, SQL"}'


def _ok_response():
    response = MagicMock()
    response.text = CONTEXT_JSON
    return response


def _used_models(instance):
    return [c.kwargs["model"] for c in instance.models.generate_content.call_args_list]


@patch('backend.generator.Client')
@patch('backend.generator.gemini_api_key', 'fake_key')
class TestGenerator(unittest.TestCase):

    def setUp(self):
        from backend import model_health
        model_health.reset()

    def test_weave_from_prompt_success(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.return_value = _ok_response()

        result = weave_from_prompt("I am Keshav, a B.Tech student who knows Python and wants to be an AI Engineer.")

        self.assertIsNotNone(result)
        self.assertEqual(result.target_name, "Keshav")
        self.assertEqual(result.target_role, "AI Engineer")
        instance.models.generate_content.assert_called_once()
        self.assertEqual(_used_models(instance), [MODELS[0]])  # default model when none is picked

    def test_picked_model_is_tried_first(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.return_value = _ok_response()

        weave_from_prompt("anything", session=ModelSession("gemini-3.6-flash"))

        self.assertEqual(_used_models(instance), ["gemini-3.6-flash"])

    def test_picked_model_already_at_limit_is_not_replaced(self, MockClient):
        """Limit reached before anything started: don't switch, tell the user to pick another model."""
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED quota")
        session = ModelSession("gemini-3-flash-preview")

        result = weave_from_prompt("anything", session=session)

        self.assertIsNone(result)
        self.assertTrue(session.requested_limit_reached)
        self.assertFalse(session.switched)
        self.assertEqual(_used_models(instance), ["gemini-3-flash-preview"])  # no other model was tried

    def test_limit_reached_mid_generation_switches_and_stays(self, MockClient):
        """Limit reached during the request (after the first pass worked): switch, and keep the new model."""
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = [_ok_response(), Exception("429 quota"), _ok_response()]
        session = ModelSession("gemini-3.6-flash")

        first = weave_from_prompt("first pass", session=session)   # served by the picked model
        second = weave_from_prompt("second pass", session=session)  # picked model runs out here

        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        used = _used_models(instance)
        self.assertEqual(used[0], "gemini-3.6-flash")
        self.assertEqual(used[1], "gemini-3.6-flash")      # tried again, got the limit error
        self.assertNotEqual(used[2], "gemini-3.6-flash")   # then switched
        self.assertTrue(session.switched)
        self.assertFalse(session.requested_limit_reached)

    def test_timed_out_call_falls_back_to_next_model(self, MockClient):
        """A call that hangs past the time limit is treated like an unavailable model: use the next one."""
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = [Exception("The read operation timed out"), _ok_response()]
        session = ModelSession("gemini-3.6-flash")

        self.assertIsNotNone(weave_from_prompt("anything", session=session))

        used = _used_models(instance)
        self.assertEqual(used[0], "gemini-3.6-flash")
        self.assertNotEqual(used[1], "gemini-3.6-flash")
        self.assertTrue(session.switched)
        self.assertFalse(session.requested_limit_reached)

    def test_client_gets_time_limit_and_no_sdk_retry(self, MockClient):
        from backend.generator import EXTRACT_TIMEOUT_S
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.return_value = _ok_response()

        weave_from_prompt("anything")

        options = MockClient.call_args.kwargs["http_options"]
        self.assertEqual(options.timeout, int(EXTRACT_TIMEOUT_S * 1000))
        self.assertEqual(options.retry_options.attempts, 1)

    def test_overloaded_model_at_start_still_falls_back(self, MockClient):
        """Overload (503) is not a quota limit: it keeps falling back to the next model."""
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = [Exception("503 Server Overloaded"), _ok_response()]
        session = ModelSession("gemini-3.6-flash")

        self.assertIsNotNone(weave_from_prompt("anything", session=session))
        self.assertTrue(session.switched)

    def test_gives_up_after_every_model_hit_its_limit_mid_generation(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED quota")
        session = ModelSession()
        session.has_responded = True  # an earlier pass already worked, so this is "mid-generation"

        context = CareerContext(target_name="Keshav", target_degree="B.Tech", target_role="AI Engineer", current_skills="Python")
        result = generate_roadmap(context, session=session)

        self.assertIsNone(result)
        self.assertTrue(session.exhausted)
        self.assertEqual(sorted(_used_models(instance)), sorted(MODELS))  # each model tried exactly once


@patch('backend.generator.Client')
@patch('backend.generator.gemini_api_key', 'fake_key')
class TestModelMemory(unittest.TestCase):
    def setUp(self):
        from backend import model_health
        self.health = model_health
        model_health.reset()

    def test_failure_is_remembered_and_blocks_the_next_request_without_calling_google(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED quota")

        weave_from_prompt("one", session=ModelSession("gemini-3-flash-preview"))
        self.assertEqual(instance.models.generate_content.call_count, 1)

        second = ModelSession("gemini-3-flash-preview")
        self.assertIsNone(weave_from_prompt("two", session=second))
        self.assertTrue(second.requested_limit_reached)
        self.assertEqual(instance.models.generate_content.call_count, 1)  # not called again

    def test_fallback_skips_models_that_just_failed(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        self.health.mark_quota_exhausted("gemini-3.1-flash-lite")  # would be the first fallback
        instance.models.generate_content.side_effect = [Exception("429 quota"), _ok_response(), _ok_response()]
        session = ModelSession("gemini-3.5-flash-lite")
        session.has_responded = True  # mid-generation, so switching is allowed

        self.assertIsNotNone(weave_from_prompt("x", session=session))
        self.assertEqual(session.current, MODELS[2])  # skipped the cooling-down model (MODELS[1])

    def test_overloaded_pick_is_skipped_silently_at_the_start(self, MockClient):
        instance = MagicMock()
        MockClient.return_value.__enter__.return_value = instance
        instance.models.generate_content.return_value = _ok_response()
        self.health.mark_unavailable("gemini-3.5-flash-lite")
        session = ModelSession("gemini-3.5-flash-lite")

        self.assertIsNotNone(weave_from_prompt("x", session=session))
        self.assertTrue(session.switched)
        self.assertNotEqual(_used_models(instance)[0], "gemini-3.5-flash-lite")

    def test_cooldown_expires(self, MockClient):
        from unittest.mock import patch as p
        self.health.mark_quota_exhausted("gemini-3.8-flash")
        self.assertFalse(self.health.is_available("gemini-3.8-flash"))
        with p("backend.model_health.time.monotonic", return_value=10**9):
            self.assertTrue(self.health.is_available("gemini-3.8-flash"))


class TestGeneratorConfig(unittest.TestCase):
    @patch('backend.generator.Client')
    @patch('backend.generator.gemini_api_key', None)
    def test_missing_api_key_returns_none_without_calling_ai(self, MockClient):
        self.assertIsNone(weave_from_prompt("anything"))
        MockClient.assert_not_called()

    def test_frontend_and_backend_model_lists_match(self):
        import re
        from pathlib import Path
        js = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "data" / "models.js").read_text(encoding="utf-8")
        frontend_ids = re.findall(r"id:\s*'([^']+)'", js)
        self.assertEqual(frontend_ids, MODELS)



class TestModelCatalog(unittest.TestCase):
    def test_catalog_covers_exactly_the_selectable_models(self):
        from backend.models_config import MODEL_CATALOG
        self.assertEqual(list(MODEL_CATALOG), MODELS)
        for entry in MODEL_CATALOG.values():
            self.assertEqual(set(entry), {"label", "hint", "group"})
            self.assertIn(entry["group"], {"main", "more"})

if __name__ == '__main__':
    unittest.main()
