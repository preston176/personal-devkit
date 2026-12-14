"""Freeform overview diagram: who talks to whom, numbered in the order things happen.
Run: python3 overview.py  -> overview.png + overview.svg next to this file."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from diagram import Canvas, render  # noqa: E402

c = Canvas(980, 500)
# Grid: 3 columns (x = 20, 370/380, 750) x 2 rows (y = 85, 375). Arrows run between box edges, right angles only.
c.box(20, 85, 220, 110, "Customer", ["anyone outside", "the company"], kind="person")
c.box(370, 75, 250, 215, "Mailbox Listener", kind="system", title_y=101)
c.inner(390, 115, 210, 72, "Inbox scan", "every 5 minutes")
c.inner(390, 200, 210, 72, "Reminder check", "one business day later")
c.box(750, 85, 210, 110, "Teams channel", ["where the team", "sees the alerts"], kind="person")
c.box(20, 375, 220, 100, "Shared inboxes", ["info@example.com", "support@example.com"])
c.box(380, 375, 230, 100, "Listener's memory", ["emails already checked,", "senders already alerted"])
c.box(750, 375, 210, 100, "HubSpot", ["the contact list", "the team keeps"])

c.arrow([(130, 195), (130, 375)]); c.badge(130, 270, 1); c.text(148, 262, ["sends an", "email"], anchor="start")
c.arrow([(370, 240), (305, 240), (305, 425), (240, 425)]); c.badge(305, 300, 2)
c.text(296, 335, ["reads sender,", "subject and time", "only"], anchor="end")
c.arrow([(620, 240), (690, 240), (690, 425), (750, 425)]); c.badge(690, 300, 3)
c.text(700, 335, ["is this a", "contact?"], anchor="start")
c.arrow([(620, 140), (750, 140)]); c.badge(662, 140, 4); c.text(712, 124, "posts the alert")
c.arrow([(855, 195), (855, 375)]); c.badge(855, 270, 5); c.text(873, 262, ["a team member", "adds the", "contact"], anchor="start")
c.arrow([(495, 290), (495, 375)]); c.badge(495, 330, 6); c.text(513, 335, "remembers", anchor="start")
# later / conditional step: dashed, routed over the top
c.arrow([(495, 75), (495, 30), (855, 30), (855, 83)], dashed=True); c.badge(495, 52, 7)
c.text(700, 22, "one reminder in the same thread, next business day, if still missing")

print(render(c, os.path.join(os.path.dirname(os.path.abspath(__file__)), "overview.png")))
