
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

file_path = folder / "cleaned_rainfall_data.csv"

df = pd.read_csv(file_path)

# Use available rainfall measurements
df["rainfall_mm"] = pd.to_numeric(
    df["rainfall_mm"], errors="coerce"
)

df["rainfall_24h_mm"] = pd.to_numeric(
    df["rainfall_24h_mm"], errors="coerce"
)

# Remove records without rainfall measurements
df = df.dropna(subset=["rainfall_mm"])

# Display rainfall summary by location
summary = df.groupby("zone_name").agg(
    average_rainfall=("rainfall_mm", "mean"),
    maximum_rainfall=("rainfall_mm", "max"),
    total_records=("rainfall_mm", "count")
).reset_index()

print("\nFLOODGUARD - RAINFALL ANALYSIS")
print("--------------------------------")
print(summary.to_string(index=False))

# Save analysis results
output_file = folder / "rainfall_summary.csv"
summary.to_csv(output_file, index=False)

print("\nRainfall analysis completed!")
print("Saved:", output_file)
