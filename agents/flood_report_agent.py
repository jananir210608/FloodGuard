
from database.db import get_connection


class FloodReportAgent:

    def analyze_reports(self):

        connection = None
        cursor = None

        try:
            connection = get_connection()

            if connection is None:
                return {
                    "success": False,
                    "message": "Database connection failed."
                }

            cursor = connection.cursor(dictionary=True)

            query = """
                SELECT
                    fr.report_id,
                    fr.report_description,
                    fr.report_status,
                    l.location_name
                FROM flood_reports fr
                JOIN locations l
                    ON fr.location_id = l.location_id
                ORDER BY fr.report_id DESC
            """

            cursor.execute(query)

            reports = cursor.fetchall()

            approved_reports = []
            pending_reports = []
            rejected_reports = []

            for report in reports:

                status = (
                    report.get("report_status") or "Pending"
                ).strip().lower()

                if status == "approved":
                    approved_reports.append(report)

                elif status == "rejected":
                    rejected_reports.append(report)

                else:
                    pending_reports.append(report)

            return {
                "success": True,
                "agent": "Flood Report Agent",

                "total_reports": len(reports),

                "approved_count": len(approved_reports),
                "pending_count": len(pending_reports),
                "rejected_count": len(rejected_reports),

                "approved_reports": approved_reports,
                "pending_reports": pending_reports,
                "rejected_reports": rejected_reports,

                # Retain the original reports field
                # for compatibility with existing agents.
                "reports": reports,

                "message": (
                    "Flood reports retrieved and categorized "
                    "using administrator review status."
                )
            }

        except Exception as error:

            print("Flood Report Agent Error:", error)

            return {
                "success": False,
                "agent": "Flood Report Agent",
                "message": "Unable to retrieve flood reports."
            }

        finally:

            if cursor is not None:
                cursor.close()

            if connection is not None:
                connection.close()
