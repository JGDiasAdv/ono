"""Cofre de mentira para os testes: um JSON na pasta temporária."""
import json, os
import keyring.backend, keyring.errors
ARQ = os.path.join(os.environ["ONO_DADOS"], "cofre_teste.json")


def _ler():
    return json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {}


class Cofre(keyring.backend.KeyringBackend):
    priority = 1

    def get_password(self, s, u): return _ler().get(f"{s}|{u}")

    def set_password(self, s, u, p):
        d = _ler(); d[f"{s}|{u}"] = p; json.dump(d, open(ARQ, "w", encoding="utf-8"))

    def delete_password(self, s, u):
        d = _ler()
        if f"{s}|{u}" not in d: raise keyring.errors.PasswordDeleteError()
        del d[f"{s}|{u}"]; json.dump(d, open(ARQ, "w", encoding="utf-8"))
