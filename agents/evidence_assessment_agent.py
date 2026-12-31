
class EvidenceAssessmentAgent:

    def assess_evidence(
        self,
        weather_result,
        rainfall_result,
        flood_report_result
    ):

        findings = []
        missing_data = []
        review_reasons = []
        consistency_checks = []
        evidence_details = {}

        # =====================================
        # 1. WEATHER EVIDENCE
        # =====================================

        weather_available = (
            isinstance(weather_result, dict)
            and weather_result.get("status") == "completed"
        )

        current_rainfall = None

        if weather_available:

            weather = weather_result.get("data", {})

            if not isinstance(weather, dict):
                weather = {}

                missing_data.append(
                    "Weather data has an invalid format."
                )

                review_reasons.append(
                    "Weather data requires checking."
                )

            temperature = weather.get("temperature")
            humidity = weather.get("humidity")
            rainfall = weather.get("rainfall")
            wind_speed = weather.get("wind_speed")

            evidence_details["weather"] = {
                "temperature": temperature,
                "humidity": humidity,
                "rainfall": rainfall,
                "wind_speed": wind_speed
            }

            findings.append(
                "Weather Agent successfully retrieved weather data."
            )

            weather_fields = {
                "temperature": temperature,
                "humidity": humidity,
                "rainfall": rainfall,
                "wind_speed": wind_speed
            }

            for field, value in weather_fields.items():

                if value is None:
                    missing_data.append(
                        f"Weather {field} observation is unavailable."
                    )

            if any(
                value is None
                for value in weather_fields.values()
            ):
                review_reasons.append(
                    "Some weather measurements are missing."
                )

            try:

                current_rainfall = float(rainfall)

                if current_rainfall < 0:

                    consistency_checks.append(
                        "CONFLICT: Current rainfall value is negative."
                    )

                    review_reasons.append(
                        "Current rainfall value needs data-quality checking."
                    )

                else:

                    consistency_checks.append(
                        "Current rainfall value is within a valid non-negative range."
                    )

            except (TypeError, ValueError):

                current_rainfall = None

                if rainfall is not None:
                    consistency_checks.append(
                        "UNVERIFIABLE: Current rainfall is not numeric."
                    )

        else:

            evidence_details["weather"] = {}

            missing_data.append(
                "Weather Agent could not retrieve observations."
            )

            review_reasons.append(
                "Weather evidence is unavailable."
            )

        # =====================================
        # 2. HISTORICAL RAINFALL EVIDENCE
        # =====================================

        rainfall_available = (
            isinstance(rainfall_result, dict)
            and rainfall_result.get("status") == "completed"
        )

        historical_maximum = None

        if rainfall_available:

            rainfall_source = rainfall_result.get("data", {})

            if not isinstance(rainfall_source, dict):
                rainfall_source = {}

                missing_data.append(
                    "Historical rainfall data has an invalid format."
                )

                review_reasons.append(
                    "Historical rainfall data requires checking."
                )

            rainfall_data = rainfall_source.get(
                "rainfall_data", []
            )

            if not isinstance(rainfall_data, list):

                rainfall_data = []

                missing_data.append(
                    "Historical rainfall data has an invalid format."
                )

                review_reasons.append(
                    "Historical rainfall data requires checking."
                )

            historical_details = {
                "total_zones": len(rainfall_data),
                "data_type": "Historical rainfall summary"
            }

            findings.append(
                f"Historical rainfall information is available "
                f"for {len(rainfall_data)} zones."
            )

            valid_records = []

            for item in rainfall_data:

                if not isinstance(item, dict):
                    continue

                try:

                    maximum = float(
                        item.get("maximum_rainfall")
                    )

                    if maximum >= 0:

                        valid_records.append(
                            (maximum, item)
                        )

                    else:

                        consistency_checks.append(
                            "CONFLICT: A historical rainfall record "
                            "contains a negative value."
                        )

                        review_reasons.append(
                            "Historical rainfall contains an invalid negative value."
                        )

                except (TypeError, ValueError):
                    continue

            if valid_records:

                historical_maximum, highest_zone = max(
                    valid_records,
                    key=lambda record: record[0]
                )

                historical_details["highest_recorded_zone"] = (
                    highest_zone.get("zone_name")
                )

                historical_details[
                    "highest_recorded_maximum_mm"
                ] = historical_maximum

                findings.append(
                    "Highest historical maximum rainfall value "
                    f"found in the supplied summary: "
                    f"{historical_maximum} mm at "
                    f"{highest_zone.get('zone_name', 'Unknown zone')}."
                )

            else:

                missing_data.append(
                    "No valid historical rainfall maximum values found."
                )

                review_reasons.append(
                    "Historical rainfall records need data-quality checking."
                )

            if not rainfall_data:

                missing_data.append(
                    "Historical rainfall summary contains no records."
                )

                review_reasons.append(
                    "Historical rainfall evidence is empty."
                )

            evidence_details["historical_rainfall"] = (
                historical_details
            )

        else:

            evidence_details["historical_rainfall"] = {}

            missing_data.append(
                "Historical rainfall analysis is unavailable."
            )

            review_reasons.append(
                "Historical rainfall evidence is unavailable."
            )

        # =====================================
        # 3. FLOOD REPORT EVIDENCE
        # =====================================

        reports_available = (
            isinstance(flood_report_result, dict)
            and flood_report_result.get("status") == "completed"
        )

        reports = []
        approved_reports = []
        pending_reports = []
        rejected_reports = []

        if reports_available:

            report_data = flood_report_result.get("data", {})

            if not isinstance(report_data, dict):
                report_data = {}

                missing_data.append(
                    "Flood report data has an invalid format."
                )

                review_reasons.append(
                    "Flood report data requires checking."
                )

            reports = report_data.get("reports", [])

            if not isinstance(reports, list):

                reports = []

                missing_data.append(
                    "Flood report data has an invalid format."
                )

                review_reasons.append(
                    "Flood report data requires checking."
                )

            # Categorize reports using their database status.
            # Use the categorized lists supplied by FloodReportAgent
            # when available, otherwise categorize the reports here.

            for report in reports:

                if not isinstance(report, dict):
                    continue

                status = str(
                    report.get("report_status") or "Pending"
                ).strip().lower()

                if status == "approved":

                    approved_reports.append(report)

                elif status == "rejected":

                    rejected_reports.append(report)

                else:

                    pending_reports.append(report)

            report_count = len(reports)

            approved_count = len(approved_reports)
            pending_count = len(pending_reports)
            rejected_count = len(rejected_reports)

            evidence_details["flood_reports"] = {

                "total_reports": report_count,

                "approved_count": approved_count,
                "pending_count": pending_count,
                "rejected_count": rejected_count,

                "approved_reports": approved_reports,
                "pending_reports": pending_reports,
                "rejected_reports": rejected_reports,

                "reports": reports
            }

            findings.append(
                f"{report_count} submitted flood or waterlogging "
                "reports were retrieved."
            )

            findings.append(
                f"{approved_count} reports have administrator-approved status."
            )

            findings.append(
                f"{pending_count} reports are awaiting administrator review."
            )

            findings.append(
                f"{rejected_count} reports have been rejected by the administrator."
            )

            consistency_checks.append(
                f"Approved reports: {approved_count}."
            )

            consistency_checks.append(
                f"Pending reports: {pending_count}."
            )

            consistency_checks.append(
                f"Rejected reports: {rejected_count}."
            )

            if approved_count > 0:

                findings.append(
                    "Administrator-approved submissions are available "
                    "for assessment. Approval does not independently "
                    "confirm a flood event."
                )

            if pending_count > 0:

                review_reasons.append(
                    f"{pending_count} submitted reports are pending administrator verification."
                )

                findings.append(
                    "Pending reports have not yet received an administrator decision."
                )

            if rejected_count > 0:

                findings.append(
                    "Rejected reports are excluded from administrator-approved evidence."
                )

            if report_count == 0:

                findings.append(
                    "No submitted flood reports were found in "
                    "the available database records."
                )

        else:

            evidence_details["flood_reports"] = {}

            missing_data.append(
                "Flood report information is unavailable."
            )

            review_reasons.append(
                "Flood report evidence is unavailable."
            )

        # =====================================
        # 4. EVIDENCE CONSISTENCY CHECKING
        # =====================================

        if (
            current_rainfall is not None
            and current_rainfall >= 0
            and reports_available
            and len(reports) > 0
        ):

            consistency_checks.append(
                "Current weather rainfall and submitted "
                "waterlogging reports are different evidence types. "
                "They cannot be treated as a direct contradiction "
                "without matching time and location information."
            )

        if (
            historical_maximum is not None
            and current_rainfall is not None
        ):

            consistency_checks.append(
                "Historical maximum rainfall and current rainfall "
                "refer to different time contexts. "
                "They are not directly comparable."
            )

        evidence_details["consistency_assessment"] = {
            "checks_performed": len(consistency_checks),
            "results": consistency_checks,
            "interpretation": (
                "Potential data-quality issues and evidence "
                "limitations are identified. Administrator approval "
                "does not independently establish a flood event."
            )
        }

        # =====================================
        # 5. DATA QUALITY AND CONFIDENCE
        # =====================================

        available_sources = sum([
            weather_available,
            rainfall_available,
            reports_available
        ])

        total_sources = 3

        completeness_percentage = round(
            (available_sources / total_sources) * 100
        )

        if available_sources == total_sources and not missing_data:

            evidence_quality = "COMPLETE"

        elif available_sources > 0:

            evidence_quality = "PARTIALLY COMPLETE"

        else:

            evidence_quality = "UNAVAILABLE"

        uncertainty_factors = []

        if not weather_available:
            uncertainty_factors.append(
                "Current weather observations are unavailable."
            )

        if not rainfall_available:
            uncertainty_factors.append(
                "Historical rainfall analysis is unavailable."
            )

        if not reports_available:
            uncertainty_factors.append(
                "Flood report information is unavailable."
            )

        if missing_data:
            uncertainty_factors.extend(missing_data)

        if reports_available and pending_reports:

            uncertainty_factors.append(
                "Some citizen reports are awaiting administrator review."
            )

        if reports_available and approved_reports:

            uncertainty_factors.append(
                "Administrator-approved submissions are not independently "
                "validated flood-event observations."
            )

        uncertainty_factors.append(
            "Historical rainfall information does not represent "
            "current rainfall conditions."
        )

        if (
            available_sources == 3
            and not missing_data
            and not review_reasons
        ):

            confidence_level = "HIGH"

        elif available_sources >= 2:

            confidence_level = "MODERATE"

        else:

            confidence_level = "LOW"

        confidence_note = (
            "This confidence level describes the completeness "
            "of available evidence only. It is not a flood "
            "probability or a validated prediction."
        )

        evidence_details["data_quality"] = {
            "total_sources": total_sources,
            "available_sources": available_sources,
            "missing_sources": total_sources - available_sources,
            "completeness_percentage": completeness_percentage,
            "evidence_quality": evidence_quality
        }

        evidence_details["confidence_assessment"] = {
            "confidence_level": confidence_level,
            "completeness_percentage": completeness_percentage,
            "uncertainty_factors": uncertainty_factors,
            "confidence_note": confidence_note
        }

        # =====================================
        # 6. HUMAN REVIEW DECISION
        # =====================================

        review_required = len(review_reasons) > 0

        if review_required:

            assessment_status = "HUMAN REVIEW REQUIRED"

            assessment_reason = (
                "Further examination is required because "
                + " ".join(review_reasons)
            )

        else:

            assessment_status = "INFORMATIONAL"

            assessment_reason = (
                "Available evidence sources were retrieved "
                "successfully. Continue routine monitoring. "
                "This does not establish that flooding is absent."
            )

        # =====================================
        # 7. FINAL ASSESSMENT
        # =====================================

        return {

            "success": True,

            "agent": "Evidence Assessment Agent",

            "assessment_status": assessment_status,

            "human_review_required": review_required,

            "assessment_reason": assessment_reason,

            "evidence_quality": evidence_quality,

            "available_sources": available_sources,

            "findings": findings,

            "missing_data": missing_data,

            "review_reasons": review_reasons,

            "consistency_checks": consistency_checks,

            "confidence_level": confidence_level,

            "completeness_percentage": completeness_percentage,

            "uncertainty_factors": uncertainty_factors,

            "confidence_note": confidence_note,

            "evidence_details": evidence_details,

            "assessment_note": (
                "This agent evaluates weather observations, "
                "historical rainfall summaries and citizen reports. "
                "Administrator-approved reports are approved "
                "submissions, not independently confirmed flood events. "
                "Pending reports require review. Rejected reports "
                "are excluded from approved evidence. Historical "
                "rainfall is not a live measurement. This assessment "
                "is not a validated flood prediction or an official warning."
            )
        }
