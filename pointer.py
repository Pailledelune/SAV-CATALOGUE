# -*- coding: utf-8 -*-
"""Etat du pointeur envoye a node.lua (/event/touch).

Pur (sans evdev) pour etre teste sur PC ; compatible Python 2.7 et 3.

- Ecran tactile : positions absolues (abs_xy), deja mises a l'echelle de l'ecran.
- Souris : deplacements relatifs (rel) additionnes dans un pointeur propre,
  borne a l'ecran ; le champ "mouse" indique que la derniere position vient
  d'une souris (node.lua affiche alors un curseur).
- Un appui + relache arrives dans le meme lot d'evenements ne sont pas perdus :
  button(False) renvoie d'abord l'appui jamais envoye, puis le relache.
"""


class InputState(object):
    def __init__(self, width, height):
        self._w = int(width)
        self._h = int(height)
        self._mx = self._w // 2
        self._my = self._h // 2
        self._sent_down = False
        self.state = dict(down=False, x=0, y=0, mouse=False)

    def _clamp(self):
        self._mx = max(0, min(self._w - 1, self._mx))
        self._my = max(0, min(self._h - 1, self._my))

    def rel(self, dx=0, dy=0):
        self._mx += int(dx)
        self._my += int(dy)
        self._clamp()
        self.state["x"] = self._mx
        self.state["y"] = self._my
        self.state["mouse"] = True

    def abs_xy(self, x=None, y=None):
        if x is not None:
            self.state["x"] = int(x)
        if y is not None:
            self.state["y"] = int(y)
        self.state["mouse"] = False

    def button(self, pressed):
        """Retourne la liste des messages a envoyer immediatement."""
        if pressed:
            # envoye en fin de lot, une fois la position du contact a jour
            self.state["down"] = True
            return []
        sent = []
        if self.state["down"] and not self._sent_down:
            sent.append(dict(self.state, down=True))
        self.state["down"] = False
        sent.append(dict(self.state))
        self._sent_down = False
        return sent

    def flush(self):
        """Message de fin de lot."""
        self._sent_down = self.state["down"]
        return dict(self.state)
