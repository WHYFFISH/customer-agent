"""T15 · 通过现有 AgentLoop 扩展查物流工具。规格见 docs/specs/w01-shipment.md。"""
import inspect
import json

from agent_app.agent import AgentLoop
from agent_app.contracts import RunStatus, ToolCall
from agent_app.doubles import ScriptedModel, final, tool_calls
from agent_app.tools import ToolExecutor, ToolRegistry
from agent_app.tools.availability import GetAvailability
from agent_app.tools.product import GetProductSpec
from agent_app.tools.shipment import GetShipment


def test_t15_registered_shipment_tool_works_through_existing_loop(erp):
    registry = ToolRegistry([GetProductSpec(erp), GetAvailability(erp), GetShipment(erp)])
    specs = registry.specs()
    assert {spec.name for spec in specs} == {
        "get_product_spec", "get_availability", "get_shipment"
    }

    model = ScriptedModel([
        tool_calls(("get_shipment", {"tracking_no": "SF1234567890"})),
        final("这票货物已到达目的地。"),
    ])
    loop = AgentLoop(model, ToolExecutor(registry), specs)

    result = loop.run("查一下 SF1234567890 的物流")

    assert result.status == RunStatus.COMPLETED
    assert erp.calls["get_shipment"] == 1
    messages = model.requests[1]["messages"]
    request = next(message for message in messages if message.get("tool_calls"))
    reply = next(message for message in messages if message["role"] == "tool")
    assert reply["name"] == "get_shipment"
    assert reply["tool_call_id"] == request["tool_calls"][0]["id"]
    payload = json.loads(reply["content"])
    assert payload["ok"] is True
    assert payload["data"]["status_code"] == "arrived"
    assert payload["data"]["last_event_at"] == "2026-09-17T12:04:00+08:00"


def test_t15_shipment_rejects_empty_input_and_reports_not_found(erp):
    executor = ToolExecutor(ToolRegistry([GetShipment(erp)]))

    empty = executor.execute(
        ToolCall("empty", "get_shipment", '{"tracking_no": ""}'), timeout_s=1
    )
    assert not empty.ok
    assert empty.error is not None
    assert empty.error.category == "input_error"
    assert erp.calls["get_shipment"] == 0

    missing = executor.execute(
        ToolCall("missing", "get_shipment", '{"tracking_no": "SF0000000000"}'), timeout_s=1
    )
    assert erp.calls["get_shipment"] == 1
    assert not missing.ok
    assert missing.error is not None
    assert missing.error.category == "not_found"
    assert missing.error.code == "shipment_not_found"


def test_t15_loop_has_no_business_tool_special_cases():
    source = inspect.getsource(AgentLoop)

    assert "get_shipment" not in source
    assert "get_product_spec" not in source
    assert "get_availability" not in source
