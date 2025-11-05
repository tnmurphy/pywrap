import modloader

if __name__ == "__main__":

    test_source="""print("Hello wurld")"""
    test_code = compile(test_source, "ml.py", "exec")

    sys.meta_path.insert(0, CodeFinder(test_code, "amodule"))
    import amodule
