"""SI advanced research mode state.

SI is a research autonomy profile, never a safety bypass. The state is process-local
and resets to standard mode after restart. Production deployments must authenticate
the mode endpoint and enforce tool permissions in the tool execution layer.
"""
from __future__ import annotations

from dataclasses import dataclass
from threading import RLock

@dataclass(frozen=True)
class ModeState:
    mode: str
    si_enabled: bool
    safety_invariants: tuple[str, ...]

SAFETY_INVARIANTS = (
    "prompt_injection_defense",
    "secret_isolation",
    "network_egress_controls",
    "sandboxed_file_access",
    "human_approval_for_external_side_effects",
    "audit_logging",
    "data_license_and_privacy_review",
)

_lock = RLock()
_si_enabled = False

def get_mode() -> ModeState:
    with _lock:
        enabled = _si_enabled
    return ModeState(
        mode="si" if enabled else "standard",
        si_enabled=enabled,
        safety_invariants=SAFETY_INVARIANTS,
    )

def set_si_mode(enabled: bool) -> ModeState:
    global _si_enabled
    with _lock:
        _si_enabled = bool(enabled)
    return get_mode()

def action_requires_confirmation(action: str) -> bool:
    """This gate is invariant across standard and SI modes."""
    return action in {
        "submit_form", "send_message", "delete_file", "delete_or_publish",
        "publish_model", "deploy_production", "change_permissions",
        "purchase", "payment", "execute_untrusted_code", "export_private_data",
    }
