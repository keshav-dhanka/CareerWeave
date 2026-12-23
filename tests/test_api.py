import unittest
from unittest.mock import patch
# pyrefly: ignore [missing-import]
from fastapi.testclient import TestClient
from backend.main import app
from backend.security import get_current_user

class TestAPI(unittest.TestCase):
    
    def setUp(self):
        from backend import model_health, rate_budget
        model_health.reset()
        rate_budget.reset()
        self.client = TestClient(app)
        # Setup override for protected endpoints so we don't need real JWTs during testing
        self.client.app.dependency_overrides[get_current_user] = lambda: {"id": 10, "full_name": "Test User", "email": "test@example.com"}

    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_roadmap_budget_returns_readable_429(self, mock_weave, mock_gen):
        from backend.schemas import CareerContext
        mock_weave.return_value = CareerContext(target_name="X", target_degree="B.Sc", target_role="Data Scientist", current_skills="Python")
        mock_gen.return_value = self._roadmap()
        payload = {"user_prompt": "I want to become a data scientist"}
        codes = [self.client.post("/generate/preview", json=payload).status_code for _ in range(16)]
        self.assertEqual(codes[:15], [200] * 15)
        self.assertEqual(codes[15], 429)
        last = self.client.post("/generate/preview", json=payload)
        self.assertIn("Too many roadmaps", last.json()["detail"])
        self.assertIn("Retry-After", last.headers)

    @patch('backend.main.generator.weave_from_prompt', return_value=None)
    def test_request_cap_returns_readable_detail(self, _mock_weave):
        from backend.main import limiter
        limiter.reset()
        payload = {"user_prompt": "I want to become a data scientist"}
        codes = [self.client.post("/generate/preview", json=payload).status_code for _ in range(61)]
        self.assertEqual(codes[60], 429)
        self.assertIn("Too many requests", self.client.post("/generate/preview", json=payload).json()["detail"])
        limiter.reset()

    def tearDown(self):
        self.client.app.dependency_overrides = {}

    def test_health_check(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "Online", "message": "Career Weave API is ready."})

    @patch('backend.main.db.create_user')
    def test_signup_auto_login(self, mock_create):
        # Database successfully creates user and returns ID 10
        mock_create.return_value = 10
        
        payload = {
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "securepassword123"
        }
        response = self.client.post("/signup", json=payload)
        
        self.assertEqual(response.status_code, 200)
        # Proves Auto-login returns a JWT token immediately
        self.assertIn("access_token", response.json())
        mock_create.assert_called_once()

    @patch('backend.main.db.get_all_user_roadmaps')
    def test_protected_history_endpoint(self, mock_get_roadmaps):
        # Database returns fake roadmaps
        mock_get_roadmaps.return_value = [{"id": 1, "career_goal": "AI Engineer"}]
        
        # We don't provide a Bearer token in headers, but it works because of the override we set up in setUp!
        response = self.client.get("/history")
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        # Proves it grabbed the injected dependency ID correctly
        mock_get_roadmaps.assert_called_once_with(10)

    @patch('backend.main.generator.weave_from_prompt')
    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.db.save_complete_roadmap')
    def test_generate_interconnection(self, mock_save, mock_gen, mock_weave):
        """Tests the full flow from API to Generator to DB without real AI hits."""
        # 1. Mock context extraction
        from backend.schemas import CareerContext, CareerRoadmap
        mock_weave.return_value = CareerContext(
            target_name="Explorer", # Testing the fallback logic!
            target_degree="Self Taught",
            target_role="Frontend Dev",
            current_skills="HTML"
        )
        
        # 2. Mock roadmap generation
        mock_gen.return_value = CareerRoadmap(
            target_name="Test User",
            target_degree="Self Taught",
            career_goal="Frontend Dev",
            is_feasible=True,
            domain="Tech",
            feasibility_reasoning="Very doable.",
            current_skill_level="Beginner",
            skill_gap_summary="Needs CSS.",
            total_weeks=4,
            curriculum=[]
        )
        
        # 3. Mock DB save
        mock_save.return_value = True

        payload = {"user_id": 10, "user_prompt": "I want to be a frontend dev."}
        response = self.client.post("/generate", json=payload)
        
        # Assertions
        self.assertEqual(response.status_code, 200)
        mock_weave.assert_called_once()
        mock_gen.assert_called_once()
        mock_save.assert_called_once()
        
        # Most importantly, verify the endpoint successfully intercepted "Explorer" and gave the AI the true DB name!
        called_context = mock_gen.call_args[0][0]
        self.assertEqual(called_context.target_name, "Test User")

    def test_example_endpoints_removed(self):
        """Examples are bundled in the frontend now, so the API no longer serves them."""
        self.assertEqual(self.client.get("/examples").status_code, 404)
        self.assertEqual(self.client.get("/examples/roadmap/1").status_code, 404)

    @patch('backend.main.db.verify_password', return_value=False)
    @patch('backend.main.db.get_user_by_email')
    def test_login_error_does_not_reveal_whether_email_exists(self, mock_get_user, _mock_verify):
        form = {"username": "someone@example.com", "password": "wrong-password"}

        mock_get_user.return_value = None  # unknown email
        unknown = self.client.post("/login", data=form)

        mock_get_user.return_value = {"id": 1, "email": "someone@example.com", "password_hash": "x"}
        wrong_pw = self.client.post("/login", data=form)

        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(wrong_pw.status_code, 401)
        self.assertEqual(unknown.json(), wrong_pw.json())

    def test_cors_blocks_unknown_origin(self):
        allowed = self.client.get("/api/health", headers={"Origin": "http://localhost:5173"})
        blocked = self.client.get("/api/health", headers={"Origin": "https://evil.example"})
        self.assertEqual(allowed.headers.get("access-control-allow-origin"), "http://localhost:5173")
        self.assertNotIn("access-control-allow-origin", blocked.headers)

    def test_unknown_model_is_rejected(self):
        response = self.client.post("/generate", json={"user_prompt": "I want to be a dev", "model": "not-a-real-model"})
        self.assertEqual(response.status_code, 422)

    @patch('backend.main.generator.weave_from_prompt', return_value=None)
    def test_allowed_model_is_forwarded_to_generator(self, mock_weave):
        self.client.post("/generate", json={"user_prompt": "I want to be a dev", "model": "gemini-3.1-flash-lite"})
        mock_weave.assert_called_once()
        session = mock_weave.call_args.kwargs["session"]
        self.assertEqual(session.requested, "gemini-3.1-flash-lite")

    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_response_reports_model_that_was_actually_used(self, mock_weave, mock_gen):
        from backend.schemas import CareerContext, CareerRoadmap

        def first_pass(prompt, session=None):
            session.advance()  # simulate: the picked model ran out of quota, the next one served the request
            return CareerContext(target_name="K", target_degree="B.Tech", target_role="Data Scientist", current_skills="Python")

        mock_weave.side_effect = first_pass
        mock_gen.return_value = CareerRoadmap(
            target_name="K", target_degree="B.Tech", career_goal="Data Scientist", is_feasible=True, domain="Tech",
            feasibility_reasoning="ok", current_skill_level="Beginner", skill_gap_summary="s", total_weeks=1, curriculum=[],
        )

        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a data scientist", "model": "gemini-3.6-flash"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Model-Requested"], "gemini-3.6-flash")
        self.assertNotEqual(response.headers["X-Model-Used"], "gemini-3.6-flash")

    @patch('backend.main.generator.weave_from_prompt')
    def test_picked_model_at_limit_returns_429_with_code(self, mock_weave):
        def fail(prompt, session=None):
            session.requested_limit_reached = True
            return None

        mock_weave.side_effect = fail
        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a data scientist", "model": "gemini-3-flash-preview"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers["X-Error-Code"], "model_limit_reached")
        self.assertIn("Try another model", response.json()["detail"])

    @patch('backend.main.generator.weave_from_prompt')
    def test_all_models_exhausted_returns_clear_503(self, mock_weave):
        def fail(prompt, session=None):
            while session.advance():
                pass
            return None

        mock_weave.side_effect = fail
        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a data scientist"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("free limit", response.json()["detail"])

    def test_prompt_length_is_capped(self):
        response = self.client.post("/generate", json={"user_prompt": "x" * 5000})
        self.assertEqual(response.status_code, 422)

    @patch('backend.main.db.save_complete_roadmap')
    def test_save_preview_rejects_oversized_roadmap(self, mock_save):
        node = {
            "week_number": 1, "topic": "t", "key_objective": "k", "task": "x",
            "difficulty": "Beginner", "estimated_hours": 5, "resources": [],
        }
        payload = {
            "target_name": "A", "target_degree": "B", "career_goal": "C", "is_feasible": True,
            "domain": "Tech", "feasibility_reasoning": "r", "current_skill_level": "Beginner",
            "skill_gap_summary": "s", "total_weeks": 100, "curriculum": [node] * 100,
        }
        response = self.client.post("/roadmap/save-preview", json=payload)
        self.assertEqual(response.status_code, 422)
        mock_save.assert_not_called()


    # ---- "tell us more" dialog ----
    def _context(self, **overrides):
        from backend.schemas import CareerContext
        values = dict(target_name="Explorer", target_degree="Open Background", target_role="Content Creator",
                      current_skills="None", suggested_skills=["Video Editing", "Canva", "video editing", "Scriptwriting"])
        values.update(overrides)
        return CareerContext(**values)

    def _roadmap(self):
        from backend.schemas import CareerRoadmap
        return CareerRoadmap(
            target_name="Guest", target_degree="x", career_goal="Content Creator", is_feasible=True, domain="Creative",
            feasibility_reasoning="ok", current_skill_level="Beginner", skill_gap_summary="s", total_weeks=1, curriculum=[],
        )

    @patch('backend.main.generator.weave_from_prompt')
    def test_missing_skills_asks_for_more_info_instead_of_failing(self, mock_weave):
        mock_weave.return_value = self._context()
        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a content creator"})
        self.assertEqual(response.status_code, 422)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], "needs_more_info")
        self.assertEqual(detail["missing"], ["skills", "education"])
        self.assertEqual(detail["target_role"], "Content Creator")
        self.assertEqual(detail["suggested_skills"], ["Video Editing", "Canva", "Scriptwriting"])  # de-duplicated

    @patch('backend.main.generator.weave_from_prompt')
    def test_missing_role_is_asked_for_too(self, mock_weave):
        mock_weave.return_value = self._context(target_role="Not Provided", current_skills="Excel", target_degree="B.Com", suggested_skills=[])
        detail = self.client.post("/generate/preview", json={"user_prompt": "I know Excel"}).json()["detail"]
        self.assertEqual(detail["missing"], ["role"])
        self.assertIsNone(detail["target_role"])

    @patch('backend.main.generator.weave_from_prompt')
    def test_only_missing_education_does_not_open_the_dialog(self, mock_weave):
        mock_weave.return_value = self._context(current_skills="Editing, Canva")
        with patch('backend.main.generator.generate_roadmap', return_value=self._roadmap()):
            response = self.client.post("/generate/preview", json={"user_prompt": "I know editing and Canva, I want to be a content creator"})
        self.assertEqual(response.status_code, 200)

    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_answers_from_the_dialog_fill_the_gaps_and_generation_continues(self, mock_weave, mock_gen):
        mock_weave.return_value = self._context()
        mock_gen.return_value = self._roadmap()
        payload = {
            "user_prompt": "I want to be a content creator",
            "details": {"skills": ["Video Editing", "Canva"], "education": "Diploma"},
        }
        response = self.client.post("/generate/preview", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_weave.call_args.args[0], "I want to be a content creator")  # answers are data, never added to the prompt
        brief = mock_gen.call_args.args[0]
        self.assertEqual(brief.current_skills, "Video Editing, Canva")
        self.assertEqual(brief.target_degree, "Diploma")

    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_skipping_everything_falls_back_to_beginner_without_asking_again(self, mock_weave, mock_gen):
        mock_weave.return_value = self._context()
        mock_gen.return_value = self._roadmap()
        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a content creator", "details": {"skills": []}})
        self.assertEqual(response.status_code, 200)
        brief = mock_gen.call_args.args[0]
        self.assertIn("Beginner", brief.current_skills)

    def test_dialog_answers_are_size_limited(self):
        response = self.client.post("/generate/preview", json={"user_prompt": "I want to be a creator", "details": {"skills": ["x"] * 31}})
        self.assertEqual(response.status_code, 422)


    # ---- context token (the retry skips the first AI pass) ----
    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_retry_with_token_does_not_call_the_extraction_again(self, mock_weave, mock_gen):
        mock_weave.return_value = self._context()
        mock_gen.return_value = self._roadmap()
        first = self.client.post("/generate/preview", json={"user_prompt": "I want to be a content creator"})
        token = first.json()["detail"]["context_token"]
        self.assertEqual(mock_weave.call_count, 1)

        retry = self.client.post("/generate/preview", json={
            "user_prompt": "I want to be a content creator", "context_token": token, "details": {"skills": ["Canva"]},
        })
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(mock_weave.call_count, 1)  # no second extraction
        self.assertEqual(mock_gen.call_args.args[0].target_role, "Content Creator")

    @patch('backend.main.generator.generate_roadmap')
    @patch('backend.main.generator.weave_from_prompt')
    def test_forged_or_foreign_token_falls_back_to_extracting_again(self, mock_weave, mock_gen):
        mock_weave.return_value = self._context(current_skills="Canva")
        mock_gen.return_value = self._roadmap()
        from backend.security import create_clarify_token
        foreign = create_clarify_token({"target_role": "Hacker"}, user_id=999)  # a token minted for another user
        for token in ("not-a-token", foreign):
            mock_weave.reset_mock()
            response = self.client.post("/generate/preview", json={
                "user_prompt": "I want to be a content creator", "context_token": token, "details": {"skills": ["Canva"]},
            })
            self.assertEqual(response.status_code, 200)
            self.assertEqual(mock_weave.call_count, 1)
            self.assertEqual(mock_gen.call_args.args[0].target_role, "Content Creator")

    @patch('backend.main.generator.weave_from_prompt')
    def test_answering_the_dialog_does_not_spend_the_roadmap_budget(self, mock_weave):
        mock_weave.return_value = self._context()
        for _ in range(30):  # far more dialog round-trips than the 15/hour roadmap budget
            self.assertEqual(self.client.post("/generate/preview", json={"user_prompt": "I want to be a content creator"}).status_code, 422)

    # ---- model health, /models ----
    def test_models_endpoint_lists_models_and_availability(self):
        from backend import model_health
        model_health.mark_quota_exhausted("gemini-3-flash-preview")
        models = self.client.get("/models").json()
        by_id = {m["id"]: m for m in models}
        self.assertEqual(models[0]["id"], "gemini-3.5-flash-lite")
        self.assertTrue(models[0]["default"])
        self.assertFalse(by_id["gemini-3-flash-preview"]["available"])
        self.assertTrue(by_id["gemini-3.8-flash"]["available"])
        self.assertTrue(all({"label", "hint", "group"} <= m.keys() for m in models))

    # ---- database outage ----
    def test_database_outage_is_a_503_not_a_credentials_error(self):
        from backend.database_manager import DatabaseUnavailable
        self.client.app.dependency_overrides = {}
        from backend.security import create_access_token
        token = create_access_token({"sub": "a@b.com"})
        with patch('backend.security.get_user_by_email', side_effect=DatabaseUnavailable()):
            response = self.client.get("/history", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("database", response.json()["detail"].lower())

    def test_unknown_user_in_token_is_still_a_401(self):
        self.client.app.dependency_overrides = {}
        from backend.security import create_access_token
        token = create_access_token({"sub": "ghost@b.com"})
        with patch('backend.security.get_user_by_email', return_value=None):
            response = self.client.get("/history", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(response.status_code, 401)

if __name__ == '__main__':
    unittest.main()
