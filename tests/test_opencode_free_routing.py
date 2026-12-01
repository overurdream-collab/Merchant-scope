import json
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app import hybrid_ai
from app import agent

def _events(payload):
    return json.dumps({"type":"text","part":{"text":json.dumps(payload,ensure_ascii=False)}})+"\n"

def test_free_model_selected_for_all_marketing_tasks():
    for task in ("content","audience","competition","prospecting","proposal"):
        assert hybrid_ai.select_backend(task)=="opencode_free"
    assert hybrid_ai.FREE_MARKETING_MODEL=="opencode/deepseek-v4.1-flash-free"
    assert hybrid_ai.select_backend("code_review")=="opencode"

def test_free_cli_invocation_temp_directory_and_no_paid_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY","do-not-pass-to-opencode")
    monkeypatch.setenv("MERCHANTSCOPE_AUTH_DSN","postgres-secret")
    monkeypatch.setenv("MERCHANTSCOPE_ALLOW_PAID_FALLBACK","0")
    captured={}
    def runner(argv,**kw):
        captured.update({"argv":argv,**kw})
        return SimpleNamespace(returncode=0,stdout=_events({"summary":"مراجعة","recommendations":[]}),stderr="")
    output=hybrid_ai.marketing_json("Evidence: one example",free_runner=runner)
    assert output["summary"]=="مراجعة"
    assert captured["argv"][0]=="opencode"
    assert captured["argv"][1:3]==["run","--standalone"]
    assert "--format" in captured["argv"] and "json" in captured["argv"]
    assert captured["argv"][captured["argv"].index("--model")+1]=="opencode/deepseek-v4.1-flash-free"
    assert "plan" in captured["argv"]
    assert captured["env"].get("DEEPSEEK_API_KEY") is None
    assert captured["env"].get("MERCHANTSCOPE_AUTH_DSN") is None
    assert captured["timeout"]<=150
    assert not captured["argv"][captured["argv"].index("--agent")+1]=="build"
    assert "merchant_data" not in captured["cwd"]

def test_quota_exhaustion_never_charges_without_optin(monkeypatch):
    monkeypatch.setenv("MERCHANTSCOPE_ALLOW_PAID_FALLBACK","0")
    monkeypatch.setenv("DEEPSEEK_API_KEY","fake-paid-key")
    def quota(argv,**kw):
        return SimpleNamespace(returncode=1,stdout="",stderr="quota exceeded")
    with pytest.raises(HTTPException) as err:
        hybrid_ai.marketing_json("User-consented public post",free_runner=quota,
                                 paid_transport=lambda *a,**k:pytest.fail("Paid provider invoked!"))
    assert err.value.status_code==503
    assert "quota" not in err.value.detail

def test_paid_fallback_explicitly_enabled_and_key_present(monkeypatch):
    monkeypatch.setenv("MERCHANTSCOPE_ALLOW_PAID_FALLBACK","1")
    monkeypatch.setenv("DEEPSEEK_API_KEY","fake-key")
    monkeypatch.setenv("MERCHANTSCOPE_DEEPSEEK_MODEL","deepseek-chat")
    def quota(argv,**kw):
        return SimpleNamespace(returncode=1,stdout="",stderr="quota")
    class FakeResponse:
        def __enter__(self):return self
        def __exit__(self,*args):return False
        def read(self,n):
            return json.dumps({"choices":[{"finish_reason":"stop","message":{"content":'{"summary":"from paid","recommendations":[]}'}}]}).encode()
    used=[]
    def paid(req,timeout):
        used.append((req.full_url,timeout))
        return FakeResponse()
    assert hybrid_ai.marketing_json("Approved text",free_runner=quota,paid_transport=paid)["summary"]=="from paid"
    assert used[0][0]=="https://api.deepseek.com/chat/completions"

def test_missing_paid_config_does_not_attempt_request(monkeypatch):
    monkeypatch.setenv("MERCHANTSCOPE_ALLOW_PAID_FALLBACK","1")
    monkeypatch.delenv("DEEPSEEK_API_KEY",raising=False)
    def fail(argv,**kw):return SimpleNamespace(returncode=1,stdout="",stderr="")
    with pytest.raises(HTTPException) as err:
        hybrid_ai.marketing_json("Approved text",free_runner=fail,
                                 paid_transport=lambda *a,**k:pytest.fail("Should not call"))
    assert err.value.status_code==503

@pytest.mark.parametrize("response",[
    "not-json",
    json.dumps({"type":"tool_use","part":{"tool":"bash"}}),
    json.dumps({"type":"text","part":{"text":"not json"}}),
    json.dumps({"type":"text","part":{"text":"[1,2]"}}),
    json.dumps({"type":"step_finish","part":{}})
])
def test_malformed_or_tool_action_fails_closed(response):
    with pytest.raises(HTTPException) as err:hybrid_ai._collect_opencode_text(response)
    assert err.value.status_code==502

def test_agent_routes_to_free_backend_not_paid(monkeypatch):
    prompt=[]
    monkeypatch.setattr(hybrid_ai,"marketing_json",lambda text:prompt.append(text) or {
       "summary":"إصلاح وصف المنتج","recommendations":[{"problem":"نقص وصف الخدمة","action":"إضافة تفاصيل حقيقية",
       "evidence_ids":[5],"priority":"medium"}]})
    result=agent.run_model("content",{"name":"متجر تجريبي","city":"صنعاء"},[
        {"id":5,"source_url":"https://example.org/post","platform":"website",
         "observed_at":"2026-12-01T00:00:00+03:00","text":"وصف المنتج"}])
    assert result["recommendations"][0]["evidence_ids"]==[5]
    assert "متجر تجريبي" in prompt[0]
