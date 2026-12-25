from __future__ import annotations

import warnings
from typing import TYPE_CHECKING, Any


from poelis_sdk import PoelisClient
from poelis_sdk.change_tracker import (
    ItemOrPropertyDeletedWarning,
    PropertyChangeTracker,
    PropertyValueChangedWarning,
)

if TYPE_CHECKING:
    pass


def test_change_tracker_baseline_recording() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", 100, "Price")
    assert "prop1" in tracker._baselines
    assert tracker._baselines["prop1"]["value"] == 100.0
    assert tracker._baselines["prop1"]["name"] == "Price"


def test_change_tracker_no_change() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", 100, "Price")
    
    change_info = tracker.check_changed("prop1", 100, "Price")
    assert change_info is None


def test_change_tracker_detects_change() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", 100, "Price")
    
    change_info = tracker.check_changed("prop1", 150, "Price")
    assert change_info is not None
    assert change_info["old_value"] == 100.0
    assert change_info["new_value"] == 150.0
    assert change_info["name"] == "Price"


def test_change_tracker_warning_emission() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", 100, "Price")
    
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        tracker.warn_if_changed("prop1", 150, "Price")
        
        assert len(w) == 1
        assert issubclass(w[0].category, PropertyValueChangedWarning)
        assert "Price" in str(w[0].message)
        assert "100" in str(w[0].message)
        assert "150" in str(w[0].message)


def test_change_tracker_disabled() -> None:
    tracker = PropertyChangeTracker(enabled=False)
    
    tracker.record_baseline("prop1", 100, "Price")
    assert "prop1" not in tracker._baselines
    
    change_info = tracker.check_changed("prop1", 150, "Price")
    assert change_info is None


def test_change_tracker_value_normalization() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", 100, "Price")
    
    change_info = tracker.check_changed("prop1", 100.0, "Price")
    assert change_info is None
    
    change_info = tracker.check_changed("prop1", 100.1, "Price")
    assert change_info is not None


def test_change_tracker_list_values() -> None:
    tracker = PropertyChangeTracker(enabled=True)
    
    tracker.record_baseline("prop1", [1, 2, 3], "Values")
    
    change_info = tracker.check_changed("prop1", [1, 2, 3], "Values")
    assert change_info is None
    
    change_info = tracker.check_changed("prop1", [1, 2, 4], "Values")
    assert change_info is not None


def test_client_enable_change_detection() -> None:
    client = PoelisClient(api_key="test_key", enable_change_detection=True)
    assert client.enable_change_detection is True
    
    client.enable_change_detection = False
    assert client.enable_change_detection is False
    
    client.enable_change_detection = True
    assert client.enable_change_detection is True


def test_client_auto_configures_files() -> None:
    client = PoelisClient(api_key="test_key", enable_change_detection=True)
    assert client._change_tracker._baseline_file == ".poelis/baseline.json"
    assert client._change_tracker._log_file == "poelis_changes.log"
    
    client2 = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file="custom_baseline.json",
        log_file="custom_log.log",
    )
    assert client2._change_tracker._baseline_file == "custom_baseline.json"
    assert client2._change_tracker._log_file == "custom_log.log"
    
    client3 = PoelisClient(api_key="test_key", enable_change_detection=False)
    assert client3._change_tracker._baseline_file is None
    assert client3._change_tracker._log_file is None


def test_client_clear_baselines() -> None:
    client = PoelisClient(api_key="test_key", enable_change_detection=True)
    
    client._change_tracker.record_baseline("prop1", 100, "Price")
    assert "prop1" in client._change_tracker._baselines
    
    client.clear_property_baselines()
    assert "prop1" not in client._change_tracker._baselines


