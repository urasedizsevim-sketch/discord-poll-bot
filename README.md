# Interactive Button-Based Discord Poll Bot

A reliable and lightweight Discord bot built in Python to create button-based server polls with persistent JSON storage. Designed with modern Slash Commands, interactive UI buttons, real-time vote tracking, and clean Embed outputs.

![Python](https://img.shields.io/badge/python-v3.10%2B-blue?style=flat-square&logo=python)
![discord.py](https://img.shields.io/badge/discord.py-v2.0%2B-blue?style=flat-square&logo=discord)
![License](https://img.shields.io/badge/license-MIT-orange?style=flat-square)

---

## Features

- **Persistent JSON Storage:** Votes and active poll states are saved in `polls.json`, ensuring polls continue working seamlessly even after bot restarts.
- **Interactive Button Controls:** Users can vote with a single click, withdraw their vote by clicking the same button again, or switch options automatically (restricted to one vote per user).
- **Live Embed Updates & Private Previews:** The poll embed updates live with every vote, plus a **Show Results** button lets users view current standings privately.
- **Poll Management & Security:** Includes an **End Poll** button restricted exclusively to the poll author or admins with the `Manage Server` permission, freezing results cleanly.
- **Modern Slash Commands:** Supports up to 5 customizable options (`option1` & `option2` required, `option3`–`option5` optional).

---

## Tech Stack

- **Language:** Python 3
- **Library:** `discord.py` (v2.0+)
- **Data Storage:** Local JSON (`polls.json`)
- **UI Components:** Discord Embeds & Persistent Interactive Views/Buttons

---

## Command Usage

| Command | Arguments | Description | Example |
| :--- | :--- | :--- | :--- |
| `/poll` | `question`, `option1`, `option2`, *(optional `option3`–`5`)* | Creates a live button-based poll embed in the channel. | `/poll question:"Favorite color?" option1:"Blue" option2:"Red" option3:"Green"` |

---

## Preview

![Bot Preview](./demo.gif)

---

## Custom Bot Commissions

Looking for a custom Discord bot tailored for your server, community, or business?  
Feel free to reach out for custom development inquiries.

- **Discord:** `uras0402_95891`
- **Website:** [urasedizsevim.org](https://urasedizsevim.org)
