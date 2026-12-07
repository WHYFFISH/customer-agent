"""get_shipment：按运单号查询物流。"""
from __future__ import annotations

from agent_app.contracts import ErpGateway, ToolSpec

SPEC = ToolSpec(
    name="get_shipment",
    description="按运单号查最新物流状态、最后更新时间和事件时间线。只读。",
    parameters={
        "type": "object",
        "properties": {
            "tracking_no": {"type": "string", "description": "非空运单号，如 SF1234567890"},
        },
        "required": ["tracking_no"],
        "additionalProperties": False,
    },
)


class GetShipment:
    spec = SPEC

    def __init__(self, erp: ErpGateway) -> None:
        self._erp = erp

    def run(self, args: dict, *, timeout_s: float) -> dict:
        shipment = self._erp.get_shipment(args["tracking_no"], timeout_s=timeout_s)
        return {
            "tracking_no": shipment["tracking_no"],
            "order_id": shipment.get("order_id"),
            "carrier": shipment.get("carrier"),
            "status_code": shipment.get("status_code"),
            "status_text": shipment.get("status_text"),
            "last_event_at": shipment.get("last_event_at"),
            "events": [
                {
                    "at": event.get("at"),
                    "status_code": event.get("status_code"),
                    "status_text": event.get("status_text"),
                    "location": event.get("location"),
                }
                for event in shipment.get("events", [])
            ],
        }
