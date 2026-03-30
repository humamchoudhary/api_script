import pandas as pd
import math
import os

# Load your CSV
df = pd.read_csv("output.csv")

# Folder to save Excel files
output_folder = "devices"
os.makedirs(output_folder, exist_ok=True)

# Settings
devices_per_file = 500
devices = df["device_id"].unique()
total_files = math.ceil(len(devices) / devices_per_file)

for i in range(total_files):
    # Devices for this file
    start_idx = i * devices_per_file
    end_idx = min((i + 1) * devices_per_file, len(devices))
    devices_chunk = devices[start_idx:end_idx]

    # Filter DataFrame for these devices
    df_chunk = df[df["device_id"].isin(devices_chunk)]

    # Excel filename
    file_name = f"devices_chunk_{i}.xlsx"
    file_path = os.path.join(output_folder, file_name)

    # Write to Excel with each device as a separate sheet
    with pd.ExcelWriter(file_path, engine="xlsxwriter") as writer:
        for device in devices_chunk:
            df_device = df_chunk[df_chunk["device_id"] == device]
            sheet_name = str(device)[:31]  # Excel sheet name limit
            df_device.to_excel(writer, sheet_name=sheet_name, index=False)

    print(f"Saved {file_path} with {len(devices_chunk)} devices.")
