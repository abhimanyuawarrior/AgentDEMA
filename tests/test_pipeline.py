import pandas as pd
from agri_platform.agents.profiling import profile_data
from agri_platform.agents.etl import transform_data
from agri_platform.agents.validation import validate_data

def test_profile_counts():
    df=pd.DataFrame({"rainfall":[10,None,20],"crop":["rice","rice","wheat"]})
    profile,_=profile_data(df)
    assert profile["rows"] == 3
    assert profile["missing_cells"] == 1

def test_etl_repairs_missing_and_duplicates():
    df=pd.DataFrame({"rainfall":[10,None,10],"crop":["rice","wheat","rice"]})
    cleaned,_=transform_data(df,True)
    assert not cleaned.duplicated().any()
    assert cleaned["rainfall"].isna().sum() == 0
    assert cleaned["rainfall"].tolist() == [10,10]
    assert cleaned["crop"].tolist() == ["rice","wheat"]

def test_etl_uses_dtype_specific_missing_value_policy():
    df=pd.DataFrame({
        "rainfall":[10,None,20],
        "crop":pd.Series(["rice",None,"wheat"], dtype="category"),
        "soil_type":pd.Series(["loam",None,"sandy"], dtype="string"),
    })

    cleaned,actions=transform_data(df,True)

    assert cleaned["rainfall"].tolist() == [10,15,20]
    assert cleaned["crop"].tolist() == ["rice","Unknown","wheat"]
    assert cleaned["soil_type"].tolist() == ["loam","Unknown","sandy"]
    assert "Unknown" not in cleaned["rainfall"].astype(str).tolist()
    assert any(action["action"] == "Fill missing rainfall with median" for action in actions)
    assert any(action["action"] == "Fill missing crop with Unknown" for action in actions)

def test_etl_reports_unfillable_numeric_column():
    df=pd.DataFrame({
        "rainfall":pd.Series([None,None], dtype="float64"),
        "crop":["rice",None],
    })

    cleaned,actions=transform_data(df,True)

    assert cleaned["rainfall"].isna().all()
    assert cleaned["crop"].tolist() == ["rice","Unknown"]
    assert any(
        action["action"] == "Missing values in rainfall; median unavailable"
        for action in actions
    )

def test_validation_score():
    df=pd.DataFrame({"x":[1,2,3]})
    assert validate_data(df)["score"] == 100
