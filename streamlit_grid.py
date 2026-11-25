import streamlit as st

# Eigenes Objekt names Grid, welches st.container und st.columns kombiniert

class Grid: # Erstellen einer neuen Klasse
    def __init__(self, rows: int=2, columns: int=3): # Definition des Grids
        """Creates a grid with the given number of rows and columns"""

        if isinstance(rows, int) and isinstance(columns, int):
            self.rows = rows
            self.columns = columns
            self.grid = [st.container() for i in range(self.rows)] # einbauen der Streamlit Container ins Grid
            for i in range(self.rows):
                self.grid[i] = st.columns(self.columns)           
        else:
            raise TypeError("Höhe und Breite müssen ganze Zahlen sein") # Fehler, falls keine Integer-Values eingegeben wurden

    def __getitem__(self, index): # Funktion erlaubt es auf Elemente des Grids über den Index zuzugreifen
        """Get the item at the given index"""

        if index in self.grid:    # Wenn Index innerhalb des Grids leigt, wird das entsprechende Element zurückgegeben; sonst gibt es einen Fehler
            return self.grid[index]
        else:
            raise KeyError(f"Index '{index}' nicht im Grid vorhanden")
        
    def __setitem__(self, index, method: callable, *args, **kwargs): # Damit werden einzelne Elemente des Grids besetzt
        """Set the item at the given index"""

        if index in self.grid:    # Wenn der Index im Grid liegt, wird über die Methode das Grid an der jeweiligen Stelle besetzt; sonst gibt es einen Fehler
            with self.grid[index]:
                method(*args, **kwargs)
        else:
            raise KeyError(f"Index '{index}' nicht im Grid vorhanden")
        
    def __len__(self):           # Gesamtlänge des Grids kann abgefragt werden - notwendig für die Befüllung
        """Get the length of the grid"""

        return len(self.grid)

    def fill(self, input: list, method: callable, fragment_kwargs: bool=True, *args, **kwargs): # Definition einer Funktion, welche genutzt werden kann um das erstelle Grid zu befüllen (als Ganzes)
            """Fill the grid with the given input and method"""
            # wenn fragment_kwargs, kwargs-Werte, die Tupel oder Listen sind, werden aufgebrochen und einzeln an die Methode für jedes Element übergeben

            if len(input) <= self.rows * self.columns:
                if len(input) < self.rows * self.columns: # falls der Input nicht ausreicht, um das gesamte Grid zu befüllen, werden none Values eingefügt
                    input += [None for i in range(self.rows * self.columns - len(input))]
                content = [input[i:i + self.columns] for i in range(0, len(input), self.columns)]
                for i, row in enumerate(content):         # jede Zeile und jede Spalte wird nacheinander durchgegangen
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