def test_package_imports():
    import macro_daily

    assert macro_daily.__doc__ == "Macro investment daily digest MVP."
