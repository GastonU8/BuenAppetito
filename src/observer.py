# Patron OBSERVER para manejar actualizaciones de capacidad y reservas

class Observer:
    def update(self, data):
        raise NotImplementedError


class Subject:
    def __init__(self):
        self._observers = []

    def attach(self, observer: Observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: Observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, data):
        for observer in self._observers:
            observer.update(data)
