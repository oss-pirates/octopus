# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot


snapshots = Snapshot()

snapshots['test_send_membership_begin_email 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_payment_notification_email 1'] = '''
    Milý/á Piráte/tko
    next: 10.08.2020
    acccount: 2600643105/2010
    variable: 666
    specific: 42
    note: "členský příspěvek, Freddy Kruger, KS A"
    '''

snapshots['test_send_payment_reminder_email 1'] = '''
    Milý/á Piráte/tko
    next: 01.08.2020
    acccount: 2600643105/2010
    variable: 1234
    specific: 13
    note: "členský příspěvek, Molotov Girl, KS A"
    deadline: 01.09.2020
    '''

snapshots['test_send_payment_repeated_email 1'] = '''
    Milý/á Piráte/tko
    next: 01.08.2020
    date: 04.02.2020
    acccount: 123456789/2010
    '''

snapshots['test_send_person_event_notifications__membership_begin 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_person_event_notifications__payment_notification 1'] = '''
    Milý/á Piráte/tko
    next: 07.12.2021
    acccount: 2600643105/2010
    variable: 99
    specific: 123
    note: "členský příspěvek, Ray Bradbury, KS A"
    '''

snapshots['test_send_person_event_notifications__payment_reminder 1'] = '''
    Milý/á Piráte/tko
    next: 01.08.2020
    acccount: 2600643105/2010
    variable: 1234
    specific: 13
    note: "členský příspěvek, Molotov Girl, KS A"
    deadline: 01.09.2020
    '''

snapshots['test_send_person_event_notifications__supporter_begin 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_person_event_notifications__suspension_payment 1'] = '''
    Milý/á Piráte/tko
    next: 09.05.2021
    acccount: 2600643105/2010
    variable: 33
    specific: 112
    note: "členský příspěvek, Stanislaw Lem, KS B"
    deadline: 09.06.2021
    '''

snapshots['test_send_person_event_notifications__suspension_payment_end 1'] = '''
    Milý/á Piráte/tko
    next: 20.04.2021
    '''

snapshots['test_send_supporter_begin_email 1'] = '''
    Milý/á Piráte/tko
    '''

snapshots['test_send_suspension_payment_email 1'] = '''
    Milý/á Piráte/tko
    next: 01.07.2020
    acccount: 2600643105/2010
    variable: 13
    specific: 88
    note: "členský příspěvek, Miyamoto Musashi, KS B"
    deadline: 01.08.2020
    '''

snapshots['test_send_suspension_payment_end_email 1'] = '''
    Milý/á Piráte/tko
    next: 02.09.2021
    '''
