"""Local, transactional history for a transform dialog."""

TransformValues = tuple[int, int, int, int]


class TransformHistory:
    def __init__(self, initial: TransformValues, limit: int = 2000):
        self.current = initial
        self.past: list[TransformValues] = []
        self.future: list[TransformValues] = []
        self.limit = limit

    def record(self, values: TransformValues) -> None:
        if values == self.current:
            return
        self.past.append(self.current)
        if len(self.past) > self.limit:
            self.past.pop(0)
        self.current = values
        self.future.clear()

    def undo(self) -> TransformValues:
        if self.past:
            self.future.append(self.current)
            self.current = self.past.pop()
        return self.current

    def redo(self) -> TransformValues:
        if self.future:
            self.past.append(self.current)
            self.current = self.future.pop()
        return self.current
