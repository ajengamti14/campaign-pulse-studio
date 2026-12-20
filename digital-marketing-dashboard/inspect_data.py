from pathlib import Path
import pandas as pd

data_folder = Path("data")
csv_files = list(data_folder.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError("File .csv belum ditemukan di dalam folder 'data/'.")

csv_path = csv_files[0]
df = pd.read_csv(csv_path)

print("Nama file:", csv_path.name)
print("Jumlah baris & kolom:", df.shape)
print("\nDaftar kolom:")
for i, col in enumerate(df.columns, start=1):
    print(f"{i}. {col} ({df[col].dtype})")

print("\n3 baris pertama:")
print(df.head(3).to_string())