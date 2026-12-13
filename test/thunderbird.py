"""Starts a hidden Thunderbird with a throwaway profile and controls it through Marionette."""
import base64
import json
import os
import pathlib
import shutil
import socket
import subprocess
import time

PORT = 2899
F10 = ""
ESCAPE = ""

PREFS = {
    "marionette.port": PORT,
    # no first-run dialogs
    "app.donation.eoy.version.viewed": 9999,
    "app.update.enabled": False,
    "datareporting.policy.bypassNotification": True,
    "datareporting.policy.dataSubmissionEnabled": False,
    "mail.accounthub.enabled": False,
    "mail.inappnotifications.enabled": False,
    "mail.provider.suppress_dialog_on_startup": True,
    "mail.rights.version": 1,
    "mail.shell.checkDefaultClient": False,
    "mail.spotlight.firstRunDone": True,
    "mailnews.start_page.enabled": False,
    # a proxy that doesn't exist keeps it offline
    "network.proxy.type": 1,
    "network.proxy.http": "127.0.0.1",
    "network.proxy.http_port": 9,
    "network.proxy.ssl": "127.0.0.1",
    "network.proxy.ssl_port": 9,
}


class Thunderbird:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.process = None
        self.socket = None
        self.last_id = 0

    def __enter__(self):
        profile = self.folder / "profile"
        home = self.folder / "home"
        shutil.rmtree(profile, ignore_errors=True)
        profile.mkdir(parents=True)
        home.mkdir(exist_ok=True)

        lines = [f"user_pref({json.dumps(name)}, {json.dumps(value)});" for name, value in PREFS.items()]
        (profile / "user.js").write_text("\n".join(lines) + "\n")

        flatpak = subprocess.check_output(["flatpak", "info", "-l", "org.mozilla.thunderbird"], text=True).strip()
        self.process = subprocess.Popen(
            [
                f"{flatpak}/files/lib/thunderbird/thunderbird",
                "--headless",
                "--no-remote",
                "--new-instance",
                "--marionette",
                "--profile", str(profile),
            ],
            env={
                **os.environ,
                "HOME": str(home),
                "MOZ_HEADLESS_WIDTH": "1440",
                "MOZ_HEADLESS_HEIGHT": "900",
                "MOZ_CRASHREPORTER_DISABLE": "1",
                "MOZ_REMOTE_ALLOW_SYSTEM_ACCESS": "1",
            },
            stdout=open(self.folder / "thunderbird.log", "w"),
            stderr=subprocess.STDOUT,
        )
        try:
            self.connect()
        except BaseException:
            self.process.terminate()
            raise
        return self

    def __exit__(self, *error):
        self.process.terminate()
        self.process.wait()

    def connect(self):
        for _ in range(120):
            try:
                self.socket = socket.create_connection(("127.0.0.1", PORT), timeout=300)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError("Thunderbird did not start, see thunderbird.log")

        self.receive()  # greeting
        self.command("WebDriver:NewSession", capabilities={})
        self.command("Marionette:SetContext", value="chrome")
        self.command("WebDriver:SetTimeouts", script=60000)
        time.sleep(4)

    def receive(self):
        """Messages look like `<length>:<json>`."""
        length = b""
        while not length.endswith(b":"):
            length += self.read(1)
        return json.loads(self.read(int(length[:-1])))

    def read(self, size):
        data = b""
        while len(data) < size:
            chunk = self.socket.recv(size - len(data))
            if not chunk:
                raise RuntimeError("Thunderbird closed the connection")
            data += chunk
        return data

    def command(self, name, **params):
        self.last_id += 1
        message = json.dumps([0, self.last_id, name, params]).encode()
        self.socket.sendall(str(len(message)).encode() + b":" + message)

        _, _, error, result = self.receive()
        if error:
            raise RuntimeError(f"{name}: {error['message']}")
        return result

    def run(self, code, *args):
        """Runs JavaScript in the current window. `await` and `sleep(ms)` work."""
        script = f"""
            const finish = arguments[arguments.length - 1];
            const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
            (async function () {{ {code} }})
                .apply(null, arguments)
                .then(value => finish({{ value }}), error => finish({{ error: String(error) }}));
        """
        result = self.command("WebDriver:ExecuteAsyncScript", script=script, args=list(args), newSandbox=False)["value"]
        if "error" in result:
            raise RuntimeError(result["error"])
        return result.get("value")

    def set_pref(self, name, value):
        self.run("Services.prefs.setIntPref(arguments[0], arguments[1]);", name, value)

    def press(self, key):
        self.command("WebDriver:PerformActions", actions=[{
            "type": "key",
            "id": "keyboard",
            "actions": [{"type": "keyDown", "value": key}, {"type": "keyUp", "value": key}],
        }])
        time.sleep(0.6)

    def install(self, xpi):
        addon = self.command("Addon:Install", path=str(xpi), temporary=False)["value"]
        self.run("""
            const { AddonManager } = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
            const addon = await AddonManager.getAddonByID(arguments[0]);
            await addon.enable();
            await sleep(2500);
        """, addon)

        loaded = self.run("""return !!document.querySelector('link[href$="driftglass.css"]');""")
        if not loaded:
            raise RuntimeError(f"{addon} is installed, but its stylesheet was not loaded")

    def main_window(self):
        return self.command("WebDriver:GetWindowHandle")["value"]

    def switch_to(self, handle):
        self.command("WebDriver:SwitchToWindow", handle=handle)

    def switch_to_type(self, window_type):
        for handle in self.command("WebDriver:GetWindowHandles"):
            self.switch_to(handle)
            if self.run("return document.documentElement.getAttribute('windowtype');") == window_type:
                return
        raise RuntimeError(f"No {window_type} window found")

    def screenshot(self, path):
        time.sleep(1.2)
        image = self.command("WebDriver:TakeScreenshot", full=False, hash=False)["value"]
        path.write_bytes(base64.b64decode(image))
