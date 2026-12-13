<p align="center"><img src="theme/icon.svg" width="96" alt=""></p>

# Driftglass

A Thunderbird theme with rounded cards on a pale blue background. Comes in light and dark.

| Light | Dark |
| --- | --- |
| ![Mail, light](screenshots/light-mail.png) | ![Mail, dark](screenshots/dark-mail.png) |
| ![Calendar, light](screenshots/light-calendar.png) | ![Calendar, dark](screenshots/dark-calendar.png) |
| ![Compose window, light](screenshots/light-compose.png) | ![Compose window, dark](screenshots/dark-compose.png) |

It also covers the address book, tasks, chat and the event window. There are a few more pictures in [screenshots](screenshots).

## Install

Grab one of the files from the [latest release](https://github.com/dotnomi/driftglass/releases/latest):

- `driftglass-1.0.0.xpi` follows your system
- `driftglass-light-1.0.0.xpi` is always light
- `driftglass-dark-1.0.0.xpi` is always dark

In Thunderbird go to ☰ → Add-ons and Themes, click the gear, choose "Install Add-on From File…" and pick the file. You can install all three and switch between them under Themes.

Needs Thunderbird 140 or newer. I've only tested it with 162 on Linux.

## Good to know

- The menu bar in the compose window is hidden, press F10 to show it.
- Buttons and inputs on the settings and add-ons pages keep their default look. Themes can't change those pages.
- In dark mode, very dark parts of images in mails look a bit lighter than they are.
- A big Thunderbird update might break something. If it does, please open an issue.
- Thunderbird for Android has no theme support.

## Building

```sh
./build.py
```

creates the three `.xpi` files. Almost everything is in [`theme/driftglass.css`](theme/driftglass.css), colours and sizes are at the top.

To check changes there is a script that takes screenshots of a hidden Thunderbird (Flatpak) with sample data. It uses its own profile, not yours.

```sh
python3 test/screenshots.py shots
python3 test/screenshots.py shots --only mail compose
```

## License

[MIT](LICENSE). Not affiliated with Mozilla or Thunderbird.
