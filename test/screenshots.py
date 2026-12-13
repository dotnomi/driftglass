#!/usr/bin/env python3
"""Takes light and dark screenshots of the theme in every part of Thunderbird.

Needs the Thunderbird Flatpak. Your own profile is not touched.
"""
import argparse
import pathlib
import subprocess
import sys

from thunderbird import ESCAPE, F10, Thunderbird

TEST = pathlib.Path(__file__).resolve().parent
ROOT = TEST.parent

OPEN_SPACE = """
    const space = gSpacesToolbar.spaces.find(space => space.name == arguments[0]);
    gSpacesToolbar.openSpace(document.getElementById("tabmail"), space);
    await sleep(arguments[1]);
"""

SET_CALENDAR_DISABLED = """
    const { cal } = ChromeUtils.importESModule("resource:///modules/calendar/calUtils.sys.mjs");
    cal.manager.getCalendars()[0].setProperty("disabled", arguments[0]);
    await sleep(1500);
"""


class Screenshots:
    def __init__(self, thunderbird, folder):
        self.tb = thunderbird
        self.folder = folder
        self.mode = "light"
        self.main = thunderbird.main_window()

    def set_mode(self, mode):
        self.mode = mode
        self.tb.set_pref("ui.systemUsesDarkTheme", int(mode == "dark"))
        self.tb.run("""
            const tabmail = document.getElementById("tabmail");
            tabmail.closeOtherTabs(tabmail.tabInfo[0]);
            tabmail.currentAbout3Pane.threadTree.table.body.focus();
            await sleep(1500);
        """)

    def save(self, name):
        self.tb.screenshot(self.folder / f"{self.mode}-{name}.png")
        print(f"{self.mode}-{name}")

    def open(self, space, wait=2500):
        self.tb.run(OPEN_SPACE, space, wait)

    def first_tab(self):
        self.tb.run("document.getElementById('tabmail').switchToTab(0); await sleep(500);")

    def select_mail(self, index):
        self.tb.run("""
            document.getElementById("tabmail").currentAbout3Pane.threadTree.selectedIndex = arguments[0];
            await sleep(2000);
        """, index)

    def mail(self):
        self.save("mail")

        self.select_mail(2)
        self.save("attachment")
        self.tb.run("""
            const message = document.getElementById("tabmail").currentAboutMessage;
            message.document.getElementById("attachmentToggle").click();
            await sleep(800);
        """)
        self.save("attachment-open")
        self.select_mail(1)

    def layouts(self):
        self.tb.set_pref("mail.pane_config.dynamic", 0)
        self.save("layout-classic")
        self.tb.set_pref("mail.pane_config.dynamic", 1)
        self.save("layout-wide")
        self.tb.set_pref("mail.pane_config.dynamic", 2)

        self.tb.set_pref("mail.threadpane.listview", 1)
        self.save("layout-table")
        self.tb.set_pref("mail.threadpane.listview", 0)

    def message(self):
        self.tb.run("""
            const tabmail = document.getElementById("tabmail");
            const messageURI = tabmail.currentAbout3Pane.gDBView.URIForFirstSelectedMessage;
            tabmail.openTab("mailMessageTab", { messageURI, background: false });
            await sleep(3000);
        """)
        self.save("message")
        self.tb.run("const tabmail = document.getElementById('tabmail'); tabmail.closeTab(tabmail.currentTabInfo);")

    def addressbook(self):
        self.open("addressbook")
        self.save("addressbook-empty")
        self.tb.run("""
            const page = document.getElementById("tabmail").currentTabInfo.browser.contentWindow;
            page.cardsPane.cardsList.selectedIndex = 0;
            await sleep(1200);
        """)
        self.save("addressbook")

    def calendar(self):
        self.open("calendar")
        self.save("calendar")
        self.tb.run("document.getElementById('calTabMonth').click(); await sleep(1500);")
        self.save("calendar-month")
        self.tb.run("document.getElementById('calTabWeek').click();")

        self.tb.run(SET_CALENDAR_DISABLED, True)
        self.save("calendar-notice")
        self.tb.run(SET_CALENDAR_DISABLED, False)

    def tasks(self):
        self.open("tasks")
        self.save("tasks")

    def chat(self):
        self.open("chat")
        self.save("chat")

    def settings(self):
        self.open("settings", wait=3500)
        self.save("settings")
        self.tb.run("openAddonsMgr(); await sleep(3500);")
        self.save("addons")
        self.tb.run("MsgAccountManager(null); await sleep(3500);")
        self.save("accounts")

    def event(self):
        self.tb.run("""
            const command = document.getElementById("calendar_new_event_command");
            setTimeout(() => command.doCommand(), 0);
            await sleep(4000);
        """)
        self.tb.switch_to_type("Calendar:EventDialog")
        self.save("event")
        self.close_window()

    def compose(self):
        self.tb.run((TEST / "compose.js").read_text())
        self.tb.switch_to_type("msgcompose")
        self.save("compose")

        self.tb.press(F10)
        self.save("compose-menu")
        self.tb.press(ESCAPE)

        self.tb.run("document.getElementById('button-contacts').click(); await sleep(2000);")
        self.save("compose-contacts")
        self.tb.run("document.getElementById('button-contacts').click(); window.gContentChanged = false;")
        self.close_window()

    def close_window(self):
        self.tb.run("setTimeout(() => window.close(), 200);")
        self.tb.switch_to(self.main)
        self.tb.run("await sleep(1000);")


AREAS = [
    "mail", "layouts", "message", "addressbook", "calendar", "tasks", "chat", "settings", "event", "compose",
]


def newest_package():
    subprocess.run([sys.executable, ROOT / "build.py"], check=True, stdout=subprocess.DEVNULL)
    return max(ROOT.glob("driftglass-[0-9]*.xpi"), key=lambda file: file.stat().st_mtime)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=pathlib.Path, help="where to put the screenshots")
    parser.add_argument("--only", nargs="+", choices=AREAS, default=AREAS, metavar="AREA",
                        help="limit to some areas: " + ", ".join(AREAS))
    parser.add_argument("--xpi", type=pathlib.Path, help="test this package instead of a fresh build")
    args = parser.parse_args()

    folder = args.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    xpi = (args.xpi or newest_package()).resolve()

    with Thunderbird(folder / "thunderbird") as tb:
        tb.run((TEST / "setup.js").read_text())
        tb.install(xpi)

        screenshots = Screenshots(tb, folder)
        for mode in ("light", "dark"):
            screenshots.set_mode(mode)
            for area in args.only:
                screenshots.first_tab()
                getattr(screenshots, area)()


if __name__ == "__main__":
    main()
