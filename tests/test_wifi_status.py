import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from pymobiledevice3.usbmux import MuxDevice

from fuel_chopper import cli


class TerminalOutput(io.StringIO):
    def isatty(self) -> bool:
        return True


class WifiStatusTest(unittest.TestCase):
    def run_until_prompt(self, interface: dict | None) -> str:
        output = TerminalOutput()
        device = MuxDevice(1, "test-phone", "USB")
        price = cli.FuelPrice("Test Station", "U91", 150, "Sydney", "NSW", "2000", -33.87, 151.21)

        def decline(prompt: str) -> str:
            print(prompt)
            return "n"

        with (
            patch("sys.argv", ["fuel-chopper", "--fuel", "U91"]),
            patch.dict("os.environ", {"NO_COLOR": ""}),
            patch.object(cli, "fetch_best_price", return_value=price),
            patch.object(cli, "require_usb_device", return_value=device),
            patch.object(cli, "read_wifi_interface", return_value=interface),
            patch.object(cli, "set_or_clear_location") as set_location,
            patch("builtins.input", side_effect=decline),
            redirect_stdout(output),
            redirect_stderr(output),
        ):
            self.assertEqual(cli.main(), 0)
            set_location.assert_not_called()
        return output.getvalue()

    def test_network_name_with_masked_address_warns_in_red_before_confirmation(self):
        output = self.run_until_prompt({"IO80211SSID": "Test Network", "IO80211BSSID": bytes(6)})
        warning = "Warning: Your iPhone is connected to Wi-Fi. Turn off Wi-Fi in Settings > Wi-Fi."
        self.assertLess(output.index(f"\033[31m{warning}\033[0m"), output.index("[y/N]"))

    def test_disconnected_status_is_green_before_confirmation(self):
        output = self.run_until_prompt({"IO80211SSID": "", "IO80211BSSID": bytes(6)})
        green_status = "\033[32mYour iPhone is not connected to Wi-Fi.\033[0m"
        self.assertLess(output.index(green_status), output.index("[y/N]"))

    def test_unavailable_status_does_not_claim_phone_is_disconnected(self):
        output = self.run_until_prompt(None)
        self.assertNotIn("Wi-Fi", output)
