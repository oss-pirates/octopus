# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_send_membership_begin_email 1'] = '<p>Milý/á Piráte/tko</p>'

snapshots['test_send_payment_notification_email 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 10.08.2020<br />
    acccount: 2600643105/2010<br />
    variable: 666<br />
    specific: 42<br />
    note: "členský příspěvek, Freddy Kruger, KS A"</p>'''

snapshots['test_send_payment_reminder_email 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 01.08.2020<br />
    acccount: 2600643105/2010<br />
    variable: 1234<br />
    specific: 13<br />
    note: "členský příspěvek, Molotov Girl, KS A"<br />
    deadline: 01.09.2020</p>'''

snapshots['test_send_payment_repeated_email 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 01.08.2020<br />
    date: 04.02.2020<br />
    acccount: 123456789/2010</p>'''

snapshots['test_send_person_event_notifications__membership_begin 1'] = '<p>Milý/á Piráte/tko</p>'

snapshots['test_send_person_event_notifications__payment_notification 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 07.12.2021<br />
    acccount: 2600643105/2010<br />
    variable: 99<br />
    specific: 123<br />
    note: "členský příspěvek, Ray Bradbury, KS A"</p>'''

snapshots['test_send_person_event_notifications__payment_reminder 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 01.08.2020<br />
    acccount: 2600643105/2010<br />
    variable: 1234<br />
    specific: 13<br />
    note: "členský příspěvek, Molotov Girl, KS A"<br />
    deadline: 01.09.2020</p>'''

snapshots['test_send_person_event_notifications__supporter_begin 1'] = '<p>Milý/á Piráte/tko</p>'

snapshots['test_send_person_event_notifications__suspension_payment 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 09.05.2021<br />
    acccount: 2600643105/2010<br />
    variable: 33<br />
    specific: 112<br />
    note: "členský příspěvek, Stanislaw Lem, KS B"<br />
    deadline: 09.06.2021</p>'''

snapshots['test_send_person_event_notifications__suspension_payment_end 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 20.04.2021</p>'''

snapshots['test_send_supporter_begin_email 1'] = '<p>Milý/á Piráte/tko</p>'

snapshots['test_send_suspension_payment_email 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 01.07.2020<br />
    acccount: 2600643105/2010<br />
    variable: 13<br />
    specific: 88<br />
    note: "členský příspěvek, Miyamoto Musashi, KS B"<br />
    deadline: 01.08.2020</p>'''

snapshots['test_send_suspension_payment_end_email 1'] = '''<p>Milý/á Piráte/tko<br />
    next: 02.09.2021</p>'''

snapshots['test_send_username_changed_email 1'] = '''<p>Milý/á Piráte/tko<br />
    old username: pirate_boy<br />
    new username: Tomas.Jedno</p>'''
