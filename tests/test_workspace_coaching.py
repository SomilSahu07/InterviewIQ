import json

import httpx
import workspace_coaching as wc


def test_automatic_coaching_uses_public_labels_only(monkeypatch):
    requests = []

    def post(url, **kwargs):
        requests.append(json.dumps(kwargs["json"]))
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": "Quick coaching tip."}]},
                    }
                ]
            },
        )

    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-key")
    monkeypatch.setattr(wc.httpx, "post", post)
    wc._generate.cache_clear()
    try:
        analysis = {
            "missing": ["education"],
            "weak_bullets": ["CONFIDENTIAL"],
            "skills": [{"skill": "Python", "evidence": "CONFIDENTIAL"}],
        }
        assert wc.resume_tip(analysis) == "Quick coaching tip."
        assert (
            wc.job_tip(
                {
                    "score": 50,
                    "requirements": [
                        {"skill": "SQL", "source": "CONFIDENTIAL", "status": "missing"}
                    ],
                }
            )
            == "Quick coaching tip."
        )
        assert (
            wc.interview_tip({"prompt": "CONFIDENTIAL"}, False, "CONFIDENTIAL")
            == "Quick coaching tip."
        )
        assert len(requests) == 3 and all("CONFIDENTIAL" not in item for item in requests)
        assert "Python" in requests[0] and "SQL" in requests[1]

        def fail(*args, **kwargs):
            raise httpx.ReadTimeout("provider unavailable")

        monkeypatch.setattr(wc.httpx, "post", fail)
        assert wc.job_tip({"score": None, "requirements": []}) is None
    finally:
        wc._generate.cache_clear()
