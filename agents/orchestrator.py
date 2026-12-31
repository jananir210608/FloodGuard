
from agents.weather_agent import WeatherAgent
from agents.rainfall_agent import RainfallAnalysisAgent
from agents.flood_report_agent import FloodReportAgent
from agents.evidence_assessment_agent import EvidenceAssessmentAgent
from agents.alert_agent import AlertAgent


class AIOrchestrator:

    def __init__(self):
        self.weather_agent = WeatherAgent()
        self.rainfall_agent = RainfallAnalysisAgent()
        self.flood_report_agent = FloodReportAgent()
        self.evidence_agent = EvidenceAssessmentAgent()
        self.alert_agent = AlertAgent()

        self.message_counter = 0

    # --------------------------------
    # AGENT EXECUTION HANDLER
    # --------------------------------

    def execute_agent(self, agent_name, function, *args):

        try:
            result = function(*args)

            if not isinstance(result, dict):
                result = {
                    "success": False,
                    "message": "Invalid agent response."
                }

            status = (
                "completed"
                if result.get("success") is True
                else "failed"
            )

            return {
                "agent": agent_name,
                "status": status,
                "data": result
            }

        except Exception as error:

            print(f"{agent_name} error: {error}")

            return {
                "agent": agent_name,
                "status": "failed",
                "data": {
                    "success": False,
                    "message": (
                        f"{agent_name} could not complete its task."
                    )
                }
            }

    # --------------------------------
    # STRUCTURED AGENT COMMUNICATION
    # --------------------------------

    def send_message(
        self,
        sender,
        receiver,
        message,
        payload=None,
        status="completed"
    ):

        self.message_counter += 1

        return {
            "message_id": f"FG-MSG-{self.message_counter:03d}",
            "from": sender,
            "to": receiver,
            "message": message,
            "payload": payload or {},
            "status": status
        }

    # --------------------------------
    # AGENT 1: WEATHER
    # --------------------------------

    def run_weather_agent(self, latitude, longitude):

        return self.execute_agent(
            "Weather Agent",
            self.weather_agent.get_weather,
            latitude,
            longitude
        )

    # --------------------------------
    # AGENT 2: RAINFALL
    # --------------------------------

    def run_rainfall_agent(self):

        return self.execute_agent(
            "Rainfall Analysis Agent",
            self.rainfall_agent.analyze_rainfall
        )

    # --------------------------------
    # AGENT 3: FLOOD REPORT
    # --------------------------------

    def run_flood_report_agent(self):

        return self.execute_agent(
            "Flood Report Agent",
            self.flood_report_agent.analyze_reports
        )

    # --------------------------------
    # FEEDBACK REQUEST IDENTIFICATION
    # --------------------------------

    def identify_recheck_requests(self, evidence_data):

        missing_data = evidence_data.get("missing_data", [])

        if not isinstance(missing_data, list):
            missing_data = []

        missing_text = " ".join(
            str(item).lower()
            for item in missing_data
        )

        requests = []

        if (
            "weather" in missing_text
            or "current weather" in missing_text
        ):
            requests.append({
                "agent": "Weather Agent",
                "reason": (
                    "Weather observations are missing, incomplete "
                    "or unavailable."
                )
            })

        if (
            "historical rainfall" in missing_text
            or "historical rainfall records" in missing_text
        ):
            requests.append({
                "agent": "Rainfall Analysis Agent",
                "reason": (
                    "Historical rainfall information is missing, "
                    "incomplete or unavailable."
                )
            })

        if (
            "flood report" in missing_text
            or "flood reports" in missing_text
        ):
            requests.append({
                "agent": "Flood Report Agent",
                "reason": (
                    "Flood report information is missing or unavailable."
                )
            })

        return requests

    # --------------------------------
    # CONTROLLED FEEDBACK AND RECHECK
    # --------------------------------

    def perform_feedback_cycle(
        self,
        requests,
        latitude,
        longitude,
        weather_result,
        rainfall_result,
        flood_report_result,
        communication_log,
        decision_trace
    ):

        feedback_attempts = []

        for request in requests:

            agent_name = request["agent"]

            communication_log.append(
                self.send_message(
                    "Evidence Assessment Agent",
                    agent_name,
                    "Recheck request: " + request["reason"],
                    {
                        "request_type": "EVIDENCE_RECHECK",
                        "reason": request["reason"]
                    }
                )
            )

            if agent_name == "Weather Agent":

                retry_result = self.run_weather_agent(
                    latitude,
                    longitude
                )

                if retry_result["status"] == "completed":
                    weather_result = retry_result

            elif agent_name == "Rainfall Analysis Agent":

                retry_result = self.run_rainfall_agent()

                if retry_result["status"] == "completed":
                    rainfall_result = retry_result

            elif agent_name == "Flood Report Agent":

                retry_result = self.run_flood_report_agent()

                if retry_result["status"] == "completed":
                    flood_report_result = retry_result

            else:
                continue

            communication_log.append(
                self.send_message(
                    agent_name,
                    "Evidence Assessment Agent",
                    "Recheck response returned.",
                    {
                        "recheck_status": retry_result["status"],
                        "recheck_success": (
                            retry_result["status"] == "completed"
                        )
                    },
                    retry_result["status"]
                )
            )

            feedback_attempts.append({
                "agent": agent_name,
                "reason": request["reason"],
                "status": retry_result["status"],
                "message": (
                    "Recheck completed."
                    if retry_result["status"] == "completed"
                    else "Recheck failed. Human review may be required."
                )
            })

            decision_trace.append({
                "step": len(decision_trace) + 1,
                "agent": agent_name,
                "action": (
                    "Responded to an evidence recheck request."
                ),
                "status": retry_result["status"],
                "output_summary": (
                    "The agent attempted to retrieve the requested "
                    "information again."
                )
            })

        return (
            weather_result,
            rainfall_result,
            flood_report_result,
            feedback_attempts
        )

    # --------------------------------
    # MAIN ORCHESTRATION
    # --------------------------------

    def run_all_agents(self, latitude, longitude):

        self.message_counter = 0

        communication_log = []
        decision_trace = []

        # STEP 1: WEATHER AGENT

        weather_result = self.run_weather_agent(
            latitude,
            longitude
        )

        weather_data = weather_result["data"]

        communication_log.append(
            self.send_message(
                "Weather Agent",
                "Evidence Assessment Agent",
                "Current weather observations shared.",
                {
                    "temperature": weather_data.get("temperature"),
                    "humidity": weather_data.get("humidity"),
                    "rainfall": weather_data.get("rainfall"),
                    "wind_speed": weather_data.get("wind_speed")
                },
                weather_result["status"]
            )
        )

        decision_trace.append({
            "step": 1,
            "agent": "Weather Agent",
            "action": "Retrieved current weather observations.",
            "status": weather_result["status"],
            "output_summary": (
                "Weather observations collected and shared."
            )
        })

        # STEP 2: RAINFALL AGENT

        rainfall_result = self.run_rainfall_agent()

        rainfall_data = rainfall_result["data"]

        communication_log.append(
            self.send_message(
                "Rainfall Analysis Agent",
                "Evidence Assessment Agent",
                "Historical rainfall analysis shared.",
                {
                    "total_zones": rainfall_data.get(
                        "total_zones", 0
                    ),
                    "data_available": (
                        rainfall_result["status"] == "completed"
                    )
                },
                rainfall_result["status"]
            )
        )

        decision_trace.append({
            "step": 2,
            "agent": "Rainfall Analysis Agent",
            "action": "Analysed historical rainfall information.",
            "status": rainfall_result["status"],
            "output_summary": (
                "Historical rainfall information shared."
            )
        })

        # STEP 3: FLOOD REPORT AGENT

        flood_report_result = self.run_flood_report_agent()

        flood_report_data = flood_report_result["data"]

        reports = flood_report_data.get("reports", [])

        report_count = (
            len(reports)
            if isinstance(reports, list)
            else 0
        )

        communication_log.append(
            self.send_message(
                "Flood Report Agent",
                "Evidence Assessment Agent",
                "Citizen-submitted reports shared for verification.",
                {
                    "total_reports": report_count,
                    "data_available": (
                        flood_report_result["status"] == "completed"
                    )
                },
                flood_report_result["status"]
            )
        )

        decision_trace.append({
            "step": 3,
            "agent": "Flood Report Agent",
            "action": "Retrieved citizen-submitted flood reports.",
            "status": flood_report_result["status"],
            "output_summary": (
                f"{report_count} submitted reports retrieved."
            )
        })

        # STEP 4: INITIAL EVIDENCE ASSESSMENT

        evidence_result = self.execute_agent(
            "Evidence Assessment Agent",
            self.evidence_agent.assess_evidence,
            weather_result,
            rainfall_result,
            flood_report_result
        )

        evidence_data = evidence_result["data"]

        decision_trace.append({
            "step": 4,
            "agent": "Evidence Assessment Agent",
            "action": (
                "Performed initial evidence assessment."
            ),
            "status": evidence_result["status"],
            "output_summary": evidence_data.get(
                "assessment_reason",
                "Initial assessment completed."
            )
        })

        # STEP 5: FEEDBACK REQUESTS

        feedback_requests = self.identify_recheck_requests(
            evidence_data
        )

        feedback_attempts = []

        if feedback_requests:

            decision_trace.append({
                "step": len(decision_trace) + 1,
                "agent": "Evidence Assessment Agent",
                "action": (
                    "Identified incomplete evidence and requested "
                    "a one-time recheck."
                ),
                "status": "requested",
                "output_summary": (
                    f"{len(feedback_requests)} evidence recheck "
                    "request(s) generated."
                )
            })

            (
                weather_result,
                rainfall_result,
                flood_report_result,
                feedback_attempts
            ) = self.perform_feedback_cycle(
                feedback_requests,
                latitude,
                longitude,
                weather_result,
                rainfall_result,
                flood_report_result,
                communication_log,
                decision_trace
            )

            # STEP 6: UPDATED EVIDENCE ASSESSMENT

            evidence_result = self.execute_agent(
                "Evidence Assessment Agent",
                self.evidence_agent.assess_evidence,
                weather_result,
                rainfall_result,
                flood_report_result
            )

            evidence_data = evidence_result["data"]

            decision_trace.append({
                "step": len(decision_trace) + 1,
                "agent": "Evidence Assessment Agent",
                "action": (
                    "Reassessed evidence after feedback responses."
                ),
                "status": evidence_result["status"],
                "output_summary": evidence_data.get(
                    "assessment_reason",
                    "Updated assessment completed."
                )
            })

        else:

            decision_trace.append({
                "step": len(decision_trace) + 1,
                "agent": "Evidence Assessment Agent",
                "action": (
                    "Checked evidence completeness. No recheck "
                    "request was necessary."
                ),
                "status": "completed",
                "output_summary": (
                    "No missing evidence requiring an agent recheck "
                    "was identified."
                )
            })

        # STEP 7: FINAL EVIDENCE TO ALERT AGENT

        communication_log.append(
            self.send_message(
                "Evidence Assessment Agent",
                "Alert and Recommendation Agent",
                evidence_data.get(
                    "assessment_reason",
                    "Final evidence assessment shared."
                ),
                {
                    "assessment_status": evidence_data.get(
                        "assessment_status"
                    ),
                    "confidence_level": evidence_data.get(
                        "confidence_level"
                    ),
                    "evidence_quality": evidence_data.get(
                        "evidence_quality"
                    ),
                    "human_review_required": evidence_data.get(
                        "human_review_required",
                        True
                    ),
                    "missing_data": evidence_data.get(
                        "missing_data", []
                    ),
                    "consistency_checks": evidence_data.get(
                        "consistency_checks", []
                    ),
                    "feedback_attempts": len(feedback_attempts)
                },
                evidence_result["status"]
            )
        )

        decision_trace.append({
            "step": len(decision_trace) + 1,
            "agent": "Evidence Assessment Agent",
            "action": (
                "Shared the final evidence assessment with "
                "the Alert Agent."
            ),
            "status": evidence_result["status"],
            "output_summary": evidence_data.get(
                "assessment_reason",
                "Evidence assessment unavailable."
            ),
            "confidence_level": evidence_data.get(
                "confidence_level", "NOT AVAILABLE"
            ),
            "evidence_quality": evidence_data.get(
                "evidence_quality", "NOT AVAILABLE"
            ),
            "human_review_required": evidence_data.get(
                "human_review_required", True
            ),
            "missing_data": evidence_data.get("missing_data", []),
            "consistency_checks": evidence_data.get(
                "consistency_checks", []
            )
        })

        # STEP 8: ALERT AGENT

        alert_result = self.execute_agent(
            "Alert and Recommendation Agent",
            self.alert_agent.generate_alert,
            evidence_data
        )

        alert_data = alert_result["data"]

        communication_log.append(
            self.send_message(
                "Alert and Recommendation Agent",
                "System Output",
                alert_data.get(
                    "recommendation",
                    "No recommendation available."
                ),
                {
                    "alert_status": alert_data.get("alert_status"),
                    "priority": alert_data.get("priority"),
                    "human_review_required": alert_data.get(
                        "human_review_required"
                    )
                },
                alert_result["status"]
            )
        )

        decision_trace.append({
            "step": len(decision_trace) + 1,
            "agent": "Alert and Recommendation Agent",
            "action": (
                "Generated a recommendation from the final "
                "evidence assessment."
            ),
            "status": alert_result["status"],
            "output_summary": alert_data.get(
                "assessment_reason",
                alert_data.get(
                    "recommendation",
                    "No recommendation available."
                )
            ),
            "alert_status": alert_data.get(
                "alert_status", "NOT AVAILABLE"
            ),
            "priority": alert_data.get(
                "priority", "NOT AVAILABLE"
            ),
            "recommendation": alert_data.get(
                "recommendation",
                "No recommendation available."
            )
        })

        # STEP 9: COLLECT FINAL AGENT RESULTS

        agents = [
            weather_result,
            rainfall_result,
            flood_report_result,
            evidence_result,
            alert_result
        ]

        completed_agents = [
            agent["agent"]
            for agent in agents
            if agent["status"] == "completed"
        ]

        failed_agents = [
            agent["agent"]
            for agent in agents
            if agent["status"] == "failed"
        ]

        # STEP 10: FINAL COORDINATED RESPONSE

        return {
            "success": len(failed_agents) == 0,

            "orchestrator": "FloodGuard AI Orchestrator",

            "agents_executed": 5,

            "completed_agents": completed_agents,

            "failed_agents": failed_agents,

            "execution_order": [
                agent["agent"] for agent in agents
            ],

            "communication_log": communication_log,

            "agent_messages": communication_log,

            "total_messages": len(communication_log),

            "decision_trace": decision_trace,

            "agent_results": agents,

            "weather_analysis": weather_result,

            "rainfall_analysis": rainfall_result,

            "flood_report_analysis": flood_report_result,

            "evidence_assessment": evidence_result,

            "alert_analysis": alert_result,

            "feedback_loop": {
                "enabled": True,
                "requests_generated": len(feedback_requests),
                "rechecks_attempted": len(feedback_attempts),
                "attempts": feedback_attempts,
                "reassessment_performed": bool(feedback_requests),
                "maximum_rechecks_per_agent": 1,
                "note": (
                    "The orchestrator performs a controlled "
                    "one-time recheck when evidence is missing "
                    "or incomplete. Rechecking does not guarantee "
                    "that missing information will become available."
                )
            },

            "system_note": (
                "Five specialized agents exchange structured "
                "information through the FloodGuard orchestrator. "
                "The orchestrator supports controlled feedback "
                "and one-time evidence rechecks. Evidence assessment "
                "identifies missing information and uncertainty. "
                "Citizen reports require human verification. "
                "Historical rainfall is not a live measurement. "
                "The system does not provide validated flood "
                "predictions or official warnings."
            )
        }
