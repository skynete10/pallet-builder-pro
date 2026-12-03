"""Ordered, ID-based selection state shared by the viewers."""


class SelectionManager:
    def __init__(self):
        self.ids = []
        self.primary = ''

    def replace(self, identifiers):
        self.ids = list(dict.fromkeys(identifiers))
        self.primary = self.ids[-1] if self.ids else ''

    def toggle(self, identifier):
        ids = list(self.ids)
        if identifier in ids:
            ids.remove(identifier)
        else:
            ids.append(identifier)
        self.replace(ids)

    def retain(self, valid_ids):
        self.replace(identifier for identifier in self.ids if identifier in valid_ids)
