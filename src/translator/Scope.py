class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.symbols = {}

    def define(self, name, type_):
        if name in self.symbols:
            raise Exception(f"Повторное объявление {name}")
        self.symbols[name] = type_

    def resolve(self, name):
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.resolve(name)
        return None
