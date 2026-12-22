import pandas as pd


def _fill_categorical_missing(series):
    if isinstance(series.dtype, pd.CategoricalDtype):
        if "Unknown" not in series.cat.categories:
            series = series.cat.add_categories(["Unknown"])
        return series.fillna("Unknown")
    return series.fillna("Unknown")


def transform_data(df, auto_repair=True):
    out = df.copy()
    actions=[]
    dup = int(out.duplicated().sum())
    if dup and auto_repair:
        out = out.drop_duplicates()
        actions.append({"action":"Remove exact duplicate rows","affected":dup,"status":"applied"})
    else:
        actions.append({"action":"Duplicate row check","affected":dup,"status":"reported"})
    for col in out.select_dtypes(include="number").columns:
        missing = int(out[col].isna().sum())
        if missing and auto_repair:
            median = out[col].median()
            if pd.notna(median):
                out[col] = out[col].fillna(median)
                actions.append({"action":f"Fill missing {col} with median","affected":missing,"status":"applied"})
            else:
                actions.append({"action":f"Missing values in {col}; median unavailable","affected":missing,"status":"reported"})
        elif missing:
            actions.append({"action":f"Missing values in {col}","affected":missing,"status":"reported"})
    categorical_dtypes = ["object", "category", "string", "bool"]
    for col in out.select_dtypes(include=categorical_dtypes).columns:
        missing = int(out[col].isna().sum())
        if missing and auto_repair:
            out[col] = _fill_categorical_missing(out[col])
            actions.append({"action":f"Fill missing {col} with Unknown","affected":missing,"status":"applied"})
        elif missing:
            actions.append({"action":f"Missing values in {col}","affected":missing,"status":"reported"})
    handled_columns = set(out.select_dtypes(include="number").columns)
    handled_columns.update(out.select_dtypes(include=categorical_dtypes).columns)
    for col in out.columns:
        if col in handled_columns:
            continue
        missing = int(out[col].isna().sum())
        if missing:
            actions.append({"action":f"Missing values in {col}; dtype not supported for automatic repair","affected":missing,"status":"reported"})
    actions.append({"action":"Rows after ETL","affected":len(out),"status":"complete"})
    return out, actions
