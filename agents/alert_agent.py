
class AlertAgent:

    def generate_alert(self, evidence_result):

        if not evidence_result.get("success"):

            return {
                "success": False,
                "agent": "Alert and Recommendation Agent",
                "alert_status": "ASSESSMENT UNAVAILABLE",
                "recommendation": (
                    "Evidence assessment failed. "
                    "A human reviewer should investigate."
                )
            }

        # Get evidence assessment

        findings = evidence_result.get("findings", [])

        missing_data = evidence_result.get(
            "missing_data", []
        )

        review_required = evidence_result.get(
            "human_review_required", False
        )

        assessment_status = evidence_result.get(
            "assessment_status", "INFORMATIONAL"
        )

        assessment_reason = evidence_result.get(
            "assessment_reason",
            "Continue monitoring available information."
        )

        evidence_details = evidence_result.get(
            "evidence_details", {}
        )

        # Count submitted reports

        report_information = evidence_details.get(
            "flood_reports", {}
        )

        total_reports = report_information.get(
            "total_reports", 0
        )

        # =================================
        # ALERT DECISION
        # =================================

        if review_required:

            alert_status = "REVIEW REQUIRED"

            recommendation = (
                "A human reviewer should verify submitted "
                "waterlogging reports and examine available "
                "weather observations."
            )

            priority = "HUMAN VERIFICATION"

        else:

            alert_status = "INFORMATIONAL"

            recommendation = (
                "Continue monitoring weather observations "
                "and newly submitted flood reports."
            )

            priority = "ROUTINE MONITORING"

        # =================================
        # PREPARE FINAL ALERT
        # =================================

        return {

            "success": True,

            "agent": "Alert and Recommendation Agent",

            "alert_status": alert_status,

            "assessment_status": assessment_status,

            "priority": priority,

            "human_review_required": review_required,

            "assessment_reason": assessment_reason,

            "total_submitted_reports": total_reports,

            "findings_summary": findings,

            "missing_information": missing_data,

            "recommendation": recommendation,

            "evidence_summary": {
                "weather_available": bool(
                    evidence_details.get("weather")
                ),

                "historical_rainfall_zones": (
                    evidence_details.get(
                        "historical_rainfall", {}
                    ).get("total_zones", 0)
                ),

                "submitted_reports": total_reports
            },

            "warning": (
                "This is an evidence-based information alert. "
                "It is not an official flood warning or a "
                "validated flood prediction."
            )
        }
