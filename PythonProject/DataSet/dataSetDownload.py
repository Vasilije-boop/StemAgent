import pandas as pd
import json
import requests
import os
from tqdm import tqdm

output_dir = "downloaded_data"
os.makedirs(output_dir, exist_ok=True)

df=pd.read_csv("../all_c_cpp_release2.0.csv")

errors = 0
print(df.shape)
ground_truth = []
for i, row in tqdm(list(df.iterrows())):
    try:
        files_changed = json.loads(row['files_changed'])
        response = requests.get(files_changed["raw_url"])
        if response.status_code == 200:
            filename = os.path.basename(files_changed["filename"])
            filepath = os.path.join(output_dir, filename)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(response.text)
            ground_truth.append({**row.to_dict(), "files_changed": filename})
    except Exception as e:
        errors +=  1

print(errors)
with open('ground_truth.json', 'w', encoding="utf-8") as f:
    json.dump(ground_truth, f)