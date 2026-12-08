# Hardcore DeathLink Tracker

A custom extension for [Archipelago](https://archipelago.gg/) that tracks player deaths using the DeathLink feature.

Each configured player has an individual death limit for their game. When a player exceeds their limit, the server announces that the hardcore run has been lost.

Death counts are saved locally and persist across server restarts.

## Features

- **Per-player death tracking:** Track deaths independently for each configured Archipelago slot.
- **Per-game identification:** Death notifications identify the player and the game they are playing.
- **Configurable death limits:** Set a different maximum death count for each player.
- **DeathLink integration:** Uses Archipelago's existing DeathLink functionality to detect deaths.
- **Duplicate packet protection:** Prevents retransmitted DeathLink events from counting as multiple deaths.
- **Persistent state:** Death counts and run status survive server restarts.
- **In-game status command:** Use `!deaths` to display everyone's current death count.
- **Non-destructive loss handling:** Exceeding a death limit announces the loss without shutting down the server.

## Requirements

- Python 3.12.10 or newer, but lower than 3.14.
- An Archipelago source checkout containing the Hardcore DeathLink modifications.
- A generated Archipelago multiworld seed.
- Archipelago clients and games that support DeathLink.

Git is recommended but optional. Some Archipelago dependencies may require Git to install successfully.

**Important:** This extension requires running Archipelago from source. The standard Archipelago installer uses packaged executables and does not load modified Python source files.

## Installation

### 1. Obtain the source code

The recommended method is to clone the repository using Git:

```bash
git clone https://github.com/dillon-cullinan/Archipelago.git
cd Archipelago
git checkout feat/HardcoreDeathLink
```

Alternatively, you can download the source without Git:

1. Open the branch on the [GitHub repository](https://github.com/dillon-cullinan/Archipelago/tree/feat/HardcoreDeathLink).
2. Click the **Code** button.
3. Select **Download ZIP**.
4. Extract the archive to a directory on your computer.
5. Open a terminal in the extracted Archipelago directory.

Git is recommended because it makes updating the source easier, but downloading the ZIP is also supported.

### 2. Configure the tracker

Create a file named `hardcore.json` in your Archipelago source directory.

Example configuration:

```json
{
  "enabled": true,
  "state_file": "hardcore_state.json",
  "slots": {
    "1": {
      "max_deaths": 50
    },
    "2": {
      "max_deaths": 25
    },
    "3": {
      "max_deaths": 10
    }
  }
}
```

#### Configuration options

| Option | Description |
|---|---|
| `enabled` | Enables or disables the hardcore tracker. |
| `state_file` | Path to the file used to persist death counts and run status. Relative paths are resolved from the configuration file's directory. |
| `slots` | Defines which Archipelago player slots are tracked. |

Each entry under `slots` represents an Archipelago player slot.

| Option | Description |
|---|---|
| `max_deaths` | Maximum number of deaths allowed before the run is lost. |

The slot numbers must correspond to the player slots in your generated multiworld.

**Death limits are exclusive:** A player with a limit of 50 can die 50 times without losing the run. Their 51st death causes the run to be lost.

Players not included in the configuration are not tracked.

### 3. Generate your multiworld

Generate an Archipelago multiworld normally using the Archipelago Generator.

Make sure the players participating in the hardcore run have DeathLink enabled in their game options.

The tracker uses the slot numbers from the generated seed to associate DeathLink events with their respective players and games.

## Starting the server

Start the modified MultiServer using your generated `.archipelago` file.

**Windows:**

```powershell
python MultiServer.py "C:\Path\To\Your\Seed.archipelago" --hardcore_config hardcore.json
```

**Linux / macOS:**

```bash
python MultiServer.py "/path/to/your/Seed.archipelago" --hardcore_config hardcore.json
```

The `--hardcore_config` argument specifies the configuration file to use.

### Dependency installation

Archipelago automatically checks and installs its required Python dependencies when `MultiServer.py` starts.

If dependencies need to be installed or updated, Archipelago will prompt you to confirm. Press Enter when prompted to proceed.

You do not need to run `ModuleUpdate.py` separately.

For more information, see the official [Archipelago Running From Source documentation](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/running%20from%20source.md).

The tracker initializes after the seed has been loaded. If a previous state file exists for that seed, the tracker restores the saved death counts and run status.

## Using the tracker

Once the server is running, players can connect using their normal Archipelago clients.

### Death notifications

Whenever a configured player dies and sends a DeathLink event, the server announces the death.

Example:

```text
Player1 (Super Mario World) died! (1/50 deaths)
```

When a player exceeds their death limit, the server announces that the hardcore run has been lost.

Example:

```text
!!! HARDCORE RUN LOST !!!
Player1 (Super Mario World) exceeded their death limit!
51/50 deaths.
```

Once the run is lost, additional deaths are ignored. The server continues running normally.

### Checking death counts

Players can use the following command in Archipelago chat:

```text
!deaths
```

Example output:

```text
Hardcore Death Tracker:
Player1 (Super Mario World): 12/50 deaths
Player2 (Minecraft): 8/25 deaths
Player3 (Factorio): 10/10 deaths
```

If the run has been lost, the output will indicate that status.

## Resetting a hardcore run

Death counts and run status are stored in the state file specified by `state_file`.

By default, this is:

```text
hardcore_state.json
```

To reset the run:

1. Stop the Archipelago server.
2. Delete `hardcore_state.json`.
3. Start the server again using the same seed and configuration.

The tracker will initialize with zero deaths for all configured players.

**Do not delete the state file while the server is running.** The server maintains the active state in memory and may recreate the file.

## Persistent state

The state file is generated automatically when the tracker records a death.

Example:

```json
{
  "seed_name": "YOUR_SEED_NAME",
  "death_counts": {
    "1": 12,
    "2": 8,
    "3": 10
  },
  "lost": false
}
```

The state file stores:

- The seed name, to prevent accidentally loading another seed's death counts.
- Each configured player's current death count.
- Whether the hardcore run has been lost.

The configuration file and state file serve different purposes:

- `hardcore.json` defines the rules of the run.
- `hardcore_state.json` stores the progress of the run.

Keep the state file if you intend to continue a run after restarting the server.

## Notes and limitations

- Only players configured in `hardcore.json` are tracked.
- Players must have DeathLink enabled and connected for their deaths to be reported.
- Deaths caused by receiving another player's DeathLink are not intended to count as original deaths.
- Duplicate DeathLink packets with the same team, slot, and timestamp are ignored.
- Duplicate-event tracking is kept in memory and is reset when the server restarts. Death counts and the lost status, however, are persisted.
- The server does not automatically terminate when the run is lost. This allows players to continue connecting and viewing the final death counts.

## Troubleshooting

### The tracker does not start

Check that:

- You are running the modified Archipelago source rather than the standard packaged installer.
- `hardcore.json` exists and contains valid JSON.
- Every configured slot exists in the generated seed.
- Every configured slot has a valid non-negative integer `max_deaths`.
- Your Python version is supported.

### Dependencies fail to install

Check that:

- Python and pip are installed correctly.
- You are using a supported Python version.
- Git is installed if a dependency requires it.

You can also try running the updater manually:

```bash
python ModuleUpdate.py
```

### Deaths are not being counted

Check that:

- The player has DeathLink enabled in their game options.
- The Archipelago client has successfully connected to the server.
- The player is included in `hardcore.json`.
- The server is running with the `--hardcore_config` argument.

### Death counts do not persist

Check that the server has write permissions to the directory containing the configured state file.

Also verify that you are restarting the server with the same seed and configuration.

---

## Credits

- [Archipelago](https://archipelago.gg/) - Multiworld randomizer framework.