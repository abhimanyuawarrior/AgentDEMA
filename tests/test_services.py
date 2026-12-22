import pandas as pd

from agri_platform.services import build_chat_prompt, soil_to_dataframe


def test_build_chat_prompt_includes_recent_context_and_latest_question():
    messages = [
        {"role": "user", "content": "What crops suit clay soil?"},
        {"role": "assistant", "content": "Rice and wheat may suit it, depending on drainage."},
        {"role": "assistant", "content": "An API request failed.", "error": True},
    ]

    prompt = build_chat_prompt(messages, "What about rainfall?")

    assert "Farmer: What crops suit clay soil?" in prompt
    assert "Assistant: Rice and wheat may suit it, depending on drainage." in prompt
    assert "API request failed" not in prompt
    assert "Farmer's latest question:\nWhat about rainfall?" in prompt


def test_soil_to_dataframe_flattens_layer_depth_measurements():
    payload = {
        "properties": {
            "layers": [
                {
                    "name": "phh2o",
                    "unit_measure": {"mapped_units": "pH*10"},
                    "depths": [
                        {"label": "0-5cm", "values": {"mean": 63, "Q0.05": 51}},
                    ],
                },
                {
                    "name": "clay",
                    "unit_measure": {"target_units": "g/kg"},
                    "depths": [{"label": "0-5cm", "values": {"mean": 280}}],
                },
            ]
        }
    }

    result = soil_to_dataframe(payload)

    assert result[["property", "depth", "unit", "mean"]].to_dict("records") == [
        {"property": "phh2o", "depth": "0-5cm", "unit": "pH*10", "mean": 63},
        {"property": "clay", "depth": "0-5cm", "unit": "g/kg", "mean": 280},
    ]
    assert result.loc[0, "Q0.05"] == 51
    assert pd.isna(result.loc[1, "Q0.05"])


def test_soil_to_dataframe_returns_empty_for_unrecognized_response():
    assert soil_to_dataframe({"properties": {"layers": []}}).empty
