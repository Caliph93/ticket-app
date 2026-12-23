from kivy.app import App
from kivy.uix.boxlayout import BoxLayout


class BaseScreen(BoxLayout):
    def __init__(self, **kw):
        kw.setdefault("orientation", "vertical")
        super().__init__(**kw)

    @property
    def app(self):
        return App.get_running_app()

    @property
    def db(self):
        return App.get_running_app().db
