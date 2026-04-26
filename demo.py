#!/usr/bin/env python3
"""
SafetyIQ Demo - Sample HSE Risk Assessment
Demonstrates risk scoring across 4 realistic work areas
"""

import json
from safetyiq import SafetyIQEngine


def main():
    """Run SafetyIQ demonstration with sample data."""
    
    engine = SafetyIQEngine()

    # ===== AREA A: Drilling Zone (Oil & Gas) =====
    engine.add_work_area(
        "area_a",
        "Drilling Zone - Onshore Platform",
        {
            "incident_history": {
                "near_miss": 8,
                "minor_injury": 2,
                "major_injury": 0,
                "fatality": 0,
            },
            "equipment_age": 7.5,  # years
            "maintenance_overdue_percent": 12,
            "worker_overtime_hours": 6.5,  # hours/week
            "consecutive_work_days": 7,
            "avg_temperature": 42,  # Celsius
            "shift_timing": "rotating",
            "training_compliance": 88,  # percent
        },
    )

    # ===== AREA B: Coal Processing Plant =====
    engine.add_work_area(
        "area_b",
        "Coal Processing Plant - Primary Crusher",
        {
            "incident_history": {
                "near_miss": 14,
                "minor_injury": 4,
                "major_injury": 1,
                "fatality": 0,
            },
            "equipment_age": 12.3,  # years (older equipment)
            "maintenance_overdue_percent": 28,  # significant backlog
            "worker_overtime_hours": 9.2,  # higher overtime
            "consecutive_work_days": 10,  # close to critical
            "avg_temperature": 35,  # hot processing zone
            "shift_timing": "rotating",
            "training_compliance": 76,  # below target
        },
    )

    # ===== AREA C: Heavy Equipment Bay =====
    engine.add_work_area(
        "area_c",
        "Heavy Equipment Maintenance Bay",
        {
            "incident_history": {
                "near_miss": 3,
                "minor_injury": 0,
                "major_injury": 0,
                "fatality": 0,
            },
            "equipment_age": 4.2,  # newer equipment
            "maintenance_overdue_percent": 5,  # well-maintained
            "worker_overtime_hours": 2.1,  # minimal overtime
            "consecutive_work_days": 5,  # good rotation
            "avg_temperature": 28,  # controlled indoor environment
            "shift_timing": "day",  # single shift
            "training_compliance": 95,  # excellent compliance
        },
    )

    # ===== AREA D: Chemical Storage =====
    engine.add_work_area(
        "area_d",
        "Chemical Storage & Handling Facility",
        {
            "incident_history": {
                "near_miss": 6,
                "minor_injury": 1,
                "major_injury": 1,
                "fatality": 0,
            },
            "equipment_age": 9.8,
            "maintenance_overdue_percent": 35,  # critical backlog
            "worker_overtime_hours": 11.5,  # excessive
            "consecutive_work_days": 12,  # dangerously high
            "avg_temperature": 18,
            "shift_timing": "night",  # night shift work
            "training_compliance": 72,  # below acceptable
        },
    )

    # ===== CALCULATE RISK SCORES =====
    print("\n" + "=" * 80)
    print("SafetyIQ - Predictive HSE Risk Assessment Report")
    print("=" * 80)

    risk_results = {}
    for area_id in ["area_a", "area_b", "area_c", "area_d"]:
        risk_score = engine.calculate_risk_score(area_id)
        risk_results[area_id] = risk_score

    # ===== GENERATE ALERTS FOR EACH AREA =====
    for area_id in ["area_a", "area_b", "area_c", "area_d"]:
        risk_score = risk_results[area_id]
        alerts = engine.generate_alerts(area_id, risk_score)

    # ===== GENERATE AND DISPLAY COMPREHENSIVE REPORT =====
    report = engine.generate_report()

    print(f"\nReport Generated: {report['timestamp']}")
    print(f"Total Work Areas Assessed: {report['total_areas']}\n")

    print("=" * 80)
    print("INDIVIDUAL AREA ASSESSMENTS")
    print("=" * 80)

    for area_id, area_data in report["areas"].items():
        print(f"\n{area_data['emoji']} {area_data['name']}")
        print(f"   Risk Score: {area_data['risk_score']}/100")
        print(f"   Risk Level: {area_data['risk_level']}")
        print("   Alerts:")
        for alert in area_data["alerts"]:
            print(f"      • {alert}")

    print("\n" + "=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)
    print(f"\n🚨 CRITICAL Areas: {report['summary']['critical_count']}")
    print(f"🔴 HIGH Risk Areas: {report['summary']['high_count']}")
    print(f"🟡 MEDIUM Risk Areas: {report['summary']['medium_count']}")
    print(f"🟢 LOW Risk Areas: {report['summary']['low_count']}")
    print(f"📊 Average Risk Score: {report['summary']['average_risk']}/100")

    print("\n" + "=" * 80)
    print("EXECUTIVE RECOMMENDATIONS")
    print("=" * 80)
    if report["recommendations"]:
        for i, rec in enumerate(report["recommendations"], 1):
            print(f"\n{i}. {rec}")
    else:
        print("\n✅ No critical recommendations at this time. Continue routine monitoring.")

    # ===== EXPORT JSON =====
    json_path = "/root/.openclaw/workspace/safetyiq/risk_assessment_report.json"
    engine.export_json(json_path)
    print(f"\n✓ Report exported to: {json_path}")

    # ===== DISPLAY JSON EXPORT =====
    print("\n" + "=" * 80)
    print("JSON EXPORT (for ERP/API Integration)")
    print("=" * 80)
    with open(json_path, "r") as f:
        json_content = f.read()
        print(json_content)

    return report


if __name__ == "__main__":
    main()
