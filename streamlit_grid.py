import streamlit as st


class Grid:
    def __init__(self, rows: int=2, columns: int=3):
        """Creates a grid with the given number of rows and columns"""

        if isinstance(rows, int) and isinstance(columns, int):
            self.rows = rows
            self.columns = columns
            self.grid = [st.container() for i in range(self.rows)]
            for i in range(self.rows):
                self.grid[i] = st.columns(self.columns)           
        else:
            raise TypeError("Rows and columns must be integers")

    def __getitem__(self, index):
        """Get the item at the given index"""

        if index in self.grid:
            return self.grid[index]
        else:
            raise KeyError(f"Index '{index}' is not in the grid")
        
    def __setitem__(self, index, method: callable, *args, **kwargs):
        """Set the item at the given index"""

        if index in self.grid:
            with self.grid[index]:
                method(*args, **kwargs)
        else:
            raise KeyError(f"Index '{index}' is not in the grid")
        
    def __len__(self):
        """Get the length of the grid"""

        return len(self.grid)

    def fill(self, input: list, method: callable, fragment_kwargs: bool=True, *args, **kwargs):
            """Fill the grid with the given input and method"""

            if len(input) <= self.rows * self.columns:
                if len(input) < self.rows * self.columns:
                    input += [None for i in range(self.rows * self.columns - len(input))]
                content = [input[i:i + self.columns] for i in range(0, len(input), self.columns)]
                for i, row in enumerate(content):
                    for j, item in enumerate(row):
                        with self.grid[i][j]:
                            if item is not None:
                                item_kwargs = dict(kwargs)
                                if fragment_kwargs:
                                    for key, value in item_kwargs.items():
                                        if isinstance(value, tuple) or isinstance(value, list):
                                            item_kwargs.update({key: value[i*self.columns+j]})
                                method(item, *args, **item_kwargs)
            else:
                NotImplemented