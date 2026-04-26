"""
SafetyIQ - Predictive HSE Incident Prevention AI Engine
Predictive risk scoring for mining, oil & gas, manufacturing, construction
Author: Satrya Yoga Pratama
License: MIT
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any


class SafetyIQEngine:
    """
    Core predictive HSE risk assessment engine.
    Calculates risk scores (0-100) based on multiple incident and safety factors.
    """

    # Risk level thresholds and labels
    RISK_LEVELS = {
        "LOW": (0, 30, "🟢"),
        "MEDIUM": (31, 60, "🟡"),
        "HIGH": (61, 80, "🔴"),
        "CRITICAL": (81, 100, "🚨"),
    }

    def __init__(self):
        """Initialize the SafetyIQ engine."""
        self.work_areas = {}
        self.risk_scores = {}
        self.alerts = {}

    def add_work_area(self, area_id: str, area_name: str, area_data: Dict[str, Any]) -> None:
        """
        Register a work area with its safety data.
        
        Args:
            area_id: Unique identifier for the area
            area_name: Human-readable name of the area
            area_data: Dictionary containing:
                - incident_history: list of incident types and counts
                - equipment_age: average equipment age in years
                - maintenance_overdue_percent: % of overdue maintenance items
                - worker_overtime_hours: average weekly overtime hours
                - consecutive_work_days: max consecutive work days without leave
                - avg_temperature: average working temperature (Celsius)
                - shift_timing: 'day'|'night'|'rotating'
                - training_compliance: % of workers with valid certifications
        """
        self.work_areas[area_id] = {
            "name": area_name,
            "data": area_data,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def calculate_risk_score(self, area_id: str) -> float:
        """
        Calculate comprehensive risk score for a work area (0-100).
        
        Risk factors weighted:
        - Incident history: 25%
        - Equipment condition: 20%
        - Worker fatigue: 20%
        - Environmental factors: 15%
        - Training compliance: 20%
        
        Args:
            area_id: Work area identifier
            
        Returns:
            Risk score (0-100)
        """
        if area_id not in self.work_areas:
            raise ValueError(f"Area {area_id} not found")

        data = self.work_areas[area_id]["data"]

        # 1. Incident History Score (0-100) - 25% weight
        incident_score = self._calculate_incident_score(data["incident_history"])

        # 2. Equipment Condition Score (0-100) - 20% weight
        equipment_score = self._calculate_equipment_score(
            data["equipment_age"],
            data["maintenance_overdue_percent"],
        )

        # 3. Worker Fatigue Score (0-100) - 20% weight
        fatigue_score = self._calculate_fatigue_score(
            data["worker_overtime_hours"],
            data["consecutive_work_days"],
        )

        # 4. Environmental Factors Score (0-100) - 15% weight
        env_score = self._calculate_environmental_score(
            data["avg_temperature"],
            data["shift_timing"],
        )

        # 5. Training Compliance Score (0-100) - 20% weight
        training_score = self._calculate_training_score(data["training_compliance"])

        # Weighted aggregate
        total_score = (
            incident_score * 0.25
            + equipment_score * 0.20
            + fatigue_score * 0.20
            + env_score * 0.15
            + training_score * 0.20
        )

        self.risk_scores[area_id] = total_score
        return total_score

    def _calculate_incident_score(self, incident_history: Dict[str, int]) -> float:
        """
        Score based on incident frequency and severity.
        
        Incidents weighted:
        - near_miss: 5 points each (indicates latent hazards)
        - minor_injury: 15 points each (actual harm occurred)
        - major_injury: 40 points each (serious incident)
        - fatality: 100 points (worst case)
        """
        score = 0
        score += incident_history.get("near_miss", 0) * 5
        score += incident_history.get("minor_injury", 0) * 15
        score += incident_history.get("major_injury", 0) * 40
        score += incident_history.get("fatality", 0) * 100

        # Cap at 100
        return min(score, 100)

    def _calculate_equipment_score(self, equipment_age: float, maintenance_overdue: float) -> float:
        """
        Score based on equipment age and maintenance status.
        
        - Equipment >10 years old is high risk
        - Every 5% of maintenance overdue = 5 risk points
        """
        age_score = min((equipment_age / 10) * 50, 50)  # Max 50 from age
        maintenance_score = (maintenance_overdue / 100) * 50  # Max 50 from maintenance

        return age_score + maintenance_score

    def _calculate_fatigue_score(
        self, overtime_hours: float, consecutive_days: int
    ) -> float:
        """
        Score based on worker fatigue indicators.
        
        - >10 hrs/week overtime: high fatigue risk
        - >7 consecutive days without rest: critical fatigue risk
        """
        overtime_score = min((overtime_hours / 15) * 50, 50)  # Max 50
        consecutive_score = max(0, (consecutive_days - 5) / 2) * 50  # Escalates after day 5

        return min(overtime_score + consecutive_score, 100)

    def _calculate_environmental_score(self, avg_temperature: float, shift_timing: str) -> float:
        """
        Score based on environmental hazards.
        
        - Extreme temperatures (>40°C, <0°C): higher risk
        - Night shift: +10 points (reduced visibility, fatigue)
        - Rotating shift: +15 points (circadian disruption)
        """
        temp_score = 0
        if avg_temperature > 40:
            temp_score = min((avg_temperature - 40) * 5, 30)
        elif avg_temperature < 0:
            temp_score = min(abs(avg_temperature) * 3, 30)

        shift_score = 0
        if shift_timing == "night":
            shift_score = 10
        elif shift_timing == "rotating":
            shift_score = 15

        return temp_score + shift_score

    def _calculate_training_score(self, training_compliance: float) -> float:
        """
        Score based on training compliance (inverse scoring - lower is better).
        
        - <80% compliance: high risk
        - Each 1% below 100% = 1 point risk
        """
        return max(0, 100 - training_compliance)

    def get_risk_level(self, score: float) -> Tuple[str, str]:
        """
        Map risk score to risk level and emoji indicator.
        
        Args:
            score: Risk score (0-100)
            
        Returns:
            Tuple of (risk_level, emoji)
        """
        for level, (min_val, max_val, emoji) in self.RISK_LEVELS.items():
            if min_val <= score <= max_val:
                return level, emoji

        return "CRITICAL", "🚨"

    def generate_alerts(self, area_id: str, risk_score: float) -> List[str]:
        """
        Generate specific alert recommendations based on risk score and factors.
        
        Args:
            area_id: Work area identifier
            risk_score: Calculated risk score (0-100)
            
        Returns:
            List of alert recommendations
        """
        alerts = []
        data = self.work_areas[area_id]["data"]

        risk_level, _ = self.get_risk_level(risk_score)

        # Base alerts by risk level
        if risk_level == "CRITICAL":
            alerts.append("🚨 CRITICAL: STOP WORK ORDER - Immediate intervention required")
            alerts.append("Contact HSE management and area supervisor immediately")

        elif risk_level == "HIGH":
            alerts.append(f"🔴 HIGH RISK: Enhanced monitoring and controls required")
            alerts.append("Schedule urgent safety assessment within 24 hours")

        elif risk_level == "MEDIUM":
            alerts.append("🟡 MEDIUM RISK: Maintain vigilance and review controls")

        # Specific factor-based alerts
        if data["incident_history"].get("major_injury", 0) > 0:
            alerts.append(f"⚠️  Recent major incident: {data['incident_history']['major_injury']} case(s) - RCA investigation required")

        if data["maintenance_overdue_percent"] > 30:
            alerts.append(
                f"⚠️  Equipment maintenance critical: {data['maintenance_overdue_percent']:.0f}% overdue - prioritize immediately"
            )

        if data["worker_overtime_hours"] > 12:
            alerts.append(
                f"⚠️  High fatigue risk: {data['worker_overtime_hours']:.1f} hrs/week overtime - rotate workforce"
            )

        if data["consecutive_work_days"] > 10:
            alerts.append(
                f"⚠️  Excessive consecutive shifts: {data['consecutive_work_days']} days without rest - grant immediate leave"
            )

        if data["avg_temperature"] > 40:
            alerts.append(
                f"⚠️  Extreme heat: {data['avg_temperature']:.1f}°C - increase hydration breaks and cool-down zones"
            )

        if data["training_compliance"] < 75:
            alerts.append(
                f"⚠️  Training gap: {data['training_compliance']:.0f}% compliance - schedule refresher courses"
            )

        if data["shift_timing"] == "rotating":
            alerts.append("⚠️  Rotating shifts detected - monitor circadian disruption effects on alertness")

        self.alerts[area_id] = alerts
        return alerts

    def generate_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive risk assessment report for all work areas.
        
        Returns:
            Dictionary with aggregated risk data and recommendations
        """
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_areas": len(self.work_areas),
            "areas": {},
            "summary": {
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "average_risk": 0.0,
            },
            "recommendations": [],
        }

        total_risk = 0

        for area_id, area_info in self.work_areas.items():
            risk_score = self.risk_scores.get(area_id)
            if risk_score is None:
                risk_score = self.calculate_risk_score(area_id)

            risk_level, emoji = self.get_risk_level(risk_score)
            alerts = self.alerts.get(area_id, [])

            if not alerts:
                alerts = self.generate_alerts(area_id, risk_score)

            report["areas"][area_id] = {
                "name": area_info["name"],
                "risk_score": round(risk_score, 1),
                "risk_level": risk_level,
                "emoji": emoji,
                "alerts": alerts,
                "data_timestamp": area_info["timestamp"],
            }

            # Update summary counts
            if risk_level == "CRITICAL":
                report["summary"]["critical_count"] += 1
            elif risk_level == "HIGH":
                report["summary"]["high_count"] += 1
            elif risk_level == "MEDIUM":
                report["summary"]["medium_count"] += 1
            else:
                report["summary"]["low_count"] += 1

            total_risk += risk_score

        # Calculate average risk
        if self.work_areas:
            report["summary"]["average_risk"] = round(total_risk / len(self.work_areas), 1)

        # Generate executive recommendations
        if report["summary"]["critical_count"] > 0:
            report["recommendations"].append(
                "URGENT: Execute immediate work stoppage in critical areas"
            )
        if report["summary"]["high_count"] > 0:
            report["recommendations"].append("HIGH PRIORITY: Implement enhanced safety controls within 24 hours")
        if report["summary"]["average_risk"] > 60:
            report["recommendations"].append("NOTICE: Overall safety posture is above acceptable threshold")

        return report

    def export_json(self, filepath: str) -> None:
        """
        Export risk assessment report to JSON file.
        
        Args:
            filepath: Path to export JSON file
        """
        report = self.generate_report()
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2)

    def export_dict(self) -> Dict[str, Any]:
        """
        Export risk assessment report as dictionary (for API integration).
        
        Returns:
            Dictionary representation of the report
        """
        return self.generate_report()
