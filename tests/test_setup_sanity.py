"""Sanity checks confirming pytest pythonpath resolves app and ETL modules."""


def test_imports_resolve():
    """:return: None; verifies 01_app, scripts shims, and etl packages import."""
    import config
    import data_loading
    import filters
    import update_data
    import update_kba_data
    from etl.bnetza import update_data as etl_update_data
    from etl.kba import update_kba_data as etl_update_kba_data

    assert config is not None
    assert filters is not None
    assert data_loading is not None
    assert update_data is etl_update_data
    assert update_kba_data is etl_update_kba_data