def test_client_get_changed_properties_returns_latest_change(tmp_path: Any) -> None:
    client = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file=str(tmp_path / "baselines.json"),
        log_file=str(tmp_path / "changes.log"),
    )

    tracker = client._change_tracker
    tracker.record_baseline("prop1", 100, "Price")
    assert tracker.check_changed("prop1", 150, "Price") is not None
    second_change = tracker.check_changed("prop1", 200, "Price")
    assert second_change is not None
    assert client.get_changed_properties() == {"prop1": second_change}


def test_warn_if_deleted_emits_warning_for_recorded_item(tmp_path: Any) -> None:
    tracker = PropertyChangeTracker(
        enabled=True,
        baseline_file=str(tmp_path / "baselines.json"),
        log_file=str(tmp_path / "changes.log"),
    )
    tracker.record_accessed_item("ws.p.item", "Item", item_id="i1")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tracker.warn_if_deleted(item_path="ws.p.item")

    assert any(issubclass(w.category, ItemOrPropertyDeletedWarning) for w in caught)
    assert tracker._deletions_this_session[-1]["path"] == "ws.p.item"


def test_property_wrapper_change_detection() -> None:
    from poelis_sdk.browser import _PropWrapper
    
    client = PoelisClient(api_key="test_key", enable_change_detection=True)
    
    prop_data = {
        "id": "prop1",
        "readableId": "Price",
        "value": "100",
        "parsedValue": 100,
        "__typename": "NumericProperty",
    }
    wrapper = _PropWrapper(prop_data, client=client)
    
    value1 = wrapper.value
    assert value1 == 100
    assert "prop1" in client._change_tracker._baselines
    
    prop_data["value"] = "150"
    prop_data["parsedValue"] = 150
    
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        value2 = wrapper.value
        
        assert value2 == 150
        assert len(w) == 1
        assert issubclass(w[0].category, PropertyValueChangedWarning)


def test_property_wrapper_no_change_detection() -> None:
    from poelis_sdk.browser import _PropWrapper
    
    client = PoelisClient(api_key="test_key", enable_change_detection=False)
    
    prop_data = {
        "id": "prop1",
        "readableId": "Price",
        "value": "100",
        "parsedValue": 100,
        "__typename": "NumericProperty",
    }
    wrapper = _PropWrapper(prop_data, client=client)
    
    value = wrapper.value
    assert value == 100
    assert "prop1" not in client._change_tracker._baselines


def test_property_wrapper_versioned_property_skipped(tmp_path: Any) -> None:
    """Versioned properties are not tracked (they're immutable)."""
    from poelis_sdk.browser import _PropWrapper
    
    baseline_file = str(tmp_path / "test_baseline.json")
    
    client = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file=baseline_file,
    )
    
    prop_data = {
        "id": "prop1",
        "readableId": "Price",
        "value": "100",
        "parsedValue": 100,
        "productVersionNumber": 5,
        "__typename": "NumericProperty",
    }
    wrapper = _PropWrapper(prop_data, client=client)
    
    value = wrapper.value
    assert value == 100
    assert "prop1" not in client._change_tracker._baselines


def test_property_wrapper_missing_id(tmp_path: Any) -> None:
    from poelis_sdk.browser import _PropWrapper
    
    baseline_file = str(tmp_path / "test_baseline.json")
    
    client = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file=baseline_file,
    )
    
    prop_data = {
        "readableId": "Price",
        "value": "100",
        "parsedValue": 100,
        "__typename": "NumericProperty",
    }
    wrapper = _PropWrapper(prop_data, client=client)
    
    value = wrapper.value
    assert value == 100
    assert len(client._change_tracker._baselines) == 0


def test_persistent_baseline_storage(tmp_path: Any) -> None:
    baseline_file = str(tmp_path / "baselines.json")
    
    tracker1 = PropertyChangeTracker(enabled=True, baseline_file=baseline_file)
    
    tracker1.record_baseline("prop1", 100, "Price")
    assert "prop1" in tracker1._baselines
    
    tracker2 = PropertyChangeTracker(enabled=True, baseline_file=baseline_file)
    assert "prop1" in tracker2._baselines
    assert tracker2._baselines["prop1"]["value"] == 100.0
    assert tracker2._baselines["prop1"]["name"] == "Price"


