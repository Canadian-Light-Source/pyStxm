"""Point-by-point SIS3820 simulation for SIMM_ EPICS devices.

The loader selects this device from the EPICS prefix. Configuration and channel
enables still use the simulated IOC PVs; select at least one channel in pyStxm.
Point triggers complete immediately and return synthetic counts without waiting
for an IOC acquisition or the configured dwell. Hardware-triggered/flyer scans
are not simulated here.
"""

import numpy as np
from ophyd.status import DeviceStatus

from bcm.devices.ophyd.sis3820_scalar import SIS3820ScalarDevice
from cls.plotWidgets.utils import gen_complete_spec_chan_name


class SimSIS3820ScalarDevice(SIS3820ScalarDevice):
    """Keep the scaler's EPICS configuration, but simulate point acquisitions."""

    def __init__(self, prefix, name):
        if not prefix.startswith("SIMM_"):
            raise ValueError("Simulated SIS3820 devices require a SIMM_ prefix")
        self._sim_rng = np.random.default_rng()
        self._sim_counts = {}
        super().__init__(prefix, name)

    def trigger(self):
        if not self.is_pxp_scan:
            return super().trigger()

        if not self.enabled_channels_lst:
            raise RuntimeError(
                f"{self.name}: no SIS3820 channels are enabled; "
                "select at least one detector channel before scanning"
            )
        self._sim_counts = {
            channel["chan_num"]: int(self._sim_rng.integers(1, 65536))
            for channel in self.enabled_channels_lst
        }
        status = DeviceStatus(self)
        status.set_finished()
        return status

    def get_read_chan_dict(self):
        if not self.is_pxp_scan:
            return super().get_read_chan_dict()

        channel_numbers, channel_names, _ = self.get_enabled_chans(update_map=False)
        data = {}
        for number, name in zip(channel_numbers, channel_names):
            if self.is_spec_scan:
                name = gen_complete_spec_chan_name(name, self.spec_spid)
            if number not in self._sim_counts:
                self._sim_counts[number] = int(self._sim_rng.integers(1, 65536))
            data[name] = np.array([self._sim_counts[number]])
        return data
