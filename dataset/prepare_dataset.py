
import pandas as pd
from pathlib import Path

# Project dataset folder
folder = Path(__file__).parent

# Read the original rainfall dataset
input_file = folder / "gcc_rain_gauge_panel.csv"

df = pd.read_csv(input_file)

# Convert rainfall columns into numeric values
rainfall_columns = [
    "rainfall_mm",
    "rainfall_prev_mm",
    "rainfall_24h_mm",
    "progressive_mm"
]

for column in rainfall_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# Treat negative rainfall values as unavailable
for column in rainfall_columns:
    df.loc[df[column] < 0, column] = pd.NA

# Save the cleaned rainfall observations
output_file = folder / "cleaned_rainfall_data.csv"
df.to_csv(output_file, index=False)

print("Dataset preparation completed!")
print("Total records:", len(df))
print("Saved file:", output_file)
print("\nRainfall columns summary:")
print(df[rainfall_columns].describe())
