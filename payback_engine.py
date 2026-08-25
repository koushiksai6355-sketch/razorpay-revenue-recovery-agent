import json
import os
from datetime import datetime, timezone
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class OrderState(str, Enum):
    FAILED_DETECTED = "FAILED_DETECTED"
    DIAGNOSED = "DIAGNOSED"
    ACTION_DISPATCHED = "ACTION_DISPATCHED"
    RECOVERED = "RECOVERED"
    ESCALATED_HUMAN = "ESCALATED_HUMAN"
    HALTED_POLICY = "HALTED_POLICY"

class ActionType(str, Enum):
    INSTANT_RETRY_LINK = "instant_retry"
    DELAYED_REMINDER = "delayed_reminder"
    DISCOUNT_NUDGE = "discount_nudge"
    ALTERNATE_METHOD = "alternate_method"
    MANUAL_ESCALATION = "manual_escalation"

class AuditRecord(BaseModel):
    timestamp: str
    event_id: str
    order_id: str
    previous_state: OrderState
    current_state: OrderState
    failure_code: str
    diagnosis_path: str
    confidence: float
    selected_strategy: ActionType
    decision_reason: str
    channel: Optional[str] = None
    simulated_message: Optional[str] = None
    recovered: bool = False
    amount: float

class ExceptionItem(BaseModel):
    order_id: str
    reason: str
    timestamp: str
    amount: float

class PaymentStateMachine:
    def __init__(self, max_attempts: int = 2):
        self.max_attempts = max_attempts
        self.processed_orders: set = set()
        self.order_attempts: Dict[str, int] = {}

    def is_duplicate(self, order_id: str) -> bool:
        if order_id in self.processed_orders:
            return True
        self.processed_orders.add(order_id)
        return False

    def validate_policy(self, order_id: str, user_opted_out: bool) -> tuple[bool, str]:
        if user_opted_out:
            return False, "USER_DND_OPT_OUT"
        current = self.order_attempts.get(order_id, 0)
        if current >= self.max_attempts:
            return False, "MAX_RETRIES_EXCEEDED"
        return True, "POLICY_PASSED"

    def record_attempt(self, order_id: str):
        self.order_attempts[order_id] = self.order_attempts.get(order_id, 0) + 1

class PayBackAgent:
    def __init__(self, confidence_threshold: float = 0.85):
        self.confidence_threshold = confidence_threshold
        self.sm = PaymentStateMachine(max_attempts=2)
        self.audit_log: List[AuditRecord] = []
        self.exception_queue: List[ExceptionItem] = []
        self.recovered_orders: List[str] = []

    def diagnose(self, error_code: str, raw_confidence: float) -> tuple[ActionType, str, float, str]:
        rules = {
            "BAD_REQUEST_PAYMENT_TIMED_OUT": ActionType.INSTANT_RETRY_LINK,
            "INSUFFICIENT_FUNDS": ActionType.DELAYED_REMINDER,
            "PAYMENT_CANCELLED_BY_USER": ActionType.DISCOUNT_NUDGE,
            "BANK_SERVER_DOWN": ActionType.ALTERNATE_METHOD,
        }
        if error_code in rules:
            return rules[error_code], "DETERMINISTIC_RULES", raw_confidence, f"Deterministic mapping executed for {error_code}"
        return ActionType.MANUAL_ESCALATION, "AI_FALLBACK", raw_confidence, f"High-risk anomaly / unrecognized code [{error_code}]"

    def generate_message(self, order: Dict[str, Any], strategy: ActionType) -> str:
        name = order.get("customer_name", "there")
        amt = order.get("amount", 0.0)
        link = f"https://rzp.io/i/{order['order_id']}"
        templates = {
            ActionType.INSTANT_RETRY_LINK: f"Hi {name}, your transaction of ₹{amt:,.2f} timed out. Complete with 1-click: {link}",
            ActionType.DELAYED_REMINDER: f"Hi {name}, payment of ₹{amt:,.2f} could not be debited. Retry with UPI/Card: {link}",
            ActionType.DISCOUNT_NUDGE: f"Hi {name}, did you leave your cart behind? Complete your ₹{amt:,.2f} order here: {link}",
            ActionType.ALTERNATE_METHOD: f"Hi {name}, bank servers are slow. Try paying via NetBanking or Cards: {link}",
        }
        return templates.get(strategy, "")

    def process_webhook_event(self, event: Dict[str, Any]) -> None:
        order_id = event["order_id"]
        event_id = event["event_id"]
        amount = event["amount"]
        error_code = event["error_code"]
        now = datetime.now(timezone.utc).isoformat()

        if self.sm.is_duplicate(order_id):
            self.exception_queue.append(ExceptionItem(order_id=order_id, reason="DUPLICATE_EVENT_DROPPED", timestamp=now, amount=amount))
            return

        passed, policy_msg = self.sm.validate_policy(order_id, event.get("user_opted_out", False))
        if not passed:
            self.exception_queue.append(ExceptionItem(order_id=order_id, reason=policy_msg, timestamp=now, amount=amount))
            self.audit_log.append(AuditRecord(
                timestamp=now, event_id=event_id, order_id=order_id,
                previous_state=OrderState.FAILED_DETECTED, current_state=OrderState.HALTED_POLICY,
                failure_code=error_code, diagnosis_path="POLICY_GATE", confidence=1.0,
                selected_strategy=ActionType.MANUAL_ESCALATION, decision_reason=policy_msg,
                recovered=False, amount=amount
            ))
            return

        strategy, diag_path, confidence, reason = self.diagnose(error_code, event.get("confidence_score", 0.5))

        if confidence < self.confidence_threshold or strategy == ActionType.MANUAL_ESCALATION:
            self.exception_queue.append(ExceptionItem(order_id=order_id, reason=f"LOW_CONFIDENCE_{confidence:.2f}", timestamp=now, amount=amount))
            self.audit_log.append(AuditRecord(
                timestamp=now, event_id=event_id, order_id=order_id,
                previous_state=OrderState.FAILED_DETECTED, current_state=OrderState.ESCALATED_HUMAN,
                failure_code=error_code, diagnosis_path=diag_path, confidence=confidence,
                selected_strategy=strategy, decision_reason=reason,
                recovered=False, amount=amount
            ))
            return

        self.sm.record_attempt(order_id)
        message = self.generate_message(event, strategy)
        is_recovered = strategy.value in event.get("ground_truth_will_convert_on", [])
        if is_recovered:
            self.recovered_orders.append(order_id)

        self.audit_log.append(AuditRecord(
            timestamp=now, event_id=event_id, order_id=order_id,
            previous_state=OrderState.DIAGNOSED,
            current_state=OrderState.RECOVERED if is_recovered else OrderState.ACTION_DISPATCHED,
            failure_code=error_code, diagnosis_path=diag_path, confidence=confidence,
            selected_strategy=strategy, decision_reason=reason, channel="WHATSAPP_TEST_MODE",
            simulated_message=message, recovered=is_recovered, amount=amount
        ))
