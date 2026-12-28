# Dataiku'nun TAKLIDI (yalniz bu makinedeki sinamalar icin): moduller yuklensin diye; veriye erisim testte ayrica taklit edilir.
def get_custom_variables():
    return {}
def default_project_key():
    return "DENEME"
class _Yok(object):
    def __init__(self, *a, **k):
        raise RuntimeError("Dataiku bu ortamda yok (taklit)")
Dataset = Folder = _Yok
def api_client():
    raise RuntimeError("Dataiku bu ortamda yok (taklit)")
def __getattr__(ad):
    if ad.startswith("__"):
        raise AttributeError(ad)
    return _Yok
