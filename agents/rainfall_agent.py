
import pandas as pd
from pathlib import Path


class RainfallAnalysisAgent:

    def analyze_rainfall(self):

        file_path = (
            Path(__file__).parent.parent
            / "dataset"
            / "rainfall_summary.csv"
        )

        try:
            if not file_path.exists():
                return {
                    "success": False,
                    "message": "Rainfall dataset not found."
                }

            df = pd.read_csv(file_path)

            return {
                "success": True,
                "agent": "Rainfall Analysis Agent",
                "total_zones": len(df),
                "rainfall_data": df.to_dict(
                    orient="records"
                )
            }

        except Exception as error:
            return {
                "success": False,
                "message": str(error)
            }
