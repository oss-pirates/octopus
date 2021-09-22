# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_send 1'] = 'Potvrzení nové emailové adresy'

snapshots['test_send 2'] = '''Vážený uživateli,

evidujeme žádost o změnu emailové adresy v Pirátských systémech. Pokud jste o změnu nežádali a tento email jste dostali omylem, prosíme ignorujte ho.

Pro potvrzení vlastnictví emailové adresy prosím otevřete odkaz:

http://foo.bar/?token=abcdef

S pozdravem,
Technický odbor, Piráti
'''
