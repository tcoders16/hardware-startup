"""Rule profiles — the bridge between technical detection and business value.

Each rule_triggered string maps to:
  - failure_mode: what is actually breaking (in plain language)
  - time_to_failure_hours: when it will fail if ignored
  - estimated_savings_inr: rupees the customer avoids losing by acting now
  - actions: prescriptive next step in 3 languages

These numbers come from the LAUNCH_PLAN benchmarks for Gujarat shops:
  ₹50K–₹5L per breakdown, ₹30–50L preventable loss/year.
"""
from __future__ import annotations

from typing import TypedDict


class ActionTexts(TypedDict):
    gujarati: str
    hindi: str
    english: str


class RuleProfile(TypedDict):
    failure_mode: str
    time_to_failure_hours: int
    estimated_savings_inr: int
    actions: ActionTexts


RULE_PROFILES: dict[str, RuleProfile] = {

    # Hydraulic pressure exceeded safe limit — pump nearing failure
    "hydraulic_pressure_max": {
        "failure_mode": "Pump degradation — bearing or seal wear",
        "time_to_failure_hours": 24,
        "estimated_savings_inr": 35000,
        "actions": {
            "gujarati": "Aaje raate pump nu inspection karo. Spare bearing order karo. Agla weekend ma replacement plan karo.",
            "hindi": "Aaj raat pump ka inspection karo. Spare bearing order karo. Agle weekend replacement plan karo.",
            "english": "Inspect pump tonight. Order spare bearing. Plan replacement next weekend.",
        },
    },

    # ML risk score crossed the high threshold — Sprint 1 ML layer.
    # Same business impact as the heuristic trend rule below, but the score
    # gives us a calibrated 0..1 confidence we can show on the UI gauge.
    "hydraulic_pump_risk": {
        "failure_mode": "Hydraulic pump seizure — ML pump-risk score crossed high",
        "time_to_failure_hours": 48,
        "estimated_savings_inr": 300000,
        "actions": {
            "gujarati": "Pump risk score uchcho — 48 kalakma seal kit badlavo (~₹3,500). Nahi badlo to ₹3 lakh nukshan.",
            "hindi": "Pump risk score zyada — 48 ghante mein seal kit badlao (~₹3,500). Nahi badle to ₹3 lakh nuksan.",
            "english": "Pump risk score elevated — replace seal kit (~₹3,500) within 48h or face ₹3,00,000+ loss.",
        },
    },

    # Pressure trending upward — Sprint 1 target failure mode
    # The BIG one: catch the pump 24-72h before seizure.
    # ₹8,500 planned fix vs ₹3,00,000+ surprise (pump + 2-3 days lost production).
    # This is the single most expensive avoidable failure in an injection molding shop.
    "hydraulic_pressure_trend": {
        "failure_mode": "Hydraulic pump seizure — the #1 cause of major unplanned downtime",
        "time_to_failure_hours": 48,   # 2 days lead time
        "estimated_savings_inr": 300000,   # ₹3 lakh = ₹1.5L pump + ₹1.5L lost production
        "actions": {
            "gujarati": "Pump fail thavanu chetavni — 48 kalakma seal kit badlavo (~₹3,500). Nahi badlo to pump seize thai jashe: ₹1.5L pump + 2-3 divas band = ₹3 lakh nukshan. Aaje j action lo.",
            "hindi": "Pump fail hone ki chetavni — 48 ghante mein seal kit badlao (~₹3,500). Agar nahi badle to pump seize hoga: ₹1.5L pump + 2-3 din band = ₹3 lakh ka nuksan. Aaj hi action lo.",
            "english": "Pump failure warning — replace seal kit (~₹3,500) within 48h. If ignored: pump seizure = ₹1.5L pump + 2-3 days lost production = ₹3,00,000+ loss. Act today.",
        },
    },

    # Cycle time drift — cooling or mold issue
    "cycle_time_drift": {
        "failure_mode": "Cooling system blockage or mold wear",
        "time_to_failure_hours": 48,
        "estimated_savings_inr": 8000,
        "actions": {
            "gujarati": "Cooling water flow check karo, mold ne saaf karo. Quality ma drift thai shake che.",
            "hindi": "Cooling water flow check karo, mold ko saaf karo. Quality mein drift ho sakta hai.",
            "english": "Check cooling water flow, clean the mold. Quality may start drifting.",
        },
    },

    # Mold temperature out of band — heater/controller issue
    "mold_temp_out_of_band": {
        "failure_mode": "Heater band or temperature controller fault",
        "time_to_failure_hours": 12,
        "estimated_savings_inr": 8000,
        "actions": {
            "gujarati": "Temperature controller check karo. Heater band ma failure hoy che. Aaje j theek karo, batch reject thai jashe.",
            "hindi": "Temperature controller check karo. Heater band fail ho raha hai. Aaj hi theek karo, batch reject ho jayega.",
            "english": "Check temperature controller. Likely heater band failure. Fix today or batch will reject.",
        },
    },

    # Unexpected stop — fault already happened
    "unexpected_stop": {
        "failure_mode": "Active fault — machine stopped",
        "time_to_failure_hours": 0,
        "estimated_savings_inr": 15000,
        "actions": {
            "gujarati": "Machine band thai gayu che. Hamna j check karo — E-stop, jam, ke power fault hoy shake che.",
            "hindi": "Machine band ho gayi hai. Abhi check karo — E-stop, jam, ya power fault ho sakta hai.",
            "english": "Machine stopped. Check now — E-stop, jam, or power fault.",
        },
    },

    # PLC alarm code — vendor-reported fault
    "alarm_codes": {
        "failure_mode": "PLC-reported fault",
        "time_to_failure_hours": 0,
        "estimated_savings_inr": 25000,
        "actions": {
            "gujarati": "PLC alarm code aaviyo che. Manual ma code joi ne action lo. Production rokai shake che.",
            "hindi": "PLC alarm code aaya hai. Manual mein code dekh kar action lo. Production ruk sakta hai.",
            "english": "PLC alarm raised. Look up code in manual and act. Production may stop.",
        },
    },
}


def get_profile(rule_triggered: str | None) -> RuleProfile | None:
    if not rule_triggered:
        return None
    return RULE_PROFILES.get(rule_triggered)
