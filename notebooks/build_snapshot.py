import json
import zipfile
from pathlib import Path
import pandas as pd

REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW = REPO / "data" / "raw"
OUT_FILE = REPO / "CONTEXT_SNAPSHOT.md"

with open(OUT_FILE, "w", encoding="utf-8") as out:
    # 1. 顶层元数据与标签分布
    out.write("# Project Data & Code Snapshot\n\n## 1. Metadata & Labels\n")
    for meta_path in [REPO / "labels.csv", RAW / "recordings.csv"]:
        if meta_path.exists():
            df_meta = pd.read_csv(meta_path)
            out.write(f"### `{meta_path.relative_to(REPO)}` (rows={len(df_meta)})\n")
            out.write(f"- Columns: `{list(df_meta.columns)}`\n")
            out.write(f"{df_meta.head(2).to_markdown(index=False)}\n\n")

    labels = pd.read_csv(REPO / "labels.csv")
    valid_labels = labels[~labels["label"].isin(["test", "empty"])]
    out.write("### Label Distribution (filtered)\n")
    out.write(f"```\n{valid_labels['label'].value_counts().to_string()}\n```\n\n")

    # 2. 抽样一个有效 .zip，剖析内部所有传感器 CSV 的 Schema
    sample_id = valid_labels["uploadId"].iloc[0]
    sample_zip = RAW / f"{sample_id}.zip"
    out.write(f"## 2. Inside Sensor Zip (`{sample_id}.zip`)\n")
    
    with zipfile.ZipFile(sample_zip) as z:
        for info in sorted(z.infolist(), key=lambda x: x.filename):
            if not info.filename.endswith(".csv"):
                continue
            size_kb = info.file_size / 1000
            if info.file_size == 0:
                out.write(f"- **{info.filename}** (`0.0 KB`): *[EMPTY FILE - DO NOT READ]*\n")
                continue
            try:
                with z.open(info.filename) as f:
                    df_s = pd.read_csv(f, nrows=5)
                cols_str = ", ".join([f"{c} ({t})" for c, t in df_s.dtypes.items()])
                sample_row = df_s.iloc[0].to_dict() if len(df_s) > 0 else {}
                out.write(f"- **{info.filename}** (`{size_kb:.1f} KB`)\n")
                out.write(f"  - Schema: `{cols_str}`\n")
                out.write(f"  - Row 0: `{sample_row}`\n")
            except Exception as e:
                out.write(f"- **{info.filename}** (`{size_kb:.1f} KB`): *[Read Error: {e}]*\n")

    # 3. 提取 notebooks/ 下的纯代码骨架（剥离所有图表与输出）
    out.write("\n## 3. Existing Notebooks Code Skeleton\n")
    for nb_path in sorted((REPO / "notebooks").glob("*.ipynb")):
        nb = json.load(open(nb_path, encoding="utf-8"))
        out.write(f"### `{nb_path.name}`\n```python\n")
        for i, cell in enumerate(nb["cells"]):
            if cell["cell_type"] == "code":
                src = "".join(cell["source"]).strip()
                if src:
                    out.write(f"# [Cell {i+1}]\n{src}\n\n")
        out.write("```\n\n")

print(f"Snapshot saved to {OUT_FILE} ({OUT_FILE.stat().st_size / 1024:.1f} KB)")
