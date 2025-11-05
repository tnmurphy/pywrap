# from importlib.abc import MetaPathFinder, Loader
from importlib.machinery import ModuleSpec
from types import ModuleType


class CodeLoader:
    """Module Loader for a piece of compiled code."""

    def __init__(self, code, fullname):
        self.code = code
        self.fullname = fullname

    def create_module(self, spec: ModuleSpec):
        mod = ModuleType(spec.name)
        mod.__spec__ = spec
        mod.__loader__ = spec.loader
        mod.__file__ = "CodeLoader"
        mod.__package__ = spec.name.rpartition(".")[0]
        return mod

    def exec_module(self, module):
        before = set(dir(module))
        exec(self.code, module.__dict__)
        after = set(dir(module))
        return None


class CodeFinder:
    def __init__(self, code, fullname):
        self.code = code
        self.fullname = fullname

    def find_spec(self, fullname, path, target=None):
        if fullname == self.fullname:
            loader = CodeLoader(self.code, self.fullname)
            spec = ModuleSpec(fullname, loader=loader)
            return spec
        return None