def test_change_logging(tmp_path: Any) -> None:
    import os
    
    log_file = str(tmp_path / "changes.log")
    
    tracker = PropertyChangeTracker(enabled=True, log_file=log_file)
    
    tracker.record_baseline("prop1", 100, "Price")
    
    change_info = tracker.check_changed("prop1", 150, "Price")
    assert change_info is not None
    
    tracker._log_change(change_info)
    
    assert os.path.exists(log_file)
    with open(log_file, "r", encoding="utf-8") as f:
        content = f.read()
        assert "Price" in content
        assert "100" in content
        assert "150" in content


def test_write_change_log(tmp_path: Any) -> None:
    import os
    
    log_file = str(tmp_path / "changes.log")
    
    tracker = PropertyChangeTracker(enabled=True, log_file=log_file)
    
    tracker.record_baseline("prop1", 100, "Price")
    tracker.record_baseline("prop2", 200, "Weight")
    
    tracker.check_changed("prop1", 150, "Price")
    tracker.check_changed("prop2", 250, "Weight")
    
    tracker.write_change_log()
    
    assert os.path.exists(log_file)
    with open(log_file, "r", encoding="utf-8") as f:
        content = f.read()
        assert "Price" in content
        assert "Weight" in content
        assert "100" in content
        assert "150" in content
        assert "200" in content
        assert "250" in content


def test_client_with_persistent_storage(tmp_path: Any) -> None:
    baseline_file = str(tmp_path / "baselines.json")
    log_file = str(tmp_path / "changes.log")
    
    client1 = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file=baseline_file,
        log_file=log_file,
    )
    
    client1._change_tracker.record_baseline("prop1", 100, "Price")
    
    client2 = PoelisClient(
        api_key="test_key",
        enable_change_detection=True,
        baseline_file=baseline_file,
        log_file=log_file,
    )
    
    assert "prop1" in client2._change_tracker._baselines
    
    change_info = client2._change_tracker.check_changed("prop1", 150, "Price")
    assert change_info is not None
    
    client2.write_change_log()
    
    import os
    assert os.path.exists(log_file)


def test_default_change_detection_warns_once_on_first_write(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    client = PoelisClient(api_key="test_key")
    assert client.enable_change_detection is True

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        client._change_tracker.record_baseline("prop1", 100, "Price")
        client._change_tracker.record_baseline("prop2", 200, "Mass")

    assert [w.category for w in caught] == [FutureWarning]
    assert (tmp_path / ".poelis" / "baseline.json").exists()


def test_explicit_change_detection_choice_does_not_warn(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    explicit = PoelisClient(api_key="test_key", enable_change_detection=True)
    set_later = PoelisClient(api_key="test_key")
    set_later.enable_change_detection = True

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        explicit._change_tracker.record_baseline("prop1", 100, "Price")
        set_later._change_tracker.record_baseline("prop1", 100, "Price")


def test_from_env_forwards_constructor_options(monkeypatch) -> None:
    monkeypatch.setenv("POELIS_API_KEY", "test_key")
    client = PoelisClient.from_env(enable_change_detection=False, timeout_seconds=5.0)

    assert client.enable_change_detection is False
    assert client._config.timeout_seconds == 5.0


def test_matlab_facade_keeps_change_detection_without_warning(tmp_path, monkeypatch) -> None:
    """MATLAB users cannot pass the option, so the facade sets it explicitly."""
    from poelis_sdk.matlab_facade import PoelisMatlab

    monkeypatch.chdir(tmp_path)
    matlab = PoelisMatlab(api_key="test_key")

    assert matlab.client.enable_change_detection is True
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        matlab.client._change_tracker.record_baseline("prop1", 100, "Price")
