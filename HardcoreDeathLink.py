
import json
import logging
import os

from pathlib import Path
from NetUtils import SlotType


class HardcoreDeathTracker:

    def __init__(self, config_path, ctx):
        self.ctx = ctx
        self.logger = logging.getLogger("HardcoreDeathLink")

        self.config_path = Path(config_path).resolve()

        with self.config_path.open("r", encoding="utf-8") as f:
            self.config = json.load(f)

        self.enabled = self.config.get("enabled", True)
        self.lost = False

        self.slots = {}
        self.death_counts = {}
        self.processed_deathlinks = set()

        state_file = self.config.get(
            "state_file",
            "hardcore_state.json"
        )

        self.state_path = (
            self.config_path.parent / state_file
        ).resolve()

        if not self.enabled:
            self.logger.info("Hardcore mode disabled.")
            return

        self._validate_config()
        self.load_state()

        self.logger.info("Hardcore Death Tracker initialized.")

    def _validate_config(self):

        configured_slots = self.config.get("slots", {})

        if not isinstance(configured_slots, dict):
            raise ValueError("'slots' must be an object.")

        for slot_string, settings in configured_slots.items():

            try:
                slot = int(slot_string)
            except (TypeError, ValueError):
                raise ValueError(
                    f"Invalid slot ID: {slot_string}"
                ) from None

            if slot not in self.ctx.slot_info:
                raise ValueError(
                    f"Configured slot {slot} does not exist "
                    "in the loaded seed."
                )

            if self.ctx.slot_info[slot].type != SlotType.player:
                raise ValueError(
                    f"Slot {slot} is not a player slot."
                )

            if not isinstance(settings, dict):
                raise ValueError(
                    f"Invalid configuration for slot {slot}."
                )

            max_deaths = settings.get("max_deaths")

            if type(max_deaths) is not int or max_deaths < 0:
                raise ValueError(
                    f"Invalid max_deaths for slot {slot}."
                )

            if slot in self.slots:
                raise ValueError(
                    f"Duplicate configured slot: {slot}"
                )

            self.slots[slot] = max_deaths
            self.death_counts[slot] = 0

            player = self.ctx.slot_info[slot].name
            game = self.ctx.games[slot]

            self.logger.info(
                f"Hardcore slot {slot}: "
                f"{player} ({game}), "
                f"maximum deaths: {max_deaths}"
            )

        if not self.slots:
            raise ValueError(
                "Hardcore mode enabled but no slots configured."
            )

    def load_state(self):

        if not self.state_path.exists():
            self.logger.info(
                "No previous hardcore state found."
            )
            return

        with self.state_path.open("r", encoding="utf-8") as f:
            state = json.load(f)

        if not isinstance(state, dict):
            raise ValueError("Invalid hardcore state file.")

        if state.get("seed_name") != self.ctx.seed_name:
            raise ValueError(
                "Hardcore state belongs to another seed."
            )

        saved_counts = state.get("death_counts", {})

        if not isinstance(saved_counts, dict):
            raise ValueError("Invalid saved death counts.")

        for slot in self.slots:

            count = saved_counts.get(str(slot), 0)

            if type(count) is not int or count < 0:
                raise ValueError(
                    f"Invalid saved death count for slot {slot}."
                )

            self.death_counts[slot] = count

        saved_lost = state.get("lost", False)

        if type(saved_lost) is not bool:
            raise ValueError("Invalid saved loss status.")

        self.lost = saved_lost

        # Recover a loss if the counter exceeded its limit
        # but the loss flag wasn't saved.
        if any(
            self.death_counts[slot] > maximum
            for slot, maximum in self.slots.items()
        ):
            self.lost = True
            self.save_state()

        self.logger.info(
            f"Restored hardcore deaths: {self.death_counts}"
        )

    def save_state(self):

        state = {
            "seed_name": self.ctx.seed_name,
            "death_counts": {
                str(slot): count
                for slot, count in self.death_counts.items()
            },
            "lost": self.lost
        }

        self.state_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = self.state_path.with_name(
            self.state_path.name + ".tmp"
        )

        with temporary_path.open("w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
            f.flush()
            os.fsync(f.fileno())

        os.replace(temporary_path, self.state_path)

    def handle_deathlink(self, client, data):

        if not self.enabled or self.lost:
            return

        if not client.auth or client.slot is None:
            return

        slot = client.slot

        if slot not in self.slots:
            return

        timestamp = data.get("time")

        if timestamp is None:
            self.logger.warning(
                "Ignoring DeathLink without timestamp: %r", data
            )
            return

        event_id = (client.team, slot, timestamp)

        if event_id in self.processed_deathlinks:
            self.logger.warning(
                "Ignoring duplicate DeathLink: team=%s slot=%s time=%s",
                client.team, slot, timestamp
            )
            return

        self.processed_deathlinks.add(event_id)

        self.death_counts[slot] += 1

        deaths = self.death_counts[slot]
        maximum = self.slots[slot]

        player = self.ctx.slot_info[slot].name
        game = self.ctx.games[slot]

        if deaths > maximum:

            self.lost = True
            self.save_state()

            message = (
                f"!!! HARDCORE RUN LOST !!! "
                f"{player} ({game}) exceeded their death limit! "
                f"{deaths}/{maximum} deaths."
            )

            self.logger.warning(message)
            self.ctx.broadcast_text_all(message)

            return

        self.save_state()

        message = (
            f"{player} ({game}) died! "
            f"({deaths}/{maximum} deaths)"
        )

        self.logger.info(message)
        self.ctx.broadcast_text_all(message)

    def get_death_summary(self):

        lines = []

        for slot, maximum in sorted(self.slots.items()):

            player = self.ctx.slot_info[slot].name
            game = self.ctx.games[slot]
            deaths = self.death_counts[slot]

            lines.append(
                f"{player} ({game}): {deaths}/{maximum} deaths"
            )

        if self.lost:
            lines.insert(
                0,
                "!!! THIS HARDCORE RUN HAS BEEN LOST !!!"
            )
        else:
            lines.insert(
                0,
                "Hardcore Death Tracker:"
            )

        return lines
